"""Issue 2769: a list asked for on clear's first-clear verb question is the list
operation's reply.

Served on beta 2026-12-21 (Web's read for issue 2757): ``clear the call mom todos``
armed the first-clear verb question ("Before I touch these ..."). After one answer it
could not read, ``show my to-dos`` got a model-written list of 5 of 29 rows ending
"still waiting on your answer", and the next ``yes`` was told nothing was waiting.

Cause: that question is ``reminder_clear``'s own (no ``clear_todos_resolver`` marker).
A turn it does not read as an answer goes to ``_reask_verb_question_if_unrecognized``,
whose command-shaped exit returned ``None`` with no router read and no mark. The live
consult stood down, because the turn had popped a question, and the conversation model
wrote the reply. Issues 2755 and 2757 fixed this for five other question kinds.

Now that exit asks the router, with the pick-target path's call and carrier, and marks
a READ it names. No release line (CXO's rule for a verb question).

Layer: the real ``IntentService.process_intent``, the real question handler, the real
consult and floor. Replaced: the to-do service (a list in memory), the preference
store, the classifier's result, the router model (records who asked) and the floor's
model client (counts calls). Not a served chat; no model is called.
"""

from types import SimpleNamespace

import pytest

from services.intent_service import released_question as rq
from services.intent_service import reminder_clear as rc
from tests.unit.services.intent_service.test_open_question_read_claim_2755 import (  # noqa: F401
    ASK,
    _ask,
    router,
)
from tests.unit.services.intent_service.test_released_whole_turn_2746 import (  # noqa: F401
    ARMING_SET,
    ENV,
    LINE,
    MODEL_REPLY,
    TAIL,
    _clean,
    model,
)

# The fixtures below are used by name in the tests' arguments.
from tests.unit.services.intent_service.test_reminder_clear_verb_1605 import (  # noqa: F401
    _USER,
    _stub_classification,
    live_service,
    pref_store,
    todo_boundary,
    variant_one_question,
)

FIRST = "clear my reminders"
REASK = (
    "I didn't catch that as an answer — nothing has been changed. "
    "For these reminders: mark them done, or delete them?"
)


async def _arm(monkeypatch, service, sid):
    """Ask the first-clear verb question through a real turn, as 1605's pins do."""
    monkeypatch.setenv(ENV, ARMING_SET)
    _stub_classification(monkeypatch, service, FIRST, "complete_todo")
    out = await service.process_intent(message=FIRST, session_id=sid, user_id=_USER)
    assert out.message.endswith(variant_one_question()), out.message
    armed = SimpleNamespace(svc=service, sid=sid, user=_USER)
    record = _still_armed(armed)
    assert record["pending_action"]["kind"] == rc.CLEAR_VERB_QUESTION_KIND
    # the kind under test: reminder_clear's own handler, not clear_todos' resolver
    assert not record["pending_action"].get("clear_todos_resolver")
    return armed


def _still_armed(armed):
    return armed.svc.workflow_offer_service.peek_pending_offer(armed.sid, user_id=armed.user)


