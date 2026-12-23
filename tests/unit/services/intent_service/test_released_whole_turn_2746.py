"""Issue 2746, Arch's option E: the released turn, driven whole.

Arch's ruling (mail 01MABG128QAQE9D3XB0W1S35MF) and HOST's condition (mail
01MABGRZPZ6RQTEN6D02AHENJ4): a pin that drives ``process_intent`` with a real pending
question and two unresolved answers, publishes no routing record by hand, and fails if
the router consult is skipped.

Each test arms one of the four questions that release on a second miss (the delete
pick, the grouped confirm's ordinal, clear's verb question, one or all), answers it
twice with something it cannot bind, and reads the reply the person gets.

Layer: the real ``IntentService.process_intent``, the real pending-question handlers,
the real consult and the real floor. Replaced: the to-do service (a list in memory),
the classifier's result for the released turn (fixed to plain conversation), the router
model (``inversion_router.route`` returns a fixed decision and records who called it)
and the floor's model client (counts calls). It is not a served chat and calls no model.
"""

import sys
from types import SimpleNamespace

import pytest

from services.domain.models import Intent
from services.intent import intent_service as chat
from services.intent_service import conversation_context as cc
from services.intent_service import conversational_floor as cf
from services.intent_service import inversion_live as il
from services.intent_service import inversion_router as ir
from services.intent_service import released_question as rq
from services.shared_types import IntentCategory
from tests.unit.services.intent_service import test_clear_words_2741_2742 as clear_words
from tests.unit.services.intent_service import test_numbered_delete_always_asks_2675 as h
from tests.unit.services.intent_service import test_overdue_copy_clear_2735 as clear_harness
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401 fixtures
    service,
    todos,
)

LINE = "I've let that question go. Nothing has been changed."
TAIL = "If you want that, say it as a plain command."
MODEL_REPLY = "A reply the model wrote."

KINDS = ["pick", "ordinal confirm", "clear's verb question", "one or all"]
# Arch's ruling (mail 01MABGMVJQ000ZRXC8DWB506PP), fired by the 2026-12-21 run: the
# one-or-all question's released turn ends in code whatever the router answered.
ENDS_IN_CODE = {"one or all"}

ENV = "PIPER_INVERSION_LIVE_CATEGORIES"
# The questions are armed with a token that names no operation, so the turn harness's
# fixed classifier arms them and the consult dispatches nothing. The answers are then
# read under each of these: that token again, and the set the routing doc records
# (docs/internal/architecture/current/intent-routing-stack.md), in which the to-do
# operations are live. The 2026-12-21 measured run used the token alone, and a row
# that depended on dispatch was not measured for it.
ARMING_SET = "todos"
DOCUMENTED_SET = (
    "read_status,read_referent,read_synthesis,create_todo,create_reminder,read_strategic,"
    "read_temporal,delete_todo,read_floor,read_floor_2,read_canonical,read_portfolio,"
    "complete_todo"
)


class _Model:
    """Stands in for the floor's model client and counts calls."""

    def __init__(self):
        self.calls = 0

    async def complete(self, **kwargs):
        self.calls += 1
        return MODEL_REPLY


class _Router:
    """Stands in for the router model. ``from_consult`` lists the messages the turn's
    own consult sent; a pending-question handler's own read of the answer is a
    different caller and is not counted there."""

    def __init__(self, live_set):
        self.outcome = "none"
        self.operation = None
        self.from_consult = []
        self.all_calls = 0
        self.live_set = live_set

    async def route(self, message, session_state=None, **kwargs):
        self.all_calls += 1
        frame = sys._getframe(1)
        while frame is not None:
            if frame.f_code.co_name == "consult_inversion_live":
                self.from_consult.append(message)
                break
            frame = frame.f_back
        return ir.RoutingDecision(
            outcome=self.outcome,
            operation=self.operation,
            confidence=0.95,
            rationale="",
            args={},
        )


@pytest.fixture(autouse=True)
def _clean():
    """Issue 2786 added the write mark here. It is a context variable, and a test in
    another file that sets it outside a turn leaves it set for the rest of the run
    (``test_floor_category_write_2219``; found when 2786's pins failed in the whole
    suite and passed alone). The release line is not said on a marked turn, so every
    test using this fixture starts and ends with the mark taken."""
    from services.intent_service.floor_write_ask import take_marked_this_turn

    cc._conversation_contexts.clear()
    rq.take_released()
    take_marked_this_turn()
    il.publish_live_route_provenance(None)
    yield
    cc._conversation_contexts.clear()
    rq.take_released()
    take_marked_this_turn()
    il.publish_live_route_provenance(None)


