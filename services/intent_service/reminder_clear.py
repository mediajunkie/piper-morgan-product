"""#1605 — reminder/todo "clear"-family verb disambiguation (three-variant copy).

PM ruling (decisions.log 2026-08-13 ~14:1x, relayed by Lead): when a verb has
no confident mapping onto the baked-in operations, Piper ASKS — never a
term-of-art decree ("'clear' shall mean delete"). CXO+PPM joint design
(FINAL copy memo 2026-08-13 22:17, PPM sign-off 22:22): three variants —

1. **First encounter** (no stored default): ask which the user means, store
   the answer via the #1510 rail (store-on-verify, distinct provenance key).
2. **Stored default = complete (WRITE)**: auto-apply + disclosure-after; no
   block; correctable on the immediately-following turn ("I meant delete").
3. **Stored default = delete (DESTRUCTIVE)**: the stored preference changes
   the MAPPING, never the consent tier — the batch delete routes through the
   REAL #1190 confirm gate (DESTRUCTIVE -> CONFIRM in every consent-matrix
   cell, consent_gate.decide_consent; PPM verified the cells personally).

WHERE IT FIRES (routing moratorium honored — no pre-classifier or prompt
changes): detection is handler-internal, inside the EXECUTION surfaces that
already claim these turns — `_handle_execution_intent`'s complete_todo /
delete_todo branches (the classifier's guess for a clear-family utterance)
and its #1333 unmapped else-branch (the classifier emitted e.g.
"clear_reminders", which no surface maps — previously a false capability
denial, the exact #1605 transcript bug). The mechanism consumed is
`consent_gate.decide_verb_interpretation` (effect-weighted per #1557: a
WRITE candidate under a "stop asking me" meta-preference may auto-apply;
a DESTRUCTIVE candidate asks regardless — process steering never lowers a
destructive ask).

SCOPE (deliberate): set-complement asks ("clear these except X") are
#1563's dangling-offer lane, NOT this build — an exception clause falls
back to a variant-1-style clarification of the whole ask rather than
guessing the set (joint-design ruling; PM's original transcript phrasing
is the pinned case).

⚠️ COPY SEAM: the three variant strings below are RATIFIED verbatim (CXO
FINAL copy, PPM signed off) — a drifted word is a bug; tests pin them
exactly. The surrounding glue copy (empty-state, batch summaries, the
correction/meta re-asks) is Lead-drafted mechanism copy at this seam; CXO
owns the voice — adjust wording here (one place), not at call sites.

Vocabulary (#1569): the copy's noun tracks the user's own noun in the
triggering turn ("reminder" vs "todo" — the per-item rule's utterance-level
form); the ratified strings are the reminder-noun forms.

CORRECTION WINDOW (the "cheapest honest version", documented per the joint
design): after a variant-2 auto-apply, "I meant delete" works on the
IMMEDIATELY-FOLLOWING turn — it rides the #846 pending-offer store (one-turn
carrier, popped before classification), so the window is one turn, not the
whole session. The correction confirms via the #1190 gate before deleting
(the items are batch-completed by then; deleting removes them entirely) and
does NOT flip the stored default — the ratified copy says "this time".

#1906 (2026-09-30, PM live on the test card): the named-target UNMATCHED
branch (``named_target_unmatched``, below) was the one branch in this file
that answered "Tell me which one you mean" WITHOUT arming an offer — every
other branch in this module calls ``set_pending_offer`` (the #846 one-slot
store). The user's pick ("Clear the first one.") had nothing to bind to, so
it re-entered classification as a fresh turn; on alpha that turn fell to the
floor, which improvised an unarmed yes/no ask outside the #1855 opener
family, and "Yes" found no pending offer to execute. THE FIX: the unmatched
branch now arms ``CLEAR_PICK_TARGET_WORKFLOW`` (kind
``CLEAR_PICK_TARGET_KIND``) with the rendered candidate list bound at offer
time; the answer binds deterministically (ordinal, name/substring, or an
unambiguous status word) and re-enters the SAME post-resolution flow a
single matched name would have taken (``_act_on_resolved_targets``) —
never a fresh classification. See ``_handle_pick_target_turn``.
"""

from __future__ import annotations

import re
import string
from dataclasses import dataclass
from datetime import date, datetime, timezone, tzinfo
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

import structlog

from services.intent_service.released_question import note_read_claimed, note_released
from services.intent_service.reminder_copy import markdown_literal
from services.shared_types import EffectClass

logger = structlog.get_logger(__name__)

# ── Carrier kinds (the #1190 pending_action carrier is action-agnostic;
#    ``kind`` is how the offer seam recognizes ours without a parallel store)
CLEAR_VERB_QUESTION_KIND = "reminder_clear_verb_question"
CLEAR_CORRECTION_KIND = "reminder_clear_correction"
CLEAR_DELETE_CONFIRMATION_KIND = "reminder_clear_delete_confirmation"
# #1906: the "which one do you mean?" clarify, now ARMED (previously the
# one unarmed branch in this file — see module docstring addendum below).
CLEAR_PICK_TARGET_KIND = "reminder_clear_pick_target_question"

# ── Registered workflow types (all action_triggered=False — offer-seam only)
CLARIFY_CLEAR_VERB_WORKFLOW = "clarify_reminder_clear_verb"
CLEAR_CORRECTION_WORKFLOW = "reminder_clear_correction"
CLEAR_DELETE_WORKFLOW = "clear_reminders_delete"
CLEAR_PICK_TARGET_WORKFLOW = "reminder_clear_pick_target"
# Issue 2790: the confirmed mark-done of a bound set of more than one row. Its yes/no
# rides the existing batch-complete confirm kind, so a dropped question gets the same
# release line as complete's own confirm (``dropped_confirm._batch_texts``).
CLEAR_COMPLETE_WORKFLOW = "clear_reminders_complete"
CLEAR_COMPLETE_CONFIRMATION_KIND = "todo_batch_complete"
# Issue 2790 (CXO 01MAGJS216, Arch 01MAGJVRY8): the meaning a verb answer gave
# ('clear' is mark done, or delete), carried on the confirm's bound intent and stored
# only when that confirm is answered yes. A no stores nothing.
PENDING_MEANING_KEY = "clear_pending_meaning"

# Effect-weighted gate input: a clear-family verb is a plausible-but-
# unverified mapping — between the suggestion floor (0.4) and the auto-apply
# bar (0.9). Same fixed value as the #1411 unmapped-status-value precedent.
VERB_CONFIDENCE = 0.7

VALUE_COMPLETE = "complete"
VALUE_DELETE = "delete"

# Clear-family build plan piece 2, Arch's 2026-10-07 correction (mail
# rule-arch-to-lead-cc-cxo-clear-todos-three-points-...-2026-10-07.md, point
# 2): a context key the ``clear_todos`` RESOLVER (services.intent_service.
# clear_todos) writes on every Intent it re-enters the action-dispatch rail
# with — CODE-WRITTEN only, after resolution, NEVER sourced from
# ``inversion_args`` or any user-controllable input. When present,
# ``maybe_handle_clear_family`` stands down unconditionally: the resolver has
# already decided the operation, so the OLD #1605 regex seam
# (``detect_clear_family_ask``) must not re-claim a turn the resolver
# produced — even though that turn's ``original_message`` is the SAME
# ambiguous "clear ..." text that caused the resolver to run in the first
# place (deliberately NOT blanked — see clear_todos.py's module docstring
# for why blanking was the wrong mechanism: it destroyed information every
# downstream consumer might read, and fought #1942's one-Intent-shape
# guarantee). This key is read in exactly one place (below); it exists
# solely to stop THIS function reclaiming a resolver-originated re-entry.
CLEAR_FAMILY_RESOLVED_KEY = "clear_family_resolved"


def inference_key(verb: str) -> str:
    """Distinct provenance key in the #1510 verified-inference store, per
    verb — PM rejected decrees partly because every synonym would demand its
    own mapping forever; asked-once-remembered is per-verb by construction
    ("handle" gets its own first encounter; a stored "clear" never speaks
    for it). #1603: keys and values are str at the JSONB boundary."""
    return f"reminder_clear_verb:{verb}"


# ---------------------------------------------------------------------------
# RATIFIED COPY (CXO FINAL 2026-08-13 22:17; PPM sign-off 22:22) — verbatim
# for verb='clear', noun='reminder'; parametrized so sibling verbs and the
# noun form "todo" reuse the same shape (#1569 vocabulary rule).
# ---------------------------------------------------------------------------


def variant_one_question(
    verb: str = "clear", noun: str = "reminder", lead: Optional[str] = None
) -> str:
    """Variant 1 — first encounter, no stored default.

    ``lead`` (CXO 11-07 18:27, #2321 N1): when the set is one line, the lead names it
    (``"review prs" (×2)``) in place of "these"; everything after it is unchanged."""
    return (
        f"Before I touch {lead or 'these'} — when you say '{verb}' on a {_word(noun)}, "
        f"do you want me to mark it done, or delete it? "
        f"I'll remember for next time. "
        # #955 line 7 (CXO 11-07 18:03): only with the forget op built.
        f'Say "forget my {verb} preference" to undo that.'
    )


def variant_two_disclosure(verb: str = "clear") -> str:
    """Variant 2 — stored default = complete (WRITE): auto-apply,
    disclosure-after, no block. The closing sentence is CORRECTION_WINDOW_ASK
    (defined below) — the same string stored on the correction offer (#1665)."""
    return (
        f"Marking these done — that's what '{verb}' has meant for you. "
        f"Say so if you meant delete this time."
    )


def variant_two_always_ask_question() -> str:
    """RATIFIED COPY (CXO 2026-08-14 07:19, PPM confirmed 07:22) — V2's form
    under ALWAYS_ASK: a stored mapping is a prior EXPLICIT answer, not an
    assumption, so it is never flushed — but under "don't make assumptions"
    the assert-then-disclose form becomes a QUESTION that leads with the
    stored value as the suggested answer. Verbatim; a drifted word is a bug."""
    return "Want me to mark these done, like usual, or something different this time?"


def variant_three_question(count: int, verb: str = "clear", noun: str = "reminder") -> str:
    """Variant 3 — stored default = delete (DESTRUCTIVE): the question that
    rides the #1190 confirm gate. Ratified form is the N>1 shape; N==1 takes
    the grammatical singular (seam note: same sentence, singular referent)."""
    target = f"these {count} {_words(noun)}" if count != 1 else f"this {_word(noun)}"
    return f"You've set '{verb}' to mean delete — delete {target}? (yes/no)"


def _unset_delete_question(noun: str, texts: List[str]) -> str:
    """Issue 2795 (CXO 01MAHZ1Q8MPRR917SVGJDHXNST): the delete confirm on a road where
    ``clear`` is NOT set to delete, so it must not say ``You've set``. Two roads: the
    first ``delete it`` answer to the verb question (the meaning is stored only on the
    ``yes``, issue 2790) and the this-time-only answer (never stored). One row takes
    the one-item confirm every delete leg uses, ``Delete the reminder "X"? (yes/no)``;
    the delete cap keeps these roads to one row, and a larger set would take the plain
    explicit confirm's form."""
    from services.intent_service.reminder_copy import delete_confirm_question

    if len(texts) == 1:
        return delete_confirm_question(texts[0], noun)
    return f"Delete these {len(texts)} {_words(noun)}? (yes/no)"


# #1665: the correction window's standing invitation — ONE constant, embedded
# in both variant-2 surfaces (ratified disclosure + meta-auto glue) and stored
# on the correction offer as its open question (same string, no drift).
CORRECTION_WINDOW_ASK = "Say so if you meant delete this time."


# ---------------------------------------------------------------------------
# Detection (handler-internal — the routing moratorium's sanctioned seam)
# ---------------------------------------------------------------------------

# The clear family: the named verbs (clear / handle / take care of / reset).
# Unmapped classifier SIBLINGS ("clear_reminders", "reset_todos", ...) reach
# the else-branch call site and are detected by the SAME message scan.
_CLEAR_FAMILY_VERBS: Tuple[Tuple[str, str], ...] = (
    ("clear", r"\bclear\b"),
    ("handle", r"\bhandle\b"),
    ("take care of", r"\btake\s+care\s+of\b"),
    ("reset", r"\breset\b"),
)

# Domain nouns — the reminder/todo family only (the unified model's two
# vocabularies, #1569). No noun, no claim.
_REMINDER_NOUN_RE = re.compile(r"\breminders?\b", re.IGNORECASE)
_TODO_NOUN_RE = re.compile(r"\bto-?dos?\b", re.IGNORECASE)

