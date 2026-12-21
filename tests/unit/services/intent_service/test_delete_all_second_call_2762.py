"""Issue 2762: after a shown list, ``delete all of them`` reaches the one-at-a-time
delete list (Arch's ruling, mail 01MACN0K3S0V87K1EDRD6Z25PD).

Served 2026-12-21 (beta ``3592bc9f85``): after ``show my to-dos``, ``delete all of
them`` got ``That's 29 open to-dos.``, a sentence the conversation model wrote. Run 3
measured why: the router's first read is "clarify"; the second call made after a
clarify with a list in scope (ADR-083 D5) names ``delete_todo`` with the target
``all``; that call accepted positions only, so the clarify stood and the turn went to
the model.

Drives the REAL ``IntentService.process_intent``. Replaced: the router model (it
answers "clarify" to the main call and, when the call carries the shown-list fact,
whatever the test sets), the classifier's result (ordinary conversation, so only the
consult can name the delete), the conversation model, and the to-do store. What the
real router answers is a measured read, not this file.
"""

import pytest

from services.intent_service import conversation_context as cc
from services.intent_service import conversational_floor as cf
from services.intent_service import inversion_live as il
from services.intent_service import inversion_router as ir
from services.intent_service import list_consult as lc
from services.intent_service import released_question as rq
from tests.unit.services.intent_service import test_numbered_delete_always_asks_2675 as h
from tests.unit.services.intent_service import test_released_whole_turn_2746 as turn

# The two names below are pytest fixtures, used by name in the tests' arguments.
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    service,
    todos,
)

MODEL_REPLY = "A reply the model wrote."
DELETE_LIST_HEAD = "I can delete one to-do at a time for now."


class _Router:
    """ "clarify" for the main call; ``second`` when the call carries the list fact."""

    def __init__(self):
        self.second = ("operation", "delete_todo", {"targets": ["all"]})
        self.blocks = []

    async def route(self, message, session_state=None, **kwargs):
        block = getattr(session_state, "state_block", None) or ""
        self.blocks.append(block)
        if "LAST LIST SHOWN" not in block:
            return ir.RoutingDecision(
                outcome="clarify", operation=None, confidence=0.3, rationale="", args={}
            )
        outcome, operation, args = self.second
        return ir.RoutingDecision(
            outcome=outcome, operation=operation, confidence=0.95, rationale="", args=args
        )


class _Model:
    def __init__(self):
        self.calls = 0

    async def complete(self, **kwargs):
        self.calls += 1
        return MODEL_REPLY


@pytest.fixture(autouse=True)
def _clean():
    cc._conversation_contexts.clear()
    rq.take_released()
    il.publish_live_route_provenance(None)
    yield
    cc._conversation_contexts.clear()
    rq.take_released()
    il.publish_live_route_provenance(None)


@pytest.fixture
def router(monkeypatch):
    stub = _Router()
    monkeypatch.setattr(ir, "route", stub.route)
    monkeypatch.setenv(turn.ENV, turn.DOCUMENTED_SET)
    return stub


@pytest.fixture
def model(monkeypatch):
    stub = _Model()
    monkeypatch.setattr(cf.ConversationalFloor, "_get_llm_client", lambda self: stub)
    return stub


def _twelve(state):
    state["todos"] = [h._todo(f"item {i}") for i in range(1, 13)]


async def _after_the_list(monkeypatch, service, todos, router, message):
    """``show my to-dos`` as a real turn, then the message. The second call is made only
    when the list was shown in the exchange right before (ADR-083 D3a), which a list
    recorded by hand is not."""
    _twelve(todos)
    sid = h._session()
    shown = await h._say(monkeypatch, service, sid, "show my to-dos", action="list_todos")
    assert shown.message.startswith("You have 12 open to-dos."), shown.message
    router.blocks.clear()
    turn._plain_conversation(monkeypatch, service, message)
    return await service.process_intent(message=message, session_id=sid, user_id=h._USER)


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["delete all of them", "delete them all"])
async def test_delete_all_after_a_shown_list_reaches_the_delete_list(
    monkeypatch, service, todos, router, model, message
):
    out = await _after_the_list(monkeypatch, service, todos, router, message)
    assert out.message.splitlines()[0].startswith(DELETE_LIST_HEAD)
    assert "…and 2 more." in out.message
    assert todos["deleted"] == [] and todos["completed"] == []
    assert model.calls == 0
    # One main call without the list fact, then the one second call with it.
    assert [("LAST LIST SHOWN" in b) for b in router.blocks] == [False, True]


@pytest.mark.asyncio
async def test_with_the_old_rule_the_clarify_stands_and_the_list_is_not_reached(
    monkeypatch, service, todos, router, model
):
    """The reversal: "all" not accepted, as before this change."""
    monkeypatch.setattr(lc, "names_the_whole_list", lambda operation, targets: False)
    out = await _after_the_list(monkeypatch, service, todos, router, "delete all of them")
    assert not out.message.startswith(DELETE_LIST_HEAD)
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_complete_all_keeps_the_clarify(monkeypatch, service, todos, router, model):
    """Only the delete names the whole list. ``complete all of them`` keeps today's
    outcome: the clarify stands and nothing is completed."""
    router.second = ("operation", "complete_todo", {"targets": ["all"]})
    out = await _after_the_list(monkeypatch, service, todos, router, "complete all of them")
    assert not out.message.startswith(DELETE_LIST_HEAD)
    assert todos["completed"] == [] and todos["deleted"] == []


@pytest.mark.asyncio
async def test_with_no_list_shown_there_is_no_second_call(
    monkeypatch, service, todos, router, model
):
    _twelve(todos)
    message = "delete all of them"
    turn._plain_conversation(monkeypatch, service, message)
    out = await service.process_intent(message=message, session_id=h._session(), user_id=h._USER)
    assert not out.message.startswith(DELETE_LIST_HEAD)
    assert all("LAST LIST SHOWN" not in b for b in router.blocks)
    assert todos["deleted"] == []
