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

from typing import Any, Optional

from services.intent_service import floored_action_audit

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


async def floor(
    service: Any, intent: Any, session_id: Optional[str], user_id: Optional[str]
) -> Any:
    """The QUERY floor site's hand-off: marks the turn when its action is in no
    vocabulary, then calls the conversational floor exactly as before."""
    if floored_action_audit.outside_vocabulary(intent.action):
        if intent.context is None:
            intent.context = {}
        intent.context[MARKER] = True
    return await service._handle_unknown_intent(
        intent, None, session_id or "default_session", user_id=user_id
    )