# An explicit disambiguating verb in the same message means the ask is NOT
# ambiguous — the user already said which operation they mean.
_EXPLICIT_VERB_RE = re.compile(
    r"""
    \bdelete\b | \bremove\b | \berase\b
    | \bcomplete(?:d)?\b | \bfinish(?:ed)?\b
    | \bmark(?:ing)?\b [^.!?]{0,40} \b(?:done|complete)\b
    | \bdone\s+with\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Exception clauses — set-complement scope, #1563's lane, never guessed here.
_EXCEPTION_RE = re.compile(
    r"\bexcept\b|\bbut\s+not\b|\bother\s+than\b|\bapart\s+from\b"
    r"|\baside\s+from\b|\bexcluding\b",
    re.IGNORECASE,
)

# #1696: PLURAL domain nouns — the bulk-shape signal for an EXPLICIT delete.
# Deliberately plural-only: 'delete my reminder' (singular, unnamed) keeps
# the which-one clarification; 'delete my reminders' is a bulk ask. These
# are shape-detection constants (the #1605 handler-internal detection
# precedent), not argument extraction — no prose is captured from them.
_BULK_REMINDER_PLURAL_RE = re.compile(r"\breminders\b", re.IGNORECASE)
_BULK_TODO_PLURAL_RE = re.compile(r"\b(?:to-?dos|tasks)\b", re.IGNORECASE)


@dataclass(frozen=True)
class ClearAsk:
    """A detected clear-family utterance over the reminder/todo domain."""

    verb: str  # family label ("clear", "handle", "take care of", "reset")
    noun: str  # "reminder" | "todo" — the user's own vocabulary (#1569)
    has_exception: bool  # exception clause present (fall back, never guess)
    named_target: Optional[str] = None  # quoted/'the X reminder' single-target ask
    # Issue 2787: the named ask used a plural noun ("the call mom todos"): every row
    # whose title EQUALS the name is meant, never one that only contains it.
    named_plural: bool = False
    # Issue 2787: the ask positively says the whole set ("clear my todos"). False
    # with no named target and no position: the flow asks which, never the whole set.
    bulk_shape: bool = False


def detect_clear_family_ask(message: Optional[str]) -> Optional[ClearAsk]:
    """Detect an ambiguous clear-family ask over the reminder/todo domain.

    Fires only when (a) a clear-family verb is present, (b) a reminder/todo
    noun is present, and (c) NO explicit complete/delete verb disambiguates
    the ask already. Explicit messages ("delete todo 3", "mark the PR review
    done") pass through untouched — the gate confiscates ambiguity, never
    imperatives (#1510's principle)."""
    text = (message or "").strip()
    if not text:
        return None
    if _EXPLICIT_VERB_RE.search(text):
        return None
    has_reminder = bool(_REMINDER_NOUN_RE.search(text))
    has_todo = bool(_TODO_NOUN_RE.search(text))
    if not (has_reminder or has_todo):
        return None
    for label, pattern in _CLEAR_FAMILY_VERBS:
        if re.search(pattern, text, re.IGNORECASE):
            noun = "reminder" if has_reminder else "todo"
            named = _extract_named_target(text)
            plural = _noun_is_plural(text, noun)
            if named is not None and plural and _names_a_position(named):
                # Issue 2787: "the first two reminders" names positions, not a title.
                # It stays with the position reader, as it was before the plural was
                # read. (The singular keeps its own short list in the extractor.)
                named = None
            return ClearAsk(
                verb=label,
                # The user's own noun wins; "reminder" wins a mixed mention
                # (the more specific origin — same tiebreak as the render
                # rule's item-in-both-blocks case, #1569).
                noun=noun,
                has_exception=bool(_EXCEPTION_RE.search(text)),
                named_target=named,
                named_plural=named is not None and plural,
                bulk_shape=_is_bulk_shape(text, pattern),
            )
    return None


def is_clear_family_passthrough(message: Optional[str]) -> bool:
    """#1595 Phase 3 (Arch ruling 2026-10-04): THE shared clear-family
    passthrough predicate, factored out of ``destructive_confirm.
    build_todo_delete_confirmation``'s inline ``detect_clear_family_ask(...)
    is not None`` check (its original, only call site) so both consent
    tiers call the SAME function instead of a second hand-written carve-out.

    True exactly when :func:`detect_clear_family_ask` claims the message —
    i.e. an ambiguous clear/handle/take-care-of/reset ask over the
    reminder/todo domain, with no explicit complete/delete verb already
    disambiguating it. A caller that gets True must NOT arm its own
    consent/confirm question on this turn; it passes through so #1605's own
    three-variant "complete or delete?" flow
    (:func:`maybe_handle_clear_family`) gets first and only claim. Called
    from exactly two sites: the DESTRUCTIVE tier
    (``destructive_confirm.build_todo_delete_confirmation``, gated there by
    ``is_delete_todo_action``) and the WRITE tier (the COLLABORATE branch in
    ``intent_service._dispatch_action_rail``, gated there by rail-entry
    identity against ``complete_todo``'s own entry) — one question per
    clear-family turn, never two."""
    return detect_clear_family_ask(message) is not None


# PM live 2026-08-15: `clear the "test the safe clarfication" reminder` acted
# on ALL FOUR reminders — the batch resolver had no concept of a named single
# target, so a specific ask executed against everything (with a stored DELETE
# default this would have been unconfirmed bulk destruction had V3 not
# counted). A named target narrows the set to the match, or CLARIFIES on
# no/ambiguous match — never falls back to the whole set.
_QUOTED_TARGET_RE = re.compile(r"[\"\u201c']([^\"\u201d']{2,80})[\"\u201d']")
# Issue 2745: the noun is read in both spellings, as ``_TODO_NOUN_RE`` reads it. With
# "todo" alone, "clear the zs temp b to-do" named no target and became the whole set.
# Issue 2787: and in the plural. With the singular alone, "clear the water the fern
# todos" named no target and became the whole set (served on beta 71f3b29ec1: a
# one-title ask was answered "That would cover 33 to-dos"). The same pattern, widened;
# no new one.
_THE_X_TARGET_RE = re.compile(r"\bthe\s+(.{2,60}?)\s+(?:reminders?|to-?dos?)\b", re.IGNORECASE)

# Issue 2787 (Arch's ruling 3, mail 01MAGBR68BRP5FP15M84881P31): the whole set is
# offered only on a positive bulk shape. These are the only words that may stand
# between the clear verb and the noun for the ask to mean "all of them". Anything
# else that names no target is asked "which?". Shape detection over a closed set
# that refuses by default; nothing is captured from the person's words.
_BULK_BETWEEN_WORDS = frozenset(
    {
        "",
        "my",
        "all",
        "all my",
        "all the",
        "all of my",
        "the",
        "every",
        # Added at review (Arch, mail 01MAGFG4V57A3E6KVPVZ0SZ36M; CXO agrees): these
        # mean the whole set as plainly as "all of my". "these" stays out: it points
        # at something shown, and the pick with the list is the answer.
        "all of the",
        "out my",
        "up my",
    }
)


# Issue 2842 (served on beta b08a72ade0: "clear my to-do mend the glimmer" was asked
# about all 34 open to-dos). The same refusal on the other side of the noun: the ask
# means the whole set only when it ends at the noun, give or take these closing
# phrases. Anything else after the noun (a title, a date, a filter) is not bulk, and
# the ask gets "which?". A closed set that refuses by default; nothing is captured.
# CXO and PPM named the four phrases (mails 01MAQGBPKMMNMKJ8VZ5J5AXXGN and
# 01MAQGDV5090AWFGDJW2BG5VT3); "list" is the noun's own tail ("my to-do list").
_BULK_AFTER_PHRASES = (("all", "of", "them"), ("for", "me"), ("please",), ("now",))
_BULK_NOUN_TAILS = frozenset({"list", "lists"})


def _ends_at_the_noun(after: str) -> bool:
    """Whether the words after the noun are only closing phrases from the closed set."""
    words = [w.strip(string.punctuation) for w in after.lower().split()]
    words = [w for w in words if w]
    if words and words[0] in _BULK_NOUN_TAILS:
        words = words[1:]
    while words:
        for phrase in _BULK_AFTER_PHRASES:
            if tuple(words[: len(phrase)]) == phrase:
                words = words[len(phrase) :]
                break
        else:
            return False
    return True


def _is_bulk_shape(text: str, verb_pattern: str) -> bool:
    """Whether the words between the clear verb and the first domain noun after it
    are one of the closed set (issue 2787), and the ask ends at that noun (issue
    2842). No verb-then-noun order: not bulk."""
    verb = re.search(verb_pattern, text, re.IGNORECASE)
    if verb is None:
        return False
    rest = text[verb.end() :]
    nouns = [m for m in (_REMINDER_NOUN_RE.search(rest), _TODO_NOUN_RE.search(rest)) if m]
    if not nouns:
        return False
    first = min(nouns, key=lambda m: m.start())
    between = rest[: first.start()]
    words = " ".join(w.strip(string.punctuation) for w in between.lower().split())
    if " ".join(words.split()) not in _BULK_BETWEEN_WORDS:
        return False
    return _ends_at_the_noun(rest[first.end() :])


def _noun_is_plural(text: str, noun: str) -> bool:
    """Whether the person's own noun is plural ("todos", "to-dos", "reminders")."""
    m = (_REMINDER_NOUN_RE if noun == "reminder" else _TODO_NOUN_RE).search(text)
    return m is not None and m.group(0).lower().endswith("s")


def _extract_named_target(text: str) -> Optional[str]:
    m = _QUOTED_TARGET_RE.search(text)
    if m:
        return m.group(1).strip()
    m = _THE_X_TARGET_RE.search(text)
    if m:
        candidate = m.group(1).strip().strip("\"'\u201c\u201d")
        # articles/pronouns alone are not names ("clear the last reminder"
        # stays a batch-family question, not a match attempt)
        if candidate.lower() in {"", "first", "last", "next", "that", "this", "one"}:
            return None
        return candidate
    return None


def detect_explicit_bulk_delete_ask(message: Optional[str]) -> Optional[str]:
    """#1696 — detect an EXPLICIT bulk delete over the reminder/todo domain.

    The inverse face of ``detect_clear_family_ask``: that seam deliberately
    declines explicit imperatives (``_EXPLICIT_VERB_RE`` — the verb is not
    ambiguous), which left 'delete my reminders' with LESS capability than
    the ambiguous 'clear my reminders' (the 1527 lane's filed finding: the
    single-item which-todo ask answered a bulk ask). This detector claims
    the PLURAL/bulk shape only: a plural domain noun, no exception clause.
    Number-free-ness and named-target-emptiness are the CALLER's checks
    (``maybe_handle_explicit_bulk_delete``) — they need todo_handlers /
    destructive_confirm machinery this module keeps lazy.

    No verb check, deliberately: this runs only inside the delete_todo rail
    entry point, so the classifier's delete_todo emission IS the verb
    evidence — remove / erase / 'get rid of' phrasings ride the same seam
    without this module growing a verb vocabulary.

    Returns the copy noun ("reminder" | "todo", #1569 — reminder wins a
    mixed mention, same tiebreak as ``detect_clear_family_ask``), or None.
    """
    text = (message or "").strip()
    if not text:
        return None
    if _EXCEPTION_RE.search(text):
        return None  # #1563's set-complement lane — never guess the set
    if _BULK_REMINDER_PLURAL_RE.search(text):
        return "reminder"
    if _BULK_TODO_PLURAL_RE.search(text):
        return "todo"
    return None


# ---------------------------------------------------------------------------
# Target resolution + batch operations
# ---------------------------------------------------------------------------


_DIFFERENT_ANSWER_RE = re.compile(r"\b(different|something else|not (this|that)|delete)\b", re.I)
_USUAL_ANSWER_RE = re.compile(
    r"\b(yes|yeah|yep|sure|ok(ay)?|usual|as usual|like usual|done|please do)\b", re.I
)


def _word(noun: str) -> str:
    """The word a person reads for a noun KEY ("todo" reads "to-do"; issue 2655)."""
    from services.intent_service.reminder_copy import noun_word

    return noun_word(noun)


def _words(noun: str) -> str:
    """The plural a person reads for a noun KEY ("todo" reads "to-dos"; issue 2655)."""
    from services.intent_service.reminder_copy import noun_plural

    return noun_plural(noun)


def _plural(noun: str, n: int) -> str:
    """The noun as a person reads it, singular or plural (issue 2655)."""
    return _word(noun) if n == 1 else _words(noun)


def _plural_key(noun: str, n: int) -> str:
    """The noun KEY, singular or plural: for a list kind, which code reads. Never
    shown, so never respelled. An offer's ``summary`` is not a key: a confirm's default
    decline shows it ("Okay — I won't {summary}"), so summaries use ``_plural``."""
    return noun if n == 1 else f"{noun}s"


def _capped_delete(
    session_id: Optional[str],
    principal: Any,
    noun: str,
    ids: List[str],
    texts: List[str],
    offer_service: Any = None,
    message: str = "",
) -> Tuple[str, bool]:
    """Issue 2019 (xian 2026-10-14, interim until soft delete): the reply for
    a bulk delete this module would otherwise arm. Nothing is deleted.

    #2318 (CXO 11-07 11:05; Arch 11:10): the cap asks an ARMED question here too,
    the #1987 delete pick over the capped lines (``arm_capped_delete_pick``),
    each labelled with its number on the last numbered list when that list holds
    them all, else 1..N (and then the capped lines become the last numbered list).
    Returns ``(reply, armed)``; when nothing can be armed (no session or store) the
    reply is the cap's statement. The copy lives in
    ``delete_cap`` / ``delete_todo_pick`` (one place, every path)."""
    from services.intent_service.delete_cap import capped_delete_reply, remember_capped_list
    from services.intent_service.delete_todo_pick import (
        arm_capped_delete_pick,
        last_numbered_list,
    )

    logger.info("reminder_clear_delete_capped", count=len(ids), session_id=session_id)
    shown = last_numbered_list(session_id, principal)
    position = {str(i): n for n, i in enumerate(getattr(shown, "ids", None) or [], 1)}
    labels = (
        [position[str(i)] for i in ids]
        if position and all(str(i) in position for i in ids)
        else None
    )
    question = arm_capped_delete_pick(
        message,
        session_id,
        principal,
        noun,
        [str(i) for i in ids],
        list(texts),
        [None] * len(ids),
        [1] * len(ids),
        None,
        labels,
        offer_service,
    )
    if labels is None:
        # Numbered 1..N: the capped lines ARE the numbered list now (context, not an
        # arm), so a later "delete the first one" binds to what was just shown.
        remember_capped_list(session_id, principal, ids, texts, _plural_key(noun, 2))
    if question is not None:
        return question, True
    return capped_delete_reply(texts, noun), False


def _pick_flag(armed: bool) -> Dict[str, Any]:
    """#2318: an armed cap carries the pick's flag, so the soft offer can't clobber it."""
    from services.intent_service.delete_todo_pick import PICK_PENDING_FLAG

    return {PICK_PENDING_FLAG: True} if armed else {}


def _capped_reply_dict(message: str, armed: bool, intent_data: Dict[str, Any]) -> Dict[str, Any]:
    """A capped reply in this module's dict shape, armed or not (#2318)."""
    out: Dict[str, Any] = {"message": message, "intent_data": {**intent_data, **_pick_flag(armed)}}
    if armed:
        out["requires_clarification"] = True
    return out


def _guard_set_lead(ids: List[str], texts: List[str], message: str) -> str:
    """#2322 (CXO 11-07): 'That would cover {N} todos:' and the set, numbered and
    grouped as "show my todos" groups it, up to 10 lines then '…and K more.'. The
    noun follows the person's word (#2219)."""
    from services.intent_service.reminder_copy import copy_noun, markdown_literal, noun_plural

    order: List[str] = []
    counts: Dict[str, int] = {}
    for text in texts:
        if text not in counts:
            order.append(text)
            counts[text] = 0
        counts[text] += 1
    noun = copy_noun(message)
    shown = order[:10]
    lines = [f"That would cover {len(ids)} {noun_plural(noun)}:"]
    lines += [
        # Issue 2886: the title as typed.
        f'{n}. "{markdown_literal(t)}"' + (f" (×{counts[t]})" if counts[t] > 1 else "")
        for n, t in enumerate(shown, 1)
    ]
    if len(order) > len(shown):
        lines.append(f"…and {len(order) - len(shown)} more.")
    return "\n".join(lines)


def _names_a_position(message: str) -> bool:
    """Whether the person's words name a position at all ('2', '#12', 'the first',
    'last'): the shared ordinal reader with an unbounded list. No new pattern."""
    return _ordinal_index(message or "", 10_000) is not None


def clear_miss_head(message: str, kind: str) -> str:
    """The first line when a clear names a number the shown list does not hold.

    CXO 2026-12-20 (mail 01MABAF9KG3EBX482JGJZ67A02): the head complete and delete say,
    ending "Here they are:" and never a count (the rows that follow may be ten of more,
    or grouped lines; a count is the paragraph after them). The number is said when the
    message holds exactly one (plain word test; no pattern)."""
    from services.intent_service.reminder_copy import kind_words
    from services.intent_service.todo_handlers import HERE_THEY_ARE

    said = [w.lstrip("#").rstrip(".?!") for w in message.replace(",", " ").split()]
    said = [w for w in said if w.isdigit()]
    opening = (
        f"There's no number {said[0]} in your {kind_words(kind)}."
        if len(said) == 1
        else f"I can't find that number in your {kind_words(kind)}."
    )
    return f"{opening} {HERE_THEY_ARE}"


async def _narrow_to_named_positions(
    intent_service: Any,
    intent: Any,
    ask: Any,
    todo_service: Any,
    todo_user_id: UUID,
    original_message: str,
    session_id: Optional[str],
    principal: str,
    base_intent_data: Dict[str, Any],
) -> Any:
    """#2321 row 7 (CXO: a named number must never widen; narrowing is yes) on the
    live #1605 path. Returns the rows the named positions bind, or a reply:

    - a numbered list was shown: each position binds that list's line (its every
      copy, as recorded); several positions bind several lines (the set then meets
      the >1 guard or the cap); a position past the list gets the list again with
      the armed clear question;
    - no list was shown: the #2046 no-list reply with the armed clear question.

    Positions are read by the shared ordinal readers against the recorded list
    (``_ordinal_index``, ``delete_todo_pick._multi_pick_indices``): no new pattern,
    nothing written here."""
    from services.intent.intent_service import IntentProcessingResult
    from services.intent_service.delete_todo_pick import (
        PICK_PENDING_FLAG,
        VERB_CLEAR,
        _multi_pick_indices,
        last_numbered_list,
    )

    handlers = intent_service.todo_handlers
    offer_service = getattr(intent_service, "workflow_offer_service", None)
    active = list(await todo_service.list_todos(user_id=todo_user_id, include_completed=False))
    shown = last_numbered_list(session_id, principal)
    shown_ids = [str(i) for i in (getattr(shown, "ids", None) or [])]

    def _armed(reply_and_flag: Tuple[str, bool]) -> IntentProcessingResult:
        reply, armed = reply_and_flag
        return IntentProcessingResult(
            success=True,
            message=reply,
            intent_data={
                **base_intent_data,
                "clear_position_unbound": True,
                **({PICK_PENDING_FLAG: True} if armed else {}),
            },
            requires_clarification=armed,
        )

    if not shown_ids:
        logger.info("reminder_clear_position_no_list", session_id=session_id)
        return _armed(
            handlers._no_list_ordinal_pick(
                active,
                ask.noun,
                VERB_CLEAR,
                "",
                original_message,
                session_id,
                principal,
                offer_service,
            )
        )

    by_id = {str(t.id): t for t in active}
    groups = getattr(shown, "groups", None) or [[i] for i in shown_ids]
    lines = [[by_id[str(i)] for i in g if str(i) in by_id] for g in groups]
    texts = [line[0].text if line else "" for line in lines]
    picked = _multi_pick_indices(original_message, texts, [None] * len(texts))
    if not picked:
        one = _ordinal_index(original_message, len(lines))
        picked = [one] if one is not None else []
    picked = [i for i in picked if 0 <= i < len(lines) and lines[i]]
    if picked:
        logger.info("reminder_clear_position_bound", count=len(picked), session_id=session_id)
        return [t for i in picked for t in lines[i]]

    # A position past the list shown: show it again and ask, armed.
    live = [line for line in lines if line]
    kind = getattr(shown, "kind", None) or f"{ask.noun}s"
    # Issue 2744 (CXO): ten rows and "…and N more.", as every other list; the pick is
    # armed over the rows shown and they become the session's numbered list. The kind
    # is said as a person reads it (issue 2655: "to-dos").
    from services.intent_service.delete_cap import CAPPED_LIST_ROWS
    from services.intent_service.reminder_copy import kind_words, markdown_literal, overflow_line

    total, live = len(live), live[:CAPPED_LIST_ROWS]
    head = clear_miss_head(original_message, kind)
    body = [head] + [
        # Issue 2886: the title as typed.
        f"{n}. {markdown_literal(line[0].text)}" + (f" (×{len(line)})" if len(line) > 1 else "")
        for n, line in enumerate(live, 1)
    ]
    if total > len(live):
        body.append(overflow_line(total - len(live)))
    # The reply numbers these lines from 1 and arms the pick over them, and the armed
    # reply records nothing itself (Arch's question, 2026-12-20). Recorded here every
    # time, capped or not, so a later position binds against the list just shown.
    handlers._remember_numbered_list(
        session_id,
        principal,
        kind,
        [str(line[0].id) for line in live],
        [line[0].text for line in live],
        groups=[[str(t.id) for t in line] for line in live],
    )
    logger.info("reminder_clear_position_out_of_range", session_id=session_id)
    return _armed(
        handlers._armed_shown_lines_reply(
            VERB_CLEAR,
            body,
            live,
            kind,
            intent,
            intent.context or {},
            session_id,
            principal,
            offer_service,
        )
    )


def _which_do_you_mean(
    intent_service: Any,
    ask: Any,
    targets: List[Any],
    original_message: str,
    session_id: Optional[str],
    principal: str,
    base_intent_data: Dict[str, Any],
) -> Any:
    """Issue 2787: the clear ask named nothing this flow can bind and did not say the
    whole set. The reply is the one the router-resolved clear gives for an ask with no
    targets (issue 2768, CXO's opening): the list, numbered, and the armed pick.
    Nothing is written."""
    from services.intent.intent_service import IntentProcessingResult
    from services.intent_service.clear_todos import NO_TARGETS_OPENING
    from services.intent_service.delete_todo_pick import PICK_PENDING_FLAG, VERB_CLEAR

    logger.info("reminder_clear_not_bulk_shape_asked_which", noun=ask.noun, session_id=session_id)
    reply, armed = intent_service.todo_handlers._no_list_ordinal_pick(
        list(targets),
        ask.noun,
        VERB_CLEAR,
        "",
        original_message,
        session_id,
        principal,
        getattr(intent_service, "workflow_offer_service", None),
        opening=None if ask.noun == "reminder" else NO_TARGETS_OPENING,
    )
    return IntentProcessingResult(
        success=True,
        message=reply,
        intent_data={
            **base_intent_data,
            "clear_not_bulk_shape": True,
            **({PICK_PENDING_FLAG: True} if armed else {}),
        },
        requires_clarification=armed,
    )


async def _resolve_targets(todo_service, user_uuid: UUID, noun: str) -> List[Any]:
    """The whole ask's target set (scope narrowing is #1563's lane):
    noun 'reminder' -> active todos carrying a reminder_date (the
    `context:reminders` family's own membership rule); noun 'todo' -> all
    active todos. Owner-scoped via user_id (#1493/#1532)."""
    todos = await todo_service.list_todos(user_id=user_uuid, include_completed=False)
    if noun == "reminder":
        return [
            t for t in todos if getattr(t, "reminder_date", None) is not None and not t.completed
        ]
    return [t for t in todos if not t.completed]


def _due_iso(todo: Any, noun: str) -> Optional[str]:
    """#1906 — the candidate's relevant due-ish timestamp, ISO-8601 (or
    None), bound into a pick-target offer at ARM time so "the overdue one"
    can be judged on the ANSWER turn without a fresh DB read (deterministic,
    offline — the #846 carrier idiom). 'reminder' -> reminder_date (the
    same field ``_resolve_targets`` scopes the reminder noun on); 'todo' ->
    due_date (the ``find_overdue_todos`` definition, #1651)."""
    from services.utils.datetime_utils import ensure_utc

    field = "reminder_date" if noun == "reminder" else "due_date"
    dt = ensure_utc(getattr(todo, field, None))
    return dt.isoformat() if dt is not None else None


async def _complete_ids(
    todo_service, ids: List[str], texts: List[str], user_uuid: UUID
) -> Tuple[List[str], int]:
    """Batch-complete by id. Returns (completed texts, failure count) —
    failures are counted honestly, never silently dropped."""
    done: List[str] = []
    failed = 0
    for tid, text in zip(ids, texts):
        try:
            result = await todo_service.complete_todo(todo_id=UUID(tid), user_id=user_uuid)
            if result:
                done.append(text)
            else:
                failed += 1
        except Exception as e:  # silent-ok: counted + logged; the summary copy states the honest denominator (m-44), never a fabricated all-done
            failed += 1
            logger.warning("reminder_clear_complete_failed", todo_id=tid, error=str(e))
    return done, failed


def _completion_summary(done: List[str], failed: int, noun: str) -> str:
    from services.intent_service.reminder_copy import listed

    after = (
        [f"({failed} couldn't be updated just now — say 'show my to-dos' to check.)"]
        if failed
        else []
    )
    lead = f"Marked {len(done)} {_plural(noun, len(done))} done:"
    # Issue 2885: a list goes through the one helper; with no list the lines stay joined.
    return listed(lead, done, after) if done else "\n".join([lead] + after)


def _empty_targets_message(verb: str, noun: str) -> str:
    # Pattern-073 discipline: describe what was actually queried.
    scope = "saved reminders" if noun == "reminder" else "active to-dos"
    return (
        f"I checked your {scope} and there are none to {verb} right now. "
        f"Nothing has been changed."
    )


# ---------------------------------------------------------------------------
# Offer builders (all ride the EXISTING #846 store / #1190 carrier shape)
# ---------------------------------------------------------------------------


def _delete_confirmation_offer(
    principal: Optional[str],
    verb: str,
    noun: str,
    ids: List[str],
    texts: List[str],
    original_message: str,
    kind: str = CLEAR_DELETE_CONFIRMATION_KIND,
    question: Optional[str] = None,
    pending_meaning: Optional[str] = None,
) -> Dict[str, Any]:
    """A #1190 pending_action offer whose "yes" dispatches the batch delete
    through CONFIRM_PENDING_ACTION_WORKFLOW -> CLEAR_DELETE_WORKFLOW. The
    target ids are resolved at OFFER time so the question's N is exactly
    what a "yes" deletes — no drift between the ask and the act.

    ``question`` (#1665): the ALREADY-RENDERED confirm ask the caller returns
    this turn (variant_three_question output, or the correction-claimed
    form) — stored verbatim, never re-rendered."""
    from services.domain.models import Intent
    from services.intent_service.destructive_confirm import (
        CONFIRM_PENDING_ACTION_WORKFLOW,
    )
    from services.shared_types import IntentCategory

    n = len(ids)
    delete_intent = Intent(
        category=IntentCategory.EXECUTION,
        action=CLEAR_DELETE_WORKFLOW,
        original_message=original_message,
        confidence=1.0,
        context={
            "original_message": original_message,
            "user_id": principal,
            "clear_target_ids": list(ids),
            "clear_target_texts": list(texts),
            "clear_noun": noun,
            "clear_verb": verb,
            **({PENDING_MEANING_KEY: pending_meaning} if pending_meaning else {}),
        },
    )
    summary = f"delete {n} {_plural(noun, n)}"
    return {
        "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
        "question": question,
        "pending_action": {
            "kind": kind,
            "action": CLEAR_DELETE_WORKFLOW,
            "intent": delete_intent,
            "summary": summary,
            "user_id": principal,
        },
        "decline_message": (
            f"Okay — I won't delete anything. Your {_plural(noun, 2)} are untouched."
        ),
    }


def _confirms_before_marking_done(ids: List[str]) -> bool:
    """Issue 2790 (CXO 01MAGFHRKH): a mark-done answer that would write to more than
    one row asks yes/no first. One row the person named keeps the direct write."""
    return len(ids) > 1


def _complete_confirmation_offer(
    principal: Optional[str],
    verb: str,
    noun: str,
    ids: List[str],
    texts: List[str],
    original_message: str,
    question: str,
    pending_meaning: Optional[str] = None,
) -> Dict[str, Any]:
    """Issue 2790: the mark-done twin of :func:`_delete_confirmation_offer`. A "yes"
    dispatches ``CLEAR_COMPLETE_WORKFLOW`` over exactly the ids bound here, so the
    question's count is what a "yes" marks done. The record is the batch-complete
    confirm kind with its titles under complete's own key, so a dropped question is
    released with complete's own line. ``pending_meaning`` is stored on the "yes"."""
    from services.domain.models import Intent
    from services.intent_service.destructive_confirm import (
        CONFIRM_PENDING_ACTION_WORKFLOW,
    )
    from services.intent_service.todo_handlers import BATCH_COMPLETE_TEXTS_KEY
    from services.shared_types import IntentCategory

    complete_intent = Intent(
        category=IntentCategory.EXECUTION,
        action=CLEAR_COMPLETE_WORKFLOW,
        original_message=original_message,
        confidence=1.0,
        context={
            "original_message": original_message,
            "user_id": principal,
            "clear_target_ids": list(ids),
            "clear_target_texts": list(texts),
            BATCH_COMPLETE_TEXTS_KEY: list(texts),
            "clear_noun": noun,
            "clear_verb": verb,
            **({PENDING_MEANING_KEY: pending_meaning} if pending_meaning else {}),
        },
    )
    return {
        "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
        "question": question,
        "pending_action": {
            "kind": CLEAR_COMPLETE_CONFIRMATION_KIND,
            "action": CLEAR_COMPLETE_WORKFLOW,
            "intent": complete_intent,
            "summary": f"complete {len(ids)} items",
            "user_id": principal,
        },
        # Complete's own decline (todo_handlers' batch confirm), verbatim.
        "decline_message": "Okay — I won't mark those done. Nothing has been changed.",
    }


def _ask_complete_confirmation(
    intent_service: Any,
    session_id: Optional[str],
    user_id: Optional[str],
    principal: Optional[str],
    verb: str,
    noun: str,
    ids: List[str],
    texts: List[str],
    original_message: str,
    pending_meaning: Optional[str] = None,
) -> Dict[str, Any]:
    """Issue 2790 (CXO 01MAGFHRKH, Arch 01MAGGQ09P): a mark-done answer over more than
    one row shows the set and asks complete's own yes/no before any write. Nothing is
    stored and nothing is written on this turn."""
    from services.intent_service.todo_handlers import _batch_confirm_question

    question = _batch_confirm_question(list(texts), [], noun)
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        _complete_confirmation_offer(
            principal,
            verb,
            noun,
            ids,
            texts,
            original_message,
            question,  # #1665: rendered once, stored and said
            pending_meaning=pending_meaning,
        ),
        user_id=user_id,
    )
    logger.info(
        "reminder_clear_complete_confirmation_armed",
        count=len(ids),
        pending_meaning=pending_meaning,
        session_id=session_id,
    )
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLEAR_COMPLETE_WORKFLOW,
            **({"verb_default_pending": pending_meaning} if pending_meaning else {}),
            "destructive_confirmation_pending": True,
        },
        "requires_clarification": True,
    }


