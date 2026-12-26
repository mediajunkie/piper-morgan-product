"""Issue 2755: a READ asked for while a question is open gets the operation's reply.

Served on beta 2026-12-21 (Web): with a delete pick open, "show my to-dos" got a list the
conversation model wrote (5 of 29 rows, "I don't have the full 29 in front of me right
now"). The pick's own router read named the list operation and released the pick, then
the live consult stood down because the turn had popped a question, and the operation
was dropped.

Arch's mechanism (mail 01MACNWP411RP20VD83BP4G9VJ): the handler marks the turn, the
consult runs, and the operation the router names goes through every normal gate. No
release line: it is not a miss. HOST's conditions (mail 01MACPB1M46VE7G5P9BGW3Y08X) are
pinned here: the mark is set for a registered READ only, and a write the consult names
on such a turn still meets its own confirm.

Layer: the real ``IntentService.process_intent``, the real handlers, consult and floor,
as in ``test_released_whole_turn_2746``. Replaced: the to-do service, the classifier's
result for the measured turn, the router model and the floor's model client. Not a
served chat; no model is called.
"""

import inspect
import sys

import pytest

from services.intent_service import inversion_live as il
from services.intent_service import inversion_router as ir
from services.intent_service import released_question as rq
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401 fixtures
    service,
    todos,
)
from tests.unit.services.intent_service.test_released_whole_turn_2746 import (  # noqa: F401 fixtures
    ARMING_SET,
    DOCUMENTED_SET,
    ENV,
    LINE,
    MODEL_REPLY,
    TAIL,
    _arm,
    _clean,
    _plain_conversation,
    _still_armed,
    model,
)

ASK = "show my to-dos"
# The two questions in this harness whose handler asks the router about an answer it
# cannot bind (``inversion_live.read_op_claims_turn``). The other two callers of that
# read, the reminder clear's pick and the first-contact question, are pinned at their
# handlers below. Two questions lose "show my to-dos" another way and are NOT fixed by
# this mark (reported to Arch for a ruling, 2026-12-21): clear's verb question releases
# through ``armed_turn_consult.classify_armed_reply``, and the grouped confirm drops
# with no router read at all.
KINDS = ["pick", "one or all"]


class _Router:
    """The router model. ``handler`` answers a pending question's own read of the
    message, ``consult`` answers the turn's live consult; each is (outcome, operation,
    args)."""

    def __init__(self):
        self.measuring = False  # the turns that arm the question get "none"
        self.handler = ("operation", "list_todos_query", {})
        self.consult = ("operation", "list_todos_query", {})
        self.from_handler = []
        self.from_consult = []

    async def route(self, message, session_state=None, **kwargs):
        if not self.measuring:
            return ir.RoutingDecision(
                outcome="none", operation=None, confidence=0.95, rationale="", args={}
            )
        who = "handler"
        frame = sys._getframe(1)
        while frame is not None:
            if frame.f_code.co_name == "consult_inversion_live":
                who = "consult"
                break
            frame = frame.f_back
        (self.from_consult if who == "consult" else self.from_handler).append(message)
        outcome, operation, args = self.consult if who == "consult" else self.handler
        return ir.RoutingDecision(
            outcome=outcome, operation=operation, confidence=0.95, rationale="", args=dict(args)
        )


@pytest.fixture
def router(monkeypatch):
    stub = _Router()
    monkeypatch.setattr(ir, "route", stub.route)
    monkeypatch.setenv(ENV, ARMING_SET)
    return stub


