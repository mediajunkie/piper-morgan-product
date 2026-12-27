"""Issue 2675: a numbered to-do delete always asks first, and deletes only what it asked about.

Served on beta 1e05be911a (Web, 2026-12-13), one chat:

1. "complete to-do 1" marked "urgent task" done.
2. "delete to-do 1" asked ``Delete the to-do "urgent task"? (yes/no)``.
3. "delete todo 1" removed "renew the domain" with no question, and the same reply
   added ``I haven't deleted "urgent task".``

The path (reproduced 2026-12-14): the confirm gate reads the number against the lines
last shown, finds that line no longer open (or the number past the end) and passes the
turn through with nothing armed. With no router target the turn then reached
``handle_delete_todo``'s numbered leg, which read a fresh open-only list and deleted by
position at once.

The rule (PPM, CXO and HOST, 2026-12-13) and Arch's build ruling (ADR-080: code decides
permission, at the write): the delete executor fails closed; the number reads against
the list the person last saw; a new delete while a question is open asks its own
question, with CXO's set-aside line when it is about a different item.

Layer: the end-to-end tests drive the real ``IntentService.process_intent`` with the
classifier's result fixed per turn (the idiom of ``test_delete_todo_confirm_1666.py``)
and the to-do service replaced by a list in memory. They do not call the router model
and are not a served chat.
"""

import inspect
import re
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from services.domain.models import Intent, Todo
from services.intent.intent_service import IntentService
from services.intent_service import reminder_clear
from services.intent_service.classifier import IntentClassifier
from services.intent_service.destructive_confirm import (
    CONFIRMED_CONTEXT_KEY,
    RESOLVED_TODO_CONTEXT_KEY,
)
from services.intent_service.dropped_confirm import (
    DroppedConfirmNote,
    SetAsideNote,
    dropped_confirm_note,
    finish_reply,
    not_deleted_line,
    set_aside_line,
    set_aside_note,
)
from services.intent_service.reminder_copy import delete_confirm_question
from services.intent_service.todo_handlers import (
    NUMBERED_DELETE_NOT_ASKED,
    TodoIntentHandlers,
)
from services.intent_service.workflow_entries import register_default_workflows
from services.shared_types import IntentCategory

_USER = "3f7b8a52-2675-4b00-9e00-000000002675"

ASK_URGENT = 'Delete the to-do "urgent task"? (yes/no)'
ASK_RENEW = 'Delete the to-do "renew the domain"? (yes/no)'
SET_ASIDE_URGENT = 'I\'ve set aside the earlier question about "urgent task".'


class _ExplosiveLLM:
    """Any attribute access means the classifier consulted the model."""

    def __getattr__(self, name):
        raise AssertionError(f"LLM boundary touched ({name}); these turns are fixed")


def _todo(text):
    return Todo(id=str(uuid4()), text=text, priority="medium", status="pending", completed=False)


@pytest.fixture
def todos(monkeypatch):
    """The to-do service as a list in memory. ``deleted`` records every title removed."""
    from services.todo.todo_management_service import TodoManagementService

    state = {
        "todos": [_todo("urgent task"), _todo("renew the domain"), _todo("book the venue")],
        "deleted": [],
        "completed": [],
    }

    async def _list(self, user_id, include_completed=False):
        return [t for t in state["todos"] if include_completed or not t.completed]

    async def _delete(self, todo_id, user_id):
        row = next((t for t in state["todos"] if t.id == str(todo_id)), None)
        if row is None:
            return False
        state["deleted"].append(row.text)
        state["todos"] = [t for t in state["todos"] if t.id != str(todo_id)]
        return True

    async def _complete(self, todo_id, user_id):
        row = next((t for t in state["todos"] if t.id == str(todo_id)), None)
        if row is None:
            return None
        row.completed = True
        state["completed"].append(row.text)
        return row

    monkeypatch.setattr(TodoManagementService, "list_todos", _list)
    monkeypatch.setattr(TodoManagementService, "delete_todo", _delete)
    monkeypatch.setattr(TodoManagementService, "complete_todo", _complete)
    return state


@pytest.fixture
def service():
    register_default_workflows()
    return IntentService(intent_classifier=IntentClassifier(llm_service=_ExplosiveLLM()))