async def _store_confirmed_meaning(
    ictx: Dict[str, Any], principal: Optional[str], verb: str
) -> Optional[bool]:
    """Issue 2790: store the meaning a confirmed "yes" carries. ``None`` when the
    confirm carries none (the always-ask roads, whose stored default never moves);
    otherwise whether the store persisted."""
    value = ictx.get(PENDING_MEANING_KEY)
    if value not in (VALUE_COMPLETE, VALUE_DELETE):
        return None
    from services.intent_service.verified_inference import (
        SOURCE_USER_VERIFIED,
        store_verified_inference,
    )

    persisted = await store_verified_inference(
        principal,
        inference_key(verb),
        value,
        source=SOURCE_USER_VERIFIED,
        confidence=VERB_CONFIDENCE,
    )
    logger.info("reminder_clear_meaning_stored_on_yes", value=value, persisted=persisted)
    return bool(persisted)


_NOT_PERSISTED_NOTE = (
    "\n\n(Heads up: I couldn't save that preference just now, "
    "so I may ask again in a future session.)"
)


def _verb_question_offer(
    principal: Optional[str],
    verb: str,
    noun: str,
    ids: List[str],
    texts: List[str],
    original_message: str,
    question: Optional[str] = None,
) -> Dict[str, Any]:
    """The variant-1 pending offer. Its answer is either/or ("mark it done" /
    "delete it"), handled kind-specifically at the offer seam BEFORE generic
    accept/decline (the verify_inference precedent). A bare affirmative falls
    to the generic accept path, which dispatches CLARIFY_CLEAR_VERB_WORKFLOW —
    an entry that re-asks and re-arms this same offer.

    ``question`` (#1665): the ALREADY-RENDERED either/or ask the caller
    returns this turn (variant one, or the ALWAYS_ASK leading form) — stored
    verbatim, never re-rendered. NOT a yes/no: the verb question is pinned
    OUTSIDE the #1664 confirm-kind set."""
    return {
        "workflow_type": CLARIFY_CLEAR_VERB_WORKFLOW,
        "question": question,
        "pending_action": {
            "kind": CLEAR_VERB_QUESTION_KIND,
            "action": CLARIFY_CLEAR_VERB_WORKFLOW,
            "user_id": principal,
            "inference_key": inference_key(verb),
            "clear_verb": verb,
            "clear_noun": noun,
            "clear_target_ids": list(ids),
            "clear_target_texts": list(texts),
            "original_message": original_message,
            "summary": f"{verb} {len(ids)} {_plural(noun, len(ids))}",
        },
        "decline_message": (
            f"Okay — I haven't touched your {_plural(noun, 2)}. " f"Nothing has been changed."
        ),
    }


def _correction_offer(
    principal: Optional[str],
    verb: str,
    noun: str,
    completed_ids: List[str],
    completed_texts: List[str],
    original_message: str,
) -> Dict[str, Any]:
    """The one-turn correction window after a variant-2 auto-apply ("Say so
    if you meant delete this time"). A correction phrase next turn routes to
    a #1190-gated delete of the just-completed items; anything else abandons
    it via the pop (the #1529 off-intent tier).

    #1665: the stored question is CORRECTION_WINDOW_ASK — the exact standing
    invitation both variant-2 surfaces render. Not a yes/no (the expected
    answer is a correction phrase), so the kind stays OUTSIDE the #1664
    confirm set."""
    return {
        "workflow_type": CLEAR_CORRECTION_WORKFLOW,
        "question": CORRECTION_WINDOW_ASK,
        "pending_action": {
            "kind": CLEAR_CORRECTION_KIND,
            "action": CLEAR_CORRECTION_WORKFLOW,
            "user_id": principal,
            "clear_verb": verb,
            "clear_noun": noun,
            "clear_target_ids": list(completed_ids),
            "clear_target_texts": list(completed_texts),
            "original_message": original_message,
            "summary": f"correct '{verb}' to delete",
        },
        "decline_message": "Good — they stay marked done.",
    }


# #2294 (CXO and Arch, 2026-11-14): the named-target statement when the person has
# NO reminders (or todos) of that kind. It used to end "Tell me which one you mean,
# or say 'never mind'…" with nothing armed, so the next turn's bare "2" went to the
# floor, which invented a count (PA, beta, 11-07). Now it is a statement that stops,
# and a short closed marker is recorded for the NEXT TURN ONLY: a bare position on
# that turn gets a code-owned line and never reaches the floor; any other message
# routes exactly as if nothing were recorded. Nothing is written on either turn.
NO_TARGETS_MARKER_KIND = "no_targets_statement_marker"
NO_TARGETS_MARKER_FLAG = "no_targets_marker_pending"
# CXO 11-14 (verbatim): the number is echoed as the person typed it, never rewritten.
NO_TARGETS_NUMBER_LINE = (
    "I'm not sure what \"{said}\" refers to. You don't have any {plural} right now."
)
# A bare position is a short reply ("2", "the second", "the second one"); a longer
# message is a new request.
_MARKER_MAX_WORDS = 3
# Any in-range reading counts: the question is only "did they name a position".
_MARKER_POSITION_SPAN = 1000


def _no_targets_marker(
    principal: Optional[str], noun: str, original_message: str
) -> Dict[str, Any]:
    """The one-turn marker. It asks nothing (``question`` is empty) and binds
    nothing; it exists so code, not the floor, answers a bare position next turn."""
    return {
        "workflow_type": NO_TARGETS_MARKER_KIND,
        "question": "",
        "pending_action": {
            "kind": NO_TARGETS_MARKER_KIND,
            "action": NO_TARGETS_MARKER_KIND,
            "user_id": principal,
            "clear_noun": noun,
            "original_message": original_message,
            "summary": f"answer a bare number after the no-{noun}s statement",
        },
        "decline_message": "",
    }


def no_targets_marker_turn(pending_offer: Dict[str, Any], message: str) -> Optional[Dict[str, Any]]:
    """The turn after the no-targets statement. A short message that names a
    position (the existing ordinal reader; no new pattern) gets CXO's line.
    ``None`` for anything else: the caller drops the marker and the turn routes
    as if nothing had been recorded."""
    payload = pending_offer.get("pending_action") or {}
    if payload.get("kind") != NO_TARGETS_MARKER_KIND:
        return None
    said = (message or "").strip()
    if not said or len(said.split()) > _MARKER_MAX_WORDS:
        return None
    if _ordinal_index(said, _MARKER_POSITION_SPAN) is None:
        return None
    noun = str(payload.get("clear_noun") or "reminder")
    logger.info("no_targets_marker_answered", noun=noun)
    return {
        "message": NO_TARGETS_NUMBER_LINE.format(
            said=markdown_literal(said), plural=_plural(noun, 2)
        ),
        "intent_data": {
            "category": "execution",
            "action": NO_TARGETS_MARKER_KIND,
            "nothing_written": True,
        },
    }


def _pick_target_offer(
    principal: Optional[str],
    verb: str,
    noun: str,
    ids: List[str],
    texts: List[str],
    due_iso: List[Optional[str]],
    original_message: str,
    question: str,
    reasked: bool = False,
    candidate_effect: Optional[str] = None,
    overdue_subset: bool = False,
) -> Dict[str, Any]:
    """#1906 — the "which one do you mean?" offer: the rendered candidate
    list bound at offer time (ids + texts, in the order shown — exactly
    what the question named, #1665), plus each candidate's relevant
    due-ish timestamp (ISO, or None) so a later "the overdue one" can be
    judged WITHOUT a fresh DB read (deterministic, offline). ``reasked``
    marks a re-armed record so a SECOND unresolved turn releases rather
    than looping (see ``_handle_pick_target_turn``). ``overdue_subset`` (issue
    2729) marks a pick re-armed over only the overdue candidates, so "the overdue
    one" there takes the ordinary re-ask instead of re-arming the subset again."""
    pending: Dict[str, Any] = {
        "kind": CLEAR_PICK_TARGET_KIND,
        "action": CLEAR_PICK_TARGET_WORKFLOW,
        "user_id": principal,
        "clear_verb": verb,
        "clear_noun": noun,
        "clear_target_ids": list(ids),
        "clear_target_texts": list(texts),
        "clear_target_due": list(due_iso),
        "original_message": original_message,
        "pick_target_reasked": reasked,
        "clear_candidate_effect": candidate_effect,
        "summary": f"pick which {_word(noun)} to {verb}",
    }
    if overdue_subset:
        pending["pick_overdue_subset"] = True
    return {
        "workflow_type": CLEAR_PICK_TARGET_WORKFLOW,
        "question": question,
        "pending_action": pending,
        "decline_message": (
            f"Okay — I haven't touched your {_plural(noun, 2)}. " f"Nothing has been changed."
        ),
    }


# ---------------------------------------------------------------------------
# The main flow — called from _handle_execution_intent's claiming branches
# ---------------------------------------------------------------------------


