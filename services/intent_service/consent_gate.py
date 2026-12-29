"""#1509 TRUST-CONSENT — the UNIFIED consent decision (one function, one seam).

THE NAMED BOUNDARY CONDITION (issue #1509 AC-1 — written down here, never
inferred per call site):

    A consent check stands between intent-formation and execution whenever the
    classified action's DECLARED EffectClass is WRITE or above (the Arch-ruled
    ``needs_consent = effect >= WRITE`` derivation, shared_types.py) AND the
    request's framing does not itself carry consent:

    - DESTRUCTIVE effect  -> CONFIRM, always (the #1190 yes/no gate; framing
      and working mode never weaken it — an execute-mode user still confirms).
    - WRITE effect, COMPOSE framing ("help me write...")   -> COLLABORATE.
    - WRITE effect, EXECUTE framing (explicit imperative)  -> PROCEED — the
      imperative IS the consent; the gate confiscates ambiguity, never
      imperatives (#1510).
    - WRITE effect, AMBIGUOUS framing -> the user's declared WorkingMode
      decides: COLLABORATE by default; PROCEED only after the user has
      established execute mode ("just do things directly from now on").
    - READ effect -> PROCEED, always. Reads are not consent territory
      (PM 2026-08-13, effect-weighting: "wrong list != lost data").

    THE OUTWARDNESS AXIS (#1509, ratified PM + CXO + PPM 2026-08-15) — a
    SECOND dimension, orthogonal to effect: effect measures how hard the data
    state is to undo; outwardness measures who else witnesses the action.
    Scope boundary (CXO's ruling, declared on ``shared_types.Outwardness``,
    never inferred per call site): OUTWARD = the action IS a communication
    act (a comment, a message, a filed issue) — NOT "touches data someone
    could theoretically later see". Consequence in this matrix (CXO's
    mechanism ruling): outward-WRITE is neither a second DESTRUCTIVE
    ("always confirm") nor a silent pass-with-logging. Under
    collaborate/ambiguous cells it checks exactly as today; wherever a
    DECLARED trust mode (WorkingMode.EXECUTE) lets an outward WRITE proceed,
    it proceeds WITH a disclosure line — Piper states what it's about to do
    and to whom BEFORE doing it (the #1605 variant-two "say it out loud"
    pattern), a transparency add-on, never a yes/no gate. DESTRUCTIVE stays
    CONFIRM in every outwardness cell (close/reopen stay DESTRUCTIVE and
    PRIVATE — PPM's settled boundary case; the axes are jointly exhaustive
    over reasons for care, not redundant nets over the same actions).

This module generalizes — it does not parallel — the two prior gates:

- #1190 (``destructive_confirm.py``) built CONFIRM for the DESTRUCTIVE tier.
  Its rail branch now takes the CONFIRM verdict from :func:`decide_consent`
  (for DESTRUCTIVE the verdict is CONFIRM in every cell, so behavior is
  identical; the decision now has one home).
- #1510 (``collaboration_gate.py``) built COLLABORATE for the create-issue
  family. Its ``gate_holds`` now delegates to :func:`decide_consent`, with the
  action's effect looked up from the workflow registry (the swap its own
  GATED_WRITE_ACTIONS comment tracked) — the create family keeps its richer
  draft-collaboration copy, selected via ``DRAFT_COLLABORATION_ACTIONS``
  (a COPY-SURFACE choice, not a gate-membership list).
- The #1510 verified-inference rail (``verified_inference.py``) measures a
  DIFFERENT quantity — inference confidence, not action consent — and PM's
  ruling keeps process-steering signals distinct. The two compose here via
  :func:`decide_verb_interpretation` (PM 2026-08-13: unmapped verbs over
  stateful operations ASK, effect-weighted), which weights the rail's
  read-back trigger by the candidate mapping's EffectClass instead of
  re-deriving either mechanism.

WHERE IT FIRES (routing moratorium honored — no pre-classifier or prompt
changes): at the #1124 action rail in ``IntentService.process_intent``,
post-classification, exactly where #1190's gate already sat — plus the
``_handle_create_issue`` backstop for legacy non-rail paths. The check turn
binds via the EXISTING #846 pending-offer store using #1190's action-agnostic
``pending_action`` carrier and acceptance workflow — acceptance re-dispatches
the ORIGINAL intent; the "yes" is never re-classified. No parallel store, no
parallel acceptance path.

TRANSCRIPT LEGIBILITY (#1509 AC-5): every held turn SAYS a check happened —
the check copy names the action in plain words and states its effect tier
(derived via ``capability_legibility.describe_effect``, never hand-written
per action), and the result carries ``consent_check_pending`` /
``destructive_confirmation_pending`` intent_data flags.

DECLINE PROPERTIES (CXO's invitation properties): declining is cheap (one
word), changes nothing else (the pop already cancelled the pending action;
the decline copy says so), and nothing nags — the same request would be
checked again ONLY because consent is per-action-instance. Deliberately NOT
reused here: the verified-inference session decline memory. Suppressing a
CONSENT check after a decline would make the next identical request execute
silently — decline memory must never lower a safety gate (it suppresses
re-asking about a preference, not re-checking an action).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any, Dict, Optional

import structlog

from services.intent_service.reminder_copy import markdown_literal
from services.shared_types import EffectClass, Outwardness

if TYPE_CHECKING:
    # Type-only: the runtime imports stay local to the functions that need
    # them (import cycle — see decide_consent / decide_verb_interpretation).
    from services.intent_service.collaboration_gate import WorkingMode
    from services.intent_service.verified_inference import (
        VerificationDecision,
        VerificationMetaMode,
    )

# #1970: structlog, not stdlib logging — this module's one log call
# (log_framing_disagreement_if_any) needs structured kwargs
# (action/hint/regex/outward), which stdlib logging.Logger.info() does not
# accept. Matches the sibling understanding-layer/live-consult modules'
# convention; nothing else in this module logged before #1970.
logger = structlog.get_logger(__name__)


# Marker inside a consent-check pending_action payload (the #1190 carrier is
# action-agnostic; ``kind`` is how the offer seam names an abandoned check in
# its logs without a parallel store — the verify_inference convention).
CONSENT_CHECK_KIND = "consent_check"


class ConsentDecision(str, Enum):
    """What the consent boundary requires before this action may execute."""

    PROCEED = "proceed"  # framing/mode/effect carry consent — execute now
    # #1509 outwardness: execute now, but the reply STATES what is being done
    # and to whom before the handler's own result — a disclosure line, never
    # a yes/no gate (CXO's mechanism ruling; the #1605 variant-two pattern).
    # Strictly MORE transparent than PROCEED, strictly LESS blocking than
    # COLLABORATE — a fourth verdict, not a modifier on the others.
    PROCEED_WITH_DISCLOSURE = "proceed_with_disclosure"
    COLLABORATE = "collaborate"  # engage the user first (draft/check turn)
    CONFIRM = "confirm"  # explicit yes/no required (#1190 destructive tier)


def decide_consent(
    effect: EffectClass,
    framing: str,
    mode: "WorkingMode",  # collaboration_gate.WorkingMode (TYPE_CHECKING import above)
    outwardness: Outwardness = Outwardness.PRIVATE,
) -> ConsentDecision:
    """THE consent decision — one function, consulted by every gate path.

    Full matrix (denominator: 2 outwardness x 3 effects x 3 framings x
    2 modes = 36 cells, every cell asserted in
    test_consent_gate_1509.TestConsentDecisionMatrix):

    ==========  ==========  =========  ===========  ==============
    outwardness effect      framing    COLLABORATE  EXECUTE mode
    ==========  ==========  =========  ===========  ==============
    PRIVATE     READ        compose    PROCEED      PROCEED
    PRIVATE     READ        execute    PROCEED      PROCEED
    PRIVATE     READ        ambiguous  PROCEED      PROCEED
    PRIVATE     WRITE       compose    COLLABORATE  COLLABORATE
    PRIVATE     WRITE       execute    PROCEED      PROCEED
    PRIVATE     WRITE       ambiguous  COLLABORATE  PROCEED
    PRIVATE     DESTRUCTIVE compose    CONFIRM      CONFIRM
    PRIVATE     DESTRUCTIVE execute    CONFIRM      CONFIRM
    PRIVATE     DESTRUCTIVE ambiguous  CONFIRM      CONFIRM
    OUTWARD     READ        compose    PROCEED      PROCEED
    OUTWARD     READ        execute    PROCEED      PROCEED
    OUTWARD     READ        ambiguous  PROCEED      PROCEED
    OUTWARD     WRITE       compose    COLLABORATE  COLLABORATE
    OUTWARD     WRITE       execute    PROCEED      PROCEED_W_DISC
    OUTWARD     WRITE       ambiguous  COLLABORATE  PROCEED_W_DISC
    OUTWARD     DESTRUCTIVE compose    CONFIRM      CONFIRM
    OUTWARD     DESTRUCTIVE execute    CONFIRM      CONFIRM
    OUTWARD     DESTRUCTIVE ambiguous  CONFIRM      CONFIRM
    ==========  ==========  =========  ===========  ==============

    #2057 (Arch's ruling 2026-10-16, issue comment 6219485412): a fourth
    framing, ``question`` (``collaboration_gate.FRAMING_QUESTION``), adds 12
    cells. READ -> PROCEED, DESTRUCTIVE -> CONFIRM (as every framing); WRITE
    -> COLLABORATE in BOTH modes and both outwardness values. A question
    never executes a write, and the declared execute mode never escalates
    it (the AMBIGUOUS escalation does not apply). Mode-invariant. The rail
    (``_dispatch_action_rail``) answers a question about an op that has a
    how-to line with that statement instead of arming the check
    (``adopted_category_reads_only.question_how_to``).

    The PRIVATE half IS the pre-axis 18-cell matrix, unchanged — PRIVATE is
    today's semantics, which is why the parameter may default to it (the
    default can never weaken a cell; see WorkflowEntry.outwardness).

    The OUTWARD half differs from PRIVATE in exactly two cells, both under
    the DECLARED trust mode (WorkingMode.EXECUTE), and in both the decision
    gets STRICTLY MORE careful, never less (the doctrine tests pin this):
    wherever trust mode lets an outward WRITE proceed, Piper still states
    what it's about to do and to whom BEFORE doing it (CXO's mechanism
    ruling: a disclosure line, not a yes/no gate — Jake's incident class
    keeps real protection, an ambiguous outward request under the default
    mode still asks, without making a trusted user re-confirm every GitHub
    comment forever).

    Cell-level rationale for the OUTWARD half:
    - OUTWARD x READ: PROCEED — a communication act creates or sends
      content, which is a write by definition, so an OUTWARD READ is
      unrepresentable by the scope boundary; the cells exist because the
      type space contains them, and they rule the safe thing.
    - OUTWARD x WRITE x compose: COLLABORATE both modes — same as PRIVATE
      (executing a request for drafting HELP is the Jake failure, #1510).
    - OUTWARD x WRITE x execute x COLLABORATE mode: PROCEED, no disclosure —
      same as today. The imperative IS the consent, and the user themselves
      said the action out loud this turn; the disclosure discipline attaches
      to the DECLARED trust mode, where actions can also fire on ambiguity.
    - OUTWARD x WRITE x execute x EXECUTE mode: PROCEED_WITH_DISCLOSURE —
      CXO's "under a declared TRUST mode, it still states what it's about
      to do and to whom before doing it" is unqualified over outward writes
      proceeding in trust mode; disclosure is not confirmation, so this
      re-confirms nothing.
    - OUTWARD x WRITE x ambiguous x EXECUTE mode: PROCEED_WITH_DISCLOSURE —
      the headline cell: the declared trust mode still proceeds (the
      graduation the user asked for, unrevoked), but the outward act is
      said out loud first.
    - OUTWARD x DESTRUCTIVE: CONFIRM in every cell — outwardness never
      substitutes for, weakens, or doubles the #1190 tier (a second
      "always confirm" would be DESTRUCTIVE by another name — CXO).

    Why DESTRUCTIVE never weakens: #1190's PM ruling is blast-radius
    protection — an execute-mode user still confirms destructive actions
    (different failures need different protections), and a compose-phrased
    destructive ask gets the STRONGER check, not a draft chat that would
    drop the deferred-action carrier.

    Why WRITE+compose collaborates even in execute mode: executing a request
    for drafting HELP is the Jake failure again (#1510).

    Mode-consultation property (updated for the axis): PRIVATE consults the
    declared mode in exactly the WRITE x AMBIGUOUS cell (unchanged); OUTWARD
    WRITE additionally consults it on execute framing (the disclosure hangs
    on whether trust mode is declared). Every other cell is mode-invariant —
    asserted in tests.
    """
    from services.intent_service.collaboration_gate import (
        FRAMING_COMPOSE,
        FRAMING_EXECUTE,
        FRAMING_QUESTION,
        WorkingMode,
    )

    if effect == EffectClass.DESTRUCTIVE:
        return ConsentDecision.CONFIRM
    if effect == EffectClass.READ:
        return ConsentDecision.PROCEED
    # WRITE — explicit framing wins both ways; ambiguity goes to the mode.
    # #2057: a question never writes and is never escalated by the mode.
    if framing in (FRAMING_COMPOSE, FRAMING_QUESTION):
        return ConsentDecision.COLLABORATE
    if framing == FRAMING_EXECUTE:
        if outwardness == Outwardness.OUTWARD and mode is WorkingMode.EXECUTE:
            return ConsentDecision.PROCEED_WITH_DISCLOSURE
        return ConsentDecision.PROCEED
    # AMBIGUOUS framing — the declared mode decides.
    if mode is WorkingMode.EXECUTE:
        if outwardness == Outwardness.OUTWARD:
            return ConsentDecision.PROCEED_WITH_DISCLOSURE
        return ConsentDecision.PROCEED
    return ConsentDecision.COLLABORATE


# ---------------------------------------------------------------------------
# #1970 — permissiveness order over the three framing values (OUTWARD only)
# ---------------------------------------------------------------------------
#
# D3's OUTWARD rule is "use the LESS PERMISSIVE of the hint and the regex
# read". That requires a total order over {execute, compose, ambiguous} —
# derived here from decide_consent's own WRITE branches above, not assumed.
#
# Walk the WRITE row of decide_consent for every (outwardness, mode) cell:
#
#   mode=COLLABORATE: execute -> PROCEED;            compose -> COLLABORATE;
#                      ambiguous -> COLLABORATE               (ties compose)
#   mode=EXECUTE:      execute -> PROCEED[_WITH_DISC]; compose -> COLLABORATE;
#                      ambiguous -> PROCEED[_WITH_DISC]        (ties execute)
#
# So execute's decision is NEVER less permissive than ambiguous's, and
# ambiguous's is NEVER less permissive than compose's, in either mode —
# with the tie landing on a DIFFERENT neighbor depending on mode (compose
# under COLLABORATE, execute under EXECUTE). That is a genuine, verified
# total order: EXECUTE (most permissive) > AMBIGUOUS > COMPOSE (least).
#
# ⚠️ This is NOT "execute, then compose, then ambiguous" — compose is the
# LEAST permissive of the three, not the middle one. Framing it the other
# way round would be unsafe: if the hint said "compose" and the regex read
# "ambiguous" under a declared EXECUTE mode, treating ambiguous as "less
# permissive than compose" would pick ambiguous as the OUTWARD winner and
# let the write PROCEED_WITH_DISCLOSURE — exactly the case D3 exists to
# stop (a communication act proceeding on the regex's word alone when the
# hint said the user was asking for collaboration). Verified against the
# matrix above, not guessed; asserted by TestFramingPermissivenessOrder in
# tests/unit/services/intent_service/test_consent_framing_hint_1970.py.
#
# #2057: "question" ranks BELOW compose. decide_consent treats the two alike
# on a WRITE (COLLABORATE in both modes), so the order above is unchanged;
# ranking question strictly lowest means a regex QUESTION read always wins a
# comparison (a question never writes, whatever a hint says).
_FRAMING_PERMISSIVENESS = {
    "question": -1,
    "compose": 0,
    "ambiguous": 1,
    "execute": 2,
}


def less_permissive_framing(a: str, b: str) -> str:
    """Of two VALID framing values, the one decide_consent's WRITE row never
    treats as more permissive than the other (see the order derived above).
    Both arguments must already be valid
    (``collaboration_gate.is_valid_framing``) — this function does no
    validation of its own. A tie returns ``a``: callers only ever compare a
    hint against the regex read, and an exact tie means either produces the
    identical decide_consent outcome for the call's actual mode/outwardness."""
    return a if _FRAMING_PERMISSIVENESS[a] <= _FRAMING_PERMISSIVENESS[b] else b


def log_framing_disagreement_if_any(
    action: Optional[str],
    hint: Optional[str],
    regex_framing: str,
    outwardness: Outwardness,
) -> None:
    """#1970 AC6 — evidence for eventually retiring ``_EXECUTE_RE``
    alternatives (Arch's design item 4): when a VALID hint disagrees with
    the deterministic regex read, log it structurally. ``hint`` must already
    be validated by the caller; this function only decides whether the two
    values differ enough to log, never whether the hint counts."""
    if hint is not None and hint != regex_framing:
        logger.info(
            "consent_framing_disagreement",
            action=action,
            hint=hint,
            regex=regex_framing,
            outward=outwardness == Outwardness.OUTWARD,
        )


def effect_for_action(action: Optional[str]) -> Optional[EffectClass]:
    """The action's DECLARED effect, from the workflow registry (#1557: effect
    is declared once at the source; consumers look it up, never infer it from
    names). None for unregistered/off-rail actions — an action with no
    declared effect has no consent derivation here (its dispatch surface owns
    that gap; see the module docstring's legacy-chain note in the report).
    """
    if not action:
        return None
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()  # idempotent; no-op when already registered
    entry = get_action_workflows().get(action)
    return entry.effect if entry is not None else None


def outwardness_for_action(action: Optional[str]) -> Optional[Outwardness]:
    """The action's DECLARED outwardness, from the workflow registry — the
    #1509 axis rides with the effect declaration (WorkflowEntry.outwardness);
    consumers look it up, never infer it from names (the effect_for_action
    contract, extended). None for unregistered/off-rail actions."""
    if not action:
        return None
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()  # idempotent; no-op when already registered
    entry = get_action_workflows().get(action)
    return entry.outwardness if entry is not None else None


async def evaluate_consent(
    effect: EffectClass,
    message: Optional[str],
    user_id: Optional[str],
    outwardness: Outwardness = Outwardness.PRIVATE,
    framing_hint: Optional[str] = None,
    action: Optional[str] = None,
) -> ConsentDecision:
    """The async wrapper the seams call: framing from the message, declared
    mode loaded ONLY for the cells that consult it — WRITE x AMBIGUOUS
    (unchanged), plus OUTWARD WRITE x EXECUTE framing (#1509 axis: the
    disclosure hangs on whether a trust mode is declared).
    READ/DESTRUCTIVE turns never touch storage (preserves #1190's
    no-DB-touch property on destructive turns), and PRIVATE
    explicitly-framed turns still never touch storage. Honest scope change:
    the #1510 no-DB-touch note this docstring used to make about
    "explicitly-framed create turns" no longer holds — the create family is
    OUTWARD, so an outward imperative now reads the mode preference. That is
    the cost of knowing whether to say the act out loud, and it is one
    fail-safe preference read (get_working_mode degrades to collaborate-mode
    semantics on storage error, which for an execute-framed WRITE is plain
    PROCEED — an error can drop the disclosure, never the action's gate).

    ``framing_hint`` (#1970, ADR-080 D1/D6 step 1): the router's unverified
    claim, from ``context["inversion_framing"]`` — the caller is responsible
    for the flag gate (``inversion_live.resolve_framing_hint`` already
    returns None when the live flag doesn't carry the ``framing_hint``
    token, so a caller that reads through it needs no second check here).
    An invalid value (wrong type, unknown string) is dropped to None exactly
    like a missing one. The D3 asymmetry:

    - no valid hint -> ``classify_framing(message)`` alone, today's behavior.
    - PRIVATE WRITE -> the valid hint is used AS IS, in place of the regex
      read (a misread "execute" skips one "shall I?" on a reversible change
      to the user's own data — the same exposure the regex has today).
    - OUTWARD WRITE -> the LESS PERMISSIVE of the hint and the regex read
      (``less_permissive_framing``) — a communication act never loses its
      ask on the LLM's word alone.
    - DESTRUCTIVE: framing is irrelevant either way — ``decide_consent``
      returns CONFIRM before ever branching on it.

    ``action`` is logging-only (the ``consent_framing_disagreement``
    telemetry, #1970 AC6) — it plays no role in the decision itself.
    """
    from services.intent_service.collaboration_gate import (
        FRAMING_AMBIGUOUS,
        FRAMING_EXECUTE,
        FRAMING_QUESTION,
        WorkingMode,
        classify_framing,
        get_working_mode,
        is_valid_framing,
    )

    regex_framing = classify_framing(message)
    valid_hint = framing_hint if is_valid_framing(framing_hint) else None
    log_framing_disagreement_if_any(action, valid_hint, regex_framing, outwardness)

    if valid_hint is None or regex_framing == FRAMING_QUESTION:
        # #2057: a question read beats any hint, PRIVATE included — a
        # question never writes on the router's word.
        framing = regex_framing
    elif outwardness == Outwardness.OUTWARD:
        framing = less_permissive_framing(valid_hint, regex_framing)
    else:
        framing = valid_hint  # PRIVATE WRITE (D3): the hint stands as is.

    consults_mode = effect == EffectClass.WRITE and (
        framing == FRAMING_AMBIGUOUS
        or (outwardness == Outwardness.OUTWARD and framing == FRAMING_EXECUTE)
    )
    if consults_mode:
        mode = await get_working_mode(user_id)
    else:
        mode = WorkingMode.COLLABORATE  # unread by decide_consent for these cells
    return decide_consent(effect, framing, mode, outwardness=outwardness)


# ---------------------------------------------------------------------------
# The generic consent-check turn (non-draft actions) — #1190 carrier reuse
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ConsentCheckOffer:
    """What the rail seam stores + asks for a held non-draft WRITE action:
    the check question for this turn, and the pending-offer record in #1190's
    action-agnostic ``pending_action`` carrier shape — acceptance re-dispatches
    the ORIGINAL intent via the existing confirm_pending_action workflow."""

    question: str
    offer: Dict[str, Any]


def _summary_for(intent) -> str:
    """Plain-words action summary for the TRUST-mode outward disclosure only
    (#2304 moved the consent check onto the entry's named words; this disclosure
    line is the one remaining reader, filed for CXO's words) (the #1190 phrasing
    convention), with the parsed issue number appended when the action is
    issue-shaped and the message carries one — same cheap parse the #1190
    gate uses; never a new read."""
    action = intent.action or "do that"
    summary = action.replace("_", " ")
    if "issue" in action or "ticket" in action:
        message = ""
        if intent.context:
            message = intent.context.get("original_message", "") or ""
        if not message:
            message = intent.original_message or ""
        match = re.search(r"#?(\d+)", message)
        if match:
            summary += f" #{match.group(1)}"
    # #2070: the portfolio writes name their target ("archive project Bar").
    # Reuse the adopted-category copy extractor (the handler's own pattern
    # family; no new regex) so the line is not left saying "archive project".
    from services.intent_service.adopted_category_reads_only import (
        _RAIL_ACTION_OPERATIONS,
        display_name_for,
    )

    operation = _RAIL_ACTION_OPERATIONS.get(action)
    if operation in ("archive", "restore", "add"):
        message = (intent.context or {}).get("original_message", "") or intent.original_message
        # #2069 (Arch's condition): add names its target from the SAME
        # resolver the handler writes from — the router's honesty-guarded
        # name first, the regex as the fallback — so the check never asks
        # about "Baz with description …" while "Baz" is stored.
        router_args = (intent.context or {}).get("inversion_args")
        name = display_name_for(operation, message or "", router_args)
        if name:
            summary += f" {name}"
    return summary


def build_consent_check_offer(intent, words, *, teach: bool = True) -> ConsentCheckOffer:
    """Build the consent-check turn for a held WRITE-effect rail action.

    ``words`` (#2304) are the op's own ``write_confirm_words.ConfirmWords``, from
    its rail entry (``resolve_write_ask``): the question says what "yes" does with
    the thing named, in the ordinary confirms' shape (CXO 11-06). The caller asks
    only when the args named it; otherwise it says CXO's "not sure" statement and
    arms nothing, so no consent check ever shows an op name.

    Composes with — never parallels — the existing machinery:
    - The offer IS a #1190 ``pending_action`` record dispatched through
      ``CONFIRM_PENDING_ACTION_WORKFLOW`` on "yes" (original intent, original
      params, never re-classified). "no"/bare-exit cancels honestly via the
      same decline path; off-intent abandons via the pop.
    - The graduation teaching phrase is the #1510 declaration-surface
      phrasing — a phrase that genuinely routes (pinned in tests); the copy
      never teaches a phrase that doesn't (#1571).

    ⚠️ COPY SEAM: CXO owns the voice of this surface; the per-op questions live
    in write_confirm_words (one place), not at call sites.
    """
    from services.intent_service.destructive_confirm import (
        CONFIRM_PENDING_ACTION_WORKFLOW,
    )

    summary = words.summary
    # CXO 11-06: the teaching line first, the yes/no question last.
    # #955 (Arch 11-08 13:56): ``teach=False`` for an action that always asks (a
    # consent-tightening action): execute mode would not skip it, so the line
    # would promise what doesn't happen.
    question = (
        (
            "(If you'd rather I just act on requests like this without checking, "
            'say "just do things directly from now on.")\n\n'
        )
        if teach
        else ""
    ) + f"{words.question}"
    return ConsentCheckOffer(
        question=question,
        offer={
            "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
            # #1665: the rendered ask rides the record — same string the rail
            # seam returns as the turn's message (built once, above), so the
            # SessionSnapshot's pending_offer_question never drifts from what
            # the user saw.
            "question": question,
            "pending_action": {
                # "kind" lets the offer seam log an abandoned consent check
                # under its own name (honest observability); the acceptance
                # path ignores it — the carrier contract (action + intent +
                # summary) is #1190's, unchanged.
                "kind": CONSENT_CHECK_KIND,
                "action": intent.action,
                "intent": intent,
                "summary": summary,
            },
            # #2308: an op's own decline line (CXO's words) when its words carry one.
            "decline_message": getattr(words, "decline", None)
            or f"Okay — I won't {markdown_literal(summary)}. Nothing has been changed.",
        },
    )


# ---------------------------------------------------------------------------
# #1509 outwardness axis — the TRUST-mode disclosure line (say it out loud)
# ---------------------------------------------------------------------------


def build_outward_disclosure(intent) -> str:
    """The disclosure line for an OUTWARD WRITE proceeding under a declared
    trust mode (PROCEED_WITH_DISCLOSURE) — states WHAT is about to happen and
    TO WHOM, in the transcript, ahead of the handler's own result.

    NOT a gate (CXO's mechanism ruling): nothing is held, nothing asks yes/no
    — the same "say it out loud" pattern as #1605's stored-default variant-2
    disclosure. The summary reuses ``_summary_for`` (the #1190 phrasing
    convention — same plain words, same cheap issue-number parse; never a new
    read), and the repository renders only when the classified intent's
    context already carries one — this builder never performs a lookup to
    decorate a transparency line.

    ⚠️ COPY SEAM: Lead-drafted mechanism copy. CXO owns the voice of this
    surface; adjust wording here (one place), not at call sites.
    """
    summary = _summary_for(intent)
    repository = None
    if intent.context:
        repository = intent.context.get("repository") or intent.context.get("repo")
    where = f" in {markdown_literal(repository)}" if repository else ""
    return (
        f"Heads up — I'm about to {markdown_literal(summary)}{where}. "
        "That's visible to other people, not just us."
    )


# ---------------------------------------------------------------------------
# PM 2026-08-13 ruling — unmapped verbs over stateful operations ASK,
# effect-weighted (decisions.log ~14:1x; implementation slots (b)+(c))
# ---------------------------------------------------------------------------


def decide_verb_interpretation(
    confidence: float,
    candidate_effect: EffectClass,
    meta_mode: Optional["VerificationMetaMode"] = None,
) -> "VerificationDecision":
    """Effect-weighted verb-interpretation gate: the #1510 rail's
    low-confidence read-back applied to VERB mapping (PM's slot (c)), with
    the ask EFFECT-WEIGHTED per #1557 (PM's slot (b)):

    - ambiguous-toward-READ may best-effort ("wrong list != lost data"):
      a READ-candidate mapping above the suggestion floor auto-applies —
      unless the user explicitly said "don't make assumptions" (ALWAYS_ASK),
      which stays the stronger signal.
    - ambiguous-toward-WRITE asks exactly per the rail's ruled behavior
      (``verified_inference.decide`` unchanged — one scoring system).
    - ambiguous-toward-DESTRUCTIVE always asks below the auto-apply bar,
      even under a "stop asking me" meta-preference — the same principle as
      #1190's mode-proof CONFIRM: a wrong destructive mapping deletes data,
      so process-steering never lowers this ask.

    DISCARD below the suggestion floor is mode- and effect-independent (too
    weak to surface; a property of the inference, not the process).

    Full matrix (denominator: 3 effects x 3 meta modes x 3 confidence bands
    = 27 cells) asserted in test_consent_gate_1509.TestVerbInterpretation.

    Deliberately NOT wired to #1605's reminder-clear offer here — PM's slot
    (a) is PPM/CXO-held design, Lead builds when sequenced. This is the
    mechanism that build consumes.
    """
    from services.intent_service.verified_inference import (
        VerificationDecision,
        VerificationMetaMode,
        decide,
        is_low_confidence,
    )

    mode = meta_mode or VerificationMetaMode.DEFAULT
    base = decide(confidence, mode)
    if base is VerificationDecision.DISCARD:
        return base
    if candidate_effect == EffectClass.READ and mode is not VerificationMetaMode.ALWAYS_ASK:
        return VerificationDecision.AUTO_APPLY
    if candidate_effect == EffectClass.DESTRUCTIVE and is_low_confidence(confidence):
        return VerificationDecision.READ_BACK
    return base