async def _ask(armed, monkeypatch, router, message=ASK):
    """The measured turn, under the live set the routing doc records."""
    monkeypatch.setenv(ENV, DOCUMENTED_SET)
    router.measuring = True
    _plain_conversation(monkeypatch, armed.svc, message)
    return await armed.svc.process_intent(message=message, session_id=armed.sid, user_id=armed.user)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_a_list_asked_for_on_an_open_question_is_the_list_operations_reply(
    monkeypatch, service, todos, router, model, kind
):
    armed = await _arm(kind, monkeypatch, service, todos)

    out = await _ask(armed, monkeypatch, router)

    assert router.from_handler == [ASK]  # the question's own read took the turn
    assert router.from_consult == [ASK]  # and the consult ran on it
    assert model.calls == 0, out.message  # the conversation model wrote nothing
    assert MODEL_REPLY not in out.message
    assert (out.intent_data or {}).get("action") == "list_todos_query", out.intent_data
    assert LINE not in out.message and TAIL not in out.message  # not a miss
    assert _still_armed(armed) is None
    assert armed.written() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_after_one_miss_the_list_is_still_the_operations_reply(
    monkeypatch, service, todos, router, model, kind
):
    """Web's served turn: the question, one answer it cannot bind, then the list."""
    armed = await _arm(kind, monkeypatch, service, todos)
    _plain_conversation(monkeypatch, armed.svc, armed.miss)
    first = await armed.svc.process_intent(
        message=armed.miss, session_id=armed.sid, user_id=armed.user
    )
    assert armed.asked_again(first.message)

    out = await _ask(armed, monkeypatch, router)

    assert router.from_consult == [ASK]
    assert model.calls == 0, out.message
    assert (out.intent_data or {}).get("action") == "list_todos_query", out.intent_data
    assert LINE not in out.message
    assert _still_armed(armed) is None
    assert armed.written() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_a_write_the_consult_names_on_a_read_claimed_turn_writes_nothing(
    monkeypatch, service, todos, router, model, kind
):
    """HOST's condition 2: the two reads differ. The question's read says READ, the
    consult's says delete. The delete meets its own gate; nothing is written on this
    turn."""
    armed = await _arm(kind, monkeypatch, service, todos)
    router.consult = ("operation", "delete_todo", {"targets": ["1"]})

    out = await _ask(armed, monkeypatch, router)

    assert router.from_consult == [ASK]
    assert armed.written() == [], out.message
    assert "Deleted" not in out.message and "Done" not in out.message


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_a_read_claim_the_consult_answers_none_goes_to_the_floor_with_no_line(
    monkeypatch, service, todos, router, model, kind
):
    """The consult disagrees and names nothing. Nothing was released by a miss, so code
    ends nothing and says no release line; the floor answers."""
    armed = await _arm(kind, monkeypatch, service, todos)
    router.consult = ("none", None, {})

    out = await _ask(armed, monkeypatch, router)

    assert router.from_consult == [ASK]
    assert out.message == MODEL_REPLY
    assert model.calls == 1
    assert armed.written() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_without_the_mark_the_operation_is_dropped(
    monkeypatch, service, todos, router, model, kind
):
    """The reversal: with the mark off this is the served defect. The consult does not
    run and the conversation model writes the reply."""
    monkeypatch.setattr(rq, "note_read_claimed", lambda operation: None)
    for name in ("delete_todo_pick", "todo_line_pick"):
        module = sys.modules[f"services.intent_service.{name}"]
        monkeypatch.setattr(module, "note_read_claimed", lambda operation: None)
    armed = await _arm(kind, monkeypatch, service, todos)

    out = await _ask(armed, monkeypatch, router)

    assert router.from_handler == [ASK]
    assert router.from_consult == []
    assert out.message == MODEL_REPLY and model.calls == 1


# ── The other two callers, at their handlers ─────────────────────────────────────


@pytest.mark.asyncio
async def test_the_first_contact_question_marks_a_read_it_releases_on(monkeypatch):
    """The interview question is a pending offer too, so the consult stood down on its
    turn in the same way (Arch asked; mail 01MACNWP411RP20VD83BP4G9VJ)."""
    from uuid import uuid4

    from services.intent_service.first_contact import (
        build_ftux_interview_offer,
        handle_ftux_interview_turn,
    )
    from tests.unit.services.intent_service.test_ftux_interview_1688 import (
        _fresh_session,
        _intent_service_mock,
    )

    monkeypatch.setenv(ENV, "read_status")

    async def _route(message, session_state=None, **kwargs):
        return ir.RoutingDecision(
            outcome="operation", operation="list_reminders_query", confidence=0.95
        )

    monkeypatch.setattr(ir, "route", _route)
    user_id = str(uuid4())
    offer = build_ftux_interview_offer(user_id)
    assert rq.armed_turn(offer, False) is True

    turn = await handle_ftux_interview_turn(
        offer,
        "list my reminders",
        session_id=_fresh_session(user_id),
        user_id=user_id,
        intent_service=_intent_service_mock(),
    )

    assert turn is None
    assert rq.armed_turn(offer, False) is False