async def maybe_handle_clear_family(
    intent_service,
    intent,
    session_id: Optional[str],
    user_id: Optional[str],
    todo_user_id: UUID,
    candidate_effect: EffectClass,
):
    """Run the #1605 three-variant flow for a clear-family utterance, or
    return None -> the caller proceeds with its normal handling (explicit
    verbs, non-domain messages).

    ``candidate_effect`` is the CLASSIFIER'S candidate mapping's declared
    effect (WRITE at the complete_todo call site, DESTRUCTIVE at the
    delete_todo and unmapped call sites) — the quantity
    ``decide_verb_interpretation`` weights (#1557): a WRITE candidate under
    TRUST_INFERENCES may auto-apply; a DESTRUCTIVE candidate reads back even
    then (process steering never lowers a destructive ask).
    """
    from services.intent.intent_service import IntentProcessingResult
    from services.intent_service.consent_gate import decide_verb_interpretation
    from services.intent_service.verified_inference import (
        SOURCE_META_AUTO,
        VerificationDecision,
        get_meta_mode,
        get_verified_inference,
        store_verified_inference,
    )

    # Arch's 2026-10-07 correction (point 2): a resolver-originated re-entry
    # carries this code-written marker and must never be reclaimed here,
    # regardless of what its (deliberately intact) original_message says.
    if (intent.context or {}).get(CLEAR_FAMILY_RESOLVED_KEY):
        return None

    original_message = intent.original_message or (intent.context or {}).get("original_message", "")
    ask = detect_clear_family_ask(original_message)
    if ask is None:
        return None
    if not session_id:
        # No session to bind an answer to — never guess a destructive-capable
        # mapping without one. Fall through to the caller's normal handling.
        return None

    principal = str(user_id) if user_id else str(todo_user_id)
    base_intent_data = {
        "category": intent.category.value if intent.category else "execution",
        "action": intent.action,
        "confidence": intent.confidence,
        "clear_verb": ask.verb,
        "clear_noun": ask.noun,
    }

    # ── Exception clause: #1563's set-complement lane — clarify the whole
    #    ask (variant-1-style), never guess the set. No write; PM live-found
    #    (2026-08-15) that the original no-offer version asked the verb
    #    question and then had nowhere to land the bare answer it INVITED
    #    ("delete" fell to the floor's canned denial). The offer is armed
    #    with NO TARGETS: the answer stores the verb (the question promises
    #    "I'll remember"), and the reply re-asks for the explicit list —
    #    still never acting on a guessed set.
    if ask.has_exception:
        logger.info(
            "reminder_clear_exception_clause_fallback",
            verb=ask.verb,
            noun=ask.noun,
            session_id=session_id,
        )
        question = variant_one_question(ask.verb, ask.noun)
        offer = _verb_question_offer(
            principal,
            ask.verb,
            ask.noun,
            [],
            [],
            original_message,
            question=question,  # #1665: rendered once, stored + said
        )
        offer["pending_action"]["exception_no_targets"] = True
        intent_service.workflow_offer_service.set_pending_offer(session_id, offer, user_id=user_id)
        message = (
            f"{question}\n\n"
            f"Also — you carved out an exception, and I don't want to guess "
            f"which {_plural(ask.noun, 2)} you mean. Once you answer, tell me "
            f"exactly which ones to include and I'll act on just those."
        )
        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                **base_intent_data,
                "verb_disambiguation_pending": True,
                "exception_clause_fallback": True,
            },
            requires_clarification=True,
        )

    todo_service = intent_service.todo_handlers.todo_service
    try:
        targets = await _resolve_targets(todo_service, todo_user_id, ask.noun)
        # #2321 row 7 / #2322 (CXO 11-07 15:50, Arch 15:48): a position the person
        # named binds from recorded state and never widens to the whole set.
        if not ask.named_target and _names_a_position(original_message):
            narrowed = await _narrow_to_named_positions(
                intent_service,
                intent,
                ask,
                todo_service,
                todo_user_id,
                original_message,
                session_id,
                principal,
                base_intent_data,
            )
            if isinstance(narrowed, IntentProcessingResult):
                return narrowed
            targets = narrowed
        if not ask.named_target and not ask.bulk_shape and not _names_a_position(original_message):
            # Issue 2787 (Arch's ruling 3): no title, no position, and the ask does
            # not positively say the whole set. Ask which, with the 2768 words and
            # the pick armed; never offer everything.
            return _which_do_you_mean(
                intent_service,
                ask,
                targets,
                original_message,
                session_id,
                principal,
                base_intent_data,
            )
        if ask.named_target:
            wanted = ask.named_target.lower()
            if ask.named_plural:
                # Issue 2787 (Arch's ruling 2): a plural named ask means every row
                # whose title equals the name. Not one that contains it: "call mom"
                # never takes "call mom tomorrow" (the 2785 lesson).
                same = " ".join(wanted.split())
                matches = [t for t in targets if " ".join((t.text or "").lower().split()) == same]
            else:
                matches = [t for t in targets if wanted in (t.text or "").lower()]
            if matches and (ask.named_plural or len(matches) == 1):
                targets = matches
            else:
                # no match or ambiguous — CLARIFY, never ACT on the whole set.
                # #1762: but DO name the whole set. The `[:6]` cap here was
                # silent and sat under the definite claim "you have: …", which
                # is simply false past six — and the user is being asked to
                # pick from a list that omits candidates. The render is also
                # the only per-turn record reaching next-turn context
                # (build_recent_history, #1122), so the hidden candidates were
                # ones the assistant believed did not exist (#1738's
                # mechanism). The target set is the user's own active
                # reminders/todos — bounded and theirs; GatherOutcome §5b.
                names = ", ".join(f"'{markdown_literal(t.text)}'" for t in targets)
                logger.info(
                    "reminder_clear_named_target_unmatched",
                    wanted=ask.named_target,
                    candidates=len(matches),
                    session_id=session_id,
                )
                if not targets:
                    # #2294 (Arch 11-14): with nothing to pick from this is a
                    # STATEMENT. "Tell me which one" had no carrier and "never
                    # mind" is a decline only at the acceptance seam, which
                    # exists only when something is armed; both were untrue here.
                    statement = (
                        f"I couldn't confidently match '{markdown_literal(ask.named_target)}' to exactly one "
                        f"{ask.noun} — you don't have any right now."
                    )
                    offer_service = getattr(intent_service, "workflow_offer_service", None)
                    marker_data: Dict[str, Any] = {}
                    if session_id and offer_service is not None:
                        offer_service.set_pending_offer(
                            session_id,
                            _no_targets_marker(principal, ask.noun, original_message),
                            user_id=user_id,
                        )
                        marker_data[NO_TARGETS_MARKER_FLAG] = True
                    return IntentProcessingResult(
                        success=True,
                        message=statement,
                        intent_data={
                            **base_intent_data,
                            "named_target_unmatched": True,
                            **marker_data,
                        },
                    )
                question = (
                    f"I couldn't confidently match '{markdown_literal(ask.named_target)}' to exactly one "
                    f"{ask.noun} — you have: {names}."
                    # #1920 exit (CXO's copy, 2026-10-02): the user learns they
                    # can bail BEFORE failing once; "never mind" is the one
                    # phrase at both prompt sites and resolves as a DECLINE
                    # at the acceptance seam (probed, not assumed).
                    + " Tell me which one you mean, or say 'never mind' and I'll "
                    "leave it alone."
                )
                # #1906: ARM the pick — the one branch in this module that
                # used to answer "tell me which one" without a carrier for
                # the answer. (No targets returned above as a statement.)
                if targets:
                    pick_ids = [str(t.id) for t in targets]
                    pick_texts = [t.text for t in targets]
                    pick_due = [_due_iso(t, ask.noun) for t in targets]
                    intent_service.workflow_offer_service.set_pending_offer(
                        session_id,
                        _pick_target_offer(
                            principal,
                            ask.verb,
                            ask.noun,
                            pick_ids,
                            pick_texts,
                            pick_due,
                            original_message,
                            question=question,  # #1665: rendered once, stored + said
                            candidate_effect=candidate_effect.name,
                        ),
                        user_id=user_id,
                    )
                return IntentProcessingResult(
                    success=True,
                    message=question,
                    intent_data={**base_intent_data, "named_target_unmatched": True},
                    requires_clarification=True,
                )
    except Exception as e:  # silent-ok: logged at error w/ exc_info; a source failure must read as trouble-loading (#1425), never fall through to a guessed mapping
        logger.error(
            "reminder_clear_target_resolution_failed",
            error=str(e),
            user_id=principal,
            exc_info=True,
        )
        scope = "reminders" if ask.noun == "reminder" else "to-dos"
        return IntentProcessingResult(
            success=True,
            message=(
                f"I had trouble loading your {scope} just now, so I haven't "
                f"touched anything. You can try again in a moment."
            ),
            intent_data=base_intent_data,
        )

    from services.intent_service.floor_write_ask import is_floor_category_write

    return await _act_on_resolved_targets(
        intent_service,
        session_id,
        user_id,
        principal,
        todo_user_id,
        todo_service,
        ask.verb,
        ask.noun,
        [str(t.id) for t in targets],
        [t.text for t in targets],
        candidate_effect,
        original_message,
        base_intent_data,
        ask_only=is_floor_category_write(intent),
    )


async def _act_on_resolved_targets(
    intent_service,
    session_id: Optional[str],
    user_id: Optional[str],
    principal: Optional[str],
    todo_user_id: UUID,
    todo_service,
    verb: str,
    noun: str,
    ids: List[str],
    texts: List[str],
    candidate_effect: EffectClass,
    original_message: str,
    base_intent_data: Dict[str, Any],
    ask_only: bool = False,
):
    """#1906 — the SHARED three-variant decision tree, reached once a
    clear-family ask has exactly ONE resolved target set: the detected
    batch, a single named-target match, or (new) a bound pick-target
    answer (``_handle_pick_target_turn`` re-enters HERE with the bound
    id/text, never a fresh classification). Extracted verbatim from
    ``maybe_handle_clear_family`` — one source of truth for the decision
    tree, not a parallel copy that can drift.

    ``ask_only`` (#2219 row 3, Arch 11-06 10:48): the turn is a floor-category
    write, so it may ask but never write. The two branches that write on this
    turn ask their existing questions instead: a stored "complete" default takes
    the always-ask form, and the trust-inferences auto-apply reads back."""
    from services.intent.intent_service import IntentProcessingResult
    from services.intent_service.consent_gate import decide_verb_interpretation
    from services.intent_service.verified_inference import (
        SOURCE_META_AUTO,
        VerificationDecision,
        get_meta_mode,
        get_verified_inference,
        store_verified_inference,
    )

    if not ids:
        return IntentProcessingResult(
            success=True,
            message=_empty_targets_message(verb, noun),
            intent_data=base_intent_data,
        )

    stored = await get_verified_inference(principal, inference_key(verb))
    stored_value = (stored or {}).get("value")

    # ── Variant 2: stored default = complete (WRITE) — auto-apply +
    #    disclosure-after; no block; one-turn correction window armed.
    #    EXCEPT under ALWAYS_ASK (CXO/PPM ruling 2026-08-14): the stored
    #    mapping is NOT flushed (a prior explicit answer is not an
    #    assumption), but the form flips from assert-then-disclose to a
    #    question that LEADS with the stored value. V3 needs no such flip —
    #    it already blocks in every mode.
    if stored_value == VALUE_COMPLETE:
        from services.intent_service.verified_inference import (
            VerificationMetaMode as _VMM,
        )

        # #2322 (Arch 11-07 15:47/15:48, P1): the legacy detector ignores positions,
        # so "clear todo 2" can resolve to every todo. A set of more than one never
        # auto-applies: it asks (a count code holds; no word reading, no new copy).
        if ask_only or len(ids) > 1 or await get_meta_mode(principal) is _VMM.ALWAYS_ASK:
            question = variant_two_always_ask_question()
            if len(ids) > 1:
                # #2322 (CXO 11-07 16:17): name the set in front of the ratified
                # question, true however the set was reached.
                question = f"{_guard_set_lead(ids, texts, original_message)}\n\n{question}"
            offer = _verb_question_offer(
                principal,
                verb,
                noun,
                ids,
                texts,
                original_message,
                question=question,  # #1665: rendered once, stored + said
            )
            offer["pending_action"]["stored_default_leading"] = VALUE_COMPLETE
            intent_service.workflow_offer_service.set_pending_offer(
                session_id, offer, user_id=user_id
            )
            logger.info(
                "reminder_clear_always_ask_question",
                verb=verb,
                targets=len(ids),
                session_id=session_id,
            )
            return IntentProcessingResult(
                success=True,
                message=question,
                intent_data={
                    **base_intent_data,
                    "verb_default_leading": VALUE_COMPLETE,
                    "verb_disambiguation_pending": True,
                },
                requires_clarification=True,
            )
        done, failed = await _complete_ids(todo_service, ids, texts, todo_user_id)
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            _correction_offer(principal, verb, noun, ids, texts, original_message),
            user_id=user_id,
        )
        logger.info(
            "reminder_clear_default_applied",
            value=VALUE_COMPLETE,
            verb=verb,
            completed=len(done),
            failed=failed,
            session_id=session_id,
        )
        return IntentProcessingResult(
            success=True,
            message=(
                f"{variant_two_disclosure(verb)}\n\n" f"{_completion_summary(done, failed, noun)}"
            ),
            intent_data={
                **base_intent_data,
                "verb_default_applied": VALUE_COMPLETE,
                "reminder_clear_correction_pending": True,
            },
        )

    # ── Variant 3: stored default = delete (DESTRUCTIVE) — the stored
    #    preference changes the mapping, never the consent tier: the batch
    #    routes through the REAL #1190 confirm gate. Blocks in every meta
    #    mode (consent matrix: DESTRUCTIVE -> CONFIRM in every cell).
    if stored_value == VALUE_DELETE:
        from services.intent_service.delete_cap import DELETE_CAPPED_FLAG, exceeds_delete_cap

        if exceeds_delete_cap(len(ids)):
            capped, armed = _capped_delete(
                session_id,
                principal,
                noun,
                ids,
                texts,
                intent_service.workflow_offer_service,
                original_message,
            )
            return IntentProcessingResult(
                success=True,
                message=capped,
                intent_data={**base_intent_data, DELETE_CAPPED_FLAG: True, **_pick_flag(armed)},
                requires_clarification=armed,
            )
        question = variant_three_question(len(ids), verb, noun)
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            _delete_confirmation_offer(
                principal,
                verb,
                noun,
                ids,
                texts,
                original_message,
                question=question,  # #1665: rendered once, stored + said
            ),
            user_id=user_id,
        )
        logger.info(
            "reminder_clear_delete_confirmation_offered",
            verb=verb,
            count=len(ids),
            session_id=session_id,
        )
        return IntentProcessingResult(
            success=True,
            message=question,
            intent_data={
                **base_intent_data,
                "action": CLEAR_DELETE_WORKFLOW,
                "verb_default_applied": VALUE_DELETE,
                "destructive_confirmation_pending": True,
            },
            requires_clarification=True,
        )

    # ── No stored default: effect-weighted gate (one scoring system).
    meta_mode = await get_meta_mode(principal)
    decision = decide_verb_interpretation(VERB_CONFIDENCE, candidate_effect, meta_mode)
    # #2322: a set of more than one never auto-applies (see variant 2 above).
    if (ask_only or len(ids) > 1) and decision is VerificationDecision.AUTO_APPLY:
        decision = VerificationDecision.READ_BACK

    if decision is VerificationDecision.AUTO_APPLY:
        # Only reachable with a WRITE candidate under TRUST_INFERENCES
        # ("stop asking me every time") — the rail's meta semantics: apply
        # the candidate without a read-back, store with meta_auto provenance
        # so the next 'clear' is a variant-2 turn. A DESTRUCTIVE candidate
        # never lands here (decide_verb_interpretation pins READ_BACK).
        done, failed = await _complete_ids(todo_service, ids, texts, todo_user_id)
        persisted = await store_verified_inference(
            principal,
            inference_key(verb),
            VALUE_COMPLETE,
            source=SOURCE_META_AUTO,
            confidence=VERB_CONFIDENCE,
        )
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            _correction_offer(principal, verb, noun, ids, texts, original_message),
            user_id=user_id,
        )
        logger.info(
            "reminder_clear_meta_auto_applied",
            verb=verb,
            completed=len(done),
            failed=failed,
            persisted=persisted,
            session_id=session_id,
        )
        # Glue copy (seam): variant 2's middle clause claims a history this
        # first meta-endorsed apply doesn't have — dropped honestly.
        return IntentProcessingResult(
            success=True,
            message=(
                f"Marking these done. Say so if you meant delete this time.\n\n"
                f"{_completion_summary(done, failed, noun)}"
            ),
            intent_data={
                **base_intent_data,
                "verb_default_applied": VALUE_COMPLETE,
                "verb_default_source": SOURCE_META_AUTO,
                "reminder_clear_correction_pending": True,
            },
        )

    if decision is not VerificationDecision.READ_BACK:
        # DISCARD is unreachable at VERB_CONFIDENCE (0.7 > suggestion floor);
        # defensive fall-through to the caller's normal handling.
        return None

    # ── Variant 1: first encounter — ask, bind the answer via the offer seam.
    # CXO 11-07 18:27 (#2321 N1): one line is named in the lead; a set of several
    # lines is listed first in the guard's words and the lead stays "these". True
    # however the set was reached (a named position, a name, or the whole list).
    line_texts = list(dict.fromkeys(texts))
    if len(line_texts) == 1:
        lead = f'"{markdown_literal(line_texts[0])}"' + (f" (×{len(ids)})" if len(ids) > 1 else "")
        question = variant_one_question(verb, noun, lead=lead)
    else:
        question = (
            f"{_guard_set_lead(ids, texts, original_message)}\n\n"
            f"{variant_one_question(verb, noun)}"
        )
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        _verb_question_offer(
            principal,
            verb,
            noun,
            ids,
            texts,
            original_message,
            question=question,  # #1665: rendered once, stored + said
        ),
        user_id=user_id,
    )
    logger.info(
        "reminder_clear_verb_question_offered",
        verb=verb,
        noun=noun,
        count=len(ids),
        session_id=session_id,
    )
    return IntentProcessingResult(
        success=True,
        message=question,
        intent_data={**base_intent_data, "verb_disambiguation_pending": True},
        requires_clarification=True,
    )