def _classified(monkeypatch, service, message, router_targets=None, action="delete_todo"):
    """Fix the classifier's result for the next turn: ``action``, with the router's
    targets when it named any."""
    context = {"original_message": message}
    if router_targets is not None:
        context["inversion_args"] = {"targets": list(router_targets)}
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action=action,
        original_message=message,
        confidence=0.95,
        context=context,
    )

    async def _classify_multiple(msg, context=None, user_id=None, session_id=None):
        return SimpleNamespace(
            intents=[intent],
            is_multi_intent=False,
            has_greeting=False,
            has_substantive_intent=True,
            primary_intent=intent,
            secondary_intents=[],
        )

    monkeypatch.setattr(service.intent_classifier, "classify_multiple", _classify_multiple)


def _show_the_list(session_id, state, grouped=True):
    """What "show my to-dos" records: one line per open to-do, by the number shown.
    ``grouped=False`` is the record every other numbered reply makes (no groups)."""
    rows = [t for t in state["todos"] if not t.completed]
    TodoIntentHandlers._remember_numbered_list(
        session_id,
        _USER,
        "todos",
        [t.id for t in rows],
        [t.text for t in rows],
        **({"groups": [[t.id] for t in rows]} if grouped else {}),
    )


async def _say(
    monkeypatch, service, session_id, message, router_targets=None, action="delete_todo"
):
    _classified(monkeypatch, service, message, router_targets, action)
    return await service.process_intent(message=message, session_id=session_id, user_id=_USER)


def _session():
    return f"sess-2675-{uuid4()}"


# --- Web's three turns ----------------------------------------------------------------


@pytest.mark.asyncio
async def test_webs_three_turns_ask_twice_and_delete_nothing(monkeypatch, service, todos):
    """Fails before the fix: turn 3 removed "renew the domain" and the reply ended
    ``I haven't deleted "urgent task".``"""
    sid = _session()
    _show_the_list(sid, todos)
    todos["todos"][0].completed = True  # turn 1: "complete to-do 1"

    turn2 = await _say(monkeypatch, service, sid, "delete to-do 1", router_targets=["1"])
    assert turn2.message == ASK_URGENT
    assert todos["deleted"] == []

    turn3 = await _say(monkeypatch, service, sid, "delete todo 1")
    assert todos["deleted"] == []
    # The same item, asked again: its own question and nothing else (the 2513 rule).
    assert turn3.message == ASK_URGENT
    assert "I haven't deleted" not in turn3.message
    assert "removed" not in turn3.message

    yes = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert todos["deleted"] == ["urgent task"]
    assert "urgent task" in yes.message and "renew the domain" not in yes.message


@pytest.mark.parametrize("turn2_targets", [["1"], None])
@pytest.mark.parametrize("turn3_targets", [["1"], None])
@pytest.mark.parametrize("shown", [True, False])
@pytest.mark.asyncio
async def test_both_spellings_ask_on_every_route(
    monkeypatch, service, todos, shown, turn2_targets, turn3_targets
):
    """Whether or not a list was shown and whether or not the router named a target,
    each delete turn is a question and nothing is removed."""
    sid = _session()
    if shown:
        _show_the_list(sid, todos)
    todos["todos"][0].completed = True

    turn2 = await _say(monkeypatch, service, sid, "delete to-do 1", turn2_targets)
    if shown:
        want = ASK_URGENT  # the list last seen
        assert turn2.message == want
    else:
        # Issue 2873: with no list shown a number binds no row. The first delete turn
        # lists the open to-dos and asks which; it arms nothing and deletes nothing.
        assert turn2.message.startswith(
            "I haven't shown you a numbered list yet. Here are your to-dos:"
        ), turn2.message
        assert "(yes/no)" not in turn2.message
        assert todos["deleted"] == []
        # That reply is now the list the person was shown: line 1 of it is the open
        # list's first row, so the second delete turn asks about that row.
        want = ASK_RENEW
    turn3 = await _say(monkeypatch, service, sid, "delete todo 1", turn3_targets)
    assert turn3.message == want
    assert todos["deleted"] == []


# --- the two wider cases: one turn, no question open ---------------------------------