def test_every_handler_that_reads_the_router_marks_before_it_releases():
    """Six handlers ask the router about an answer they cannot bind (the fifth, the
    grouped delete confirm, since issue 2757; the sixth, the overdue-line offer, since
    issue 2808). Each must mark the turn between that
    read and the ``return None`` that releases the question. Issue 2771 adds one more
    caller, the read at the drop in ``process_intent``, which marks the same way and
    is held to one call site by its own pin
    (``test_dropped_question_read_2771.py``). Another caller fails this until it is
    added here and marks too."""
    import pathlib
    import subprocess

    root = pathlib.Path(__file__).resolve().parents[4]
    found = subprocess.run(
        ["git", "grep", "-l", "await read_op_claims_turn(", "--", "services"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert sorted(found) == [
        "services/intent_service/delete_todo_pick.py",
        "services/intent_service/first_contact.py",
        "services/intent_service/grouped_confirm_ordinal.py",
        "services/intent_service/overdue_line_offer.py",  # issue 2808
        "services/intent_service/released_question.py",  # issue 2771: the read at the drop
        "services/intent_service/reminder_clear.py",
        "services/intent_service/todo_line_pick.py",
    ]
    for path in found:
        source = (root / path).read_text()
        assert source.count("await read_op_claims_turn(") == 1, path
        after_read = source.split("await read_op_claims_turn(", 1)[1]
        release = after_read.split("return None", 1)[0]
        assert "if read_op is not None:" in release, path
        assert "note_read_claimed(read_op)" in release, path


# ── The mark itself (HOST's condition 1) ─────────────────────────────────────────


def test_the_mark_is_set_for_a_registered_read_only():
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.shared_types import EffectClass

    entries = get_action_workflows()
    assert entries["list_todos_query"].effect is EffectClass.READ
    assert entries["delete_todo"].effect is not EffectClass.READ

    rq.note_read_claimed("list_todos_query")
    assert rq.armed_turn({"kind": "any"}, False) is False

    rq.take_released()
    for not_a_read in ("delete_todo", "close_issue", "no_such_operation", "", None):
        rq.note_read_claimed(not_a_read)
        assert rq.armed_turn({"kind": "any"}, False) is True, not_a_read


def test_the_mark_is_cleared_with_the_turn_and_is_not_a_release():
    rq.note_read_claimed("list_todos_query")
    assert rq.released_this_turn() is False
    il.publish_live_route_provenance(None)
    assert rq.released_turn_tail("s") is None  # code never ends a read-claimed turn
    assert rq.take_released() is False  # no release line is owed
    assert rq.armed_turn({"kind": "any"}, False) is True  # cleared


def test_an_offer_that_belonged_to_someone_else_still_stands_down():
    rq.note_read_claimed("list_todos_query")
    assert rq.armed_turn({"kind": "any"}, True) is True


def test_a_failed_lookup_leaves_the_turn_unmarked(monkeypatch):
    from services.intent_service import workflow_dispatcher as wd

    def boom():
        raise RuntimeError("no registry")

    monkeypatch.setattr(wd, "get_action_workflows", boom)
    rq.note_read_claimed("list_todos_query")
    assert rq.armed_turn({"kind": "any"}, False) is True


def test_the_mark_takes_the_operation_name_and_nothing_else():
    """HOST's line: no message text, no ids. One argument, the operation's name, which
    is looked up and not kept."""
    assert list(inspect.signature(rq.note_read_claimed).parameters) == ["operation"]
    source = inspect.getsource(rq.note_read_claimed)
    code = source.split('"""')[2]
    assert "_read_claimed.set(True)" in code
    assert "session" not in code and "message" not in code and "user" not in code