async def maybe_handle_explicit_bulk_delete(
    intent_service,
    intent,
    session_id: Optional[str],
    user_id: Optional[str],
    todo_user_id: UUID,
):
    """#1696 — the EXPLICIT bulk delete seam ('delete my reminders').

    Runs inside ``run_delete_todo_workflow`` AFTER ``maybe_handle_clear_family``
    declines (so #1605 keeps first claim on ambiguous shapes). Claims a turn
    only when ALL of: bulk plural shape (``detect_explicit_bulk_delete_ask``),
    a session to bind the confirm to, NO todo number, and NO named target —
    i.e. exactly the turns whose only prior answer was the single-item
    which-todo ask. Everything else returns None -> the caller proceeds to
    ``handle_delete_todo`` unchanged (numbered, named, and singular asks).

    The consent path is the clear-family flow's ALREADY-#1190-GATED delete
    leg: targets resolved at OFFER time (``_resolve_targets`` — the noun
    scopes the set, #1569), ids+texts bound into the pending action, and the
    crisp "yes" dispatches ``CLEAR_DELETE_WORKFLOW`` (action_triggered=False,
    offer-seam only). Nothing is deleted on the ask turn. Unlike variant 3,
    the question is the plain confirm — the user SAID delete, so no
    stored-preference framing, and nothing is read from or written to the
    #1510 verb store.
    """
    from services.intent.intent_service import IntentProcessingResult

    # Lazy import (same circularity note as the kind constants above).
    from services.intent_service.destructive_confirm import _named_delete_target

    original_message = intent.original_message or (intent.context or {}).get("original_message", "")
    noun = detect_explicit_bulk_delete_ask(original_message)
    if noun is None:
        return None
    if not session_id:
        # No session to bind the confirm answer to — never arm an offer
        # nothing can pop. Fall through to the caller's normal handling.
        return None
    if intent_service.todo_handlers._extract_todo_id(original_message):
        return None  # numbered ask — the #1190 gate's positional leg owns it
    if _named_delete_target(original_message):
        return None  # named ask — the #1527 named-target leg owns it

    principal = str(user_id) if user_id else str(todo_user_id)
    base_intent_data = {
        "category": intent.category.value if intent.category else "execution",
        "action": intent.action,
        "confidence": intent.confidence,
        "clear_noun": noun,
    }

    todo_service = intent_service.todo_handlers.todo_service
    try:
        targets = await _resolve_targets(todo_service, todo_user_id, noun)
    except Exception as e:  # silent-ok: logged at error w/ exc_info; a source failure must read as trouble-loading (#1425), never a guessed set or an ungated delete
        logger.error(
            "bulk_delete_target_resolution_failed",
            error=str(e),
            user_id=principal,
            exc_info=True,
        )
        scope = "reminders" if noun == "reminder" else "to-dos"
        return IntentProcessingResult(
            success=True,
            message=(
                f"I had trouble loading your {scope} just now, so I haven't "
                f"touched anything. You can try again in a moment."
            ),
            intent_data=base_intent_data,
        )

    if not targets:
        return IntentProcessingResult(
            success=True,
            message=_empty_targets_message("delete", noun),
            intent_data=base_intent_data,
        )

    ids = [str(t.id) for t in targets]
    texts = [t.text for t in targets]
    n = len(ids)
    from services.intent_service.delete_cap import DELETE_CAPPED_FLAG, exceeds_delete_cap

    if exceeds_delete_cap(n):
        capped, armed = _capped_delete(
            session_id,
            principal,
            noun,
            ids,
            texts,
            intent_service.workflow_offer_service,
            original_message,
        )
        return IntentProcessingResult(
            success=True,
            message=capped,
            intent_data={**base_intent_data, DELETE_CAPPED_FLAG: True, **_pick_flag(armed)},
            requires_clarification=armed,
        )
    # Plain explicit confirm — variant 3's target grammar without its
    # stored-preference clause (mechanism copy at the CXO-owned seam).
    target = f"these {n} {_words(noun)}" if n != 1 else f"this {_word(noun)}"
    question = f"Delete {target}? (yes/no)"
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        _delete_confirmation_offer(
            principal,
            "delete",
            noun,
            ids,
            texts,
            original_message,
            question=question,  # #1665: rendered once, stored + said
        ),
        user_id=user_id,
    )
    logger.info(
        "explicit_bulk_delete_confirmation_offered",
        noun=noun,
        count=n,
        session_id=session_id,
    )
    return IntentProcessingResult(
        success=True,
        message=question,
        intent_data={
            **base_intent_data,
            "action": CLEAR_DELETE_WORKFLOW,
            "explicit_bulk_delete": True,
            "destructive_confirmation_pending": True,
        },
        requires_clarification=True,
    )


# ---------------------------------------------------------------------------
# Offer-seam turn handling (kind-specific, BEFORE generic accept/decline —
# the verified_inference.handle_verification_turn_meta precedent)
# ---------------------------------------------------------------------------

_COMPLETE_ANSWER_RE = re.compile(
    r"\bdone\b|\bcomplete(?:d)?\b|\bfinish(?:ed)?\b|\bcheck(?:ed)?\s+(?:them|these|it)?\s*off\b",
    re.IGNORECASE,
)
_NEGATED_DELETE_RE = re.compile(
    r"\b(?:don'?t|do\s+not|never)\b[^.!?]{0,20}\bdelete\b", re.IGNORECASE
)

# #1650: a delete CLAIM must be a crisp phrase — the delete verb anchored at
# the head of a short, single-line turn, after at most a lead-in ("no,",
# "wait,", "actually", "I meant…"). The old unanchored \bdelete\b claimed
# ASIDES that merely mention deleting: PM's live "please note that I'll need
# to figure out later why you thought I wanted you to delete a project."
# (one line, ~95 chars — under the #1631 floor) reads as "I meant delete" to
# a substring match, and the claim arms a live delete confirm. A false claim
# here is one crisp "yes" from data loss, so the pattern is deliberately
# narrow; a missed phrase just falls to off-intent / an honest re-ask, where
# the user can re-ask in full words.
#
# #1653: the SAME pattern (reused, not duplicated — no new extraction regex
# per the TestExtractionPatternRatchet discipline) is also the verb-answer
# turn's delete claim: the verb question's delete branch targets
# clear_reminders_delete (registry-declared DESTRUCTIVE×PRIVATE →
# NAMED_OBJECT tier), so the claim takes this crisp bar too. The unanchored
# _DELETE_ANSWER_RE it replaces was the #1650 residue the issue filed: with
# the verb QUESTION armed, the same PM aside read as "the verb means delete"
# and stored a wrong, STICKY verb default.
_CORRECTION_CLAIM_RE = re.compile(
    r"^(?:(?:no|yes|yeah|yep|wait|hold\s+on|actually|oops|oh|sorry|hmm)[,!\s]+)*"
    r"(?:i\s+(?:actually\s+)?(?:meant|want(?:ed)?\s+(?:you\s+to\s+)?)\s*)?"
    r"(?:please\s+)?(?:delete|remove|get\s+rid\s+of)\b",
    re.IGNORECASE,
)


def _principal_mismatch(payload: Dict[str, Any], user_id: Optional[str]) -> bool:
    """#1532: the store and the todos are the USER's. If the turn's principal
    differs from the one the offer was built for (auth changed between
    turns), nothing may act or store."""
    offer_user = payload.get("user_id")
    principal = str(user_id) if user_id else None
    return bool(offer_user and principal and offer_user != principal)


async def handle_reminder_clear_turn(
    pending_offer: Dict[str, Any],
    message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service,
) -> Optional[Dict[str, Any]]:
    """Kind-specific handling for a popped reminder-clear offer. Returns the
    acceptance-seam dict shape ({"message", "intent_data"[, "requires_clarification"]})
    when this turn was claimed; None falls through to generic accept /
    decline / off-intent handling (bare "yes" -> the registered workflow's
    re-ask; "no"/bare exit -> the offer's honest decline copy; anything
    else -> abandoned via the pop)."""
    payload = pending_offer.get("pending_action") or {}
    kind = payload.get("kind")
    # #1665/#1653: the arm-site's rendered ask rides the offer record —
    # threaded so the contract consult states what it knows (Arch's
    # input-adequacy condition), even when that is None.
    armed_question = pending_offer.get("question")
    if kind == CLEAR_VERB_QUESTION_KIND:
        return await _handle_verb_answer_turn(
            payload, message, session_id, user_id, intent_service, armed_question=armed_question
        )
    if kind == CLEAR_CORRECTION_KIND:
        return await _handle_correction_turn(
            payload, message, session_id, user_id, intent_service, armed_question=armed_question
        )
    if kind == CLEAR_PICK_TARGET_KIND:
        return await _handle_pick_target_turn(
            payload, message, session_id, user_id, intent_service, armed_question=armed_question
        )
    return None


# ---------------------------------------------------------------------------
# #1906 — "which one do you mean?" answer binding
# ---------------------------------------------------------------------------

_ORDINAL_WORDS: Dict[str, int] = {
    "first": 0,
    "second": 1,
    "third": 2,
    "fourth": 3,
    "fifth": 4,
    "sixth": 5,
    "seventh": 6,
    "eighth": 7,
    "ninth": 8,
    "tenth": 9,
}
_ORDINAL_WORD_RE = re.compile(r"\b(" + "|".join(_ORDINAL_WORDS) + r"|last)\b", re.IGNORECASE)
# Bare/hash-prefixed numeric position ("1", "#2", "2nd") — a position
# reference, never argument-extraction prose (#1595's ratchet): this is the
# SAME shape-detection precedent as the module's own named-target regexes,
# just over digits instead of quoted text.
_NUMERIC_ORDINAL_RE = re.compile(r"#\s*(\d+)\b|\b(\d+)(?:st|nd|rd|th)?\b")
# The status ask, as a crisp WHOLE-ANSWER shape. Issue 2724 (Arch 12-19,
# 01MA82W2NRYM4W111XGSBG68EE), on the #1650 precedent of _CORRECTION_CLAIM_RE: the
# old word test (\boverdue\b anywhere) read "the one that isn't overdue", "anything
# but the overdue one" and "the overdue one? no" as asking FOR the overdue item, bound
# it, and under a stored "complete" default wrote before anyone was asked. A veto list
# of negators defaults to bind for the phrase nobody listed. This inverts it: the
# answer asks for the overdue one only when ALL of it, trimmed and without trailing
# punctuation, is an optional lead-in, an optional verb, one of the closed shapes, and
# an optional "please". Anything else that mentions "overdue" fails closed to the
# ordinary ask-again. The accepted cost: "not sure, the overdue one" costs one more
# turn. A shape served reads show missing is added here by review.
# Two accepted answers cannot reach this today: "no, the overdue one" and "the overdue
# one?" exit the answer turn earlier (a leading decline, a trailing question). If that
# earlier exit ever changes they start binding here; re-read this shape then (HOST, Arch).
_OVERDUE_ASK_RE = re.compile(
    r"(?:(?:no|yes|yeah|yep|wait|hold\s+on|actually|oops|oh|sorry|hmm)[,!\s]+)*"
    r"(?:i\s+(?:actually\s+)?meant\s+)?"
    r"(?:please\s+)?"
    r"(?:(?:delete|remove|clear|complete|finish|mark|do)\s+)?"
    r"(?:overdue"
    r"|the\s+overdue\s+(?:one|ones|to-?do|reminder|task|item)"
    r"|the\s+one\s+(?:that['\u2019]?s|that\s+is|which\s+is)\s+overdue"
    r"|whichever\s+is\s+overdue)"
    r"(?:[,\s]+please)?",
    re.IGNORECASE,
)


def _asks_for_overdue(text: str) -> bool:
    """The whole answer is a crisp ask for the overdue one (see ``_OVERDUE_ASK_RE``).
    The ONE test behind both :func:`_overdue_status` (what binds) and
    :func:`none_overdue` (the 2723 line), so the two cannot disagree. Code only
    shrinks what it binds (ADR-080): an answer that mentions "overdue" in any other
    way is never resolved to the complement; it takes the ordinary ask-again."""
    return bool(_OVERDUE_ASK_RE.fullmatch((text or "").strip().rstrip(".!?,;: ")))


