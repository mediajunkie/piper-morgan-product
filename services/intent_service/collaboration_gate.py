"""#1510 FTUX-TRUST — compose vs. execute: the collaborate-first gate.

PM's spec (2026-08-07, verbatim): "It clearly does not involve writing out
anywhere by default. Piper should work with the user first before immediately
jumping to task completion, until/unless the user has established that working
model."

What lives here (the UNGATED half, per PPM's 2026-08-09 unblock memo):

1. **The declaration surface** — a per-user declared working mode:
   - ``WorkingMode.COLLABORATE`` (the default; nobody has to declare it):
     Piper drafts/proposes and checks in before external writes when the
     request isn't an explicit imperative.
   - ``WorkingMode.EXECUTE`` (explicitly declared, e.g. "just do things
     directly from now on"; revertible, e.g. "ask me first from now on"):
     ambiguous requests escalate to direct execution.
   Persisted per-user in the ``users.preferences`` JSONB column — the
   existing DB-backed preference store (#1422; same store the onboarding
   formality writer and ``PersonalityProfile.load_with_preferences`` use).
   Deliberately NOT ``UserPreferenceManager``: that store is in-memory and
   per-instance — a "persisted" mode there would silently reset on restart.

2. **Framing classification** — deterministic compose / execute / ambiguous
   read of the request phrasing. Explicit framing wins both ways: a compose
   ask ("help me write…") collaborates even in execute mode (executing a
   request for drafting HELP is the Jake failure again), and an explicit
   imperative ("create an issue…") executes even in collaborate mode. Only
   AMBIGUOUS framing consults the declared mode — that is the "tied to the
   declared mode, not hardcoded per-verb" requirement. A QUESTION (#2057:
   "how do I archive Foo?") never executes a write and never consults the
   mode (consent_gate.decide_consent).

3. **The gate decision** (``gate_holds``) + the collaboration/confirmation
   copy the wired handler surfaces.

Layer context (diagnosed 2026-08-09): the Understanding layer cannot express
compose-vs-execute — the classifier prompt has no compose-side action name
for issue writes, so "help me write a ticket about X" emits create_ticket —
and the Acting layer executed any classified write action unconditionally.
The classifier half is routing-moratorium material (corpus/inversion); this
module is the action-layer half, which is where a declared-mode gate belongs
regardless: deterministic, mode-tied, and testable.

Deliberately NOT built (blocked pending PM, per PPM memo): anything
inferential — counters, per-kind thresholds, trust decay, graduation
matrices. Do not add them here without PM's ruling on the #1510 fork.
"""

from __future__ import annotations

import logging
import re
from enum import Enum
from typing import Any, Optional

from services.intent_service.reminder_copy import markdown_literal

logger = logging.getLogger(__name__)

WORKING_MODE_PREF_KEY = "working_mode"
"""users.preferences JSONB key holding the declared working mode ('collaborate'/'execute')."""


class WorkingMode(str, Enum):
    """The user's declared compose-vs-execute working model (#1510)."""

    COLLABORATE = "collaborate"
    EXECUTE = "execute"


# Framing verdicts (strings, not an enum — they travel into log lines and tests)
FRAMING_COMPOSE = "compose"
FRAMING_EXECUTE = "execute"
FRAMING_AMBIGUOUS = "ambiguous"
# #2057 (Arch's ruling 2026-10-16, issue comment 6219485412; ADR-080 D4): a
# QUESTION asks how, not for the act. On a WRITE it never executes, and the
# declared mode never escalates it (consent_gate.decide_consent). Not one of
# the router-hint values (_VALID_FRAMINGS below): a hint can never claim it,
# and evaluate_consent lets the regex's QUESTION read beat any hint.
FRAMING_QUESTION = "question"

# #1970: the gate's three values ARE the vocabulary any untrusted framing
# claim (the understanding-layer router's raw JSON "framing" key; the #1970
# context-carried hint, validated in consent_gate.py) is checked against —
# no new enum (ADR-080 D1's design). One shared validity check so "what
# counts as valid" lives in exactly one place next to the constants.
_VALID_FRAMINGS = frozenset({FRAMING_COMPOSE, FRAMING_EXECUTE, FRAMING_AMBIGUOUS})