@pytest.mark.asyncio
async def test_one_turn_after_a_line_was_completed_asks(monkeypatch, service, todos):
    """Fails before the fix: "delete todo 1" removed "renew the domain" at once."""
    sid = _session()
    _show_the_list(sid, todos)
    todos["todos"][0].completed = True
    reply = await _say(monkeypatch, service, sid, "delete todo 1")
    assert reply.message == ASK_URGENT
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_number_past_the_shown_list_deletes_nothing(monkeypatch, service, todos):
    """Fails before the fix: three lines shown, a fourth to-do added later, and "delete
    todo 4" removed the fourth, which the person never saw numbered."""
    sid = _session()
    _show_the_list(sid, todos)
    todos["todos"].append(_todo("added later"))
    reply = await _say(monkeypatch, service, sid, "delete todo 4")
    assert todos["deleted"] == []
    # CXO (mail 01M9THPGW1): the count is true and the head never denies a number the
    # person can see below it. Four open to-dos, four lines, the question last.
    lines = reply.message.splitlines()
    assert lines[0] == "That number wasn't on the list I showed you. You have 4:"
    assert [line for line in lines if line[:1].isdigit()] == [
        '1. "urgent task"',
        '2. "renew the domain"',
        '3. "book the venue"',
        '4. "added later"',
    ]
    assert reply.message.rstrip().endswith("or 'never mind' to leave them alone.")
    # "yes" answers nothing here: still nothing removed.
    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert todos["deleted"] == []
    # Answering "4" asks about the fourth line of the list in that reply.
    picked = await service.process_intent(message="4", session_id=sid, user_id=_USER)
    assert picked.message == 'Delete the to-do "added later"? (yes/no)'
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_the_fresh_list_becomes_the_list_later_numbers_bind_to(monkeypatch, service, todos):
    """Arch's condition (mail 01M9THRC5W): the list in that reply is recorded as the
    session's numbered list, so a later "delete todo 4" asks about its fourth line."""
    sid = _session()
    _show_the_list(sid, todos)
    todos["todos"].append(_todo("added later"))
    await _say(monkeypatch, service, sid, "delete todo 4")
    again = await _say(monkeypatch, service, sid, "delete todo 4", ["4"])
    assert again.message.endswith('Delete the to-do "added later"? (yes/no)')
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_number_past_even_the_list_as_it_stands_keeps_the_old_head(
    monkeypatch, service, todos
):
    sid = _session()
    _show_the_list(sid, todos)
    todos["todos"].append(_todo("added later"))
    reply = await _say(monkeypatch, service, sid, "delete todo 7")
    assert reply.message.splitlines()[0] == "There's no number 7 in your to-dos. You have 4:"
    assert todos["deleted"] == []


@pytest.mark.parametrize("grouped", [True, False])
@pytest.mark.asyncio
async def test_the_last_one_never_moves_to_the_line_before(monkeypatch, service, todos, grouped):
    """Arch's required change (mail 01M9THRC5W): three lines shown, line 3 deleted,
    "mark the last one done" completes nothing and the head names number 3."""
    sid = _session()
    _show_the_list(sid, todos, grouped=grouped)
    todos["todos"].pop(2)
    reply = await _say(
        monkeypatch, service, sid, "mark the last one done", ["last"], action="complete_todo"
    )
    assert todos["completed"] == []
    assert reply.message.splitlines()[0] == "Number 3 isn't on your list any more. You have 2:"


# --- shown numbers never close up (Arch, 2026-12-14) ----------------------------------

GONE_ONE = "Number 1 isn't on your list any more. You have 2:"
WHICH_ONE_LAST = "or 'never mind' to leave them alone."