_WORD_RE = re.compile(r"[a-z0-9']+")
# #2003 — a quoted name is the user's exact reference: it binds only by
# literal containment (either direction) and is NEVER fuzzy-matched; a
# name that matches nothing stays unmatched. Shape detection (quotes),
# not argument extraction.
_QUOTED_NAME_RE = re.compile(r"[\"\u201c\u201d']([^\"\u201c\u201d']{2,})[\"\u201c\u201d']")
_NUMBER_WORDS = frozenset(
    {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"}
)
# Words that frame a pick answer ("delete the plants reminder") and must
# not count against the candidate in the #2003 coverage rule; they are
# dropped from the MESSAGE side only, never from the candidate titles.
_PICK_FRAME_WORDS = frozenset(
    {
        "reminder",
        "reminders",
        "todo",
        "todos",
        "task",
        "tasks",
        "item",
        "items",
        "remove",
        "removing",
        "deleting",
        "clearing",
        "want",
        "wanna",
        "just",
        "actually",
        "get",
        "rid",
        "drop",
        "kill",
        "called",
        "named",
        "about",
        "with",
    }
)


def _quoted_name(text: str) -> Optional[str]:
    """The first quoted segment of an answer turn, or None."""
    m = _QUOTED_NAME_RE.search(text or "")
    return m.group(1).strip() if m else None


_PICK_STOPWORDS = frozenset(
    {
        "the",
        "a",
        "an",
        "to",
        "for",
        "my",
        "on",
        "it",
        "and",
        "one",
        "that",
        "this",
        "clear",
        "delete",
        "please",
        "of",
        "in",
        "at",
        "do",
        "mean",
        "you",
    }
)


def _ordinal_index(text: str, n: int) -> Optional[int]:
    """'the first one' / 'second' / '#2' / '1' / 'last' -> a 0-based index,
    or None when the text names no IN-RANGE position (an out-of-range
    number, e.g. an issue number in an unrelated command, is deliberately
    NOT an ordinal reference here — it falls through to the other binding
    forms and then the command-release check)."""
    m = _ORDINAL_WORD_RE.search(text)
    if m:
        word = m.group(1).lower()
        if word == "last":
            return n - 1 if n else None
        idx = _ORDINAL_WORDS.get(word)
        return idx if idx is not None and idx < n else None
    m = _NUMERIC_ORDINAL_RE.search(text)
    if m:
        raw = m.group(1) or m.group(2)
        try:
            pos = int(raw)
        except (TypeError, ValueError):
            return None
        idx = pos - 1
        return idx if 0 <= idx < n else None
    return None


async def answer_day(user_id: Any, noun: Optional[str]) -> Tuple[Optional[date], Optional[tzinfo]]:
    """Issue 2722 (Arch 01MA7QT5DTAMN916ZRJR8KKZ54): the person's today and zone
    for "the overdue one", resolved on the ANSWER turn, once, by the async turn
    that calls :func:`_resolve_pick_target`.

    The pick record binds the candidates (the #846 carrier), not the clock: the
    zone is no candidate, and today was never bound. So nothing is stored at arm
    time and no arm path can forget it. ``(None, None)`` for any noun but
    ``todo``: a reminder carries a time and keeps the instant comparison. An
    unusable zone degrades to UTC, as on the other three surfaces (issue 2720)."""
    if noun != "todo":
        return None, None
    zone: tzinfo = timezone.utc
    try:
        from zoneinfo import ZoneInfo

        from services.utils.datetime_utils import user_timezone_name

        zone = ZoneInfo(await user_timezone_name(user_id))
    except Exception:  # silent-ok: an unusable or unknown zone degrades to UTC, never a dead turn
        zone = timezone.utc
    return datetime.now(timezone.utc).astimezone(zone).date(), zone


def none_overdue(
    text: str,
    due_iso: List[Optional[str]],
    noun: Optional[str] = None,
    user_today: Optional[date] = None,
    user_zone: Optional[tzinfo] = None,
) -> bool:
    """Issue 2723 (CXO): the answer names the overdue state ("the overdue one") and NO
    candidate is overdue by the rule the pick itself uses (:func:`_overdue_status`). The
    ask-again then says so, instead of "Still not sure which", which read as if the
    phrase had not been understood. False when the word is absent, and when one or more
    candidates are overdue (one binds; several keep the ordinary ask-again)."""
    if not _asks_for_overdue(text):
        return False
    return _overdue_status(text, due_iso, noun, user_today, user_zone)[0] == "none"


def _overdue_status(
    text: str,
    due_iso: List[Optional[str]],
    noun: Optional[str] = None,
    user_today: Optional[date] = None,
    user_zone: Optional[tzinfo] = None,
) -> Tuple[str, Optional[int]]:
    """'the overdue one' -> ('bound', idx) when EXACTLY ONE candidate is
    overdue, ('ambiguous', None) when more than one is, or ('none', None) when
    the word isn't present, no candidate carries a timestamp, or none
    qualify — the status form simply doesn't resolve this turn (never guessed).

    Issue 2722 (CXO's rule from 2720): for the ``todo`` noun "overdue" is the
    due-day predicate (``temporal_utils.read_due_day``) against the person's
    today and zone, so a to-do due today is not overdue. The caller passes both
    (:func:`answer_day`); UTC is read if they are missing. Any other noun, or
    none, keeps the instant comparison: a reminder is overdue once its moment
    has passed."""
    if not _asks_for_overdue(text):
        return "none", None
    overdue = overdue_indices(due_iso, noun, user_today, user_zone)
    if len(overdue) == 1:
        return "bound", overdue[0]
    if len(overdue) > 1:
        return "ambiguous", None
    return "none", None


def overdue_indices(
    due_iso: List[Optional[str]],
    noun: Optional[str] = None,
    user_today: Optional[date] = None,
    user_zone: Optional[tzinfo] = None,
) -> List[int]:
    """Issue 2729 (Arch 01MA9XTTWMPW5Z1RP9YK6PP17T, condition d): the candidate
    positions that are overdue, in pick order. The ONE loop behind
    :func:`_overdue_status` (which calls it), so what binds and what re-arms the
    overdue subset pick cannot disagree. Pure: no answer text is read here.
    For the ``todo`` noun the due-day bucket against the person's today and zone;
    any other noun the instant comparison (see :func:`_overdue_status`)."""
    from services.intent_service.temporal_utils import read_due_day

    now = datetime.now(timezone.utc)
    overdue: List[int] = []
    for i, iso in enumerate(due_iso):
        if not iso:
            continue
        try:
            dt = datetime.fromisoformat(iso)
        except ValueError:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        if noun == "todo":
            zone: tzinfo = user_zone or timezone.utc
            today = user_today or now.astimezone(zone).date()
            if read_due_day(dt, today, zone).bucket == "overdue":
                overdue.append(i)
        elif dt < now:
            overdue.append(i)
    return overdue


def overdue_subset_question(texts: List[str]) -> str:
    """Issue 2729 (CXO's words, 01MA9XX0CT7H4YG8NVXGAQJTAG): the prose pick re-armed
    over only the overdue candidates after "the overdue one" named several. The ONE
    place this sentence lives; same shape as the 2723 "None of these is overdue" line,
    and it does not offer "the overdue one" as an answer form."""
    names = ", ".join(f"'{markdown_literal(t)}'" for t in texts)
    return (
        "More than one of these is overdue"
        + (f" — you have: {names}. " if names else ". ")
        + "Tell me which one you mean (first, second, or by name), "
        "or say 'never mind' to drop it."
    )


def _name_index(text: str, texts: List[str]) -> Tuple[str, Optional[int]]:
    """Name/substring match against the rendered candidate texts ('review
    the pr' -> the literal match; 'the test card one' -> the candidate
    whose words COVER every significant word the user typed). Returns
    ('bound', idx), ('ambiguous', None) on a tie, or ('none', None).

    #2003 (served on alpha b713b91cb5): 'delete the reminder "web check
    alpha one"' — a title that no longer existed — used to bind to "web
    check alpha two" on word overlap. Two rules close that: a QUOTED name
    binds only by literal containment and is never fuzzy-matched; an
    unquoted reference binds only when ONE candidate contains every
    significant word of it (number words count when any candidate title
    uses them, so "…alpha one" cannot cover "…alpha two")."""
    lower = (text or "").lower()
    quoted = _quoted_name(text)
    if quoted:
        q = quoted.lower()
        hits = [
            i
            for i, t in enumerate(texts)
            if (t or "").strip() and ((t or "").lower() in q or q in (t or "").lower())
        ]
        if len(hits) == 1:
            return "bound", hits[0]
        if len(hits) > 1:
            return "ambiguous", None
        return "none", None

    exact_hits = [
        i for i, t in enumerate(texts) if (t or "").strip() and (t or "").lower() in lower
    ]
    if len(exact_hits) == 1:
        return "bound", exact_hits[0]
    if len(exact_hits) > 1:
        return "ambiguous", None

    def _significant(words: List[str], drop_frame: bool) -> set:
        out = set()
        for w in words:
            if len(w) < 3 or w in _PICK_STOPWORDS:
                continue
            if drop_frame and w in _PICK_FRAME_WORDS:
                continue
            out.add(w)
        return out

    raw_message_words = _WORD_RE.findall(lower)
    message_words = _significant(raw_message_words, drop_frame=True)
    if not message_words:
        return "none", None
    covering = [
        i
        for i, t in enumerate(texts)
        if message_words <= _significant(_WORD_RE.findall((t or "").lower()), drop_frame=False)
    ]
    if len(covering) > 1:
        return "ambiguous", None
    if not covering:
        return "none", None
    # Sibling guard: "web check alpha one" covers "web check alpha two" once
    # the number words are set aside ("one" is also the pronoun in "the
    # plants one"). When BOTH sides carry a number word and they share
    # none, the user named a sibling that is not in the list — no guess.
    msg_nums = {w for w in raw_message_words if w in _NUMBER_WORDS}
    cand_nums = {
        w for w in _WORD_RE.findall((texts[covering[0]] or "").lower()) if w in _NUMBER_WORDS
    }
    if msg_nums and cand_nums and not (msg_nums & cand_nums):
        return "none", None
    return "bound", covering[0]


def _resolve_pick_target(
    text: str,
    texts: List[str],
    due_iso: List[Optional[str]],
    noun: Optional[str] = None,
    user_today: Optional[date] = None,
    user_zone: Optional[tzinfo] = None,
) -> Tuple[str, Optional[int]]:
    """Bind an answer turn to exactly one candidate. Tries, in order: an
    ordinal/positional reference (unambiguous by construction, so it wins
    outright), an unambiguous status word ("the overdue one"), then a
    name/substring match. The FIRST form that produces a verdict (bound or
    ambiguous) decides — never silently overridden by a weaker, later
    form. Returns ('bound', idx) | ('ambiguous', None) | ('none', None)."""
    idx = _ordinal_index(text, len(texts))
    if idx is not None:
        return "bound", idx
    status, idx = _overdue_status(text, due_iso, noun, user_today, user_zone)
    if status != "none":
        return status, idx
    return _name_index(text, texts)


async def _handle_pick_target_turn(
    payload: Dict[str, Any],
    message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service,
    armed_question: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """#1906 — the FIX: the "which one do you mean?" clarify is now an
    armed carrier. Binds the answer to exactly one of the candidates stored
    at offer time (ordinal / name / an unambiguous status word), then
    re-enters ``_act_on_resolved_targets`` with the bound id/text — the
    SAME post-resolution flow a single matched name would have taken.
    Never a fresh classification.

    Returns None to fall through to the generic seam for STATE_QUESTION,
    DECLINE, and a bare accept naming nothing — the SAME idiom
    ``_handle_verb_answer_turn`` uses: the generic seam's ACCEPT path
    dispatches the registered ``run_reminder_clear_pick_target_workflow``,
    which re-asks and re-arms (nothing to bind in a bare "yes")."""
    text = (message or "").strip()
    if not text:
        return None

    if _principal_mismatch(payload, user_id):
        logger.warning(
            "reminder_clear_pick_target_principal_mismatch",
            offer_user=payload.get("user_id"),
            turn_user=user_id,
        )
        return {
            "message": "Let's hold off on that — nothing has been changed.",
            "intent_data": {
                "category": "execution",
                "action": CLEAR_PICK_TARGET_WORKFLOW,
                "principal_mismatch": True,
            },
        }

    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )

    _axes = declared_axes_for_workflow(CLEAR_PICK_TARGET_WORKFLOW)
    verdict = evaluate_acceptance(
        text,
        effect=_axes[0] if _axes else None,
        outwardness=_axes[1] if _axes else None,
        armed_question=armed_question,  # #1665: threaded from the offer record
    )
    if verdict is AcceptanceVerdict.STATE_QUESTION:
        logger.info(
            "reminder_clear_pick_target_state_question_falls_through",
            session_id=session_id,
        )
        return None  # LOW_CEREMONY: generic seam re-arms silently, answers
    if verdict is AcceptanceVerdict.DECLINE:
        logger.info("reminder_clear_pick_target_declined", session_id=session_id)
        return None  # generic flow -> honest decline via decline_message
    if verdict is AcceptanceVerdict.ACCEPT:
        # A bare "yes" names nothing — the generic seam's ACCEPT path
        # dispatches the registered re-ask + re-arm (never bind blind).
        logger.info("reminder_clear_pick_target_bare_accept", session_id=session_id)
        return None

    ids = payload.get("clear_target_ids") or []
    texts = payload.get("clear_target_texts") or []
    due_iso = payload.get("clear_target_due") or []
    verb = payload.get("clear_verb") or "clear"
    noun = payload.get("clear_noun") or "reminder"
    original_message = payload.get("original_message") or ""

    # Issue 2722: the person's today and zone, read here on the answer turn.
    user_today, user_zone = await answer_day(user_id or payload.get("user_id"), noun)
    status, idx = _resolve_pick_target(text, texts, due_iso, noun, user_today, user_zone)

    if status == "bound" and idx is not None and 0 <= idx < len(ids):
        logger.info("reminder_clear_pick_target_bound", index=idx, session_id=session_id)
        principal = str(user_id) if user_id else payload.get("user_id")
        try:
            todo_user_id = UUID(str(principal))
        except (ValueError, TypeError):
            return {
                "message": (
                    "I need you to be logged in to update to-dos. " "Nothing has been changed."
                ),
                "intent_data": {
                    "category": "execution",
                    "action": CLEAR_PICK_TARGET_WORKFLOW,
                    "error_type": "AuthenticationRequired",
                },
            }
        try:
            candidate_effect = EffectClass[
                payload.get("clear_candidate_effect") or EffectClass.WRITE.name
            ]
        except KeyError:
            candidate_effect = EffectClass.WRITE
        todo_service = intent_service.todo_handlers.todo_service
        result = await _act_on_resolved_targets(
            intent_service,
            session_id,
            user_id,
            principal,
            todo_user_id,
            todo_service,
            verb,
            noun,
            [ids[idx]],
            [texts[idx]],
            candidate_effect,
            original_message,
            {
                "category": "execution",
                "action": verb,
                "clear_verb": verb,
                "clear_noun": noun,
                "pick_target_bound": True,
            },
        )
        if result is None:
            return None  # defensive fall-through (DISCARD — unreachable)
        return {
            "message": result.message,
            "intent_data": result.intent_data,
            "requires_clarification": result.requires_clarification,
        }

    # Issue 2729 (Arch 01MA9XTTWMPW5Z1RP9YK6PP17T; CXO 01MA9XX0CT7H4YG8NVXGAQJTAG):
    # "the overdue one" with SEVERAL candidates overdue. The binder above returned
    # ambiguous-by-overdue (an ordinal binds first, and a whole-answer overdue ask
    # names no candidate); re-arm a FRESH pick over only the overdue rows, bound by
    # id, saying more than one is overdue. On a pick that is already that subset the
    # phrase falls to the ordinary re-ask below, so the pick cannot loop.
    if status == "ambiguous" and _asks_for_overdue(text) and not payload.get("pick_overdue_subset"):
        subset = [i for i in overdue_indices(due_iso, noun, user_today, user_zone) if i < len(ids)]
        if len(subset) > 1:
            sub_texts = [texts[i] if i < len(texts) else "" for i in subset]
            question = overdue_subset_question(sub_texts)
            intent_service.workflow_offer_service.set_pending_offer(
                session_id,
                _pick_target_offer(
                    payload.get("user_id"),
                    verb,
                    noun,
                    [ids[i] for i in subset],
                    sub_texts,
                    [due_iso[i] if i < len(due_iso) else None for i in subset],
                    original_message,
                    question=question,
                    reasked=False,  # a fresh pick for the release rule
                    candidate_effect=payload.get("clear_candidate_effect"),
                    overdue_subset=True,
                ),
                user_id=user_id,
            )
            logger.info(
                "reminder_clear_pick_target_overdue_subset_armed",
                session_id=session_id,
                count=len(subset),
            )
            return {
                "message": question,
                "intent_data": {
                    "category": "execution",
                    "action": CLEAR_PICK_TARGET_WORKFLOW,
                    "named_target_unmatched": True,
                    "pick_target_pending": True,
                    "pick_overdue_subset": True,
                },
                "requires_clarification": True,
            }

    # Unresolved (no reference named, or an ambiguous one). A command-shaped
    # turn releases — the SAME #1899 reads-only discriminator the reminder-
    # task carrier uses (surface 1 pre_classify first, free + deterministic;
    # a second, narrower oracle only for a live-flagged READ verdict) — an
    # unrelated product command must not be swallowed as a failed pick.
    from services.intent_service.pre_classifier import PreClassifier

    claimed = PreClassifier.pre_classify(text)
    if claimed is not None:
        logger.info(
            "reminder_clear_pick_target_command_released",
            session_id=session_id,
            claimed_action=claimed.action,
        )
        return None

    # #1920 (CXO/Arch 2026-10-02): a cross-family WRITE the router names
    # ("close issue #108" — QUERY-registered GitHub writes — inside a
    # reminder pick) releases too; a same-family write never does. The
    # carrier's own family comes from the registry, for its pending op.
    from services.intent_service.inversion_live import registry_category_for

    read_op = await _router_read_marked(
        text,
        session_id,
        user_id,
        intent_service,
        carrier_category=registry_category_for("delete_todo"),
    )
    if read_op is not None:
        logger.info(
            "reminder_clear_pick_target_command_released",
            session_id=session_id,
            claimed_action=read_op,
        )
        return None

    if payload.get("pick_target_reasked"):
        logger.info("reminder_clear_pick_target_release_after_reask", session_id=session_id)
        note_released()  # issue 2746
        return None  # second unresolved turn in a row — release, no loop

    names = ", ".join(f"'{markdown_literal(t)}'" for t in texts)
    if none_overdue(text, due_iso, noun, user_today, user_zone):
        # Issue 2723 (CXO): the phrase was understood; the answer is that nothing is.
        question = (
            "None of these is overdue"
            + (f" — you have: {names}. " if names else ". ")
            + "Tell me which one you mean (first, second, or by name), "
            "or say 'never mind' to drop it."
        )
    elif payload.get("pick_overdue_subset"):
        # Issue 2729 (CXO, mail 01MAA0CZ3C96SSQET9EJM8BM4P): on a pick over the overdue
        # rows the person has just tried "the overdue one", so it is not offered again.
        question = (
            (f"Still not sure which one — you have: {names}. " if names else "")
            + "Tell me which one you mean (first, second, or by name), or say 'never mind' to drop it."
        )
    else:
        question = (
            (f"Still not sure which one — you have: {names}. " if names else "")
            + "Tell me which one you mean (first, second, by name, or "
            "'the overdue one'), or say 'never mind' to drop it."  # #1920 exit, CXO's copy
        )
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        _pick_target_offer(
            payload.get("user_id"),
            verb,
            noun,
            ids,
            texts,
            due_iso,
            original_message,
            question=question,  # #1665: rendered once, stored + said
            reasked=True,
            candidate_effect=payload.get("clear_candidate_effect"),
            overdue_subset=bool(payload.get("pick_overdue_subset")),  # issue 2729
        ),
        user_id=user_id,
    )
    logger.info("reminder_clear_pick_target_reasked", session_id=session_id)
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLEAR_PICK_TARGET_WORKFLOW,
            "named_target_unmatched": True,
            "pick_target_pending": True,
        },
        "requires_clarification": True,
    }