@pytest.fixture(params=[ARMING_SET, DOCUMENTED_SET], ids=["no op live", "documented set"])
def router(monkeypatch, request):
    stub = _Router(request.param)
    monkeypatch.setattr(ir, "route", stub.route)
    monkeypatch.setenv(ENV, ARMING_SET)
    return stub


@pytest.fixture
def model(monkeypatch):
    stub = _Model()
    monkeypatch.setattr(cf.ConversationalFloor, "_get_llm_client", lambda self: stub)
    return stub


def _plain_conversation(monkeypatch, svc, message):
    """Fix the classifier's result for a turn nothing claimed: ordinary conversation.
    The router's answer, not this, is what the ending reads."""
    intent = Intent(
        category=IntentCategory.CONVERSATION,
        action="chat",
        original_message=message,
        confidence=0.9,
        context={"original_message": message},
    )

    async def _classify_multiple(msg, context=None, user_id=None, session_id=None):
        return SimpleNamespace(
            intents=[intent],
            is_multi_intent=False,
            has_greeting=False,
            has_substantive_intent=False,
            primary_intent=intent,
            secondary_intents=[],
        )

    monkeypatch.setattr(svc.intent_classifier, "classify_multiple", _classify_multiple)


async def _arm(kind, monkeypatch, svc, state):
    """Ask one of the four questions through real turns. Returns what the test needs:
    the service, the session and its user, an answer the question cannot bind, a check
    that a reply is the question again, and a read of what was written."""
    if kind == "clear's verb question":
        svc, cstate = await clear_words._to_verb_question(monkeypatch)
        return SimpleNamespace(
            svc=svc,
            sid=cstate["sid"],
            user=clear_harness._USER,
            miss="hmm",
            asked_again=lambda m: m == clear_words._REASK,
            written=lambda: cstate["completed"] + cstate["deleted"],
        )
    sid = h._session()
    state["todos"] = [h._todo(t) for t in ("review prs", "review prs", "review prs", "urgent task")]
    if kind == "pick":
        first = await h._say(monkeypatch, svc, sid, "delete a to-do")
        assert first.message.startswith("Which to-do should I delete?")
        miss, again = "purple", (lambda m: m.startswith("Still not sure which to-do you mean"))
    elif kind == "ordinal confirm":
        first = await h._say(
            monkeypatch, svc, sid, "delete review prs", router_targets=["name:review prs"]
        )
        question = 'Delete one of your 3 "review prs" to-dos? (yes/no)'
        assert first.message == question
        miss, again = "the ninth one", (lambda m: m == question)
    else:
        await h._say(monkeypatch, svc, sid, "show my to-dos", action="list_todos")
        first = await h._say(
            monkeypatch, svc, sid, "complete to-do 1", router_targets=["1"], action="complete_todo"
        )
        question = '"review prs" is on your list 3 times. Complete one, or all 3?'
        assert first.message == question
        miss, again = "the newest one", (lambda m: m == question)
    return SimpleNamespace(
        svc=svc,
        sid=sid,
        user=h._USER,
        miss=miss,
        asked_again=again,
        written=lambda: state["completed"] + state["deleted"],
    )


async def _answer(armed, monkeypatch):
    _plain_conversation(monkeypatch, armed.svc, armed.miss)
    return await armed.svc.process_intent(
        message=armed.miss, session_id=armed.sid, user_id=armed.user
    )