@pytest.mark.parametrize("router_targets", [["1"], None])
@pytest.mark.asyncio
async def test_ungrouped_list_line_one_completed_then_delete_one_never_names_line_two(
    monkeypatch, service, todos, router_targets
):
    """Fails before the fix: the shown ids that were still open closed up, so "1"
    pointed at what was shown as line 2 and the question named it. CXO's words for a
    number the person saw whose item is gone (mail 01M9TFG9E7), then the list as it
    stands and the which-one question as the last line."""
    sid = _session()
    _show_the_list(sid, todos, grouped=False)
    todos["todos"][0].completed = True
    reply = await _say(monkeypatch, service, sid, "delete todo 1", router_targets)
    assert todos["deleted"] == []
    assert reply.message != ASK_RENEW
    lines = reply.message.splitlines()
    assert lines[0] == GONE_ONE
    assert [line for line in lines if line[:1].isdigit()] == [
        '1. "renew the domain"',
        '2. "book the venue"',
    ]
    assert reply.message.rstrip().endswith(WHICH_ONE_LAST)
    # A reflexive "yes" answers nothing: there is no yes/no question on the page.
    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_after_the_gone_line_reply_a_bare_one_picks_the_first_item_listed(
    monkeypatch, service, todos
):
    """CXO's rule (mail 01M9TFG9E7): the fresh list in that reply is what the question
    binds to, so "1" picks the first item the person is looking at, and it is asked
    about by name before anything is removed."""
    sid = _session()
    _show_the_list(sid, todos, grouped=False)
    todos["todos"][0].completed = True
    await _say(monkeypatch, service, sid, "delete todo 1")
    picked = await service.process_intent(message="1", session_id=sid, user_id=_USER)
    assert picked.message == ASK_RENEW
    assert todos["deleted"] == []
    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert todos["deleted"] == ["renew the domain"]


@pytest.mark.asyncio
async def test_mark_one_done_on_a_gone_line_reads_the_same_head(monkeypatch, service, todos):
    sid = _session()
    _show_the_list(sid, todos, grouped=False)
    todos["todos"].pop(0)  # line 1 is deleted elsewhere
    reply = await _say(monkeypatch, service, sid, "mark 1 done", ["1"], action="complete_todo")
    assert reply.message.splitlines()[0] == GONE_ONE
    assert todos["completed"] == []


@pytest.mark.parametrize("router_targets", [["2"], None])
@pytest.mark.asyncio
async def test_grouped_list_line_one_deleted_then_delete_two_names_line_two_as_shown(
    monkeypatch, service, todos, router_targets
):
    """Fails before the fix on the router-target route: the deleted line was dropped,
    the lines after it moved up, and "2" asked about "book the venue" (shown as 3)."""
    sid = _session()
    _show_the_list(sid, todos)
    todos["todos"].pop(0)  # line 1's row is deleted elsewhere
    reply = await _say(monkeypatch, service, sid, "delete todo 2", router_targets)
    assert reply.message == ASK_RENEW
    assert todos["deleted"] == []


@pytest.mark.parametrize("grouped", [True, False])
@pytest.mark.asyncio
async def test_mark_two_done_after_line_one_is_deleted_leaves_line_three_open(
    monkeypatch, service, todos, grouped
):
    """Fails before the fix: an ordinal binds firmly, so "mark 2 done" completed the
    to-do shown as line 3 with no question."""
    sid = _session()
    _show_the_list(sid, todos, grouped=grouped)
    todos["todos"].pop(0)
    await _say(monkeypatch, service, sid, "mark 2 done", ["2"], action="complete_todo")
    assert "book the venue" not in todos["completed"]
    assert todos["completed"] in (["renew the domain"], [])
    venue = next(t for t in todos["todos"] if t.text == "book the venue")
    assert venue.completed is False


