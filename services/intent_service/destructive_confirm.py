"""#1190 — multi-turn confirmation gate for DESTRUCTIVE rail actions.

PM ruling (decisions.log 2026-08-10 ~10:55): close_issue / reopen_issue are
DESTRUCTIVE (blast-radius protection — a close removes the issue from every
open-state board and query at once; the 2026-07 auto-close incident closed a
live Beta Blocker from a commit message). A classified intent whose rail
entry derives ``needs_confirm`` (== EffectClass.DESTRUCTIVE) must NOT
execute on the turn it was classified: the gate registers a pending action
and asks one clear yes/no question instead.

WHERE THE GATE SITS (routing-fix moratorium, Lead 2026-08-08): at the ACTION
layer, post-classification — the #1124 rail dispatch seam in
``IntentService.process_intent`` (the ``intent.action in
get_action_workflows()`` branch). No pre-classifier or prompt changes. The
#1510 collaborate-gate (compose-vs-execute working mode, upstream of
creates) is ORTHOGONAL: an execute-mode user still confirms destructive
actions — different failures need different protections (PPM).

HOW THE CONFIRMATION RIDES THE EXISTING SEAM (#846 / #1529 — verified by
reading, not invented in parallel):

- The confirmation IS a pending offer in ``WorkflowOfferService``'s
  session-scoped store (#846 — deliberately session-keyed, one-turn-shaped).
  No parallel store exists or is permitted.
- ``process_intent`` pops the pending offer BEFORE classification and before
  the process-resume check, so the #1529 offer-binding ordering (pending
  offer beats resume-check) holds for confirmations by construction.
- "yes" → the acceptance path dispatches ``workflow_type`` — here the
  CONFIRM_PENDING_ACTION_WORKFLOW entry — whose entry point re-dispatches
  the ORIGINAL rail action with the ORIGINAL classified Intent (resolved
  params intact). The "yes" itself is NEVER re-classified.
- "no" / refusal → the decline path returns the stored honest-cancel copy;
  nothing fires. Bare #888/#1529 exit commands ("cancel", "stop", "forget
  it") count as refusal via :func:`detect_bare_exit` — the #1529 exit tier
  applied to a one-turn offer.
- Any other message (off-intent) → the pop already cancelled the pending
  action (nothing can fire it later), and normal processing answers the new
  message — the #1529 off_intent tier ("let normal processing answer").

PENDING-ACTION RECORD SHAPE (the generic deferred-action carrier, Part 3):

    {
        "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
        "question": str,   # #1665: the ALREADY-RENDERED ask the user saw this
                           # turn — stored verbatim at arm time (never
                           # re-rendered later) so the SessionSnapshot's
                           # pending_offer_question can never drift from what
                           # was actually said. Optional on the shape; every
                           # arm site populates it.
        "pending_action": {
            "kind": str,       # offer family (#1664: confirm-ness derives from
                               # this — see offer_is_confirm below); this
                               # module's records carry DESTRUCTIVE_CONFIRM_KIND
            "action": str,     # rail key to dispatch on "yes" (e.g. "close_issue")
            "intent": Intent,  # ORIGINAL classified Intent — resolved params
                               # (issue number, repo context, principal) intact
            "summary": str,    # human phrase ("close issue #123 'title'"),
                               # reused in the question and the cancel copy
        },
        "decline_message": str,  # honest-cancel copy for the "no" path
    }

The carrier is deliberately action-agnostic: ``pending_action`` can hold ANY
deferred rail action + its params — acceptance always re-dispatches
``action`` with ``intent`` through the workflow registry. #1571's
drafted-issue binding SHIPPED as the second consumer (2026-08-15):
``services/intent_service/drafted_issue.py`` builds its own record (kind
``drafted_issue``) and delegates acceptance to the same
``run_confirm_pending_action_workflow`` mirror.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import structlog

from services.domain.models import Intent
from services.intent_service.reminder_copy import (
    copy_noun,
    delete_confirm_question,
    delete_summary_phrase,
    markdown_literal,
    said_noun,
)

logger = structlog.get_logger(__name__)

# Registered in workflow_entries.register_default_workflows with
# action_triggered=False: the classifier can never emit it; only the
# offer-acceptance seam dispatches it.
CONFIRM_PENDING_ACTION_WORKFLOW = "confirm_pending_action"

# #1664: the destructive-confirmation records this module builds now carry a
# kind of their own (they were the one kindless #846 producer), so confirm-ness
# can be derived from the offer KIND instead of the carrier workflow_type —
# repo clarification rides the same carrier with a non-yes/no open question,
# and deriving from the carrier mislabeled it "(yes/no confirm)".
DESTRUCTIVE_CONFIRM_KIND = "destructive_action_confirmation"

# ---------------------------------------------------------------------------
# #1664 — is_confirm derives from the offer KIND, in ONE place.
#
# The #1650 confirm-kind table (soft_invocation's CONFIRM-tier comment +
# intent_service's offer-seam enumeration): the offer kinds whose OPEN
# QUESTION is a yes/no — an accept FIRES a held action, so they ride the
# strict detect_confirm_response detector. Exactly this set:
#
#   - destructive close/reopen confirms ..... DESTRUCTIVE_CONFIRM_KIND (here)
#   - reminder-clear delete confirms ........ reminder_clear.CLEAR_DELETE_CONFIRMATION_KIND
#   - consent checks ........................ consent_gate.CONSENT_CHECK_KIND
#   - unmapped-status-value close confirm ... intent_service._offer_status_close_clarification
#         (a destructive close confirm by another name — its copy is literally
#         "...? (yes/no)" and "yes" dispatches close_issue)
#   - drafted-issue FILE confirm ............ drafted_issue.DRAFTED_ISSUE_KIND,
#         but ONLY in the ready-to-file state (title AND body present) — the
#         mid-compose states' open question is "what's it about?"/"what should
#         the body say?", which is NOT a yes/no
#   - closed-default repo bind .............. repo_clarification.REPO_QUESTION_KIND,
#         but ONLY with a default on offer (payload["default_repo"]) — a crisp
#         "yes" then binds the default and FIRES the held operation; the OPEN
#         repo question ("Which repository...?") is NOT a yes/no (issue 1664's
#         literal defect)
#
# The kind strings are literals here (their home modules import THIS module,
# so importing theirs back would be circular); the #1664 tests pin each
# literal against its source constant so drift fails loudly.
_CONFIRM_KINDS = frozenset(
    {
        DESTRUCTIVE_CONFIRM_KIND,
        "reminder_clear_delete_confirmation",  # reminder_clear.CLEAR_DELETE_CONFIRMATION_KIND
        "consent_check",  # consent_gate.CONSENT_CHECK_KIND
        "unmapped_field_value_clarification",  # intent_service._offer_status_close_clarification
        # #1855 layer 2: unarmed_offer.FLOOR_BOUND_OFFER_KIND. The floor's own
        # sentence IS a yes/no ("Want me to add project X?") and a crisp accept
        # FIRES the bound command, so it belongs to this table on both counts.
        "floor_bound_offer",
        # Issue 2792 (Arch's ruling on the issue, 2026-12-23): the two batch to-do
        # confirms are yes/no questions whose plain accept carries out the bound
        # action, so they belong here on the table's own rule. The table feeds the
        # session snapshot's "(yes/no confirm)" marker. While a question is open that
        # snapshot reaches only the shadow observer: the live consult stands down on
        # an armed snapshot (inversion_live, reason "armed_snapshot"), so no call
        # that answers a turn is shown it.
        "todo_batch_complete",  # todo_handlers' batch complete record; reminder_clear.CLEAR_COMPLETE_CONFIRMATION_KIND
        "todo_batch_delete",  # todo_handlers' batch delete record
    }
)

_DRAFTED_ISSUE_KIND = "drafted_issue"  # drafted_issue.DRAFTED_ISSUE_KIND
_REPO_QUESTION_KIND = "issue_repo_question"  # repo_clarification.REPO_QUESTION_KIND


def offer_is_confirm(offer: Optional[Dict[str, Any]]) -> bool:
    """#1664 — is the pending offer's open question a yes/no confirm?

    Derived from the offer KIND per the #1650 confirm-kind table (enumerated
    above), never from the carrier workflow_type: repo clarification rides
    CONFIRM_PENDING_ACTION_WORKFLOW with an open "Which repository...?" ask,
    so carrier-derived confirm-ness lied to the router about what kind of
    answer is expected. The two state-dependent rows (drafted-issue file
    confirm, closed-default repo bind) read the payload fields that define
    the state; everything else is a set membership.

    One deliberate fallback: a carrier record with NO kind at all reads as a
    confirm — the only kindless #846 producer was ever this module's own
    destructive-confirmation builder (which now stamps its kind), so a stale
    in-flight record still renders honestly instead of losing its confirm
    marker.
    """
    if not offer:
        return False
    pending = offer.get("pending_action") or {}
    kind = pending.get("kind")
    if kind in _CONFIRM_KINDS:
        return True
    if kind == _DRAFTED_ISSUE_KIND:
        # File confirm only when the draft is fully shaped: with title AND
        # body present the open ask is 'say "file it as is"' — a yes/no.
        # Mid-compose (either slot empty) the open ask is the compose
        # question, and a crisp "yes" is re-asked, not fired blind.
        draft = pending.get("draft") or {}
        return bool((draft.get("title") or "").strip() and (draft.get("body") or "").strip())
    if kind == _REPO_QUESTION_KIND:
        # Closed-default bind only: with a default on offer, a crisp "yes"
        # binds it and fires the held operation (#1650). The open form's
        # "yes" merely re-asks — not a confirm.
        return bool(pending.get("default_repo"))
    return kind is None and offer.get("workflow_type") == CONFIRM_PENDING_ACTION_WORKFLOW


# Context marker the confirm entry point sets before re-dispatching, so the
# close/reopen handlers' own in-message confirmation (#902's "yes, close
# #123" regex) recognizes the rail confirmation and executes in ONE turn
# instead of asking a second time.
CONFIRMED_CONTEXT_KEY = "destructive_confirmed"
# #2205 (CXO 15:25): the repository a close/reopen confirm names (display only; the
# handler resolves its target from ``repository`` or the user's designated default).
CONFIRM_REPOSITORY_CONTEXT_KEY = "confirm_repository"

# Rail-key families whose handlers were READ (verify-first, 2026-08-10) to
# take every mutating call ONLY after a successful issue-number parse: with
# no number in the message, both handlers run fuzzy-match / clarification
# paths that never write. For those messages the gate passes through — there
# is no blast radius to confirm, and the handler's clarification copy is the
# better turn. ⚠️ Invariant: if either handler ever writes on its no-number
# path, this pass-through must be removed in the same commit.
_CLOSE_FAMILY = frozenset({"close_issue", "close_issue_query"})
_REOPEN_FAMILY = frozenset({"reopen_issue", "reopen_issue_query"})

# #1666: the delete-todo rail family — the canonical action plus the
# ActionMapper raw-emission aliases (remove_todo / cancel_todo → delete_todo)
# that the classifier can emit and workflow_entries registers on the same
# WorkflowEntry. This family's confirm is built by the ASYNC builder below
# (build_todo_delete_confirmation), never by build_confirmation_offer: the
# target is POSITIONAL ("todo 3" is a list index, not an id), so the only
# honest "confirm WHAT, not just WHICH" ask requires the same owner-scoped
# list read the handler itself performs — done once here, one turn earlier,
# with the resolved row BOUND into the intent so the confirmed yes deletes
# exactly what was named in the ask.
_DELETE_TODO_FAMILY = frozenset(
    {
        "delete_todo",
        "remove_todo",
        "cancel_todo",
        # 1527 (v70 live): reminder-noun raw emissions, rail-registered as
        # delete_todo_entry aliases — same family, same title-bound confirm.
        "delete_reminder",
        "remove_reminder",
        "cancel_reminder",
        # #2294: the classifier's raw emission for a bare "delete the first one".
        "delete_item",
        # Arch 11-06 15:59: its plural, "delete X and Y".
        "delete_items",
    }
)

# The legacy classifier's generic-noun inventions (#2294, Arch 15:59): no todo is
# presumed without a recorded numbered list.
_GENERIC_ITEM_NOUNS = frozenset({"delete_item", "delete_items"})

# Context key for the gate-time resolution (see build_todo_delete_confirmation):
# {"todo_id": str, "text": str, "number": str}. handle_delete_todo honors it
# ONLY together with CONFIRMED_CONTEXT_KEY — an unconfirmed intent never
# carries a usable binding.
RESOLVED_TODO_CONTEXT_KEY = "delete_todo_resolved"
# Issue 2735 (Arch 01MAAABJQNM13D4DKSHC3T3HN7): on a GROUPED delete confirm ("Delete one
# of your 3 …?"), the ids of the group's copies in list order, beside ``copies``. A
# record armed before this key existed has none and binds nothing by ordinal.
GROUP_COPY_IDS_KEY = "copy_ids"
# Issue 2821: the date words a ONE-row delete question said (another line shares the
# title), carried on the resolved record so the result line can say which one went. For
# the undated line of such a title it holds todo_handlers.NO_DUE_DATE_TAG.
ONE_ROW_DUE_KEY = "one_row_due"


def is_delete_todo_action(action: Optional[str]) -> bool:
    """True when ``action`` is a delete-todo rail key (#1666 family)."""
    return action in _DELETE_TODO_FAMILY


# Bare full-message exits that cancel a pending confirmation honestly —
# the #888 registry set ∪ the #1529 additions, applied at the offer seam.
# (detect_offer_response's DECLINE_PATTERNS already catch "no"/"nope"/
# "not now"/"never mind"; this covers the exit-verb shapes it misses.)


def _bare_exit_commands() -> frozenset:
    from services.process.escape import BARE_EXIT_COMMANDS
    from services.process.registry import ESCAPE_COMMANDS

    return ESCAPE_COMMANDS | BARE_EXIT_COMMANDS | frozenset({"abort", "don't", "dont"})


def detect_bare_exit(message: str) -> bool:
    """True when the whole message is a bare exit command ("cancel", "stop",
    "forget it") — the #1529 exit tier for a pending confirmation. Exact
    match on the stripped, lowercased full message (Arch guidance on #888)."""
    if not message:
        return False
    return message.strip().lower().rstrip(".!?") in _bare_exit_commands()


@dataclass(frozen=True)
class ConfirmationOffer:
    """What the gate hands back: the question to ask this turn, and the
    pending-offer record (shape documented in the module docstring) to store
    in the #846 session-scoped store."""

    question: str
    offer: Dict[str, Any]


def _issue_number_from(intent: Intent) -> Optional[int]:
    """The close/reopen number, by the same rule their handlers now use (issue
    2460, ``typed_issue_number`` with no free-text field): ``#N`` or a bare number,
    only when exactly one distinct number appears in the original message. Its only
    callers are the close/reopen confirm builders (writes)."""
    from services.intent_service.issue_write_gate import typed_issue_number

    message = ""
    if intent.context:
        message = intent.context.get("original_message", "") or ""
    if not message:
        message = intent.original_message or ""
    return typed_issue_number(message, has_free_text_field=False)


def _issue_title_from(intent: Intent) -> Optional[str]:
    """Cheap-read-only title lookup (#1190 spec: fetch the title only if a
    read is ALREADY available on the path — never issue a new call here).
    Present when an upstream turn (e.g. the #902 fuzzy-match flow) stashed it."""
    if not intent.context:
        return None
    return intent.context.get("issue_title") or intent.context.get("matched_issue_title")


def build_confirmation_offer(intent: Intent, words: Any = None) -> Optional[ConfirmationOffer]:
    """Build the confirmation question + pending-action record for a
    DESTRUCTIVE rail intent, or ``None`` to pass through to the handler.

    ``words`` (#2304): the op's own ``write_confirm_words.ConfirmWords`` from its
    rail entry. Every confirm other than close/reopen arms with them; the rail
    reads them through ``resolve_write_ask`` and says CXO's "not sure" statement
    (nothing armed) when the args name nothing, so this builder is never asked
    to word an op it can't name. Asked anyway, it refuses (raises) rather than
    arm a question that shows an op name or pass an unconfirmed write through.

    ``None`` is returned ONLY for the two verified read-only-clarification
    shapes (close/reopen with no parseable issue number — see the
    ``_CLOSE_FAMILY`` invariant note). Unknown destructive actions ALWAYS
    defer (safe default: an unconfirmed destructive write must never fire).
    """
    action = intent.action
    issue_number = _issue_number_from(intent)
    decline: Optional[str] = None  # #2308: an op's own decline line, when its words carry one

    if action in _CLOSE_FAMILY or action in _REOPEN_FAMILY:
        if issue_number is None:
            # Verified read-only clarification path — nothing destructive can
            # fire without a number; let the handler ask "which issue?".
            return None
        verb = "close" if action in _CLOSE_FAMILY else "reopen"
        title = _issue_title_from(intent)
        summary = f"{verb} issue #{issue_number}"
        if title:
            summary += f" '{title}'"
        # #2205 (CXO 15:25): a confirm whose repository is known names it.
        repository = (intent.context or {}).get(CONFIRM_REPOSITORY_CONTEXT_KEY)
        if repository:
            summary += f" in {repository}"
        # Issue 2894: the question is a reply, so the stored summary is escaped here,
        # where it is written, as the decline below escapes it.
        question = f"{markdown_literal(summary[0].upper() + summary[1:])}? (yes/no)"
    elif words is not None:
        # #2304: the entry's own words (CXO's per-op line, the thing named).
        summary = words.summary
        question = words.question
        decline = words.decline
    else:
        raise ValueError(
            f"#2304: no confirm words for {action!r}; the rail resolves the entry's "
            "write_ask (or says the 'not sure' statement) before building a confirm"
        )

    return ConfirmationOffer(
        question=question,
        offer={
            "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
            # #1665: the rendered ask rides the record — same string the
            # caller returns as the turn's message (built once, above).
            "question": question,
            "pending_action": {
                "kind": DESTRUCTIVE_CONFIRM_KIND,
                "action": action,
                "intent": intent,
                "summary": summary,
            },
            "decline_message": decline
            or f"Okay — I won't {markdown_literal(summary)}. Nothing has been changed.",
        },
    )


# ---------------------------------------------------------------------------
# #1666 — the delete-todo confirm builder (async: positional target needs the
# owner-scoped list read to say WHAT would be deleted).
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TodoDeleteGate:
    """Outcome of :func:`build_todo_delete_confirmation` — exactly one leg set.

    - ``offer``: arm this confirmation (the resolvable destructive shape).
    - ``passthrough``: dispatch to the rail entry point unconfirmed — used
      ONLY for the verified read-only / non-owning shapes (see builder body).
    - ``error_message``: the todo lookup itself failed — return this honest
      no-op turn directly. Never pass a possibly-deleting turn through
      unverified, and never arm a number-only confirm (#1666 AC: the user
      confirms WHAT, not just WHICH).
    - ``clarification``: a named target resolved to zero or several todos
      (#1527 named-target leg) — return this honest ask/didn't-find turn
      directly. Nothing armed, nothing deleted; it names todos/reminders,
      never projects (the 1527 misroute's exact wound).
    - ``line_pick``: a named target matched SEVERAL lines of the numbered list
      the person just saw (#2219 Gap A follow-up; CXO 11-06 18:32, Arch 18:45):
      the matching lines and the number each was shown with (``None`` when no
      list was shown: the matches as lines numbered 1..k, CXO 11-06 19:22). The caller arms
      the #1987 pick over them through ``delete_todo_pick.arm_named_line_pick``
      (arming stays in the pick module); ``clarification`` then carries the
      statement said only if nothing can pop an answer.
    """

    offer: Optional[ConfirmationOffer] = None
    passthrough: bool = False
    error_message: Optional[str] = None
    clarification: Optional[str] = None
    line_pick: Optional[Tuple[List[List[Any]], Optional[List[int]]]] = None


def named_line_no_match(named: str) -> str:
    """CXO 11-06 18:32: a name that matches no line of the list just shown."""
    return (
        f'I couldn\'t find a to-do called "{markdown_literal(named)}", so nothing was changed. '
        'Say "show my to-dos" to see them.'
    )


def named_line_pick_unarmable(count: int, verb: str) -> str:
    """Said only when a several-line pick cannot be armed (no session or store):
    a statement, never a question with nothing armed (#1730)."""
    return (
        f'{count} to-dos on your list match that. Say "show my to-dos" to see them '
        f"numbered, then '{verb} to-do' with the number. Nothing has been changed."
    )


# --- #1527 named-target delete: deriving the target WITHOUT new patterns ----
#
# PM live 2026-08-29 (v64): "delete my hydrate reminder" — the phrase Piper
# itself taught — ROUTES correctly post-1527 but then died on this gate's
# no-number passthrough: handle_delete_todo's only no-number answer was
# "Which todo? Try: 'delete todo [number]'". The named target must resolve
# the way complete_todo's already does.
#
# The extraction-pattern ratchet (TestExtractionPatternRatchet, PM-ratified
# the same day) forbids growing the regex micro-parsers, so the target is
# NOT parsed out of the message — it is derived by set subtraction: drop the
# delete-command vocabulary and stopwords, keep the rest, and match THAT
# against the DB list with the shared todo_handlers matcher. String
# filtering against known word sets, zero new interpretation patterns.
_DELETE_COMMAND_NOISE = frozenset(
    {
        # the delete-family verbs this gate's rail actions cover
        "delete",
        "remove",
        "cancel",
        "erase",
        "drop",
        "trash",
        "scrap",
        # "get rid of" (phrasal, #1527's third verb)
        "get",
        "rid",
        # domain nouns — the user names the KIND, the todo text never does
        # ("todo"/"task" are already _STOPWORDS; plurals and "reminder" not)
        "reminder",
        "reminders",
        "todos",
        "tasks",
        # connective/lead-in noise around a named target
        "about",
        "called",
        "titled",
        "named",
        "please",
        # #1696: the bare universal quantifier never NAMES a todo — without
        # this, "delete all my reminders" resolved 'all' as a named target
        # and answered with the matching-"all" miss instead of reaching the
        # explicit bulk seam at the rail entry point.
        "all",
    }
)


# #1943, the "first N" delete shape (Web's served FAIL on alpha 4bd1a236e9,
# 2026-10-11: `delete the first two reminders` armed ONE confirm naming the row
# whose text contained "two"). A target that only POSITIONS ("first two",
# "last", "1-3", "the second one") is not a NAME: resolved by the shared
# matcher it fuzzy-binds to whatever row shares a word. A word-SET check (the
# _named_delete_target idiom; no new message-parsing regex —
# TestExtractionPatternRatchet untouched), reusing todo_handlers._is_positional
# for the digit and range tokens. A positional-only target is nothing-named to
# this leg, so the turn falls through to the rail entry point: with router
# args the targets hook resolves the positions against the numbered list the
# user was shown (or asks honestly); without them the handler's which-todo ask
# lists the candidates numbered (#1987).
_POSITIONAL_WORDS = frozenset(
    {
        "first",
        "second",
        "third",
        "fourth",
        "fifth",
        "sixth",
        "seventh",
        "eighth",
        "ninth",
        "tenth",
        "last",
        "next",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
        "both",
    }
)


def _is_positional_only(named_target: str) -> bool:
    """True when every word of a candidate name is a position/count word or a
    digit/range token — i.e. the user pointed at list positions, named nothing."""
    from services.intent_service.todo_handlers import _is_positional

    words = re.findall(r"\w+", named_target or "")
    return bool(words) and all(w.lower() in _POSITIONAL_WORDS or _is_positional(w) for w in words)


# #2169 (Arch 10-24 18:28): containers the to-do delete family doesn't own, named after a
# preposition outside any quoted title ("remove "x" from my list "y"", "delete the task
# in my project"). A word-SET scan in the _named_delete_target idiom, no extraction regex.
_FOREIGN_CONTAINER_WORDS = {
    "list": "list",
    "lists": "list",
    "project": "project",
    "projects": "project",
}
_CONTAINER_PREPOSITIONS = frozenset({"from", "in", "on", "off", "out"})
_CONTAINER_LOOKAHEAD = 4

# CXO 10-24: the named-leg miss. No quote of the stripped message (it isn't their words).
NAMED_DELETE_NOT_FOUND = (
    "I couldn't find a to-do that matches that. Nothing was deleted. Ask me to show your "
    'to-dos and I\'ll number them, then say "delete to-do N".'
)

# CXO 10-24 (18:32, then the to-do tail): each names where the thing can be done today; the list
# line adds the to-do reading (a bare "my list" may mean the to-do list).
FOREIGN_CONTAINER_DECLINE = {
    "list": (
        "I can't remove items from a list from chat yet. Open the list on your Lists page "
        'and use Remove next to it. If you meant a to-do, say "delete to-do N".'
    ),
    "project": (
        "I can't remove things inside a project from chat yet. Open the project on your "
        "Projects page."
    ),
}


def _names_a_foreign_container(message: str) -> Optional[str]:
    """ "list" or "project" when the ask points into one, else None. Quoted spans are a
    title, never the container, so they are blanked first. Plain string scanning, no
    regex: the #1943 binder ratchet counts every regex that reads the message."""
    words = _unquoted_words(message or "")
    for i, word in enumerate(words):
        if word in _CONTAINER_PREPOSITIONS:
            for j in range(i + 1, min(i + 1 + _CONTAINER_LOOKAHEAD, len(words))):
                kind = _FOREIGN_CONTAINER_WORDS.get(words[j])
                if kind is None:
                    continue
                if kind == "list" and _is_todo_family_list(words, j):
                    return None  # "my todo list" is the to-do family's own list
                return kind
    return None


# Arch 10-24 (the final #2169 rule): a list qualified by the to-do family's own nouns is that family's own
# list ("from my todo list", "my to-do list", "my reminders list"), never a foreign one.
_TODO_FAMILY_NOUNS = frozenset({"todo", "todos", "task", "tasks", "reminder", "reminders"})


def _without_own_list_phrase(message: str) -> str:
    """``message`` minus a "from my todo list"-style phrase (the preposition through
    "list"), so the to-do family's own list is never part of the named target. Plain
    word scanning (the #1943 binder ratchet); the rest keeps its words in order."""
    words = "".join(ch if ch.isalnum() else " " for ch in (message or "")).split()
    lowered = [w.lower() for w in words]
    for i, word in enumerate(lowered):
        if word not in _CONTAINER_PREPOSITIONS:
            continue
        for j in range(i + 1, min(i + 1 + _CONTAINER_LOOKAHEAD, len(lowered))):
            if lowered[j] in ("list", "lists") and _is_todo_family_list(lowered, j):
                return " ".join(words[:i] + words[j + 1 :])
    return message


def _is_todo_family_list(words: list, list_at: int) -> bool:
    before = words[max(0, list_at - 2) : list_at]
    if before and before[-1] in _TODO_FAMILY_NOUNS:
        return True
    return before[-2:] == ["to", "do"]


_QUOTE_OPEN_CLOSE = {'"': '"', "\u201c": "\u201d", "'": "'", "\u2018": "\u2019"}


def _unquoted_words(message: str) -> list:
    """The lowercase words of ``message`` outside quoted spans. An apostrophe inside a
    word ("don't") is not a quote."""
    out = []
    closer = None
    for i, ch in enumerate(message):
        if closer is not None:
            if ch == closer:
                closer = None
            out.append(" ")
            continue
        is_apostrophe = (
            ch in "'\u2019"
            and 0 < i < len(message) - 1
            and message[i - 1].isalnum()
            and message[i + 1].isalnum()
        )
        if ch in _QUOTE_OPEN_CLOSE and not is_apostrophe:
            closer = _QUOTE_OPEN_CLOSE[ch]
            out.append(" ")
            continue
        out.append(ch.lower() if ch.isalnum() else " ")
    return "".join(out).split()


def _named_delete_target(message: str) -> str:
    """The message minus delete-command vocabulary and stopwords, in order.

    "delete my hydrate reminder" → "hydrate"; "delete the reminder to
    hydrate" → "hydrate"; "delete my reminders" → "" (nothing named — the
    caller passes through; at the rail entry point the #1696 explicit bulk
    seam claims the plural/bulk shape, and only a singular unnamed ask
    falls to the handler's which-todo ask).
    """
    from services.intent_service.todo_handlers import _STOPWORDS

    kept = [
        word
        for word in re.findall(r"\w+", message)
        if word.lower() not in _STOPWORDS and word.lower() not in _DELETE_COMMAND_NOISE
    ]
    return " ".join(kept)


def _named_delete_words_as_typed(message: str) -> str:
    """The stretch of the person's own message from the first to the last word the
    matcher keeps, exactly as typed (issue 2520).

    :func:`_named_delete_target` drops stopwords to build a SEARCH key: "delete the todo
    handle the vendor call" gives "handle vendor call". Quoting that key back in a
    not-found line put words in the person's mouth they did not type (served on beta
    19c3184628: `I couldn't find a todo called "handle vendor call"`). This returns
    "handle the vendor call": the same words, with what the person wrote between them.
    A title in double quotes is returned as quoted. No word list of its own; it reuses
    the key's. "" when the key is empty. It only words a refusal: nothing is looked up
    or changed with it."""
    from services.intent_service.todo_handlers import _STOPWORDS

    # Word spans by a plain scan (letters, digits, underscore), the same words the key's
    # ``\w+`` finds. No pattern here: this file's binder count is a ratchet.
    spans: List[Tuple[int, int]] = []
    start = -1
    for i, ch in enumerate(message + " "):
        if ch.isalnum() or ch == "_":
            if start < 0:
                start = i
        elif start >= 0:
            spans.append((start, i))
            start = -1
    kept = [
        (a, b)
        for a, b in spans
        if message[a:b].lower() not in _STOPWORDS
        and message[a:b].lower() not in _DELETE_COMMAND_NOISE
    ]
    if not kept:
        return ""
    # A title the person put in double quotes is theirs exactly: say that, whole.
    for opener, closer in (('"', '"'), ("\u201c", "\u201d")):
        start = message.find(opener)
        end = message.find(closer, start + 1) if start != -1 else -1
        if end != -1 and message[start + 1 : end].strip():
            return " ".join(message[start + 1 : end].split())
    return " ".join(message[kept[0][0] : kept[-1][1]].split())


# #1987: the words that POINT at something already in the conversation. A
# word-SET check (the _named_delete_target idiom), not a message-parsing
# regex — TestExtractionPatternRatchet is untouched. Deliberately excludes the
# indefinite shapes ("delete a reminder", "delete one"): those name no
# referent, and CXO's 10-12 bar on that ask (list the candidates numbered)
# is the other half of #1987, not this leg.
_REFERENT_WORDS = frozenset({"that", "this", "it"})


def _points_at_recent(message: str) -> bool:
    words = {w.lower() for w in re.findall(r"\w+", message)}
    return bool(words & _REFERENT_WORDS)


def _recent_created_referent(
    message: str, todo_handlers: Any, session_id: Optional[str], todo_user_id: Any
) -> Any:
    """The row this session just created, when the message points at it and
    nothing has been shown since that could be the pointer's real target.
    None → the caller keeps the honest which-todo passthrough."""
    if not session_id or not _points_at_recent(message):
        return None
    recall = getattr(todo_handlers, "_recall_created_todo", None)
    if recall is None:
        return None
    recent = recall(session_id, todo_user_id)
    if recent is None:
        return None
    # A numbered list rendered AFTER the creation makes "that" ambiguous (it
    # may mean a row on screen) — don't guess; the which-todo ask is honest.
    recall_numbered = getattr(todo_handlers, "_recall_numbered_list", None)
    numbered = recall_numbered(session_id, todo_user_id) if recall_numbered else None
    shown_at = getattr(numbered, "shown_at", None)
    created_at = getattr(recent, "created_at", None)
    if shown_at is not None and created_at is not None and shown_at > created_at:
        return None
    return recent


def _armed_todo_delete(
    intent: Intent,
    todo: Any,
    position: int,
    question: str,
    summary: str,
    noun: str = "reminder",
    decline: Optional[str] = None,
) -> TodoDeleteGate:
    """Bind the resolved row into the intent (list-shift protection: the
    confirmed yes deletes exactly this row by id, never a positional
    re-resolve) and arm the #1190 confirm. Copy-on-write on the context.
    Issue 2046: the confirm's noun rides the binding so the result line
    after the yes says the same noun."""
    intent.context = dict(intent.context or {})
    intent.context[RESOLVED_TODO_CONTEXT_KEY] = {
        "todo_id": todo.id,
        "text": todo.text,
        "number": str(position),
        "noun": noun,
    }
    return TodoDeleteGate(
        offer=ConfirmationOffer(
            question=question,
            offer={
                "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
                # #1665: the rendered ask rides the record — the same string
                # the caller returns as the turn's message (built once).
                "question": question,
                "pending_action": {
                    "kind": DESTRUCTIVE_CONFIRM_KIND,
                    "action": intent.action,
                    "intent": intent,
                    "summary": summary,
                },
                # Issue 2761: a grouped confirm passes its own decline (the group and
                # its count); every other confirm keeps the summary's line.
                "decline_message": decline
                or f"Okay — I won't {markdown_literal(summary)}. Nothing has been changed.",
            },
        )
    )


def _shown_line_numbering(
    session_id: Optional[str], todo_user_id: Any, todos: List[Any]
) -> List[List[Any]]:
    """#2219 Gap A (CXO 11-06 07:35: a grouped line is ONE number): the open copies on
    each line of the last numbered todo list shown, by the number the person saw. A
    line whose copies are all gone stays as an empty slot so later numbers never shift.
    ``[]`` when no grouped list was recorded (only "show my todos" records groups)."""
    from services.intent_service.delete_todo_pick import last_numbered_list

    shown = last_numbered_list(session_id, todo_user_id)
    groups = getattr(shown, "groups", None) or []
    if not groups:
        return []
    by_id = {str(t.id): t for t in todos or []}
    return [[by_id[str(i)] for i in group if str(i) in by_id] for group in groups]


def _shown_ids_as_lines(
    session_id: Optional[str], todo_user_id: Any, todos: List[Any]
) -> List[List[Any]]:
    """Issue 2675 (Arch 2026-12-14): the last numbered list shown when it was recorded
    WITHOUT groups (every numbered reply but "show my todos"), as one line per shown
    id. A line whose to-do is no longer open stays as an empty slot, so a number never
    comes to mean a different row. ``[]`` when no list was recorded. Used for a
    numbered delete only: before it, "delete todo 1" after such a list read the number
    against a fresh open list."""
    from services.intent_service.delete_todo_pick import last_numbered_list

    shown = last_numbered_list(session_id, todo_user_id)
    ids = getattr(shown, "ids", None) or []
    if not ids:
        return []
    by_id = {str(t.id): t for t in todos or []}
    return [[by_id[str(i)]] if str(i) in by_id else [] for i in ids]


def _one_row_decline(title: str, noun: str, words: str) -> Optional[str]:
    """Issue 2821 (CXO): the decline that names its line, when the one-row question did
    (``words``: its date words or "no due date"). None otherwise: the usual decline."""
    if not words:
        return None
    from services.intent_service.todo_handlers import one_row_delete_decline_line

    return one_row_delete_decline_line(title, noun, words)


def _armed_line_delete(
    intent: Intent, line: List[Any], number: int, message: str, todos: Any = None
) -> TodoDeleteGate:
    """One copy of a shown line, the same confirm the pick and the router path arm:
    a grouped line says its count (CXO 11-06 08:30) and deletes exactly one copy."""
    from services.intent_service.todo_handlers import (
        grouped_delete_confirm_question,
        grouped_delete_decline_line,
    )

    row = line[0]
    noun = copy_noun(message)
    copies = len(line)
    # Issue 2794 (CXO): the date, when another open row has this title on another line.
    from services.intent_service.todo_handlers import shared_title_due

    line_due = shared_title_due(row, todos, [t.id for t in line]) if copies > 1 else ""
    from services.intent_service.todo_handlers import shared_title_one_row_due

    one_row_due = shared_title_one_row_due(row, todos) if copies == 1 else ""
    # Issue 2821 (CXO): the undated line of a title a dated line shares says so.
    from services.intent_service.todo_handlers import shared_title_one_row_undated_tag

    one_row_tag = (
        shared_title_one_row_undated_tag(row, todos) if copies == 1 and not one_row_due else ""
    )
    question = (
        grouped_delete_confirm_question(row.text, copies, noun, line_due)
        if copies > 1
        else delete_confirm_question(row.text, noun, due=one_row_due, tag=one_row_tag)
    )
    gate = _armed_todo_delete(
        intent,
        row,
        number,
        question=question,
        summary=delete_summary_phrase(row.text, noun),
        noun=noun,
        decline=grouped_delete_decline_line(row.text, copies, noun, line_due)
        if copies > 1
        else _one_row_decline(row.text, noun, one_row_due or one_row_tag),
    )
    if copies > 1:
        intent.context[RESOLVED_TODO_CONTEXT_KEY]["copies"] = copies
        if line_due:
            intent.context[RESOLVED_TODO_CONTEXT_KEY]["line_due"] = line_due
        # Issue 2735: the group's copies by id, in list order, so an ordinal answer
        # ("the second one") binds a copy by id (grouped_confirm_ordinal).
        intent.context[RESOLVED_TODO_CONTEXT_KEY][GROUP_COPY_IDS_KEY] = [str(t.id) for t in line]
    elif one_row_due or one_row_tag:
        # Issue 2821: the one-row question said its date (or "no due date"); the result
        # says it too.
        intent.context[RESOLVED_TODO_CONTEXT_KEY][ONE_ROW_DUE_KEY] = one_row_due or one_row_tag
    return gate


def _router_targets(intent: Intent) -> List[str]:
    """The targets the router named for this turn (none on a classifier-path turn)."""
    from services.intent_service.todo_handlers import _router_target_tokens

    args = (intent.context or {}).get("inversion_args")
    return list(_router_target_tokens(args.get("targets"))) if isinstance(args, dict) else []


def _router_named_several(intent: Intent) -> bool:
    """Did the router name more than one row for this turn: several targets, or one
    target that is a set by itself (``all``, a range such as ``1-12``; issue 2752)?
    Read from the args the router sent (``inversion_args.targets``), never from the
    message's words."""
    from services.intent_service.todo_handlers import router_target_names_a_set

    targets = _router_targets(intent)
    return len(targets) > 1 or any(router_target_names_a_set(t) for t in targets)


def _names_several_bare_numbers(message: str) -> bool:
    """Issue 2748 (Arch's narrow test): two or more bare numbers joined by "and" or a
    comma ("1 and 99", "2, 5", "#1, #2 and #3"). Plain word tests, no pattern. Ordinal
    words and titles are not read: this only keeps a one-number gate from arming on a
    message that carries two. Numbers inside a quoted title are part of the title."""
    text = (message or "").lower().replace("“", '"').replace("”", '"')
    if text.count('"') and text.count('"') % 2 == 0:
        text = " ".join(text.split('"')[::2])
    words = text.replace(",", " , ").split()
    joined = False  # a number, then only joiners, since the last other word
    seen_number = False
    for word in words:
        token = word.strip(".!?;:").lstrip("#")
        if token.isdigit():
            if seen_number and joined:
                return True
            seen_number, joined = True, False
        elif word in ("and", ",") and seen_number:
            joined = True
        else:
            seen_number = joined = False
    return False


async def build_todo_delete_confirmation(
    intent: Intent,
    todo_handlers: Any,
    todo_user_id: Any,
    session_id: Optional[str] = None,
) -> TodoDeleteGate:
    """Build the #1190 confirmation for a delete-todo rail intent (#1666).

    Passthrough legs — each verified read-only or non-deleting at the rail
    entry point (mirror of the _CLOSE_FAMILY invariant; if any of these paths
    ever deletes, its passthrough must be removed in the same commit):

    - **clear-family shape** (#1605 boundary, pinned both ways): an ambiguous
      clear/handle/reset utterance the classifier guessed as delete_todo
      belongs to ``reminder_clear.maybe_handle_clear_family``'s three-variant
      flow, which the rail entry point runs FIRST — this gate never steals
      those shapes, and reminder_clear's own delete confirms stay #1190-gated
      inside that flow. Conversely, explicit imperatives ("delete todo 3")
      are ``None`` to the shared ``is_clear_family_passthrough`` predicate
      (via ``detect_clear_family_ask``'s ``_EXPLICIT_VERB_RE``), so this gate
      owns them — the boundary holds in both directions. #1595 Phase 3
      (Arch ruling 2026-10-04) factored this check into
      ``reminder_clear.is_clear_family_passthrough`` — the SAME predicate
      the WRITE-tier consent branch (``intent_service._dispatch_action_rail``)
      now calls for ``complete_todo``, so a clear-family turn gets exactly
      ONE question (#1605's own) instead of a consent "shall I?" first on
      one tier and the real question on the other.
    - **no principal**: the entry point returns the auth-required decline.
    - **no parseable todo number AND no named target**: passthrough. At the
      rail entry point the #1696 explicit bulk seam
      (``reminder_clear.maybe_handle_explicit_bulk_delete``, after the
      clear-family seam) claims the PLURAL/bulk shape ("delete my
      reminders") and arms the clear-family flow's #1190-gated batch
      confirm; a singular unnamed ask falls to handle_delete_todo's
      "Which todo should I remove?" clarification (its only no-number
      path). Both are read-only on this turn.
    - **number out of range / non-numeric**: handle_delete_todo returns the
      "couldn't find todo #N" / "doesn't look like a number" copy.
    - **a number with no list shown** (issue 2873): passthrough, nothing armed. A
      number binds only a line the person was shown; the handler lists every open
      to-do numbered and asks which.

    Named-target leg (#1527's remaining scope, PM live 2026-08-29): a
    no-number delete that DOES name a target ("delete my hydrate reminder")
    resolves it against the owner's list with complete_todo's shared matcher
    (exact → fuzzy, same threshold). One match → the title-bound confirm
    arms ('Delete the reminder "hydrate"? (yes/no)', issue 2046; DESTRUCTIVE kind, resolved row
    bound). Several → the clarification leg asks which, listing candidates
    by real list position. Zero → the clarification leg answers honestly in
    todo/reminder vocabulary — never a project lookup.
    """
    # Lazy import: reminder_clear imports THIS module (kind constants), so a
    # module-level import back would be circular.
    from services.intent_service.reminder_clear import is_clear_family_passthrough

    message = ""
    if intent.context:
        message = intent.context.get("original_message", "") or ""
    if not message:
        message = intent.original_message or ""

    if is_clear_family_passthrough(message):
        return TodoDeleteGate(passthrough=True)

    if todo_user_id is None:
        return TodoDeleteGate(passthrough=True)

    container = _names_a_foreign_container(message)
    if container is not None:
        # #2169 (Arch 10-24 18:28): an ask that names a list or project the to-do family
        # doesn't own never resolves into it; it declines with nothing armed.
        return TodoDeleteGate(clarification=FOREIGN_CONTAINER_DECLINE[container])

    if intent.action in _GENERIC_ITEM_NOUNS:
        # Arch 11-06 08:06 (iii), restated 15:59: the invented generic nouns bind to
        # todos only when this session recorded a numbered todo or reminder list.
        # With none, the handler's honest ask answers, never a todo name lookup.
        from services.intent_service.delete_todo_pick import last_numbered_list

        if last_numbered_list(session_id, todo_user_id) is None:
            return TodoDeleteGate(passthrough=True)

    if _router_named_several(intent):
        # Issue 2748 (served on beta 2026-12-20: "delete 1 and 99" armed the confirm for
        # line 1 and dropped 99 without a word). This gate reads ONE number from the
        # message and binds one row, so arming here would confirm part of the ask.
        # Issue 2752 (served the same day): one target that is a set ("1-12") came here
        # too, and the gate's own reading of the message looked up "dos 1 through 12" as
        # a title. The rail entry point's targets hook (``handle_delete_todo_targets``)
        # resolves every target the router named: it says which one it could not find
        # and arms nothing, or asks over the set. It never deletes on this turn.
        return TodoDeleteGate(passthrough=True)

    if not _router_targets(intent) and _names_several_bare_numbers(message):
        # Issue 2748, second half (Arch 2026-12-20, mail 01MAB7WRS21A7V9QAW4WC57YSD): a
        # turn the router answered with "clarify" reaches here with no targets. Two
        # numbers are in the message and this gate would bind the first. It refuses to
        # arm and says so. It does not decide what the message means, and it does not
        # pass through: the handler's own number reader would bind the first again.
        from services.intent_service.reminder_copy import DELETE_SEVERAL_NUMBERS_NOT_ARMED

        logger.info("delete_gate_several_numbers_not_armed", session_id=session_id)
        return TodoDeleteGate(clarification=DELETE_SEVERAL_NUMBERS_NOT_ARMED)

    todo_number = todo_handlers._extract_todo_id(message)
    named_target = None
    referent = None
    if todo_number is None:
        named_target = _named_delete_target(_without_own_list_phrase(message))
        if named_target and _is_positional_only(named_target):
            # #1943: "first two" / "last" / "1-3" point at positions, they
            # name nothing — never fuzzy-bind them (see _POSITIONAL_WORDS).
            named_target = ""
        if not named_target:
            # #1987: nothing numbered, nothing named — but "delete that
            # reminder" / "delete it" the turn after "Reminder saved: …"
            # POINTS at the row this session just created. That row is
            # bound below by id into the same title-bound confirm the named
            # leg arms; without one (or with a newer numbered list on
            # screen) the handler's "Which todo should I remove?" ask is
            # still the honest turn.
            referent = _recent_created_referent(message, todo_handlers, session_id, todo_user_id)
            if referent is None:
                return TodoDeleteGate(passthrough=True)

    try:
        todos = await todo_handlers.todo_service.list_todos(
            user_id=todo_user_id, include_completed=False
        )
    except Exception as e:  # silent-ok: error-logged; returns an honest no-op turn, never an ungated delete or a number-only confirm
        logger.error(
            "todo_delete_confirm_lookup_failed",
            error=str(e),
            action=intent.action,
        )
        return TodoDeleteGate(
            error_message=(
                "I couldn't look up your to-dos just now, so I haven't "
                "deleted anything. Try again in a moment."
            )
        )

    shown_lines = _shown_line_numbering(session_id, todo_user_id, todos)

    if todo_number is not None:
        try:
            idx = int(todo_number) - 1
        except ValueError:
            return TodoDeleteGate(passthrough=True)
        # Issue 2675: a list recorded without groups numbers the ask too.
        numbered_lines = shown_lines or _shown_ids_as_lines(session_id, todo_user_id, todos)
        if numbered_lines:
            # #2219 Gap A (PA's served run on 34efff2af8): after a grouped list,
            # "delete todo 5" means line 5 as shown, never the 5th stored row.
            # Issue 2675: the pass-through below no longer reaches a delete. The
            # handler's numbered leg asks (the line is gone, or the number is past
            # the list), and nothing is removed without a confirmed binding.
            if idx < 0 or idx >= len(numbered_lines) or not numbered_lines[idx]:
                return TodoDeleteGate(passthrough=True)
            return _armed_line_delete(intent, numbered_lines[idx], idx + 1, message, todos)
        # Issue 2873 (Arch's ruling 2026-12-27, mail 01MAWF94T3NT93BSM0G0HD5HNZ; the
        # rule of issue 2854): a number binds only to a list the person was shown.
        # With none shown this leg used to arm the confirm for the Nth row in stored
        # order. Served on beta 10a5c8d640: "delete 9" on an account with 30 open
        # to-dos asked about a row the person had never seen at 9. It now arms
        # nothing. The handler answers on either road with every open to-do numbered
        # and the pick (``handle_delete_todo_targets``; the classifier's road reaches
        # it through ``_ask_before_numbered_delete``), and nothing is deleted.
        return TodoDeleteGate(passthrough=True)

    # --- just-created referent leg (#1987) ----------------------------------
    if referent is not None:
        row = next((t for t in todos if str(t.id) == str(referent.id)), None)
        if row is None:
            # Created this session, gone from the owner's list now (deleted
            # on the Todos page, completed, or a restart lost it): honest
            # didn't-find in todo/reminder vocabulary, nothing armed.
            return TodoDeleteGate(
                clarification=(
                    f'I can\'t find "{markdown_literal(referent.text)}" anymore — it may already have been '
                    "removed. Say 'show my to-dos' to see the list — nothing has been deleted."
                )
            )
        position = next(i + 1 for i, t in enumerate(todos) if t.id == row.id)
        # Issue 2046: one confirm form; the noun is the user's — said now,
        # or else the one they used when they created the row.
        noun = said_noun(message) or ("reminder" if referent.kind == "reminder" else "todo")
        return _armed_todo_delete(
            intent,
            row,
            position,
            question=delete_confirm_question(row.text, noun),
            summary=delete_summary_phrase(row.text, noun),
            noun=noun,
        )

    # --- named-target leg (#1527 remaining scope) ---------------------------
    # Lazy import (same circularity note as reminder_clear above).
    from services.intent_service.todo_handlers import (
        _meaningful_words,
        resolve_named_todo_target,
    )

    matches = resolve_named_todo_target(named_target, todos)
    # #2169 (Arch 10-24 18:53, accepting 76092fdaf1 in place of his exact-only rule): a
    # DESTRUCTIVE bind needs every word the person named in the title. The shared 0.3
    # overlap suits completion's best match (reversible); here it bound a list-item ask to
    # a different to-do. Several containing matches still get the which-one ask.
    named_words = _meaningful_words(named_target or "")
    matches = [t for t in matches if named_words <= _meaningful_words(t.text)]

    if not matches:
        if shown_lines:
            # #2219 Gap A follow-up (CXO 11-06 18:32): after the list, the miss names
            # what was asked for.
            # Issue 2520: the line quotes the person's own words, not the search key
            # (which has its stopwords removed).
            said = _named_delete_words_as_typed(_without_own_list_phrase(message))
            return TodoDeleteGate(clarification=named_line_no_match(said or named_target or ""))
        # CXO 10-24: never quote the stripped message back as their words.
        return TodoDeleteGate(clarification=NAMED_DELETE_NOT_FOUND)

    if len(matches) > 1 and shown_lines:
        # #2219 Gap A (PA's served run on 34efff2af8): matches are named by the line
        # the person saw. Copies of one grouped line ARE that line (the router path's
        # rule, 699891f8fe); several lines are the ARMED #1987 pick over those lines,
        # labelled by the numbers shown (CXO 11-06 18:32/18:47; Arch 18:45).
        line_of = {str(t.id): n for n, line in enumerate(shown_lines, 1) for t in line}
        hit = sorted({line_of[str(t.id)] for t in matches if str(t.id) in line_of})
        if len(hit) == 1 and all(str(t.id) in line_of for t in matches):
            return _armed_line_delete(intent, shown_lines[hit[0] - 1], hit[0], message, todos)
        if hit and all(str(t.id) in line_of for t in matches):
            return TodoDeleteGate(
                line_pick=([shown_lines[n - 1] for n in hit], hit),
                clarification=named_line_pick_unarmable(len(hit), "delete"),
            )

    if len(matches) > 1:
        # #2219 (CXO 11-06 19:22): no list shown. Identical copies are ONE line: the
        # one-copy grouped confirm. Different todos: the ARMED #1987 pick over the
        # matches as lines, numbered 1..k (armed at the call site, in the pick module).
        from services.intent_service.delete_todo_pick import match_lines

        lines = match_lines(matches, todos)
        if len(lines) == 1:
            position = next(i + 1 for i, t in enumerate(todos) if t.id == lines[0][0].id)
            return _armed_line_delete(intent, lines[0], position, message, todos)
        return TodoDeleteGate(
            line_pick=(lines, None),
            clarification=named_line_pick_unarmable(len(lines), "delete"),
        )

    todo = matches[0]
    position = next(i + 1 for i, t in enumerate(todos) if t.id == todo.id)
    # Same WHAT-binding as the positional leg: the confirmed yes deletes the
    # row named in the ask by id, immune to list shift. Issue 2046: the same
    # confirm the numbered leg says, in the user's noun.
    noun = copy_noun(message)
    return _armed_todo_delete(
        intent,
        todo,
        position,
        question=delete_confirm_question(todo.text, noun),
        summary=delete_summary_phrase(todo.text, noun),
        noun=noun,
    )


# ---------------------------------------------------------------------------
# #1926 / #1595 Phase 3 — the unlink_repo confirm builder (CXO's 2026-10-03
# ruling, Arch's 2026-10-03 ruling §2: manage_repos splits into list [READ] /
# link [WRITE] / unlink [DESTRUCTIVE] by effect class; this module builds the
# DESTRUCTIVE third's confirm). Second DESTRUCTIVE family on this gate after
# delete_todo (#1666) — same custom-builder shape (a positional/named target
# needs a resolved row; unlink_repo needs a resolved repo+project+link, for
# the SAME "confirm WHAT, not just WHICH" reason), different resolution: a
# name-keyed lookup (repo full_name + project name), not a positional index,
# so no list-shift binding is needed — re-resolving by name at execute time
# (canonical_handlers._handle_unlink_repo) is exactly what the LEGACY branch
# always did.
# ---------------------------------------------------------------------------

_UNLINK_REPO_FAMILY = frozenset({"unlink_repo"})


def is_unlink_repo_action(action: Optional[str]) -> bool:
    """True when ``action`` is the unlink-repo rail key (#1926 family — no
    alias today, unlike delete_todo's alias family: unlink_repo has exactly
    one registered name, same shape as link_repo/archive_project/
    restore_project)."""
    return action in _UNLINK_REPO_FAMILY


@dataclass(frozen=True)
class UnlinkRepoGate:
    """Outcome of :func:`build_unlink_repo_confirmation` — exactly one leg
    set.

    - ``offer``: arm this confirmation (repo + project + link all resolved).
    - ``passthrough_result``: resolution failed BEFORE arming — missing
      slots, project not found, repo not found, or the repo isn't linked to
      that project (CXO's #1926 constraint 2: "resolve before arming, never
      after the yes" — this dict is the SAME clarification/not-found copy
      the legacy ``_handle_repo_management`` UNLINK branch always returned,
      returned here directly with NOTHING armed).
    """

    offer: Optional[ConfirmationOffer] = None
    passthrough_result: Optional[Dict[str, Any]] = None


async def build_unlink_repo_confirmation(
    intent: Intent,
    canonical_handlers: Any,
    user_id: Optional[Any],
) -> UnlinkRepoGate:
    """Build the #1190 confirmation for an unlink_repo rail intent (#1926).

    CXO's 2026-10-03 ruling on #1926, verbatim, is the acceptance criteria
    this function implements:

    1. **Only unlink confirms** — handled upstream, by this family being the
       ONLY one routed through this builder (list_repos/link_repo are
       READ/WRITE, never reach the #1190 gate at all).
    2. **Resolve before arming, never after the yes** —
       ``canonical_handlers._resolve_unlink_repo_confirmation`` resolves
       repo + project + link-existence BEFORE this function ever builds a
       question; on any failure (missing slots / project not found / repo
       not found / not linked), ``passthrough_result`` carries the honest
       clarification/not-found copy and NOTHING is armed. Delegates its
       slot/project/repo resolution to ``_resolve_unlink_repo_target`` — the
       SAME extraction ``_handle_unlink_repo`` uses at execute time (Arch's
       DESTRUCTIVE build condition: the rendered confirm prompt pulls its
       identifying detail from the SAME extraction the legacy path uses).
       No new extraction pattern (TestExtractionPatternRatchet).
    3. **Copy** — CXO's three sentences, verbatim: the ask names what
       doesn't happen (the repo itself isn't touched) and that it can be
       re-linked; the ``is_primary`` clause is appended ONLY when the
       resolved link is primary; the decline copy ("Okay, I've left {repo}
       linked to {project}.") rides ``decline_message``, fired identically
       on an explicit "no" or a bare "never mind" exit
       (``detect_bare_exit`` — both resolve to the SAME decline path in
       ``process_intent``). Success copy is UNCHANGED
       ("Done! I've unlinked…") — built by ``_handle_unlink_repo``, not
       here.
    4. **Exit copy** — the #1899 convention ("…or say 'never mind'…") lives
       IN the rendered question, at the prompt site, same shape as
       ``reminder_clear``'s pick-target re-ask.
    5. **No widening** — this builder is reachable ONLY via
       ``is_unlink_repo_action``'s single-name family; "disconnect my
       GitHub" is an integration-level phrase this unit does not touch
       (no pre_classifier/regex change) and does not route to
       ``unlink_repo`` today.
    """
    resolution = await canonical_handlers._resolve_unlink_repo_confirmation(intent, user_id)
    if not resolution["ok"]:
        return UnlinkRepoGate(passthrough_result=resolution["result"])

    repo_name = resolution["repo_name"]
    project_name = resolution["project_name"]
    is_primary = resolution["is_primary"]

    question = (
        f"Unlink {markdown_literal(repo_name)} from {markdown_literal(project_name)}? The repository itself "
        "isn't touched, and you can link it again later."
    )
    if is_primary:
        question += (
            " It's currently this project's primary repository, and "
            "linking it again won't restore that."
        )
    question += " Say yes to confirm, or say 'never mind' and I'll leave it linked."

    summary = f"unlink {repo_name} from {project_name}"
    decline_message = (
        f"Okay, I've left {markdown_literal(repo_name)} linked to {markdown_literal(project_name)}."
    )

    return UnlinkRepoGate(
        offer=ConfirmationOffer(
            question=question,
            offer={
                "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
                # #1665: the rendered ask rides the record — the same
                # string the caller returns as the turn's message.
                "question": question,
                "pending_action": {
                    "kind": DESTRUCTIVE_CONFIRM_KIND,
                    "action": intent.action,
                    "intent": intent,
                    "summary": summary,
                },
                "decline_message": decline_message,
            },
        )
    )


# ---------------------------------------------------------------------------
# #1959 / ADR-080 D2 — the close/reopen resolve-first gate.
#
# PM's report (test account, alpha `99289b6690`, 2026-10-07): "close issue
# 99999" armed "Close issue #99999? (yes/no)" — a confirm on a target that
# doesn't exist — and only AFTER the "yes" did the honest "There's no issue
# #99999 ... nothing was changed" reply land (via the WRITE path's #1858
# not-found check, update_issue -> GitHubIssueNotFound -> intent_service's
# _unverified_write_result). ADR-080 D2: resolve against real data BEFORE
# the #1190 confirm — a missing issue gets that exact reply directly, with
# nothing armed.
#
# Third DESTRUCTIVE-family builder on this gate (after delete_todo #1666 and
# unlink_repo #1926), same "confirm WHAT, not just WHICH" shape: resolve
# first, arm second, nothing executes before the arm. Unlike delete_todo's
# positional target, close/reopen's target is already fully specified by the
# issue NUMBER (#N) — what's missing isn't WHICH issue, it's whether that
# issue exists at all, and (if it does) its title, so the armed question
# reads like the handler's own "Close issue #123: 'title'?" instead of a
# bare number.
#
# Resolution MUST NOT itself execute anything destructive: the repo is
# resolved with the SAME helpers the handlers call (_slotfill_issue_request,
# extract_natural_repo_name, resolve_repo_name, the #1411
# _resolve_default_repository consult — no new extraction pattern, per
# TestExtractionPatternRatchet), and existence is checked with a READ
# (GitHubIntegrationRouter.get_issue — the SAME call the handlers' own
# pre-confirm preview step makes), never a write. On ANY ambiguity — repo
# unresolvable, GitHub not connected, the read itself erroring, or a
# degenerate read result with neither a title nor a state — this falls back
# to EXACTLY today's behavior (the generic build_confirmation_offer arm,
# unenriched): never a false "no such issue" claim, and never a block on
# the user for a read failure (the execution path re-verifies regardless).
# ---------------------------------------------------------------------------

_CLOSE_REOPEN_RESOLVE_FAMILY = _CLOSE_FAMILY | _REOPEN_FAMILY


def is_close_reopen_action(action: Optional[str]) -> bool:
    """True when ``action`` is a close/reopen rail key (#1959 resolve-first
    family — the same two families ``build_confirmation_offer`` already
    special-cases for its no-number passthrough, now also resolved against
    real data before arming)."""
    return action in _CLOSE_REOPEN_RESOLVE_FAMILY


@dataclass(frozen=True)
class CloseReopenGate:
    """Outcome of :func:`build_close_reopen_confirmation` — exactly one leg
    set, or neither (meaning: no parseable issue number — pass straight
    through to the handler's own "which issue?" ask, the same invariant
    ``build_confirmation_offer`` already honors for these two families).

    - ``offer``: arm this confirmation — either the generic fallback shape
      (ambiguous resolution) or the enriched shape (issue resolved; its
      title rides in ``intent.context["issue_title"]`` so
      ``build_confirmation_offer`` renders it without a second copy of that
      question format).
    - ``passthrough_result``: resolution reached a definitive, NON-arming
      answer — a confirmed not-found, or an honest "already closed/open" —
      as a plain ``{"message": str, "requires_clarification": bool,
      "intent_data": {NOT_PERFORMED_KEY: kind}}`` dict (#2399: every leg sets its
      own not-performed kind; the caller sends ``success=False`` on it)
      (mirrors ``UnlinkRepoGate.passthrough_result``'s shape; the caller in
      ``intent_service.py`` wraps it into the turn's ``IntentProcessingResult``,
      so this module never needs to import that class).
    """

    offer: Optional[ConfirmationOffer] = None
    passthrough_result: Optional[Dict[str, Any]] = None


def _repository_first_offer(
    intent: Intent, issue_number: int, principal: Optional[str]
) -> ConfirmationOffer:
    """#2205 (CXO 15:25): close/reopen with no user-designated repository asks the
    repository FIRST, on the #1567 repo-question carrier (``persist_default``: the
    answer is kept as the user's default, as the question says). ``then_confirm``
    tells the answer seam to arm THIS module's confirm, now naming the repository,
    instead of firing the held write."""
    from services.intent.intent_service import WRITE_TARGET_ISSUE_QUESTION
    from services.intent_service.repo_clarification import build_repo_question_offer

    question = WRITE_TARGET_ISSUE_QUESTION.format(number=issue_number)
    offer = build_repo_question_offer(
        intent, issue_number, principal, question=question, persist_default=True
    )
    offer["pending_action"]["then_confirm"] = True
    return ConfirmationOffer(question=question, offer=offer)


def _named_repository_first_offer(
    intent: Intent,
    issue_number: int,
    principal: Optional[str],
    asked_name: str,
    resolution: Any,
    default_repo: Optional[str],
) -> ConfirmationOffer:
    """Issue 2502 (Arch 2026-12-02, mail 01M8WHCS1Y): the person NAMED a repository and
    it did not resolve to exactly one. Ask the repository first, with the honest
    question about that name (``repo_resolution_question``: what was and wasn't
    checked, and the default offered as a "yes" when one exists), on the #1567 carrier
    with ``then_confirm``: the answer arms this module's confirm, naming the repository.

    NOT ``persist_default`` (unlike the no-name #2205 ask): the person named a different
    repository, so their answer this time is not a statement about their default."""
    from services.intent_service.repo_clarification import (
        build_repo_question_offer,
        repo_resolution_question,
    )

    question = repo_resolution_question(asked_name, resolution, default_repo)
    offer = build_repo_question_offer(
        intent,
        issue_number,
        principal,
        asked_name=asked_name,
        default_repo=default_repo,
        question=question,
        persist_default=False,
    )
    offer["pending_action"]["then_confirm"] = True
    return ConfirmationOffer(question=question, offer=offer)


async def build_close_reopen_confirmation(
    intent: Intent,
    intent_service: Any,
    workflow_id: Optional[str],
) -> CloseReopenGate:
    """Build the #1190 confirmation for a close/reopen rail intent (#1959).

    ``intent_service`` is the owning ``IntentService`` instance — the same
    duck-typed "handlers" parameter shape ``build_todo_delete_confirmation``
    (``todo_handlers``) and ``build_unlink_repo_confirmation``
    (``canonical_handlers``) already take. Three of its methods are reused
    here, never re-derived: ``_slotfill_issue_request`` (the deterministic
    repo/title/body slot-fill), ``_resolve_default_repository`` (the #1411
    quiet default-repo consult — returns ``None`` rather than raising/asking,
    exactly the "honest repo-unresolvable" signal this gate needs), and
    ``_unverified_write_result`` (the #1858 not-found reply formatter — see
    below).

    Resolution order mirrors ``_handle_close_issue_query`` /
    ``_handle_reopen_issue_query`` exactly: explicit context slot → the
    slot-fill's repository → the natural "in the X repository" phrasing
    (bare name resolved against the user's repos) → the #1411 default-repo
    consult. A NAMED-but-unresolvable repo, or no default configured, is
    "repo unresolvable" — one of the three documented fallback conditions —
    never a not-found signal; it falls back to the unenriched generic arm,
    same as today, so the handler's own (session-permitting) repo-question
    ask still gets first claim on it after the "yes".

    Existence check (Lead review, 2026-10-08, on the first version of this
    gate — commit 81bc120df1 did NOT land as-is): ``GitHubMCPSpatialAdapter
    .probe_issue_connector`` — a tri-state existence probe (``"found"`` /
    ``"not_found"`` / ``"unknown"``), NEVER ``GitHubIntegrationRouter
    .get_issue``. Two problems with the native ``get_issue`` read ruled it
    out: (1) it is the WRONG path for alpha's OAuth-connected users — the
    live handlers' own "review issue" flow reads via the connector
    (``get_issue_connector``/the user's own OAuth grant), falling back to
    ``get_issue`` only on CONNECT_REQUIRED, while ``get_issue`` itself goes
    through a separately-configured PAT session that is either absent (→
    every close reads as not-found) or a shared token (→ a private repo
    404s under Piper's own credentials → false not-found); (2) ``get_issue``
    collapses 401/403/404/network-error/no-session ALL to ``None``, so
    "clean ``None`` ⇒ not-found" can fire confidently on an auth or
    rate-limit failure — precisely the #1858/#1941 honesty class this gate
    exists to close, reopened one layer down. ``probe_issue_connector``
    mirrors ``get_issue_connector``'s resolve → bound-binding → ``issue_read``
    (method=get) call shape but classifies instead of collapsing: ``"found"``
    only from a parsed payload that carries a real issue number; ``"not_found"``
    only from POSITIVE not-found evidence (in-band content text or an
    exception leaf matching ``_is_not_found_text`` — the SAME check #1858's
    write-verification readback leg already uses); issue 2437: every
    degradation (REPO_UNRESOLVED, CONNECT_REQUIRED, STALE_TOKEN, UNREACHABLE,
    the App check, ...) is ``"degraded"`` carrying its ``DegradationResponse``,
    answered here with ``close_reopen_degrade_line`` and nothing armed; a served
    but unparseable result is ``"unknown"`` — never inferred as not-found. ``"not_found"`` is handed to ``intent_service
    ._unverified_write_result`` via a locally-built ``GitHubIssueNotFound``
    — the EXACT formatter the write path's own #1858 not-found leg already
    uses, so the copy can never drift between the two paths that can
    produce it. ``"unknown"`` falls back to the generic arm — the SAME
    fallback every other ambiguity in this function already takes.
    """
    action = intent.action
    issue_number = _issue_number_from(intent)
    if issue_number is None:
        # Verified read-only clarification path (mirrors
        # build_confirmation_offer's own invariant for these two families):
        # nothing destructive can fire without a number; let the handler
        # ask "which issue?".
        return CloseReopenGate()

    # 2459 (Arch's gate), before anything is armed. The number here is parsed from
    # the person's words, so it is accepted; a refusal would pass through unarmed to
    # the handler, whose same gate says its ask. No session is threaded to this
    # builder, so no created head is read here (only a typed number can pass).
    from services.intent_service.issue_write_gate import gate_issue_write

    _gate = await gate_issue_write(
        intent,
        issue_number,
        has_free_text_field=False,
        repository=None,
        user_id=None,
        session_id=None,
        created_head=None,
        stamp=False,
    )
    if not _gate.accepted:
        return CloseReopenGate()

    message = intent.context.get("original_message") or intent.original_message or ""

    def _fallback() -> CloseReopenGate:
        # Any ambiguity: arm EXACTLY today's generic confirm — no
        # enrichment, no not-found claim. The execution path re-verifies.
        return CloseReopenGate(offer=build_confirmation_offer(intent))

    try:
        # Lazy import: intent_service.py lazily imports THIS module (same
        # circularity note as the todo_handlers/canonical_handlers builders
        # above), so a module-level import back would be circular.
        from services.intent_service.chat_helpers import _principal_from_intent

        _gh_user_id = _principal_from_intent(intent)
        if _gh_user_id is None:
            # No principal to scope the connector probe to (AC #7: reads
            # must use the acting user's own GitHub connection, never a
            # shared/default token) — honest fallback, same as any other
            # ambiguity here.
            return _fallback()

        from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed
        from services.mcp.consumer.connector import DegradationReason, DegradationResponse
        from services.mcp.consumer.github_adapter import (
            CLOSE_VERB,
            GITHUB_CLOSE_NOT_CONNECTED_REPLY,
            GITHUB_CONNECTION_COULD_NOT_CHECK_REPLY,
            GITHUB_DEFAULT_REPOSITORY_COULD_NOT_LOOK_UP_REPLY,
            GITHUB_ISSUE_COULD_NOT_CHECK_REPLY,
            GITHUB_REOPEN_NOT_CONNECTED_REPLY,
            REOPEN_VERB,
            GitHubMCPSpatialAdapter,
            close_reopen_degrade_line,
            github_app_write_refusal_line,
        )

        _verb = CLOSE_VERB if action in _CLOSE_FAMILY else REOPEN_VERB

        def _could_not_check(line: str, read_name: str) -> CloseReopenGate:
            # Issue 2448 (Arch 2026-11-26): a read that RAISED is answered with the line
            # for the thing that could not be checked, and nothing is armed. The line is
            # chosen by which read failed (each has its own ``try`` below), never by
            # matching on the exception. The generic yes/no confirm is never the answer
            # to "we couldn't check".
            # The log names the read and the exception's class, never its text: a
            # message from a database or GitHub client can carry an id or part of a
            # token (HOST, mail 01M8CYQVQP).
            import sys as _sys

            _raised = _sys.exc_info()[1]
            logger.warning(
                "close_reopen_gate_read_failed",
                read=read_name,
                error_type=type(_raised).__name__ if _raised is not None else "unknown",
            )
            return CloseReopenGate(
                passthrough_result={
                    "message": line,
                    "requires_clarification": False,
                    "intent_data": {NOT_PERFORMED_KEY: NotPerformed.DEGRADED},
                }
            )

        # Issue 2446 (Arch 2026-11-26): the connection is answered before any question
        # about the target. A question is never asked for an action that cannot run, so
        # the one resolver (ADR-070 B4) is asked here, before any repository resolution.
        # A degrade arms nothing: no repository question, no pending action.
        try:
            _credential = await GitHubMCPSpatialAdapter().resolve_credential(_gh_user_id)
        except Exception:  # silent-ok: read 1, the connection; answered with its could-not-check line and logged (issue 2448)
            return _could_not_check(GITHUB_CONNECTION_COULD_NOT_CHECK_REPLY, "resolve_credential")
        if isinstance(_credential, DegradationResponse):
            if _credential.reason is DegradationReason.CONNECT_REQUIRED:
                # No binding and no token: never connected.
                return CloseReopenGate(
                    passthrough_result={
                        "message": (
                            GITHUB_CLOSE_NOT_CONNECTED_REPLY
                            if _verb == CLOSE_VERB
                            else GITHUB_REOPEN_NOT_CONNECTED_REPLY
                        ),
                        "requires_clarification": False,
                        "intent_data": {NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED},
                    }
                )
            # Any other degrade (a stale grant, an unreadable store, ...): the line the
            # probe's degrade leg below says for the same reason (issue 2437).
            return CloseReopenGate(
                passthrough_result={
                    "message": close_reopen_degrade_line(_credential, _verb),
                    "requires_clarification": False,
                    "intent_data": {NOT_PERFORMED_KEY: NotPerformed.DEGRADED},
                }
            )

        from services.integrations.github.github_integration_router import (
            GitHubIssueNotFound,
        )

        _repo = intent.context.get("repository") or intent.context.get("repo")
        if not _repo:
            _repo = intent_service._slotfill_issue_request(message).get("repository")
        if not _repo:
            # Issue 2502 (Arch 2026-12-02, mail 01M8WHCS1Y): the named repository is
            # read BEFORE the confirm, through the ONE reader the handlers share
            # (``named_repository_in``; issue 2492 gave it to update). Resolved: this
            # confirm names it. Named and not resolved to exactly one: the repository
            # is asked FIRST (the honest not-found question about that name), and the
            # confirm follows the answer, naming it. Driven 2026-12-02: the old plain
            # "Close issue #N? (yes/no)" was said here before Piper knew where.
            from services.intent_service.repo_clarification import named_repository_in

            try:
                _named, _res = await named_repository_in(message, _gh_user_id)
            except Exception:  # silent-ok: read 2, the repository's full name on GitHub; answered and logged (issue 2448)
                return _could_not_check(GITHUB_ISSUE_COULD_NOT_CHECK_REPLY, "resolve_repo_name")
            if _named and _res is not None:
                if _res.status == "resolved":
                    _repo = _res.full_name
                else:
                    # The default is optional sugar on the ask (offered as a "yes");
                    # unreadable, the question is asked without it. Not one of the
                    # gate's could-not-check reads: nothing depends on it.
                    _offered_default: Optional[str] = None
                    try:
                        from uuid import UUID

                        from services.integrations.github.repo_resolver import (
                            get_user_default_repo,
                        )

                        _offered_default = await get_user_default_repo(UUID(str(_gh_user_id)))
                    except Exception:  # silent-ok: optional sugar on the ask; the question is asked without the default offer
                        _offered_default = None
                    return CloseReopenGate(
                        offer=_named_repository_first_offer(
                            intent, issue_number, _gh_user_id, _named, _res, _offered_default
                        )
                    )
        if not _repo:
            # No named repo at all. #2205 (Arch 13:48; CXO 15:25): a close/reopen
            # is a WRITE, so only a default the USER designated serves it; with
            # none (unset, auto-picked, legacy), ask the repository FIRST, then
            # this confirm names it. No write precedes both answers.
            from services.integrations.github.repo_resolver import get_user_write_target

            try:
                _repo = await get_user_write_target(_gh_user_id)
            except Exception:  # silent-ok: read 3, Piper's own default-repository record; answered and logged (issue 2448)
                return _could_not_check(
                    GITHUB_DEFAULT_REPOSITORY_COULD_NOT_LOOK_UP_REPLY, "get_user_write_target"
                )
            if not _repo:
                return CloseReopenGate(
                    offer=_repository_first_offer(intent, issue_number, _gh_user_id)
                )

        if "/" not in _repo:
            return _fallback()
        _owner, _name = _repo.split("/", 1)
        if not _owner or not _name:
            return _fallback()
        # #2205 (CXO 15:25): the confirm names the repository it will act on. A
        # named or answered repo already rides ``repository`` (the handler acts on
        # it); a user default is the same one the handler's router resolves.
        intent.context = dict(intent.context or {})
        intent.context[CONFIRM_REPOSITORY_CONTEXT_KEY] = _repo

        # #2379 (Arch 2026-11-15 15:49): on a GitHub App connection, a close or reopen
        # aimed at a repository the App isn't installed on is answered here, before
        # any confirm is armed. Without this the probe says "unknown" (it never reads
        # such a repository), the generic confirm is armed, and GitHub refuses the yes.
        try:
            _not_installed = await github_app_write_refusal_line(_gh_user_id, _repo)
        except Exception:  # silent-ok: read 4, the App installation check on GitHub; answered and logged (issue 2448)
            return _could_not_check(
                GITHUB_ISSUE_COULD_NOT_CHECK_REPLY, "github_app_write_refusal_line"
            )
        if _not_installed is not None:
            return CloseReopenGate(
                passthrough_result={
                    "message": _not_installed,
                    "requires_clarification": False,
                    # Arch 2026-11-16 16:45: all five write verbs record the same thing.
                    "intent_data": {NOT_PERFORMED_KEY: NotPerformed.DEGRADED, "repository": _repo},
                }
            )

        try:
            status, issue_details, _probed = await GitHubMCPSpatialAdapter().probe_issue_connector(
                _gh_user_id, issue_number=issue_number, explicit_repo=_repo
            )
        except Exception:  # silent-ok: read 5, the issue; answered and logged (issue 2448)
            return _could_not_check(GITHUB_ISSUE_COULD_NOT_CHECK_REPLY, "probe_issue_connector")

        if status == "degraded":
            # Issue 2437 (Arch, decisions.log 2026-11-25 08:54 and 09:04): the connector
            # can't serve now, so a yes would be armed for a write it can't run. Say the
            # degrade's line instead; nothing is armed and nothing is written. The line
            # comes from the probe's own degrade (``_probed``), never re-derived here.
            from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed

            return CloseReopenGate(
                passthrough_result={
                    "message": close_reopen_degrade_line(_probed, _verb),
                    "requires_clarification": False,
                    "intent_data": {NOT_PERFORMED_KEY: NotPerformed.DEGRADED, "repository": _repo},
                }
            )

        if status == "unknown":
            # The connector served but gave no evidence either way (a degenerate or
            # unparseable body). Honest fallback, never a block on the user and never a
            # guessed claim: the write may still succeed.
            return _fallback()

        if status == "not_found":
            # Positive not-found evidence from the probe (content text or
            # an exception leaf matching _is_not_found_text) — definitive.
            not_found = GitHubIssueNotFound(issue_number=issue_number, owner=_owner, repo=_name)
            result = intent_service._unverified_write_result(not_found, intent, workflow_id)
            from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed

            return CloseReopenGate(
                passthrough_result={
                    "message": result.message,
                    "requires_clarification": result.requires_clarification,
                    # #2399 (Arch 2026-11-24 07:10): set on this branch, never read from text.
                    "intent_data": {NOT_PERFORMED_KEY: NotPerformed.NOT_FOUND},
                }
            )

        # status == "found"
        raw_title = issue_details.get("title") if issue_details else None
        state = issue_details.get("state") if issue_details else None
        if not raw_title and not state:
            # Degenerate shape (the probe parsed SOMETHING with a real
            # number but neither title nor state came through) — not
            # definitive either way.
            return _fallback()

        from services.utils.text_sanitation import display_title

        title = display_title(raw_title, f"(untitled issue #{issue_number})")

        # #2399 (Arch 2026-11-24 07:10): nothing was changed, and nothing needed to be.
        from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed

        if action in _CLOSE_FAMILY and state == "closed":
            return CloseReopenGate(
                passthrough_result={
                    "message": f"Issue #{issue_number}: {markdown_literal(title)} is already closed.",
                    "requires_clarification": False,
                    "intent_data": {NOT_PERFORMED_KEY: NotPerformed.ALREADY_IN_STATE},
                }
            )
        if action in _REOPEN_FAMILY and state == "open":
            return CloseReopenGate(
                passthrough_result={
                    "message": f"Issue #{issue_number}: {markdown_literal(title)} is already open.",
                    "requires_clarification": False,
                    "intent_data": {NOT_PERFORMED_KEY: NotPerformed.ALREADY_IN_STATE},
                }
            )

        # Found, mutable: stash the real title so build_confirmation_offer
        # renders it — reuses that builder's EXACT question/summary format,
        # no second copy of that string to drift.
        intent.context = dict(intent.context or {})
        intent.context["issue_title"] = title
        return CloseReopenGate(offer=build_confirmation_offer(intent))
    except Exception:  # silent-ok: any unexpected resolution failure falls back to EXACTLY today's generic #1190 confirm — never a block on the user, and the execution path re-verifies regardless
        return _fallback()