def _still_armed(armed):
    return armed.svc.workflow_offer_service.peek_pending_offer(armed.sid, user_id=armed.user)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_the_second_miss_reaches_the_router_and_code_ends_the_turn(
    monkeypatch, service, todos, router, model, kind
):
    armed = await _arm(kind, monkeypatch, service, todos)
    monkeypatch.setenv(ENV, router.live_set)
    router.from_consult.clear()

    first = await _answer(armed, monkeypatch)
    assert armed.asked_again(first.message)
    # The question is still open, so the consult stands down as it always did.
    assert router.from_consult == []
    assert _still_armed(armed) is not None

    second = await _answer(armed, monkeypatch)
    # Released: the consult ran on this message, its "none" is on the turn's record,
    # and the floor ended the turn in code.
    assert router.from_consult == [armed.miss]
    assert second.message == f"{LINE}\n\n{TAIL}"
    assert model.calls == 0
    assert armed.written() == []
    assert _still_armed(armed) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_a_released_turn_the_router_answers_clarify_ends_in_code_too(
    monkeypatch, service, todos, router, model, kind
):
    """Until 2026-12-21 a "clarify" left the reply to the floor model. Arch and CXO
    ruled the code ending for it on every kind (mails 01MACN0K3S0V87K1EDRD6Z25PD,
    01MACMXG0W9GBMNJP110EYDH1M): the model kept asking the closed question again."""
    armed = await _arm(kind, monkeypatch, service, todos)
    monkeypatch.setenv(ENV, router.live_set)
    await _answer(armed, monkeypatch)
    router.from_consult.clear()
    router.outcome = "clarify"

    second = await _answer(armed, monkeypatch)
    assert router.from_consult == [armed.miss]
    assert second.message == f"{LINE}\n\n{TAIL}"
    assert model.calls == 0
    assert armed.written() == []
    assert _still_armed(armed) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_a_real_question_as_the_second_answer_is_not_a_miss(
    monkeypatch, service, todos, router, model, kind
):
    """CXO's and Arch's landing condition (mails 01MACMXG0W9GBMNJP110EYDH1M,
    01MACQPGCJNZB8PCKMD06XQ477): a real question must not be counted as the second miss
    and ended in code. Each question's handler asks ``acceptance.evaluate_acceptance``
    first, and a state question (``is_state_question``) leaves the question open and
    the turn to normal routing: the pick (``delete_todo_pick.py``), clear's verb
    question (``reminder_clear.py``), one or all (``todo_line_pick.py``), and the
    grouped confirm at the chat module's offer seam."""
    armed = await _arm(kind, monkeypatch, service, todos)
    monkeypatch.setenv(ENV, router.live_set)
    first = await _answer(armed, monkeypatch)
    assert armed.asked_again(first.message)
    router.from_consult.clear()
    question = "what's the oldest one?"
    _plain_conversation(monkeypatch, armed.svc, question)

    out = await armed.svc.process_intent(message=question, session_id=armed.sid, user_id=armed.user)

    assert _still_armed(armed) is not None  # the question is still open
    assert LINE not in out.message and TAIL not in out.message
    assert MODEL_REPLY in out.message and model.calls == 1
    assert armed.written() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_with_the_old_armed_rule_the_consult_is_skipped_and_the_ending_never_fires(
    monkeypatch, service, todos, router, model, kind
):
    """What the turn did before option E, kept as a test so the pins above are known to
    depend on the consult: with the consult told "armed" on every turn that popped a
    question, the router is not asked, no record exists and the model writes the reply."""
    monkeypatch.setattr(chat, "armed_turn", lambda offer, dropped: offer is not None or dropped)
    armed = await _arm(kind, monkeypatch, service, todos)
    monkeypatch.setenv(ENV, router.live_set)
    await _answer(armed, monkeypatch)
    router.from_consult.clear()

    second = await _answer(armed, monkeypatch)
    assert router.from_consult == []
    if kind in ENDS_IN_CODE:  # its ending does not wait for the router
        assert second.message == f"{LINE}\n\n{TAIL}"
        assert model.calls == 0
    else:
        assert second.message == f"{LINE}\n\n{MODEL_REPLY}"
        assert model.calls == 1


@pytest.mark.asyncio
async def test_no_live_set_means_no_router_call_and_the_floor_answers(
    monkeypatch, service, todos, router, model
):
    """With the live set empty the consult does no work, so the ending cannot fire and
    the released turn is answered as it was before this change."""
    monkeypatch.delenv(ENV)
    armed = await _arm("ordinal confirm", monkeypatch, service, todos)
    await _answer(armed, monkeypatch)

    second = await _answer(armed, monkeypatch)
    assert router.all_calls == 0
    assert second.message == f"{LINE}\n\n{MODEL_REPLY}"
    assert model.calls == 1