def is_valid_framing(value: Any) -> bool:
    """Is ``value`` exactly one of the three values :func:`classify_framing`
    returns? Any other value (wrong type, unknown string, None) is invalid —
    callers drop an invalid claim to None rather than propagate it.

    The ``isinstance`` guard matters, not just style: every caller here
    feeds this an UNTRUSTED value (raw parsed JSON, or whatever landed in
    ``context["inversion_framing"]``), which can be a dict or list — both
    unhashable, so ``value in <frozenset>`` would raise ``TypeError``
    instead of returning False. Checking the type first means an
    unhashable claim is simply invalid, never a crash."""
    return isinstance(value, str) and value in _VALID_FRAMINGS


# #1509 (2026-08-13): the tracked derivation swap LANDED — gate membership is
# now DERIVED from the declared WorkflowEntry.effect via the unified consent
# decision (services/intent_service/consent_gate.py; boundary condition named
# there). This set's remaining role is COPY-SURFACE SELECTION ONLY: actions
# whose consent check renders as the rich draft-collaboration turn below
# (slot-filled subject, shape-the-body invitation) instead of the generic
# yes/no consent check. It decides HOW a held turn reads, never WHETHER a
# turn is held — adding an action here does not gate it, and removing one
# does not ungate it.
DRAFT_COLLABORATION_ACTIONS = frozenset(
    {
        "create_issue",
        "create_github_issue",
        "create_item",
        "create_ticket",
        "make_github_issue",
        "new_github_issue",
    }
)

# Back-compat alias (pre-#1509 name). The semantics changed with the rename —
# see the comment above — so new code should use DRAFT_COLLABORATION_ACTIONS.
GATED_WRITE_ACTIONS = DRAFT_COLLABORATION_ACTIONS


def is_draft_collaboration_action(action: Optional[str]) -> bool:
    """Does a held consent turn for this action render as the draft
    collaboration (this module's copy) rather than the generic check
    (consent_gate's)? Copy-surface selection only — never gate membership."""
    return action in DRAFT_COLLABORATION_ACTIONS


# ---------------------------------------------------------------------------
# Framing classification (deterministic)
# ---------------------------------------------------------------------------

