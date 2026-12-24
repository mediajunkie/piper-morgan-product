"""Issue 2735, the complete pick: "the overdue one" on a GROUPED line completes one
overdue copy by id (CXO's forms, mail 01MAAF1NDWW0M91YK5Y048PEED; Arch's six
conditions for the new pending kind, mail 01MAAF66KM8SAZ2TJTPA73W2M8; HOST's lines,
mail 01MAAF3WVEWP8127D7XMWVSKZ3).

Before: the complete pick judged a grouped line by its first copy, as delete did.

Drives the REAL ``IntentService.process_intent``; only the LLM boundary and the to-do
store are replaced. Overdue copies are due in December 2020 and the others in 2099, so
the real clock decides nothing here.
"""

import json
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from services.domain.models import Todo
from services.intent.intent_service import IntentService
from services.intent_service import overdue_copy_complete as occ
from services.intent_service.classifier import IntentClassifier
from services.intent_service.grouped_confirm_ordinal import GROUP_ANSWER_KINDS
from services.intent_service.workflow_entries import register_default_workflows

_USER = "3f7b8a52-2735-4c00-9e00-000000002736"
_LATER = datetime(2099, 1, 1, tzinfo=timezone.utc)
_SAME_DAY = 'Mark one of your 2 overdue "call mom" to-dos as done? (yes/no)'
_DONE_DATED = "Nice - I've marked 'call mom' (due Dec 19, 2020) as done. Good progress!"
_NUMBER_ONLY = "Say the number, or 'never mind' to leave them alone."


def _past(day):
    return datetime(2020, 12, day, tzinfo=timezone.utc)  # all-day, long overdue


class _Emission:
    async def complete(self, task_type=None, **kwargs):
        return json.dumps(
            {
                "category": "execution",
                "action": "complete_todo",
                "confidence": 0.9,
                "reasoning": "complete a todo",
            }
        )


def _todo(text, due=None):
    return Todo(
        id=str(uuid4()),
        text=text,
        priority="medium",
        status="pending",
        completed=False,
        due_date=due,
    )


def _store(monkeypatch, mom, tomorrow=(_LATER, _LATER)):
    """Four "call mom" copies with the due dates given, then two "call mom tomorrow".
    "complete the call mom todo" asks the pick over the two grouped lines."""
    from services.todo.todo_management_service import TodoManagementService

    t = [_todo("call mom", d) for d in mom] + [_todo("call mom tomorrow", d) for d in tomorrow]
    state = {"todos": t, "completed": [], "sid": f"e2e-2735-complete-{uuid4()}"}

    async def _list_todos(self, user_id, include_completed=False):
        return [x for x in state["todos"] if x.id not in set(state["completed"])]

    async def _complete(self, todo_id, user_id):
        state["completed"].append(str(todo_id))
        return next(x for x in state["todos"] if x.id == str(todo_id))

    monkeypatch.setattr(TodoManagementService, "list_todos", _list_todos)
    monkeypatch.setattr(TodoManagementService, "complete_todo", _complete)
    return state


def _service():
    register_default_workflows()
    return IntentService(intent_classifier=IntentClassifier(llm_service=_Emission()))


async def _turn(service, state, message):
    return await service.process_intent(message=message, session_id=state["sid"], user_id=_USER)


def _armed(service, state):
    return service.workflow_offer_service.peek_pending_offer(state["sid"], _USER)


_OVERDUE_LINES = (
    "(1) call mom (overdue, was due Thu, Dec 17, 2020)\n"
    "\n"
    "(3) call mom (overdue, was due Sat, Dec 19, 2020)\n"
    "\n"
    "Say the number, or 'never mind' to leave them alone."
)


async def _pick(service, state):
    """The pick every test starts from: one line per title and due date (issue 2794),
    no two lines equal, nothing completed yet."""
    pick = await _turn(service, state, "complete the call mom todo")
    shown = [ln.split(". ", 1)[1] for ln in pick.message.split("\n") if ln[:1].isdigit()]
    assert len(shown) >= 2 and len(set(shown)) == len(shown)
    assert any(ln.startswith("call mom (") for ln in shown)
    assert any(ln.startswith("call mom tomorrow (") for ln in shown)
    assert state["completed"] == []
    return pick