@pytest.mark.asyncio
async def test_a_position_on_a_gone_line_is_unresolved_never_a_neighbour():
    from services.intent_service.todo_handlers import (
        filled_slots,
        gone_line_head,
        gone_line_number,
        positional_miss_head,
        resolve_router_targets,
    )

    a, c = _todo("a"), _todo("c")
    slots = [a, None, c]  # line 2 is gone
    assert resolve_router_targets(["2"], [a, c], ordinal_candidates=slots) == ([], ["2"])
    assert resolve_router_targets(["3"], [a, c], ordinal_candidates=slots) == ([c], [])
    assert resolve_router_targets(["1-3"], [a, c], ordinal_candidates=slots) == ([a, c], [])
    assert resolve_router_targets(["2-2"], [a, c], ordinal_candidates=slots) == ([], ["2-2"])
    # "last" is the last line shown; if it is gone it never moves to the line before.
    assert resolve_router_targets(["last"], [a], ordinal_candidates=[a, None]) == ([], ["last"])
    assert resolve_router_targets(["last"], [a, c], ordinal_candidates=slots) == ([c], [])
    assert gone_line_number("last", [a, None]) == "2" and gone_line_number("last", slots) is None
    assert gone_line_number("2", slots) == "2" and gone_line_number("#2", slots) == "2"
    assert gone_line_number("4", slots) is None  # past the end: the list never had a 4
    assert gone_line_number("1", slots) is None and gone_line_number("name:a", slots) is None
    assert filled_slots(slots) == [a, c]
    assert gone_line_head("1", 2) == "Number 1 isn't on your list any more. You have 2:"
    assert positional_miss_head("2", slots, "todos", 2) == gone_line_head("2", 2)
    assert positional_miss_head("4", slots, "todos", 2) == (
        "There's no number 4 in your to-dos. You have 2:"
    )
    # On the list as it stands (5 lines) but not on the one shown (3): never denied.
    assert positional_miss_head("4", slots, "todos", 5) == (
        "That number wasn't on the list I showed you. You have 5:"
    )
    assert positional_miss_head("7", slots, "todos", 5) == (
        "There's no number 7 in your to-dos. You have 5:"
    )


# --- a new delete while a question is open --------------------------------------------


@pytest.mark.asyncio
async def test_a_new_delete_about_another_item_sets_the_old_question_aside(
    monkeypatch, service, todos
):
    sid = _session()
    _show_the_list(sid, todos)
    first = await _say(monkeypatch, service, sid, "delete to-do 1", router_targets=["1"])
    assert first.message == ASK_URGENT

    second = await _say(monkeypatch, service, sid, "delete todo 2")
    assert second.message == f"{SET_ASIDE_URGENT}\n\n{ASK_RENEW}"
    assert "I haven't deleted" not in second.message
    assert todos["deleted"] == []

    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    # The yes answers the question on the page, and only that one.
    assert todos["deleted"] == ["renew the domain"]


def test_the_set_aside_line_is_cxos_words():
    assert set_aside_line("urgent task") == SET_ASIDE_URGENT


def test_the_set_aside_note_is_for_a_different_item_only():
    dropped = dropped_confirm_note({"question": delete_confirm_question("urgent task")})
    assert isinstance(dropped, DroppedConfirmNote)
    same = {"question": delete_confirm_question("urgent task")}
    other = {"question": delete_confirm_question("renew the domain")}
    pick = {"question": "Which to-do should I delete?", "pending_action": {"kind": "x"}}
    assert set_aside_note(dropped, same) is None
    assert set_aside_note(dropped, other) == SET_ASIDE_URGENT
    assert isinstance(set_aside_note(dropped, other), SetAsideNote)
    # A new ask that names no single item (a pick) is still a different question.
    assert set_aside_note(dropped, pick) == SET_ASIDE_URGENT


def test_a_dropped_batch_confirm_gets_cxos_line_without_a_title():
    """CXO's add (mail 01M9THPGW1), verbatim."""
    batch = DroppedConfirmNote("I haven't deleted those 2.", ["a", "b"])
    note = set_aside_note(batch, {"question": delete_confirm_question("c")})
    assert note == "I've set aside the earlier question about those to-dos."
    assert isinstance(note, SetAsideNote)
    # CXO (mail 01M9TK4M64): one word by kind when the dropped batch was reminders.
    reminders = DroppedConfirmNote("I haven't deleted those 2.", ["a", "b"], "reminder")
    assert set_aside_note(reminders, {"question": delete_confirm_question("c")}) == (
        "I've set aside the earlier question about those reminders."
    )


