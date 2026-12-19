"""Issue 2683: tell the floor when a QUERY turn's own action could not be run.

The classifier sometimes names a QUERY action nothing registers ("list_todos_in_project"
for "show me the todos in the Launch project"). No handler runs, and the turn reaches the
conversational floor through ``IntentService._handle_generic_query``. Since issue 1570
that entry gathers the person's context, pending to-dos among it, so the floor can answer
"what todos are pending?" from the real list. The same list, which carries no project,
could be presented as one project's when the ask was scoped to a project.

Arch's ruling (2026-12-16, mail 01M9ZSQKYZHHQ8C9HRMAJ3430Q; option A, a fixed line with no
floor call, was withdrawn the same day because it turned 1570's correct answer into a
refusal), CXO's words (mail 01M9ZSPF3ZXQG6YSE831ABHJE1):

- At this entry only, and only when ``floored_action_audit.outside_vocabulary`` holds for
  the action, the floor's context gains one directive. The gather is unchanged and the
  floor still answers.
- The directive says the ask's own lookup did not run, that any to-dos in context are the
  account's whole pending list, and that they are never to be presented as one project's.
- Whether the message names a project is the floor model's reading, never code's
  (ADR-080). So this is a prompt rule, and it is measured at the floor before it lands.

The two sentences a person reads are CXO's and are pinned by
``tests/unit/services/intent_service/test_unrun_query_action_2683.py``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from services.intent_service import floored_action_audit

if TYPE_CHECKING:
    from services.domain.models import Intent
    from services.intent.intent_service import IntentProcessingResult, IntentService

# The key on ``intent.context`` and on the floor's ``domain_context``.
MARKER = "unrun_query_action"

# CXO's words. A change to either is CXO's.
SCOPED_ASK_LINE = (
    "I didn't look up that project's to-dos. "
    "These are all your pending to-dos, across every project:"
)
NO_LIST_LINE = (
    "I didn't look that up, so I can't tell you what's there. "
    "Try asking another way, or tell me which project or list you mean."
)

DIRECTIVE = (
    "- LOOKUP NOT RUN THIS TURN: the specific lookup the user's current message asks "
    "for could not be run, so nothing in this context was fetched for that ask. Any "
    "PENDING TODOS listed in this context are the user's whole pending list, across "
    "every project; they carry no project and are not the result of this ask. Never "
    "present them, or any other list here, as the contents of one project, list or "
    "filter. Follow whichever of these fits the current message: (1) it asks for the "
    "to-dos of a named project, list or filter, and PENDING TODOS are listed here: say "
    f'"{SCOPED_ASK_LINE}" and then give that whole list, and after it do not suggest '
    "another way to ask and do not say that a different wording or request would find "
    "that project's to-dos, because nothing here shows one would; (2) it asks for stored data "
    "about the user and no list in this context answers it: reply with exactly "
    f'"{NO_LIST_LINE}" and nothing else; (3) it asks for the whole pending list, with '
    "no project, list or filter named: give the list as you normally would; (4) it is "
    "not a request for the user's stored data (a follow-up, a general question, "
    "conversation): this note does not apply, so answer normally."
)


# Issue 2698: the gather hands the floor a cut of the pending list (five items at this
# entry) with the true count beside it. Above that cut the line above is untrue, so the
# directive has a second form. Code picks the form by comparing two counts, which is
# data and not a reading of the message (ADR-080; Arch 01MA2K2W0CAXYNF0SCNAH4SV8D).
# The words are CXO's to change.
PARTIAL_ASK_LINE = (
    "I didn't look up that project's to-dos. "
    "These are {shown} of your {total} pending to-dos, across every project:"
)

_WHOLE_PREMISE = (
    "Any PENDING TODOS listed in this context are the user's whole pending list, across "
    "every project; they carry no project and are not the result of this ask."
)
# Third candidate (Arch 01MA2QW9V0QSP8VBW0P0HNG9VR, CXO 01MA2QYNXMWZR0Z5X5MQXTAN96).
# The directive names the two numbers and nothing else about the rest of the list: no
# sentence here mentions other to-dos, a remainder or a way to see them, even to forbid
# it. Two screens on 12-17 showed that naming the rest puts it in the reply (told the
# list was "only" part, models offered a way to the rest; told not to offer one, OpenAI
# still did, 5 of 12, and repeated the sentence). The header carries the fact.
_PARTIAL_PREMISE = (
    "The PENDING TODOS listed in this context are {shown} of the user's {total} "
    "pending to-dos, across every project; they carry no project and are not the "
    "result of this ask. Never call them all of the user's to-dos."
)
_WHOLE_CASE_1 = f'"{SCOPED_ASK_LINE}" and then give that whole list, and after it'
_PARTIAL_CASE_1 = (
    '"{line}" and then give the {shown} listed, do not ask the user which project or '
    "list they mean, and after it"
)
_WHOLE_CASE_3 = "give the list as you normally would;"
_PARTIAL_CASE_3 = "give the {shown} listed and say they are {shown} of {total};"


def directive_for(shown: int, total: int) -> str:
    """The directive for this turn's list: ``DIRECTIVE`` when the floor is shown every
    pending to-do (or none), the partial form when ``total`` exceeds ``shown``."""
    if shown <= 0 or total <= shown:
        return DIRECTIVE
    line = PARTIAL_ASK_LINE.format(shown=shown, total=total)
    out = DIRECTIVE
    for whole, partial in (
        (_WHOLE_PREMISE, _PARTIAL_PREMISE),
        (_WHOLE_CASE_1, _PARTIAL_CASE_1),
        (_WHOLE_CASE_3, _PARTIAL_CASE_3),
    ):
        if out.count(whole) != 1:  # the base text moved; fail where a test sees it
            raise ValueError(f"unrun_query_action: expected one of {whole!r}")
        out = out.replace(whole, partial.format(shown=shown, total=total, line=line))
    return out


def listed_and_total(domain_context: Any) -> tuple[int, int]:
    """How many pending to-dos the floor is shown, and how many the account has that
    could have been shown. To-dos moved to the reminders block (issue 1985) are shown
    there, so they count on neither side."""
    todos = domain_context.get("pending_todos")
    shown = len(todos) if isinstance(todos, list) else 0
    count = domain_context.get("pending_todo_count")
    moved = domain_context.get("pending_todos_in_reminders") or 0
    if not isinstance(count, int) or not isinstance(moved, int):
        return shown, shown
    return shown, max(count - moved, shown)


async def floor(
    service: IntentService,
    intent: Intent,
    session_id: str,
    user_id: Optional[str],
) -> IntentProcessingResult:
    """The QUERY floor site's hand-off: marks the turn when its action is in no
    vocabulary, then calls the conversational floor exactly as before."""
    if floored_action_audit.outside_vocabulary(intent.action):
        if intent.context is None:
            intent.context = {}
        intent.context[MARKER] = True
    return await service._handle_unknown_intent(
        intent, None, session_id, user_id=user_id
    )