# ── one overdue copy: completed at once, by id, and the line says which ──


@pytest.mark.asyncio
async def test_the_one_overdue_copy_is_completed_at_once_with_its_date(monkeypatch):
    """The third copy is the only overdue one. Before: the group read as not overdue."""
    state = _store(monkeypatch, mom=(_LATER, _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    done = await _turn(service, state, "the overdue one")
    assert done.message == _DONE_DATED
    assert state["completed"] == [state["todos"][2].id]
    assert _armed(service, state) is None


# ── several overdue copies on one day: the yes/no, one id chosen at arm time ──


@pytest.mark.asyncio
async def test_two_overdue_copies_on_one_day_ask_and_yes_completes_the_first(monkeypatch):
    state = _store(monkeypatch, mom=(_LATER, _past(19), _LATER, _past(19)))
    service = _service()
    await _pick(service, state)
    ask = await _turn(service, state, "the overdue one")
    assert ask.message == _SAME_DAY
    assert state["completed"] == []
    offer = _armed(service, state)
    record = offer["pending_action"]
    # Arch 1: one id, chosen at arm time (the first overdue copy), and the title.
    assert record["kind"] == occ.COMPLETE_COPY_KIND
    assert record["todo_id"] == state["todos"][1].id
    assert record["title"] == "call mom"
    assert not any(isinstance(v, (list, tuple)) for v in record.values())
    assert offer["workflow_type"] == occ.COMPLETE_COPY_WORKFLOW
    done = await _turn(service, state, "yes")
    assert done.message == _DONE_DATED
    assert state["completed"] == [state["todos"][1].id]
    assert _armed(service, state) is None


@pytest.mark.asyncio
async def test_no_gives_the_picks_decline_line_and_completes_nothing(monkeypatch):
    from services.intent_service.delete_todo_pick import VERB_COMPLETE, _decline_message

    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "the overdue one")
    declined = await _turn(service, state, "no")
    assert declined.message == _decline_message("todo", VERB_COMPLETE)
    assert state["completed"] == [] and _armed(service, state) is None


@pytest.mark.asyncio
async def test_anything_else_releases_the_record_and_a_later_yes_completes_nothing(monkeypatch):
    """Arch 4: neither yes nor no returns None; the record, popped at the top of the
    turn, is gone."""
    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "the overdue one")
    pending = _armed(service, state)
    out = await occ.handle_complete_copy_confirm_turn(
        pending,
        "what's the weather",
        session_id=state["sid"],
        user_id=_USER,
        intent_service=service,
    )
    assert out is None
    await _turn(service, state, "what's the weather")
    after = _armed(service, state)
    assert (
        after is None or (after.get("pending_action") or {}).get("kind") != occ.COMPLETE_COPY_KIND
    )
    await _turn(service, state, "yes")
    assert state["completed"] == []


@pytest.mark.asyncio
async def test_a_copy_completed_elsewhere_since_the_ask_is_said_and_no_other_is_touched(
    monkeypatch,
):
    """Arch 2 / HOST: yes re-reads by id; a row gone since the ask completes nothing."""
    from services.intent_service.floor_write_ask import one_item_gone_line

    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "the overdue one")
    state["completed"].append(state["todos"][0].id)  # gone from the open rows
    out = await _turn(service, state, "yes")
    assert out.message == one_item_gone_line("call mom")
    assert state["completed"] == [state["todos"][0].id]


@pytest.mark.asyncio
async def test_another_principal_cannot_answer_the_confirm(monkeypatch):
    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "the overdue one")
    out = await occ.handle_complete_copy_confirm_turn(
        _armed(service, state),
        "yes",
        session_id=state["sid"],
        user_id=str(uuid4()),
        intent_service=service,
    )
    assert out["intent_data"]["principal_mismatch"] is True
    assert state["completed"] == []


# ── several overdue copies on different days: the pick over copies ──