@pytest.mark.asyncio
async def test_a_partly_resolved_ask_lists_what_is_open_now_with_the_true_count(
    monkeypatch, service, todos
):
    """CXO (mail 01M9TK4M64): "mark 1 and 4 done" after three lines were shown and a
    fourth added. Nothing changes, the head and the list are of the four open now, and
    the 10-06 closing words stay last."""
    sid = _session()
    _show_the_list(sid, todos)
    todos["todos"].append(_todo("added later"))
    reply = await _say(
        monkeypatch, service, sid, "mark 1 and 9 done", ["1", "9"], action="complete_todo"
    )
    assert todos["completed"] == []
    lines = reply.message.splitlines()
    assert lines[0] == "There's no number 9 in your to-dos. You have 4:"
    assert len([line for line in lines if line[:1].isdigit()]) == 4
    assert lines[-1] == "Nothing has been changed. Say it again with the right name or number."
    assert lines[-2] == "" and lines[-3][:1].isdigit()  # issue 2739: its own paragraph
    # Arch's condition (mail 01M9TK5HXY): that list is the session's numbered list now,
    # so a later "delete todo 4" asks about its fourth line; nothing was armed by it.
    again = await _say(monkeypatch, service, sid, "delete todo 4", ["4"])
    assert again.message == 'Delete the to-do "added later"? (yes/no)'
    assert todos["deleted"] == [] and todos["completed"] == []


def test_the_set_aside_line_opens_the_reply_and_the_question_closes_it():
    note = SetAsideNote(set_aside_line("urgent task"))
    assert finish_reply(ASK_RENEW, note) == f"{SET_ASIDE_URGENT}\n\n{ASK_RENEW}"
    assert finish_reply("", note) == SET_ASIDE_URGENT
    # The 2513 line is unchanged: it still closes a reply that armed nothing.
    old = dropped_confirm_note({"question": delete_confirm_question("urgent task")})
    assert finish_reply("Here are your to-dos.", old) == (
        "Here are your to-dos.\n\n" + not_deleted_line("urgent task")
    )


# --- at the write: the executor fails closed ------------------------------------------


def _handlers():
    return IntentService(
        intent_classifier=IntentClassifier(llm_service=_ExplosiveLLM())
    ).todo_handlers


def _delete_intent(message, context=None):
    return Intent(
        category=IntentCategory.EXECUTION,
        action="delete_todo",
        original_message=message,
        confidence=0.95,
        context={"original_message": message, **(context or {})},
    )


@pytest.mark.asyncio
async def test_the_handler_with_no_confirmed_marker_deletes_nothing_and_asks(todos):
    """Arch's guard against the next new route: called directly, with nothing upstream
    having asked, the numbered leg returns the question."""
    svc = IntentService(intent_classifier=IntentClassifier(llm_service=_ExplosiveLLM()))
    sid = _session()
    _show_the_list(sid, todos)
    reply = await svc.todo_handlers.handle_delete_todo(
        _delete_intent("delete todo 1"),
        sid,
        user_id=UUID(_USER),
        offer_service=svc.workflow_offer_service,
        principal=_USER,
    )
    assert reply == 'Delete the to-do "urgent task"? (yes/no)'
    assert todos["deleted"] == []
    armed = svc.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)
    assert armed and armed["question"] == reply


@pytest.mark.asyncio
async def test_the_handler_with_nowhere_to_hold_the_answer_deletes_nothing(todos):
    reply = await _handlers().handle_delete_todo(
        _delete_intent("delete todo 1"), "", user_id=UUID(_USER), offer_service=None
    )
    assert reply == NUMBERED_DELETE_NOT_ASKED
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_the_handler_with_no_list_shown_shows_it_and_asks_which(todos):
    """No list was shown, so there is no number to read: the target path's own reply
    for that state (issue 2046), armed, and nothing deleted."""
    svc = IntentService(intent_classifier=IntentClassifier(llm_service=_ExplosiveLLM()))
    sid = _session()
    reply = await svc.todo_handlers.handle_delete_todo(
        _delete_intent("delete todo 1"),
        sid,
        user_id=UUID(_USER),
        offer_service=svc.workflow_offer_service,
        principal=_USER,
    )
    assert todos["deleted"] == []
    assert reply.startswith("I haven't shown you a numbered list yet. Here are your to-dos:")
    assert reply.rstrip().endswith("or 'never mind' to leave them alone.")
    assert svc.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)