async def _handle_verb_answer_turn(
    payload: Dict[str, Any],
    message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service,
    armed_question: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    # Clear-family build plan piece 2 (2026-10-07): a verb-question offer
    # armed by the NEW router-args resolver (services.intent_service.
    # clear_todos.run_clear_todos) carries this marker. Delegate to that
    # module's own answer handler — purely additive, no existing payload
    # ever sets this key, so every line below is unreached and unchanged
    # for #1605's OLD regex-triggered carrier. See clear_todos.py's module
    # docstring for why this answer turn is NOT routed through the ratified
    # code below.
    #
    # NAMED RETIREMENT (Arch, 2026-10-07 ruling point 1 — also logged on the
    # clear-family epic-0 entry, dev/2026/09/25/inversion-epic0-remaining-
    # scope-2026-09-25.md, so it can't be orphaned): this guard is an
    # INTERIM shape, acceptable only because it leaves two implementations
    # of "act on the verb answer" — one of which (the ratified code below)
    # acts OUTSIDE the rail, so the consent gate, the write allowlist, and
    # the live-dispatch flag don't apply to it. When ``clear_todos`` flips
    # live and ``detect_clear_family_ask`` retires under the
    # reminder-clear-binding ratchet, DELETE this function's direct-action
    # path below the guard — every verb answer then goes through the
    # resolver and re-enters the rail, and this early-return/marker check
    # goes with it.
    if payload.get("clear_todos_resolver"):
        from services.intent_service.clear_todos import handle_clear_todos_verb_answer

        return await handle_clear_todos_verb_answer(
            payload, message, session_id, user_id, intent_service, armed_question=armed_question
        )

    from services.intent_service.verified_inference import (
        SOURCE_USER_VERIFIED,
        VerificationMetaMode,
        detect_meta_feedback,
        set_meta_mode,
        store_verified_inference,
    )

    verb = payload.get("clear_verb") or "clear"
    noun = payload.get("clear_noun") or "reminder"
    ids = payload.get("clear_target_ids") or []
    texts = payload.get("clear_target_texts") or []
    key = payload.get("inference_key") or inference_key(verb)
    original_message = payload.get("original_message") or ""

    if _principal_mismatch(payload, user_id):
        logger.warning(
            "reminder_clear_principal_mismatch",
            offer_user=payload.get("user_id"),
            turn_user=user_id,
        )
        return {
            "message": "Let's hold off on that — nothing has been changed or stored.",
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_CLEAR_VERB_WORKFLOW,
                "principal_mismatch": True,
            },
        }
    principal = str(user_id) if user_id else payload.get("user_id")

    # Meta-feedback is the DISTINCT channel (PM's #1510 ruling) — it steers
    # the process, but delete stays on the table for THIS ask, so the verb
    # question re-arms rather than resolving silently (the same principle
    # that keeps variant 3 blocking under TRUST_INFERENCES).
    meta = detect_meta_feedback(message)
    if meta is not None:
        meta_persisted = await set_meta_mode(principal, meta)
        # #1665: the re-armed record's open question is this turn's re-ask.
        reask = (
            "For this one I still need the call, since delete isn't "
            "something I'll guess at: mark these done, or delete them?"
        )
        _rearm_verb_question(intent_service, session_id, user_id, payload, question=reask)
        if meta is VerificationMetaMode.TRUST_INFERENCES:
            lead = "Understood — I'll stop checking my inferences with you."
        else:
            lead = (
                "Understood — I won't act on my own inferences without " "checking with you first."
            )
        msg = f"{lead} {reask}"
        if not meta_persisted:
            msg += (
                "\n\n(Heads up: I couldn't save that preference just now, "
                "so it may not stick across sessions.)"
            )
        return {
            "message": msg,
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_CLEAR_VERB_WORKFLOW,
                "meta_mode": meta.value,
                "verb_disambiguation_pending": True,
            },
            "requires_clarification": True,
        }

    # ── #1653 (#1739 acceptance-contract adoption for this seam). AXES,
    #    MAPPED EXPLICITLY: the ARMED workflow (clarify_reminder_clear_verb)
    #    is registry-declared READ×PRIVATE → LOW_CEREMONY.
    #
    #    ARM SURVIVAL — the SILENT LOW-tier form, stated per CXO's
    #    survival-must-be-stated rule (contract doc §5a READ row): a
    #    STATE_QUESTION verdict returns None, which lands the turn on the
    #    generic seam's already-adopted READ branch — that branch re-arms
    #    THIS offer silently and normal processing answers the question.
    #    Silent (not the standup_complete_todo visible form) because nothing
    #    can fire from the survived arm: the delete branch still runs
    #    through the #1190 NAMED_OBJECT confirm, and a stale "delete" answer
    #    only arms a fresh, fully-rendered confirm. Before #1653 a question
    #    mentioning 'delete' ("delete them?") was CLAIMED as a verb answer
    #    by the unanchored substring below — a state query stored a sticky
    #    preference (contract axis (a) violated at this seam).
    #
    #    ACCEPT/DECLINE verdicts deliberately do NOT act here: crisp verb
    #    answers legitimately open with accept/decline lead-ins ("yes,
    #    delete them" / "no, delete them") and must reach the claims below
    #    first; a bare accept/decline matches no claim and falls through to
    #    the generic seam's adopted READ branch exactly as before.
    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )
    from services.intent_service.soft_invocation import is_prose_reply

    _axes = declared_axes_for_workflow(CLARIFY_CLEAR_VERB_WORKFLOW)
    verdict = evaluate_acceptance(
        message,
        effect=_axes[0] if _axes else None,
        outwardness=_axes[1] if _axes else None,
        armed_question=armed_question,  # #1665: threaded from the offer record
    )
    if verdict is AcceptanceVerdict.STATE_QUESTION:
        logger.info(
            "reminder_clear_verb_state_question_falls_through",
            session_id=session_id,
        )
        return None

    # ── The verb claims. TIER JUDGMENT (#1653): each claim is judged at its
    #    TARGET action's registry-declared axes, not the seam's —
    #    - delete → clear_reminders_delete: DESTRUCTIVE×PRIVATE →
    #      NAMED_OBJECT, so the claim takes the #1650 crisp bar: the SAME
    #      anchored _CORRECTION_CLAIM_RE (reused, no new regex) + the #1631
    #      prose floor. A missed crisp phrasing costs an honest re-ask turn,
    #      never a wrong sticky store (the filed defect).
    #    - complete → complete_todo: WRITE×PRIVATE → LOW_CEREMONY, so
    #      word-level detection stands, gated by the prose floor only
    #      (contract axis (c): asides neither accept nor steal, every tier).
    text = (message or "").strip()
    prose = is_prose_reply(text)
    wants_delete = (
        not prose and bool(_CORRECTION_CLAIM_RE.match(text)) and not _NEGATED_DELETE_RE.search(text)
    )
    wants_complete = not prose and bool(_COMPLETE_ANSWER_RE.search(message))
    if wants_delete and wants_complete:
        # contradictory — command-shaped forms ("delete the completed ones")
        # fall through and route normally; a genuinely garbled answer gets
        # the #1648 honest re-ask instead of a silent abandon.
        return await _reask_verb_question_if_unrecognized(
            payload, message, session_id, user_id, intent_service
        )

    # ── Exception-clause answers (PM live 2026-08-15): the verb STORES (the
    #    question promised "I'll remember"), but there are NO bound targets —
    #    the exception made the set unresolved, so nothing executes and no
    #    V3 confirm arms. The reply confirms the stored verb and re-asks for
    #    the explicit list. Never guess the set.
    if payload.get("exception_no_targets"):
        value = None
        if wants_delete:
            value = VALUE_DELETE
        elif wants_complete:
            value = VALUE_COMPLETE
        if value is None:
            # not a verb answer — #1648: unrecognized non-command turns
            # re-ask + re-arm; accepts/declines/exits/commands fall through.
            return await _reask_verb_question_if_unrecognized(
                payload, message, session_id, user_id, intent_service
            )
        persisted = await store_verified_inference(
            principal, key, value, source=SOURCE_USER_VERIFIED, confidence=VERB_CONFIDENCE
        )
        logger.info(
            "reminder_clear_exception_verb_stored",
            value=value,
            persisted=persisted,
            session_id=session_id,
        )
        verb_meaning = "delete" if value == VALUE_DELETE else "mark done"
        # 2793 (CXO 01MAHW6GD6KY9H2SQA6M1F51TJ): "I'll remember that" is said only
        # when it was stored; otherwise the reply opens with the ask for the list.
        msg = (
            f"Now tell me exactly which {_plural(noun, 2)} to include "
            f"(your exception noted), and I'll act on just those."
        )
        if persisted:
            msg = f"Got it — '{verb}' means {verb_meaning}, and I'll remember that. {msg}"
        else:
            msg += _NOT_PERSISTED_NOTE
        return {
            "message": msg,
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_CLEAR_VERB_WORKFLOW,
                "verb_default_stored": value,
                "exception_list_pending": True,
            },
            "requires_clarification": True,
        }

    # ── ALWAYS_ASK leading-question answers (CXO/PPM 2026-08-14): the stored
    #    default is a prior explicit answer — NEVER flipped here. "like
    #    usual"/bare yes → complete without re-store ceremony; "different"/
    #    delete → the V3 confirm for THIS batch only, stored default intact.
    if payload.get("stored_default_leading") == VALUE_COMPLETE:
        if wants_delete or _DIFFERENT_ANSWER_RE.search(message):
            from services.intent_service.delete_cap import (
                DELETE_CAPPED_FLAG,
                exceeds_delete_cap,
            )

            if exceeds_delete_cap(len(ids)):
                capped, armed = _capped_delete(
                    session_id,
                    principal,
                    noun,
                    ids,
                    texts,
                    intent_service.workflow_offer_service,
                    original_message,
                )
                return _capped_reply_dict(
                    capped,
                    armed,
                    {
                        "category": "execution",
                        "action": CLARIFY_CLEAR_VERB_WORKFLOW,
                        "this_time_only": True,
                        DELETE_CAPPED_FLAG: True,
                    },
                )
            question = _unset_delete_question(noun, texts)
            intent_service.workflow_offer_service.set_pending_offer(
                session_id,
                _delete_confirmation_offer(
                    principal,
                    verb,
                    noun,
                    ids,
                    texts,
                    original_message,
                    question=question,  # #1665: rendered once, stored + said
                ),
                user_id=user_id,
            )
            logger.info(
                "reminder_clear_always_ask_this_time_delete",
                session_id=session_id,
            )
            return {
                # ⚠️ COPY SEAM (glue): the parenthetical is Lead-drafted.
                "message": (
                    f"{question}\n"
                    f"(Your usual '{verb}' stays mark-done — this is just "
                    f"for this batch.)"
                ),
                "intent_data": {
                    "category": "execution",
                    "action": CLEAR_DELETE_WORKFLOW,
                    "this_time_only": True,
                    "destructive_confirmation_pending": True,
                },
                "requires_clarification": True,
            }
        if wants_complete or _USUAL_ANSWER_RE.search(message):
            if _confirms_before_marking_done(ids):
                # Issue 2790 (Arch 01MAGJVRY8, A): the same rule on this road. More
                # than one row confirms first; the stored default is not touched.
                return _ask_complete_confirmation(
                    intent_service,
                    session_id,
                    user_id,
                    principal,
                    verb,
                    noun,
                    ids,
                    texts,
                    original_message,
                )
            todo_service = intent_service.todo_handlers.todo_service
            try:
                user_uuid = UUID(str(principal))
            except (ValueError, TypeError):
                return {
                    "message": (
                        "I need you to be logged in to update to-dos. " "Nothing has been changed."
                    ),
                    "intent_data": {
                        "category": "execution",
                        "action": CLARIFY_CLEAR_VERB_WORKFLOW,
                        "error_type": "AuthenticationRequired",
                    },
                }
            done, failed = await _complete_ids(todo_service, ids, texts, user_uuid)
            logger.info(
                "reminder_clear_always_ask_usual_applied",
                completed=len(done),
                failed=failed,
                session_id=session_id,
            )
            return {
                "message": _completion_summary(done, failed, noun),
                "intent_data": {
                    "category": "execution",
                    "action": "complete_todo",
                    "verb_default_applied": VALUE_COMPLETE,
                },
            }
        # not an answer — #1648: unrecognized non-command turns re-ask +
        # re-arm; accepts/declines/exits/commands keep their handling.
        return await _reask_verb_question_if_unrecognized(
            payload, message, session_id, user_id, intent_service
        )

    if wants_delete:
        # Issue 2790 (CXO 01MAGJS216, Arch 01MAGJVRY8, B): the meaning is stored on
        # the confirm's "yes", not here, so a "no" stores nothing.
        from services.intent_service.delete_cap import DELETE_CAPPED_FLAG, exceeds_delete_cap

        if exceeds_delete_cap(len(ids)):
            # Issue 2019: the bulk delete is capped and nothing is deleted. Nothing is
            # stored on this road either: its one-row confirm comes after a pick, and
            # the pick does not carry the meaning yet (the router-resolved road's
            # issue, 2791, moves a meaning across a re-entry).
            capped, armed = _capped_delete(
                session_id,
                principal,
                noun,
                ids,
                texts,
                intent_service.workflow_offer_service,
                original_message,
            )
            return _capped_reply_dict(
                capped,
                armed,
                {
                    "category": "execution",
                    "action": CLARIFY_CLEAR_VERB_WORKFLOW,
                    DELETE_CAPPED_FLAG: True,
                },
            )
        question = _unset_delete_question(noun, texts)
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            _delete_confirmation_offer(
                principal,
                verb,
                noun,
                ids,
                texts,
                original_message,
                question=question,  # #1665: rendered once, stored + said
                pending_meaning=VALUE_DELETE,
            ),
            user_id=user_id,
        )
        logger.info(
            "reminder_clear_verb_answered",
            value=VALUE_DELETE,
            stored_on="yes",
            session_id=session_id,
        )
        return {
            "message": question,
            "intent_data": {
                "category": "execution",
                "action": CLEAR_DELETE_WORKFLOW,
                "verb_default_pending": VALUE_DELETE,
                "destructive_confirmation_pending": True,
            },
            "requires_clarification": True,
        }

    if wants_complete:
        if _confirms_before_marking_done(ids):
            # Issue 2790: a first answer that would write to more than one row asks
            # complete's own yes/no first. Nothing is stored and nothing is written
            # here; the "yes" stores the meaning, then marks exactly these rows done.
            return _ask_complete_confirmation(
                intent_service,
                session_id,
                user_id,
                principal,
                verb,
                noun,
                ids,
                texts,
                original_message,
                pending_meaning=VALUE_COMPLETE,
            )
        persisted = await store_verified_inference(
            principal, key, VALUE_COMPLETE, source=SOURCE_USER_VERIFIED, confidence=VERB_CONFIDENCE
        )
        todo_service = intent_service.todo_handlers.todo_service
        try:
            user_uuid = UUID(str(principal))
        except (ValueError, TypeError):
            return {
                "message": (
                    "I need you to be logged in to update to-dos. " "Nothing has been changed."
                ),
                "intent_data": {
                    "category": "execution",
                    "action": CLARIFY_CLEAR_VERB_WORKFLOW,
                    "error_type": "AuthenticationRequired",
                },
            }
        done, failed = await _complete_ids(todo_service, ids, texts, user_uuid)
        logger.info(
            "reminder_clear_verb_answered",
            value=VALUE_COMPLETE,
            persisted=persisted,
            completed=len(done),
            failed=failed,
            session_id=session_id,
        )
        # 2793 (CXO 01MAHTP11PA19HQ9GSH2ZJ2GTB): "I'll remember that" is said only
        # when it was stored; otherwise the summary, then the heads-up.
        msg = _completion_summary(done, failed, noun)
        if persisted:
            msg = f"Got it — '{verb}' means mark done, and I'll remember that.\n\n{msg}"
        else:
            msg += _NOT_PERSISTED_NOTE
        return {
            "message": msg,
            "intent_data": {
                "category": "execution",
                "action": "complete_todo",
                "verb_default_stored": VALUE_COMPLETE,
                "verb_default_persisted": persisted,
            },
        }

    # not an answer — #1648: unrecognized non-command turns re-ask + re-arm
    # (the silent-abandon audit found the same gap here as in the drafted-
    # issue carrier); accepts/declines/exits fall to the generic flow and
    # command-shaped turns abandon via the pop, exactly as before.
    return await _reask_verb_question_if_unrecognized(
        payload, message, session_id, user_id, intent_service
    )


async def _handle_correction_turn(
    payload: Dict[str, Any],
    message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service,
    armed_question: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """ "I meant delete" on the turn after a variant-2 auto-apply: route the
    just-completed batch to a #1190-gated delete. Does NOT flip the stored
    default (ratified copy: "this time"). Anything else falls through.

    #1650: the claim is ANCHORED and non-prose — a turn that merely mentions
    deleting mid-sentence (PM's live aside) is not a correction and falls
    through to the off-intent tier (the pop drops the window; the new turn
    routes normally).

    #1653 (contract axis (a)): an interrogative turn is a state query, not a
    correction claim — "delete them?" is head-anchored AND question-shaped,
    and before this gate it armed the delete confirm off a question. A
    STATE_QUESTION verdict falls through to the generic seam's adopted READ
    branch (reminder_clear_correction: READ×PRIVATE → LOW_CEREMONY), which
    re-arms the window silently (§5a) and lets normal processing answer."""
    text = (message or "").strip()
    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )
    from services.intent_service.soft_invocation import is_prose_reply

    if is_prose_reply(text):
        return None  # multi-line / long prose never claims the correction
    _axes = declared_axes_for_workflow(CLEAR_CORRECTION_WORKFLOW)
    if (
        evaluate_acceptance(
            message,
            effect=_axes[0] if _axes else None,
            outwardness=_axes[1] if _axes else None,
            armed_question=armed_question,  # #1665: threaded from the record
        )
        is AcceptanceVerdict.STATE_QUESTION
    ):
        logger.info(
            "reminder_clear_correction_state_question_falls_through",
            session_id=session_id,
        )
        return None
    if not _CORRECTION_CLAIM_RE.match(text) or _NEGATED_DELETE_RE.search(text):
        return None
    if _principal_mismatch(payload, user_id):
        logger.warning(
            "reminder_clear_correction_principal_mismatch",
            offer_user=payload.get("user_id"),
            turn_user=user_id,
        )
        return {
            "message": "Let's hold off on that — nothing has been changed.",
            "intent_data": {
                "category": "execution",
                "action": CLEAR_CORRECTION_WORKFLOW,
                "principal_mismatch": True,
            },
        }

    principal = str(user_id) if user_id else payload.get("user_id")
    verb = payload.get("clear_verb") or "clear"
    noun = payload.get("clear_noun") or "reminder"
    ids = payload.get("clear_target_ids") or []
    texts = payload.get("clear_target_texts") or []
    n = len(ids)
    from services.intent_service.delete_cap import DELETE_CAPPED_FLAG, exceeds_delete_cap

    if exceeds_delete_cap(n):
        capped, armed = _capped_delete(
            session_id,
            principal,
            noun,
            ids,
            texts,
            intent_service.workflow_offer_service,
            payload.get("original_message") or "",
        )
        return _capped_reply_dict(
            capped,
            armed,
            {
                "category": "execution",
                "action": CLEAR_CORRECTION_WORKFLOW,
                "correction_of": VALUE_COMPLETE,
                DELETE_CAPPED_FLAG: True,
            },
        )
    target = f"these {n} {_plural(noun, n)}" if n != 1 else f"this {_word(noun)}"
    question = f"Got it — delete {target} instead? (yes/no)"
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        _delete_confirmation_offer(
            principal,
            verb,
            noun,
            ids,
            texts,
            payload.get("original_message") or "",
            question=question,  # #1665: rendered once, stored + said
        ),
        user_id=user_id,
    )
    logger.info("reminder_clear_correction_claimed", count=n, session_id=session_id)
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLEAR_DELETE_WORKFLOW,
            "destructive_confirmation_pending": True,
            "correction_of": VALUE_COMPLETE,
        },
        "requires_clarification": True,
    }