# Compose markers: the user is asking to WORK ON the artifact together.
# "draft" is compose by definition — a draft is the thing you make before
# filing, so even imperative "draft a ticket…" is a compose ask.
_COMPOSE_RE = re.compile(
    r"""
    \bhelp\s+me\b
    | \blet'?s\b
    | \bcan\s+we\b | \bcould\s+we\b | \bshould\s+we\b
    | \btogether\b
    | \bwork\s+with\s+me\b
    | \bdraft\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Execute markers: an explicit imperative aimed at the write itself, allowing
# politeness/address prefixes ("please…", "hey piper, …", "can you…").
# #1509 verb generalization: the gate now covers EVERY WRITE-effect rail
# action (update/comment/reminder/preference families, not just creates), so
# the imperative verb list carries those families' verb-initial shapes —
# "change the title of issue #108 to X" and "remind me at 3pm to Y" are
# explicit imperatives and must read EXECUTE, or the generalized gate would
# confiscate imperatives (the thing #1510 promised it never does).
# "draft"/"write" stay OUT: drafting is compose by definition (#1510).
#
# complete/finish/done (#1595 Phase 3, Arch ruling 2026-10-04, in-reply-to
# ask-lead-to-arch-cc-cxo-ppm-complete-todo-entry-parked-write-consent-gate-
# holds-plain-completions-2026-10-04.md): NOT a policy change — this
# contract comment already says the gate "covers EVERY WRITE-effect rail
# action", so a WRITE rail entry whose verb is missing here is a coverage
# gap in an EXISTING contract, not a new judgment. complete_todo registering
# as a WRITE rail entry (Arch's 2026-10-03 §4 ruling) surfaced the gap: its
# plainest phrasings ("complete todo 1", "complete my hydrate reminder")
# were reading AMBIGUOUS, arming a generic consent check instead of
# executing. See TestExecuteVocabCoverage (tests/test_architecture_
# enforcement.py) for the mechanical ratchet that catches the next one
# (link/archive/restore will each hit this in turn per Arch's memo).
# "clear" is deliberately NOT added here — it is where completion and
# deletion collide (#1605); a clear-family ask must reach that
# disambiguation BEFORE either this gate or the #1190 destructive-confirm
# gate arms its own question. See reminder_clear.is_clear_family_passthrough
# (the single predicate both tiers call) and its two call sites:
# destructive_confirm.build_todo_delete_confirmation and the WRITE/COLLABORATE
# branch in intent_service._dispatch_action_rail.
#
# archive/restore (#1595 Phase 3, Arch's 2026-10-04 manage_portfolio split,
# §2): archive_project / restore_project register as WRITE rail entries with
# `flip_write_allowlist_key` set — TestExecuteVocabCoverage (tests/test_
# architecture_enforcement.py) therefore requires their verbs here, same
# coverage-gap-in-an-existing-contract reasoning as complete/finish/done
# above, caught by the SAME mechanical ratchet that comment introduced
# ("link/archive/restore will each hit this in turn"). "add" is already
# covered (the literal word is in the base list above) — add_project needed
# no new verb.
#
# link (#1595 Phase 3, Arch's 2026-10-03 §2 manage_repos split): link_repo
# registers as a WRITE rail entry with `flip_write_allowlist_key` set —
# TestExecuteVocabCoverage therefore requires its verb here too, same
# coverage-gap reasoning, same mechanical ratchet (this is the "link" Arch's
# memo named as the next one to hit it).
#
# connect (#1595 Phase 3, Arch's 2026-10-04 §2 ruling, corpus-driven
# coverage): the PRIOR comment here said "connect" is "an extraction-layer
# synonym, never a registry verb" and declined to add it — true of the
# OLD registry-verb-only check (test_every_qualifying_verb_classifies_
# execute, which only probes ONE synthetic phrase per action, f"{verb} the
# item"), which cannot see that a corpus phrase using a DIFFERENT verb
# still names the SAME op. The NEW corpus-driven test
# (test_every_corpus_write_phrase_classifies_execute) resolves each corpus
# row's `manage_repos` legacy label to its link/list sub-family (the SAME
# "Link operations" vs "List operations" grouping pre_classifier.py's own
# REPO_MANAGEMENT_PATTERNS comments already draw) and found two real corpus
# rows — "connect my repository to the project" / "connect octocat/
# hello-world to the project" — that resolve to link_repo (WRITE) and did
# NOT classify EXECUTE. Added because the test demanded it, not by
# inspection (Arch's own words): this IS the "add connect because the test
# demands it" ruling landing.
#
# don't let me forget / need to remember (discovered BUILDING the
# corpus-driven test, not anticipated by Arch's memo): two corpus rows
# (REMINDER_PATTERNS literals, phase3-conversion) resolve directly to
# create_reminder (WRITE, no alias needed) and also failed — "don't let me
# forget to submit the report" / "I need to remember to submit my
# timesheet". Neither is verb-initial, so no single verb addition covers
# them; added as two additional anchor phrases (not a bare verb) recognizing
# the SAME idiomatic reminder-trigger shape REMINDER_PATTERNS already claims
# as create_reminder with confidence 1.0 — without this, a confidently
# pre-classified create_reminder turn phrased this way reads AMBIGUOUS here
# and arms an unnecessary "shall I?" COLLABORATE pause (consent_gate.
# decide_consent's PRIVATE/WRITE/ambiguous/default-mode cell) for a request
# the pre-classifier was never unsure about.
_EXECUTE_RE = re.compile(
    r"^\s*"
    # #2098 (2026-10-20): "Actually, change the title to …" (Web's scenario-B3 turn,
    # now a corpus row) is an imperative behind a discourse marker; "actually" joins
    # the lead-ins TestExecuteVocabCoverage demands be transparent. A DESTRUCTIVE
    # action still CONFIRMs in every cell, so the marker changes no consent outcome
    # there; for a WRITE it reads as the same request without the marker.
    r"(?:(?:please|hey|hi|ok(?:ay)?|piper|actually)[,!\s]+)*"
    r"(?:go\s+ahead\s+and\s+)?"
    r"(?:(?:can|could|would|will)\s+you\s+(?:please\s+)?)?"
    # 1943 (2026-10-06): "I want you to clear …" / "I'd like you to …" are
    # imperatives with a stated subject — the same request, not a question.
    r"(?:i\s+(?:want|'?d\s+like|would\s+like)\s+you\s+to\s+(?:please\s+)?)?"
    r"(?:"
    r"(?:create|file|open|make|add|submit|log"
    r"|update|change|set|edit|modify|rename"
    r"|comment|reply|post|remind|use|append|assign|schedule|mark|move"
    r"|complete|finish|done|clear"
    r"|archive|restore|link|connect"
    # 2026-10-09 (Phase 3 rule-10 rows): archive/restore/add_project imperatives
    # the corpus now carries — "hide the project", "put … away", "unarchive",
    # "bring back …", "start a new project" — per this regex's #1509 contract
    # (every WRITE rail action's verb-initial shape), enforced by
    # TestExecuteVocabCoverage.
    r"|hide|put|unarchive|bring\s+back|start)\b"
    r"|don'?t\s+let\s+me\s+forget\b"
    r"|(?:i\s+)?need\s+to\s+remember\b"
    # 1943: "I'm done with the first and the third" — a completion stated
    # in the first person is an execute request for complete_todo.
    r"|i(?:'m|\s+am)\s+done\s+with\b"
    r")",
    re.IGNORECASE,
)


# #2057 question framing. A permission rule that errs toward not writing, so
# it is not a routing pattern (Arch: it lives HERE, in the gate, never in
# pre_classifier.py). Evaluated only AFTER the anchored imperative check, so
# "can you archive Foo?" stays an imperative. Triggered by an interrogative
# head or a trailing "?". The one list of heads; keep it small.
_QUESTION_HEAD_RE = re.compile(
    r"^\s*(?:(?:please|hey|hi|ok(?:ay)?|piper|so|um|and)[,!\s]+)*"
    r"(?:"
    r"how\b"  # how do I / how would I / how can I / how to
    # what/why/when/where/which only with an auxiliary after them: "what
    # happens if I archive Foo", but not "when I get home remind me to ...".
    r"|(?:what|why|when|where|which)(?:'s|\s+(?:do|does|did|is|are|was|would|will"
    r"|can|could|should|happens?))\b"
    r"|(?:should|can|could|do|would|may|might)\s+i\b"
    r"|is\s+(?:there|it\s+possible)\b"  # is there a way to ...
    r")",
    re.IGNORECASE,
)


def is_question_framed(message: Optional[str]) -> bool:
    """#2057: interrogative head or trailing "?" (the head list is
    ``_QUESTION_HEAD_RE``). Says nothing about the anchored imperative;
    :func:`classify_framing` checks that first."""
    text = (message or "").strip()
    if not text:
        return False
    return text.endswith("?") or bool(_QUESTION_HEAD_RE.search(text))


def classify_framing(message: Optional[str]) -> str:
    """Deterministic compose/execute/ambiguous read of a request's phrasing.

    The ANCHORED execute check runs first (#1509 ordering fix): it only
    matches an imperative verb at the head of the message (politeness
    prefixes allowed), so a verb-initial imperative that merely MENTIONS a
    compose word later ("add the draft notes to the meeting doc") reads as
    the imperative it is. Compose-phrased asks are untouched by the ordering:
    "help me create…", "let's write…", and bare "draft…" all fail the
    anchored execute match and land on their compose markers exactly as
    before. Anything with neither marker is AMBIGUOUS — and ambiguity is
    exactly what the declared mode (default: collaborate) decides.

    #2057: after the execute check, a question (``is_question_framed``) is
    QUESTION, which no mode escalates to a write.
    """
    text = (message or "").strip()
    if not text:
        return FRAMING_AMBIGUOUS
    if _EXECUTE_RE.search(text):
        return FRAMING_EXECUTE
    # #2057: a question (not an anchored imperative) is QUESTION, before the
    # compose markers: "how can we archive Foo?" asks how. For a WRITE,
    # QUESTION and COMPOSE both collaborate, so the order changes no
    # draft-collaboration turn (decide_consent).
    if is_question_framed(text):
        return FRAMING_QUESTION
    if _COMPOSE_RE.search(text):
        return FRAMING_COMPOSE
    return FRAMING_AMBIGUOUS


# ---------------------------------------------------------------------------
# Mode declarations (the declaration surface, detection half)
# ---------------------------------------------------------------------------

# A declaration is a STANDING instruction, so it needs a durative marker
# ("from now on", "going forward", …) — a bare "just do it" is a one-off nudge
# about the current task, not a working-model change. "go back to…" carries
# its own durativity (it names a standing state to return to). "by default"
# added 2026-08-13 (#1591): PM's live declaration was "…by default from now
# on" — "by default" alone is durative by meaning ("make this the standing
# default") and is shared with the standup-mode declaration detector.
_DURATIVE_RE = re.compile(
    r"\b(?:from\s+now\s+on|going\s+forward|in\s+(?:the\s+)?future|always|"
    r"by\s+default|go\s+back\s+to)\b",
    re.IGNORECASE,
)


def has_durative_marker(message: Optional[str]) -> bool:
    """Public read of the shared durative-marker vocabulary (#1591: the
    standup-mode declaration detector composes with THIS definition of
    "standing instruction" rather than growing a diverging copy — #1555)."""
    return bool(message and _DURATIVE_RE.search(message))


# Collaborate-mode declarations / reverts. Checked FIRST: negated execute
# phrasings ("stop doing things directly…") contain execute-ish substrings.
_COLLAB_DECL_RE = re.compile(
    r"""
    \bcheck(?:ing)?\s+with\s+me\b
    | \bask(?:ing)?\s+(?:me\s+)?(?:first|before)\b
    | \bdrafts?\s+first\b
    | \bwork(?:ing)?\s+with\s+me\b
    | \bcollaborat(?:e|ing|ion)\b
    | \bstop\s+(?:just\s+)?doing\s+things\s+directly\b
    | \bdon'?t\s+just\s+do\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Execute-mode declarations (PM's example: "just do things directly from now on").
_EXEC_DECL_RE = re.compile(
    r"""
    \bjust\s+do\s+(?:things|it|them)\b
    | \bdo\s+things\s+directly\b
    | \bdon'?t\s+ask\b
    | \bno\s+need\s+to\s+(?:ask|check|confirm)\b
    | \bskip\s+the\s+(?:draft|check|confirmation)s?\b
    | \bexecute\s+mode\b
    """,
    re.IGNORECASE | re.VERBOSE,
)


def detect_mode_declaration(message: Optional[str]) -> Optional[WorkingMode]:
    """Detect an explicit working-mode declaration; None for anything else.

    Conservative on purpose: requires a durative marker so task requests and
    one-off nudges never flip a standing mode. Collaborate/revert phrasings
    win over execute phrasings (negations contain execute substrings).
    """
    text = (message or "").strip()
    if not text or not _DURATIVE_RE.search(text):
        return None
    if _COLLAB_DECL_RE.search(text):
        return WorkingMode.COLLABORATE
    if _EXEC_DECL_RE.search(text):
        return WorkingMode.EXECUTE
    return None


# ---------------------------------------------------------------------------
# Persistence — users.preferences JSONB (the existing per-user pref store)
# ---------------------------------------------------------------------------


async def _load_preferences(user_id: str) -> dict:
    """Read users.preferences for one user. Seam kept tiny for testability."""
    from sqlalchemy import select

    from services.database.models import User
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        row = await session.execute(select(User.preferences).where(User.id == str(user_id)))
        prefs = row.scalar_one_or_none()
        return prefs or {}


async def _save_preference(user_id: str, key: str, value) -> bool:
    """Write one key into users.preferences. False if the user row is absent."""
    from sqlalchemy import select

    from services.database.models import User
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(select(User).where(User.id == str(user_id)))
        user = result.scalar_one_or_none()
        if user is None:
            return False
        # New dict on purpose: reassignment is what marks the JSONB column
        # dirty; mutating the existing dict in place can silently not persist.
        prefs = dict(user.preferences or {})
        prefs[key] = value
        user.preferences = prefs
        await session.commit()
        return True


async def get_working_mode(user_id: Optional[str]) -> WorkingMode:
    """The user's declared working mode; COLLABORATE when unset/unknown/error.

    Fail-safe direction is load-bearing: a storage error must degrade to
    collaborate-first (draft and ask), never escalate to direct execution.
    """
    if not user_id:
        return WorkingMode.COLLABORATE
    try:
        raw = (await _load_preferences(str(user_id))).get(WORKING_MODE_PREF_KEY)
    except Exception as e:  # silent-ok: fail-safe DIRECTION is the point — a storage error degrades to collaborate-first (draft+ask), never escalates to direct execution (#1510)
        logger.warning("working_mode_read_failed user_id=%s error=%s", user_id, e)
        return WorkingMode.COLLABORATE
    try:
        return WorkingMode(raw)
    except (ValueError, TypeError):
        return WorkingMode.COLLABORATE


async def read_declared_working_mode(user_id: Optional[str]) -> Optional[str]:
    """#1595 snapshot read: the mode the user actually DECLARED, or None.

    Unlike :func:`get_working_mode`, this does NOT default to collaborate —
    the SessionSnapshot must distinguish "declared collaborate" from "never
    declared" (a fabricated declaration would be routing context that was
    never said; contract item 3 forbids fabricated values). An unset key or
    an unrecognized stored value reads as None. A storage error RAISES —
    the one caller is the fail-open snapshot assembly, which maps the raise
    to None + a ``field_errors`` entry; swallowing here would erase that
    distinction. Gate decisions must keep using ``get_working_mode`` (its
    collaborate-first error direction is load-bearing THERE).
    """
    if not user_id:
        return None
    raw = (await _load_preferences(str(user_id))).get(WORKING_MODE_PREF_KEY)
    try:
        return WorkingMode(raw).value
    except (ValueError, TypeError):
        return None


async def set_working_mode(user_id: Optional[str], mode: WorkingMode) -> bool:
    """Persist a declared working mode. False = not persisted (be honest about it)."""
    if not user_id:
        return False
    try:
        return await _save_preference(str(user_id), WORKING_MODE_PREF_KEY, mode.value)
    except Exception as e:  # silent-ok: False = "not persisted", surfaced to the caller honestly rather than claiming a save that did not happen
        logger.warning("working_mode_write_failed user_id=%s error=%s", user_id, e)
        return False


# ---------------------------------------------------------------------------
# The gate decision
# ---------------------------------------------------------------------------


async def gate_holds(action: Optional[str], message: Optional[str], user_id: Optional[str]) -> bool:
    """True → collaborate (draft + ask) instead of executing this action.

    #1509: now a DELEGATION to the unified consent decision
    (``consent_gate.decide_consent`` — one function for all three gate
    paths; the boundary condition is named there, not here). The #1510
    semantics are unchanged as a projection of that matrix:
    - Non-write actions never hold (effect < WRITE → PROCEED).
    - COMPOSE framing always holds; EXECUTE framing never holds — the
      default confiscates ambiguity, not imperatives.
    - AMBIGUOUS framing is decided by the declared mode. Mode-tied,
      not per-verb: membership is the DECLARED WorkflowEntry.effect (the
      derivation swap the old GATED_WRITE_ACTIONS comment tracked).
    - DESTRUCTIVE actions never hold HERE (decide_consent → CONFIRM): the
      #1190 confirmation gate at the rail owns them.
    """
    from services.intent_service.consent_gate import (
        ConsentDecision,
        effect_for_action,
        evaluate_consent,
        outwardness_for_action,
    )
    from services.shared_types import EffectClass, Outwardness

    effect = effect_for_action(action)
    if effect is None or effect < EffectClass.WRITE:
        return False
    # #1509 outwardness axis: pass the DECLARED outwardness so this
    # projection consults the same 36-cell matrix as the rail (COLLABORATE
    # cells are outwardness-invariant today, but the decision stays whole —
    # no second, narrower matrix hiding in a delegating caller).
    outwardness = outwardness_for_action(action) or Outwardness.PRIVATE
    verdict = await evaluate_consent(effect, message, user_id, outwardness=outwardness)
    return verdict is ConsentDecision.COLLABORATE


# ---------------------------------------------------------------------------
# Copy builders (deterministic, no LLM — testable and honest)
# ---------------------------------------------------------------------------


def draft_open_question(
    subject: Optional[str] = None,
    body: Optional[str] = None,
    draft_bound: bool = True,
) -> str:
    """#1665: the drafted-issue turn's OPEN QUESTION, per state — the exact
    substring ``build_collaboration_response`` embeds, factored out so the
    arm site can store the SAME rendered copy on the pending-offer record
    (store what was said, never re-render — one source, no drift).

    States mirror the response builder's branches:
    - both slots given → the draft is ready; the open ask is the file
      confirm (``draft_bound=False`` keeps the unbound teach phrasing);
    - subject only → the body ask;
    - body only → the title ask (#1649 partial);
    - neither → "What's it about?" (#1630 subjectless arm).
    """
    if subject and body:
        if draft_bound:
            return 'If it looks right, say "file it as is" and I\'ll ' "create it right now."
        return (
            'When it looks right, say something like "create this issue '
            f"in owner/repo about {subject}\" and I'll file it."
        )
    if subject:
        return "What should the body say — the problem, steps to reproduce, impact?"
    if body:
        return (
            "What should the title be? A short headline is plenty — give me "
            "one and the draft is ready to file."
        )
    return (
        "What's it about? A sentence on the problem is plenty — we can shape "
        "the title and details together from there."
    )


def build_collaboration_response(
    subject: Optional[str] = None,
    repository: Optional[str] = None,
    draft_bound: bool = False,
    body: Optional[str] = None,
) -> str:
    """The collaborate-first reply for a gated issue-write: draft + ask.

    Proposes a starting draft grounded in what was extractable from the
    request and asks ONLY for what is genuinely missing — it never announces
    a write, and it never re-asks for a slot the request explicitly gave
    (#1649: PM stated subject AND description in quotes and still got
    "What's it about?" — teach-then-ignore).

    ``draft_bound`` (#1571): the caller armed the drafted-issue pending
    binding, so "file it as is" now actually routes — teach THAT phrase.
    Never teach it unbound (#1571's original defect was teaching a phrase
    that didn't route). A SUBJECTLESS ask arms a minimal carrier too
    (#1630 — so the "What's it about?" answer binds instead of routing
    through the greedy chain), but its copy still teaches no file phrase:
    the draft has no content yet, and the bind reply teaches it once it
    does.

    ``body`` (#1649): an explicitly-stated description. With BOTH slots
    given the draft is fully shaped — present it (the #1627 bind-reply echo
    shape) ready to file, no question asked. With only the body given, ask
    only for the missing title.
    """
    where = f" in **{markdown_literal(repository)}**" if repository else ""
    # #1665: the open ask embeds via draft_open_question — the SAME function
    # the arm site stores on the pending-offer record, so the stored copy is
    # a verbatim substring of this message by construction.
    if subject and body:
        return (
            "Here's the draft from what you gave me — nothing is filed "
            f"yet{where}:\n\n"
            f"**Title**: {subject}\n\n"
            f"**Body**:\n{body}\n\n"
            "Tell me what to add or change. "
            f"{draft_open_question(subject, body, draft_bound)} "
            "(If you'd rather I just file things directly, say "
            '"just do things directly from now on" and I will.)'
        )
    if subject:
        if draft_bound:
            execute_line = (
                'If this draft works as-is, say "file it as is" and I\'ll ' "create it right now. "
            )
        else:
            execute_line = (
                'When it looks right, say something like "create this issue '
                f"in owner/repo about {subject}\" and I'll file it. "
            )
        return (
            "Happy to shape this with you before anything gets filed. "
            f"Here's a draft to start from{where}:\n\n"
            f"**Title**: {subject}\n\n"
            f"{draft_open_question(subject, None)} "
            f"Tell me what to add or change. {execute_line}"
            "(If you'd rather I just file things directly, say "
            '"just do things directly from now on" and I will.)'
        )
    if body:
        # #1649 partial: description given, title missing — ask ONLY for the
        # title. No file phrase yet (#1571's never-teach-unbound rule: the
        # draft isn't file-ready without a title); the bind reply teaches it
        # once the answer names the draft.
        return (
            "Happy to shape this with you before anything gets filed. "
            f"I've got the description — here's the draft so far{where}:\n\n"
            f"**Body**:\n{body}\n\n"
            f"{draft_open_question(None, body)} "
            "(If you'd rather I just file things directly, say "
            '"just do things directly from now on" and I will.)'
        )
    return (
        "Happy to work on this ticket with you before anything gets filed. "
        f"{draft_open_question(None, None)} "
        "(If you'd rather I just file things directly, say "
        '"just do things directly from now on" and I will.)'
    )


def mode_confirmation_message(mode: WorkingMode, persisted: bool) -> str:
    """Confirmation copy for a working-mode declaration.

    ``persisted=False`` must be visible to the user — claiming a durable mode
    change that didn't save would be a confabulated capability.
    """
    if mode is WorkingMode.EXECUTE:
        msg = (
            "Got it — I'll act on your requests directly from now on. "
            'Say "ask me first from now on" any time and I\'ll go back to '
            "drafting things with you before acting."
        )
    else:
        msg = (
            "Got it — I'll draft and check with you before taking action "
            'from now on. Say "just do things directly from now on" if you '
            "want me to act without checking."
        )
    if not persisted:
        msg += (
            "\n\n(Heads up: I couldn't save that preference just now, so it "
            "may not stick across sessions.)"
        )
    return msg