@pytest.mark.parametrize(
    "context",
    [
        {CONFIRMED_CONTEXT_KEY: True},  # a marker with no binding confirms nothing
        {RESOLVED_TODO_CONTEXT_KEY: {"todo_id": str(uuid4()), "text": "x"}},  # no marker
    ],
)
@pytest.mark.asyncio
async def test_half_a_confirmation_deletes_nothing(todos, context):
    svc = IntentService(intent_classifier=IntentClassifier(llm_service=_ExplosiveLLM()))
    sid = _session()
    _show_the_list(sid, todos)
    reply = await svc.todo_handlers.handle_delete_todo(
        _delete_intent("delete todo 2", context),
        sid,
        user_id=UUID(_USER),
        offer_service=svc.workflow_offer_service,
        principal=_USER,
    )
    assert todos["deleted"] == []
    assert reply == ASK_RENEW


@pytest.mark.asyncio
async def test_the_confirmed_bound_delete_still_deletes_exactly_that_item(todos):
    target = todos["todos"][1]
    reply = await _handlers().handle_delete_todo(
        _delete_intent(
            "delete todo 1",  # the number is not re-read at "yes"
            {
                CONFIRMED_CONTEXT_KEY: True,
                RESOLVED_TODO_CONTEXT_KEY: {
                    "todo_id": target.id,
                    "text": target.text,
                    "number": "2",
                    "noun": "todo",
                },
            },
        ),
        _session(),
        user_id=UUID(_USER),
    )
    assert todos["deleted"] == ["renew the domain"]
    assert "renew the domain" in reply


@pytest.mark.asyncio
async def test_the_clear_reminders_executor_refuses_an_unconfirmed_intent(todos):
    """The third executor (``reminder_clear``): reachable only through the confirm path
    by registration, and now it checks the marker itself too."""
    ids = [t.id for t in todos["todos"]]
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action=reminder_clear.CLEAR_DELETE_WORKFLOW,
        original_message="clear my reminders",
        confidence=0.95,
        context={
            "clear_target_ids": ids,
            "clear_target_texts": [t.text for t in todos["todos"]],
            "user_id": _USER,
        },
    )
    svc = IntentService(intent_classifier=IntentClassifier(llm_service=_ExplosiveLLM()))
    out = await reminder_clear.run_clear_reminders_delete_workflow(
        _session(), user_id=_USER, context={"intent": intent, "intent_service": svc}
    )
    assert todos["deleted"] == []
    assert out["message"] == "Let's hold off on that — nothing has been deleted."
    assert out["intent_data"]["not_confirmed"] is True


# --- the three executors, named --------------------------------------------------------


def _delete_calls(source):
    return re.findall(r"\.delete_todo\(", source)


def test_every_delete_executor_sits_under_a_confirmed_marker():
    """There are three places in the chat path that call the to-do service's delete.
    Each is named here with the check that stands above it. A fourth, or one that moves
    out from under its check, fails this test and needs HOST's read."""
    single = inspect.getsource(TodoIntentHandlers.handle_delete_todo)
    assert len(_delete_calls(single)) == 1
    assert single.index("if _resolved and _ctx.get(CONFIRMED_CONTEXT_KEY):") < single.index(
        ".delete_todo("
    )

    batch = inspect.getsource(TodoIntentHandlers.handle_delete_todo_targets)
    assert len(_delete_calls(batch)) == 1
    assert batch.index(
        "if ctx.get(CONFIRMED_CONTEXT_KEY) and ctx.get(BATCH_DELETE_IDS_KEY):"
    ) < batch.index(".delete_todo(")

    clear = inspect.getsource(reminder_clear.run_clear_reminders_delete_workflow)
    assert len(_delete_calls(clear)) == 1
    assert clear.index("if not ictx.get(CONFIRMED_CONTEXT_KEY):") < clear.index(".delete_todo(")

    # No other function in the two modules deletes.
    import services.intent_service.todo_handlers as todo_handlers_module

    assert len(_delete_calls(inspect.getsource(todo_handlers_module))) == 2
    assert len(_delete_calls(inspect.getsource(reminder_clear))) == 1


# --- issue 2677: three reply gaps from the served read of this fix ---------------------