@pytest.mark.asyncio
async def test_overdue_copies_on_different_days_ask_a_pick_and_the_number_completes(monkeypatch):
    state = _store(monkeypatch, mom=(_past(17), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    ask = await _turn(service, state, "the overdue one")
    # Issue 2794: the two overdue rows are two dated lines, so this is 2729's pick over
    # lines, in the list's own line words and the numbers the person saw (1 and 3);
    # the titles are the same, so the number only (CXO 01MAMTR5S9).
    assert ask.message == "More than one of these is overdue:\n\n" + _OVERDUE_LINES
    assert "delete" not in ask.message.lower()
    done = await _turn(service, state, "3")
    assert done.message == _DONE_DATED
    assert state["completed"] == [state["todos"][2].id]


@pytest.mark.asyncio
async def test_a_number_after_the_copy_picks_re_ask_still_completes_with_the_date(monkeypatch):
    state = _store(monkeypatch, mom=(_past(17), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "the overdue one")
    again = await _turn(service, state, "hmm")
    assert again.message == ("Still not sure which to-do you mean — you have:\n\n" + _OVERDUE_LINES)
    done = await _turn(service, state, "1")
    assert (
        done.message == "Nice - I've marked 'call mom' (due Dec 17, 2020) as done. Good progress!"
    )
    assert state["completed"] == [state["todos"][0].id]


# ── what did not change ──


@pytest.mark.asyncio
async def test_a_number_on_the_complete_pick_still_asks_one_or_all(monkeypatch):
    """A grouped line picked by number is not narrowed: the one-or-all question."""
    from services.intent_service.todo_line_pick import GROUP_LINE_KIND

    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "1")
    assert _armed(service, state)["pending_action"]["kind"] == GROUP_LINE_KIND
    assert state["completed"] == []


@pytest.mark.asyncio
async def test_no_overdue_copy_leaves_the_turn_to_the_picks_own_path(monkeypatch):
    state = _store(monkeypatch, mom=(_LATER, _LATER, _LATER, _LATER))
    service = _service()
    await _pick(service, state)
    out = await _turn(service, state, "the overdue one")
    assert "overdue" in out.message.lower() and state["completed"] == []


# ── the kind's wiring ──


def test_the_kind_is_routed_by_the_one_dispatcher_and_registered_as_a_read():
    """Arch 6: through handle_group_answer_turn (no chat-module line). The landing is
    registered and writes nothing."""
    from services.intent_service.acceptance import declared_axes_for_workflow
    from services.shared_types import EffectClass

    assert occ.COMPLETE_COPY_KIND in GROUP_ANSWER_KINDS
    axes = declared_axes_for_workflow(occ.COMPLETE_COPY_WORKFLOW)
    assert axes is not None and axes[0] is EffectClass.READ


@pytest.mark.asyncio
async def test_the_landing_re_asks_the_same_question_and_writes_nothing(monkeypatch):
    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "the overdue one")
    record = _armed(service, state)["pending_action"]
    out = await occ.run_confirm_complete_overdue_copy_workflow(
        state["sid"], _USER, {"pending_action": record, "intent_service": service}
    )
    assert out["message"] == "Just so I get it right: " + _SAME_DAY
    assert _armed(service, state)["pending_action"]["todo_id"] == record["todo_id"]
    assert state["completed"] == []


@pytest.mark.asyncio
async def test_the_2737_seam_passes_the_question_unchanged(monkeypatch):
    """Arch's pin: the question leaves a whole turn exactly as asked, because the
    record is armed when the seam reads the reply."""
    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    ask = await _turn(service, state, "the overdue one")
    assert ask.message == _SAME_DAY
    assert "say it as a command" not in ask.message


def test_logs_carry_no_title_and_no_id(monkeypatch):
    """HOST: read the module's log calls; none passes the title or an id."""
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(occ))
    calls = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "logger"
    ]
    assert calls
    for call in calls:
        assert {k.arg for k in call.keywords} <= {
            "session_id",
            "overdue",
            "dated",
            "error_type",
            "kind",
        }