async def _router_read_marked(
    text: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service,
    *,
    carrier_category: Optional[str],
) -> Optional[str]:
    """This file's one router read of an answer its questions cannot bind (the pick
    target since issue 2755, the verb question since issue 2769). Returns what
    ``read_op_claims_turn`` names for the caller's carrier: a READ, or a write of
    another family. The turn is marked here, so no caller can read without marking; the
    mark itself is set only for a registered READ."""
    from services.intent_service.inversion_live import read_op_claims_turn

    read_op = await read_op_claims_turn(
        text,
        session_id=session_id,
        user_id=user_id,
        intent_service=intent_service,
        carrier_category=carrier_category,
    )
    if read_op is not None:
        note_read_claimed(read_op)  # issues 2755 and 2769
    return read_op


async def _mark_a_read_the_router_names(
    text: str, session_id: Optional[str], user_id: Optional[str], intent_service
) -> None:
    """Issue 2769: the verb question is being abandoned for a command-shaped turn. Ask
    the router what the turn is, as the pick-target path does, so a READ is marked and
    the live consult may dispatch it. A phrase the pre-classifier still claims needs no
    router call (it routes on its own)."""
    from services.intent_service.inversion_live import registry_category_for
    from services.intent_service.pre_classifier import PreClassifier

    if PreClassifier.pre_classify(text) is not None:
        return
    read_op = await _router_read_marked(
        text,
        session_id,
        user_id,
        intent_service,
        carrier_category=registry_category_for("delete_todo"),
    )
    if read_op is not None:
        logger.info(
            "reminder_clear_verb_question_command_released",
            session_id=session_id,
            claimed_action=read_op,
        )


async def _reask_verb_question_if_unrecognized(
    payload: Dict[str, Any],
    message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service,
) -> Optional[Dict[str, Any]]:
    """#1648 audit (the drafted-issue silent-abandon, checked on the reminder
    side — it existed here too): an armed either/or question whose turn is
    neither a verb answer, meta-feedback, an accept/decline/bare-exit, nor a
    command-shaped new ask ("the first one", "whichever is safer") used to
    return None and silently abandon into the routing chain mid-flow — where
    the floor is the likeliest claimant and cannot clear anything. Such a
    turn now RE-ASKS honestly and RE-ARMS.

    Returns the re-ask dict, or None when the turn should keep its existing
    handling: accepts/declines/exits fall to the generic flow (bare "yes" →
    the registered re-ask workflow; "no"/exit → the honest decline), and
    command-shaped turns abandon via the pop and route normally (the
    carrier's documented off-intent rule).

    Issue 2769: a command-shaped turn that abandons is first read by the router, as
    the pick-target path above does (issue 2755). A READ it names is marked, so the
    live consult runs on this turn and the list the person asked for is the list
    operation's reply. Before, the consult stood down (the turn popped a question)
    and the conversation model wrote the list. A write or an unregistered name is
    not marked. No release line (CXO's rule for a verb question)."""
    from services.intent_service.destructive_confirm import detect_bare_exit
    from services.intent_service.drafted_issue import is_command_shaped
    from services.intent_service.soft_invocation import detect_offer_response

    text = (message or "").strip()
    if not text:
        return None
    if detect_bare_exit(text):
        return None
    if detect_offer_response(text) is not None:
        return None
    if is_command_shaped(text):
        await _mark_a_read_the_router_names(text, session_id, user_id, intent_service)
        return None
    noun = payload.get("clear_noun") or "reminder"
    # #1665: the re-armed record's open question is this turn's re-ask copy.
    reask = f"For these {_plural(noun, 2)}: mark them done, or delete them?"
    _rearm_verb_question(intent_service, session_id, user_id, payload, question=reask)
    logger.info("reminder_clear_verb_unrecognized_reasked", session_id=session_id)
    return {
        "message": (f"I didn't catch that as an answer — nothing has been changed. " f"{reask}"),
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_CLEAR_VERB_WORKFLOW,
            "verb_disambiguation_pending": True,
            "verb_question_reasked": True,
        },
        "requires_clarification": True,
    }


def _rearm_verb_question(
    intent_service, session_id, user_id, payload, question: Optional[str] = None
) -> None:
    """Re-arm the variant-1 offer with its original payload (the pop already
    consumed it; a re-ask turn must re-store it or the next answer has
    nothing to bind to). ``question`` (#1665): the re-ask copy this turn
    renders — stored verbatim so the record's open question tracks what was
    actually said."""
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        {
            "workflow_type": CLARIFY_CLEAR_VERB_WORKFLOW,
            "question": question,
            "pending_action": dict(payload),
            "decline_message": (
                f"Okay — I haven't touched your "
                f"{_plural(payload.get('clear_noun') or 'reminder', 2)}. "
                f"Nothing has been changed."
            ),
        },
        user_id=user_id,
    )


# ---------------------------------------------------------------------------
# Workflow entry points (registered action_triggered=False in
# workflow_entries.register_default_workflows — offer-seam reachable only)
# ---------------------------------------------------------------------------


async def run_clarify_reminder_clear_verb_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """Generic-accept landing for the variant-1 offer: a bare "yes" doesn't
    answer an either/or question — re-ask and re-arm the offer. effect: READ
    (nothing written; the real writes happen on an ANSWERED turn)."""
    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != CLEAR_VERB_QUESTION_KIND or intent_service is None:
        logger.error(
            "clarify_reminder_clear_missing_or_foreign_payload",
            kind=payload.get("kind"),
            has_intent_service=intent_service is not None,
        )
        return None
    noun = payload.get("clear_noun") or "reminder"
    # #1665: the re-armed record's open question is this turn's re-ask copy.
    question = (
        f"Just so I get it right — for these {_plural(noun, 2)}: "
        f"mark them done, or delete them?"
    )
    _rearm_verb_question(intent_service, session_id, user_id, payload, question=question)
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_CLEAR_VERB_WORKFLOW,
            "verb_disambiguation_pending": True,
        },
    }


async def run_reminder_clear_pick_target_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """#1906 — generic-accept landing for the pick-target offer: a bare
    "yes" doesn't name a candidate — re-ask and re-arm. effect: READ
    (nothing written; the real bind + act happens on an ANSWERED turn,
    handled kind-specifically at the offer seam — ``_handle_pick_target_turn``)."""
    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != CLEAR_PICK_TARGET_KIND or intent_service is None:
        logger.error(
            "reminder_clear_pick_target_missing_or_foreign_payload",
            kind=payload.get("kind"),
            has_intent_service=intent_service is not None,
        )
        return None
    texts = payload.get("clear_target_texts") or []
    # #1665: the re-armed record's open question is this turn's re-ask copy.
    names = ", ".join(f"'{markdown_literal(t)}'" for t in texts)
    question = (
        f"Just so I get it right — you have: {names}. " if names else ""
    ) + "Which one do you mean?"
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        {
            "workflow_type": CLEAR_PICK_TARGET_WORKFLOW,
            "question": question,
            "pending_action": dict(payload),
            "decline_message": (
                f"Okay — I haven't touched your "
                f"{_plural(payload.get('clear_noun') or 'reminder', 2)}. "
                f"Nothing has been changed."
            ),
        },
        user_id=user_id,
    )
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLEAR_PICK_TARGET_WORKFLOW,
            "named_target_unmatched": True,
            "pick_target_pending": True,
        },
    }


async def run_reminder_clear_correction_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """Generic-accept landing for the correction window: a bare "yes" after
    "Say so if you meant delete this time" is ambiguous — point at the
    working phrase and re-arm the window one more turn. effect: READ."""
    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != CLEAR_CORRECTION_KIND or intent_service is None:
        logger.error(
            "reminder_clear_correction_missing_or_foreign_payload",
            kind=payload.get("kind"),
            has_intent_service=intent_service is not None,
        )
        return None
    # #1665: this re-arm turn's own re-ask copy (not CORRECTION_WINDOW_ASK —
    # the bare-yes turn renders the working phrase, so store THAT).
    reask = "If you meant delete, say 'I meant delete' and I'll take care of it."
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        {
            "workflow_type": CLEAR_CORRECTION_WORKFLOW,
            "question": reask,
            "pending_action": dict(payload),
            "decline_message": "Good — they stay marked done.",
        },
        user_id=user_id,
    )
    return {
        "message": f"They're marked done. {reask}",
        "intent_data": {
            "category": "execution",
            "action": CLEAR_CORRECTION_WORKFLOW,
            "reminder_clear_correction_pending": True,
        },
    }


async def run_clear_reminders_delete_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """The CONFIRMED batch delete — dispatched ONLY through the #1190
    confirm path (run_confirm_pending_action_workflow re-dispatches the
    stored action on an explicit "yes"; action_triggered=False keeps the
    classifier/rail structurally away). effect: DESTRUCTIVE — deletes the
    todo rows resolved at offer time, by id, owner-scoped (#1532)."""
    ctx = context or {}
    intent = ctx.get("intent")
    intent_service = ctx.get("intent_service")
    if intent is None or intent_service is None:
        logger.error(
            "clear_reminders_delete_missing_context",
            has_intent=intent is not None,
            has_intent_service=intent_service is not None,
        )
        return None
    ictx = intent.context or {}
    # Issue 2675 (Arch 2026-12-13, ADR-080): the check sits at the write. This entry is
    # registered so that only the confirm path can dispatch it, and that path marks the
    # intent confirmed; an intent without the marker deletes nothing, whatever route
    # brought it here.
    from services.intent_service.destructive_confirm import CONFIRMED_CONTEXT_KEY

    if not ictx.get(CONFIRMED_CONTEXT_KEY):
        logger.error("clear_reminders_delete_without_confirmed_marker")
        return {
            "message": "Let's hold off on that — nothing has been deleted.",
            "intent_data": {
                "category": "execution",
                "action": CLEAR_DELETE_WORKFLOW,
                "not_confirmed": True,
            },
        }
    ids = ictx.get("clear_target_ids") or []
    texts = ictx.get("clear_target_texts") or []
    noun = ictx.get("clear_noun") or "reminder"

    offer_user = ictx.get("user_id")
    principal = str(user_id) if user_id else offer_user
    if offer_user and principal and offer_user != principal:
        logger.warning(
            "clear_reminders_delete_principal_mismatch",
            offer_user=offer_user,
            turn_user=principal,
        )
        return {
            "message": "Let's hold off on that — nothing has been deleted.",
            "intent_data": {
                "category": "execution",
                "action": CLEAR_DELETE_WORKFLOW,
                "principal_mismatch": True,
            },
        }
    try:
        user_uuid = UUID(str(principal))
    except (ValueError, TypeError):
        return {
            "message": (
                "I need you to be logged in to delete to-dos. " "Nothing has been deleted."
            ),
            "intent_data": {
                "category": "execution",
                "action": CLEAR_DELETE_WORKFLOW,
                "error_type": "AuthenticationRequired",
            },
        }

    from services.intent_service.delete_cap import DELETE_CAPPED_FLAG, exceeds_delete_cap

    if exceeds_delete_cap(len(ids)):
        # Issue 2019 belt: a multi-item carrier armed before the cap shipped
        # (or by any arm site the cap missed) deletes nothing; #2318: it asks the
        # cap's armed question over those lines.
        logger.info("reminder_clear_delete_capped_at_confirm", count=len(ids))
        capped, armed = _capped_delete(
            session_id,
            principal,
            noun,
            ids,
            texts,
            getattr(intent_service, "workflow_offer_service", None),
            intent.original_message or ictx.get("original_message") or "",
        )
        return _capped_reply_dict(
            capped,
            armed,
            {
                "category": "execution",
                "action": CLEAR_DELETE_WORKFLOW,
                DELETE_CAPPED_FLAG: True,
            },
        )

    # Issue 2790: the meaning the verb answer gave is stored here, on the "yes".
    persisted = await _store_confirmed_meaning(ictx, principal, ictx.get("clear_verb") or "clear")

    todo_service = intent_service.todo_handlers.todo_service
    deleted: List[str] = []
    failed = 0
    for tid, text in zip(ids, texts):
        try:
            ok = await todo_service.delete_todo(todo_id=UUID(tid), user_id=user_uuid)
            if ok:
                deleted.append(text)
            else:
                failed += 1
        except Exception as e:  # silent-ok: counted + logged; the summary states the honest denominator (m-44), never a fabricated all-deleted
            failed += 1
            logger.warning("reminder_clear_delete_failed", todo_id=tid, error=str(e))

    logger.info(
        "reminder_clear_batch_deleted",
        deleted=len(deleted),
        failed=failed,
        session_id=session_id,
    )
    n = len(deleted)
    if n == 1 and not failed:
        # Issue 2521 (CXO 2026-12-04): the one-item line, the same on every delete leg.
        from services.intent_service.reminder_copy import one_item_deleted_line

        lead, listed_titles = one_item_deleted_line(deleted[0], noun), []
    else:
        lead, listed_titles = f"Deleted {n} {_plural(noun, n)}:", list(deleted)
    from services.intent_service.reminder_copy import listed

    after = (
        [
            f"({failed} couldn't be deleted just now — it may already be gone. "
            f"Say 'show my to-dos' to check.)"
        ]
        if failed
        else []
    )
    # Issue 2885: a list goes through the one helper. With no list (the one-item line,
    # or nothing deleted) the lines stay joined as before.
    message = listed(lead, listed_titles, after) if listed_titles else "\n".join([lead] + after)
    if persisted:
        # CXO 01MAHS8RBDXS650PEJAAKEJCZK: the verb question promised to remember, and
        # the "yes" is where that is kept. Said only when the store succeeded.
        verb = ictx.get("clear_verb") or "clear"
        message = f"Got it — '{verb}' means delete, and I'll remember that.\n\n{message}"
    elif persisted is False:
        message += _NOT_PERSISTED_NOTE
    return {
        "message": message,
        "intent_data": {
            "category": "execution",
            "action": CLEAR_DELETE_WORKFLOW,
            "deleted_count": n,
            "failed_count": failed,
            **(
                {"verb_default_stored": VALUE_DELETE, "verb_default_persisted": persisted}
                if persisted is not None
                else {}
            ),
        },
    }


async def run_clear_reminders_complete_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """Issue 2790: the CONFIRMED mark-done of a bound set, dispatched only through the
    confirm path's "yes" (``run_confirm_pending_action_workflow`` re-dispatches the
    stored action and marks the intent confirmed; action_triggered=False keeps the
    classifier and the rail away). effect: WRITE. It marks done exactly the rows bound
    when the question was asked, owner-scoped, and stores the meaning the verb answer
    gave, if the confirm carries one, before the first write."""
    ctx = context or {}
    intent = ctx.get("intent")
    intent_service = ctx.get("intent_service")
    if intent is None or intent_service is None:
        logger.error(
            "clear_reminders_complete_missing_context",
            has_intent=intent is not None,
            has_intent_service=intent_service is not None,
        )
        return None
    ictx = intent.context or {}
    from services.intent_service.destructive_confirm import CONFIRMED_CONTEXT_KEY

    # The check sits at the write (issue 2675's rule): without the confirm path's
    # marker nothing is stored and nothing is marked done, whatever route came here.
    if not ictx.get(CONFIRMED_CONTEXT_KEY):
        logger.error("clear_reminders_complete_without_confirmed_marker")
        return {
            "message": "Let's hold off on that — nothing has been changed.",
            "intent_data": {
                "category": "execution",
                "action": CLEAR_COMPLETE_WORKFLOW,
                "not_confirmed": True,
            },
        }
    ids = ictx.get("clear_target_ids") or []
    texts = ictx.get("clear_target_texts") or []
    noun = ictx.get("clear_noun") or "reminder"
    verb = ictx.get("clear_verb") or "clear"

    offer_user = ictx.get("user_id")
    principal = str(user_id) if user_id else offer_user
    if offer_user and principal and offer_user != principal:
        logger.warning(
            "clear_reminders_complete_principal_mismatch",
            offer_user=offer_user,
            turn_user=principal,
        )
        return {
            "message": "Let's hold off on that — nothing has been changed.",
            "intent_data": {
                "category": "execution",
                "action": CLEAR_COMPLETE_WORKFLOW,
                "principal_mismatch": True,
            },
        }
    try:
        user_uuid = UUID(str(principal))
    except (ValueError, TypeError):
        return {
            "message": "I need you to be logged in to update to-dos. Nothing has been changed.",
            "intent_data": {
                "category": "execution",
                "action": CLEAR_COMPLETE_WORKFLOW,
                "error_type": "AuthenticationRequired",
            },
        }

    persisted = await _store_confirmed_meaning(ictx, principal, verb)
    done, failed = await _complete_ids(
        intent_service.todo_handlers.todo_service, ids, texts, user_uuid
    )
    logger.info(
        "reminder_clear_batch_completed",
        completed=len(done),
        failed=failed,
        meaning_stored=persisted is not None,
        session_id=session_id,
    )
    summary = _completion_summary(done, failed, noun)
    if persisted is None:
        # No meaning to store (the always-ask road): the summary alone, as before.
        message = summary
    elif persisted:
        # CXO 01MAGJS216: the sentence the first answer used to get, now after the yes.
        message = f"Got it — '{verb}' means mark done, and I'll remember that.\n\n{summary}"
    else:
        # 2793: not stored, so no "I'll remember that"; the summary, then the heads-up.
        message = summary + _NOT_PERSISTED_NOTE
    return {
        "message": message,
        "intent_data": {
            "category": "execution",
            "action": "complete_todo",
            "completed_count": len(done),
            "failed_count": failed,
            **(
                {"verb_default_stored": VALUE_COMPLETE, "verb_default_persisted": persisted}
                if persisted is not None
                else {"verb_default_applied": VALUE_COMPLETE}
            ),
        },
    }