@pytest.mark.asyncio
async def test_2677_a_pick_past_the_ten_lines_listed_still_binds(monkeypatch, service, todos):
    """Served on beta f0563860c5: after `You have 17:` and `…and 7 more.`, "17" got
    "Still not sure". CXO (mail 01M9TQY0B9): the pick binds over the whole list as it
    stands, not only the ten lines the reply lists."""
    sid = _session()
    _show_the_list(sid, todos)
    for n in range(4, 13):
        todos["todos"].append(_todo(f"later {n}"))
    reply = await _say(monkeypatch, service, sid, "delete todo 12")
    lines = reply.message.splitlines()
    assert lines[0] == "That number wasn't on the list I showed you. You have 12:"
    assert "…and 2 more." in lines
    # Issue 2739 (CXO): a blank line before and after, so it is its own paragraph.
    at = lines.index("…and 2 more.")
    assert lines[at - 1] == "" and lines[at + 1] == "" and lines[at - 2].startswith("10. ")
    picked = await service.process_intent(message="12", session_id=sid, user_id=_USER)
    assert picked.message == 'Delete the to-do "later 12"? (yes/no)'
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_2677_the_head_says_no_count_when_lines_are_not_to_dos(monkeypatch, service, todos):
    """Served: the head said `You have 16:` on a page whose list said 20 open to-dos,
    because a "(×2)" line counts once. CXO: drop the count when they differ."""
    sid = _session()
    _show_the_list(sid, todos)
    todos["todos"].append(_todo("urgent task"))  # a second copy: one line, two to-dos
    reply = await _say(monkeypatch, service, sid, "delete todo 9")
    first = reply.message.splitlines()[0]
    assert first == "There's no number 9 in your to-dos. Here they are:"
    assert "You have" not in first
    assert todos["deleted"] == []


def test_2677_all_three_heads_drop_the_count_the_same_way():
    from services.intent_service.todo_handlers import positional_miss_head

    a, c = _todo("a"), _todo("c")
    slots = [a, None, c]
    assert positional_miss_head("2", slots, "to-dos", 4, say_count=False) == (
        "Number 2 isn't on your list any more. Here they are:"
    )
    assert positional_miss_head("4", slots, "to-dos", 5, say_count=False) == (
        "That number wasn't on the list I showed you. Here they are:"
    )
    assert positional_miss_head("9", slots, "to-dos", 5, say_count=False) == (
        "There's no number 9 in your to-dos. Here they are:"
    )


@pytest.mark.asyncio
async def test_2677_marking_a_done_line_done_says_it_is_already_done(monkeypatch, service, todos):
    """Served: "mark to-do 15 done" on a line already done replied `Nice - I've marked
    't675 one' as done. Good progress!`. CXO's words; nothing changes. This is the
    router-targets path, the one the served turn took. The older path with no targets
    reads open to-dos only, so a done line is not found there and it says so."""
    router_targets = ["1"]
    sid = _session()
    _show_the_list(sid, todos)
    todos["todos"][0].completed = True
    reply = await _say(
        monkeypatch, service, sid, "mark to-do 1 done", router_targets, action="complete_todo"
    )
    assert reply.message == '"urgent task" is already done.'
    assert todos["completed"] == []


@pytest.mark.asyncio
async def test_2677_a_bare_yes_to_the_wider_pick_removes_nothing(monkeypatch, service, todos):
    """HOST (mail 01M9TTDVZ1): the pick now covers lines the reply did not list; a bare
    "yes" before any number still picks nothing and removes nothing."""
    sid = _session()
    _show_the_list(sid, todos)
    for n in range(4, 13):
        todos["todos"].append(_todo(f"later {n}"))
    await _say(monkeypatch, service, sid, "delete todo 12")
    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_2677_a_complete_pick_past_the_listed_lines_completes_nothing(
    monkeypatch, service, todos
):
    """Arch (mail 01M9TTEJAF): a bound complete writes at once, so a line the reply did
    not list must not bind. "mark 12 done" on a stale list, then a bare "12": nothing
    is completed on either turn."""
    sid = _session()
    _show_the_list(sid, todos)
    for n in range(4, 13):
        todos["todos"].append(_todo(f"later {n}"))
    first = await _say(monkeypatch, service, sid, "mark 12 done", ["12"], action="complete_todo")
    assert first.message.splitlines()[0] == (
        "That number wasn't on the list I showed you. You have 12:"
    )
    await service.process_intent(message="12", session_id=sid, user_id=_USER)
    assert todos["completed"] == []
    assert all(not t.completed for t in todos["todos"])