def _nothing_written(state):
    return state["completed"] == [] and state["deleted"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("missed_first", [False, True], ids=["at once", "after one miss"])
async def test_a_list_asked_for_on_the_first_clear_question_is_the_list_operations_reply(
    monkeypatch, live_service, pref_store, todo_boundary, router, model, missed_first
):
    armed = await _arm(monkeypatch, live_service, f"2769-list-{missed_first}")
    if missed_first:
        # Web's chat: one answer the question cannot read, and it is asked again
        router.handler = router.consult = ("none", None, {})
        again = await _ask(armed, monkeypatch, router, message="the overdue one")
        assert again.message == REASK
        assert _still_armed(armed) is not None
        router.handler = router.consult = ("operation", "list_todos_query", {})
        router.from_handler.clear()
        router.from_consult.clear()

    out = await _ask(armed, monkeypatch, router)

    assert router.from_handler == [ASK]  # the question's exit asked the router
    assert router.from_consult == [ASK]  # so the live consult ran on the turn
    assert model.calls == 0, out.message  # the conversation model wrote nothing
    assert MODEL_REPLY not in out.message
    assert (out.intent_data or {}).get("action") == "list_todos_query", out.intent_data
    assert LINE not in out.message and TAIL not in out.message  # a verb question: no line
    assert "still waiting" not in out.message
    assert _still_armed(armed) is None
    assert _nothing_written(todo_boundary)


@pytest.mark.asyncio
async def test_yes_after_the_list_closed_the_question_writes_nothing(
    monkeypatch, live_service, pref_store, todo_boundary, router, model
):
    armed = await _arm(monkeypatch, live_service, "2769-yes")
    await _ask(armed, monkeypatch, router)
    router.handler = router.consult = ("none", None, {})

    await _ask(armed, monkeypatch, router, message="yes")

    assert _nothing_written(todo_boundary)
    assert _still_armed(armed) is None


@pytest.mark.asyncio
async def test_a_write_the_router_names_at_that_exit_is_not_marked(
    monkeypatch, live_service, pref_store, todo_boundary, router, model
):
    """The mark is for a READ only. A write named by the question's own read sets
    nothing, the consult stands down as before, and nothing is written."""
    armed = await _arm(monkeypatch, live_service, "2769-write")
    router.handler = ("operation", "delete_todo", {"targets": ["1"]})

    out = await _ask(armed, monkeypatch, router, message="delete the first one")

    assert router.from_consult == []
    assert _nothing_written(todo_boundary), out.message


@pytest.mark.asyncio
async def test_a_verb_answer_asks_no_router(
    monkeypatch, live_service, pref_store, todo_boundary, router, model
):
    """An answer the question reads is bound as before, with no router call. Issue
    2790: over two rows the bound answer asks complete's yes/no and writes nothing."""
    armed = await _arm(monkeypatch, live_service, "2769-answer")

    out = await _ask(armed, monkeypatch, router, message="mark them done")

    assert router.from_handler == []
    assert out.message == 'Complete 2 reminders: "Review the PR" and "Call the vendor"? (yes/no)'
    assert todo_boundary["completed"] == [] and todo_boundary["deleted"] == []


@pytest.mark.asyncio
async def test_without_the_mark_the_model_writes_the_list(
    monkeypatch, live_service, pref_store, todo_boundary, router, model
):
    """Reversal: with the exit's mark switched off, the turn is what beta served."""
    monkeypatch.setattr(rc, "note_read_claimed", lambda op: None)
    armed = await _arm(monkeypatch, live_service, "2769-reversal")

    out = await _ask(armed, monkeypatch, router)

    assert router.from_handler == [ASK]
    assert router.from_consult == []
    # Issue 2786: a model-written reply after a dropped write question opens with the line.
    assert out.message == f"{LINE}\n\n{MODEL_REPLY}" and model.calls == 1


def test_this_file_reads_the_router_in_one_place_and_marks_there():
    """Both of this file's questions go through one helper: one router read with the
    category its caller names (the delete carrier's), marked in the same function. It is not a miss, so the
    helper says no release line."""
    import inspect

    whole = inspect.getsource(rc)
    assert whole.count("await read_op_claims_turn(") == 1
    helper = inspect.getsource(rc._router_read_marked)
    assert helper.count("await read_op_claims_turn(") == 1
    assert "carrier_category=carrier_category" in helper
    assert helper.count("note_read_claimed(read_op)") == 1
    assert "note_released" not in helper
    exit_ = inspect.getsource(rc._mark_a_read_the_router_names)
    assert exit_.count("await _router_read_marked(") == 1
    assert 'carrier_category=registry_category_for("delete_todo")' in exit_
    assert "note_released" not in exit_
    assert rq.read_claimed_this_turn() is False
