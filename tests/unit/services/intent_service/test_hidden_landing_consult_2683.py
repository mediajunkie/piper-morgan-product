"""Issue 2683: a turn the router answered NONE, landing on a hidden project-to-do entry,
gets one more router call with the person's stored project names before the
"which project?" question is armed.

Arch's ruling (2026-12-30, issue comment 8242004989; mails 01MB4ZBTTG84N13HA5P0M6AWXM
and 01MB50W5FCQ778HEEJ7D59VWX2):
1. the trigger is the landing on ``list_project_todos`` / ``list_todos_by_project``
   after a router NONE, not every NONE;
2. the 2425 consult is reused whole (fact line, ceiling, ``accepted_project``, the
   warning-level line with a distinct ``trigger`` field);
3. on acceptance, that project's open to-dos through 2301's render, the project
   re-checked under the turn's principal; anything else leaves today's question
   unchanged, byte for byte;
4. it is a read: nothing is written and nothing new is armed.

LAYER: the consult function and the handler entry through their own functions, with the
router call, the snapshot, the project read and the todo service each replaced at one
seam. No model call, no database.
DENOMINATOR: scope (no record, routed live, CLARIFY, sub-threshold, NONE); acceptance
(the read, stored spelling; a write; another operation; clarify; none; error; two
stored matches; a name past the ones shown; a raising call; no projects); the block
sent; the log line's ``trigger``; the handler for both hidden names (accepted, kept,
out of scope, no message, a project gone at the re-check, a failed re-check); nothing
written or armed on acceptance; the 2425 trigger's acceptance set unchanged.
"""

import asyncio
import types
from contextlib import contextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import OperationalError
from structlog.testing import capture_logs

from services.domain.models import Intent
from services.intent_service import inversion_live, inversion_router, snapshot_assembly
from services.intent_service import project_consult as pc
from services.intent_service import project_todos_read as ptr
from services.intent_service import todo_project_attach as attach
from services.intent_service.inversion_router import RoutingDecision
from services.intent_service.inversion_router import SessionSnapshot as RouterSnapshot
from services.intent_service.session_snapshot import SessionSnapshot
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.shared_types import IntentCategory

USER = "26830000-0000-4000-8000-000000002683"
MSG = "please show me the to-dos in my Launch project"
BOTH = list(ptr.CLASSIFIER_ACTION_NAMES)
QUESTION_TWO = (
    "Which project's to-dos do you want? Your projects: Launch, Harbor Pilot. "
    "Tell me the name and I'll show them."
)


def _project(pid, name):
    return types.SimpleNamespace(id=pid, name=name, created_at=None)


TWO = [_project("p-1", "Launch"), _project("p-2", "Harbor Pilot")]


def _decision(outcome="operation", operation="list_todos_query", args=None):
    return RoutingDecision(
        outcome=outcome,
        operation=operation if outcome == "operation" else None,
        args=args if args is not None else {},
        confidence=0.9,
        llm_calls=1,
    )


NAMES_LAUNCH = _decision(args={"project": "launch"})
# A write the 2425 trigger DOES accept on its own message (asserted below), so the
# cases that refuse it here show the hidden landing's narrower set, not a bad write.
WRITE_MSG = "add book venue to my launch project"
WRITE = _decision(operation="create_todo", args={"project": "launch", "text": "book venue"})


@contextmanager
def _provenance(record):
    """This turn's routing record, as the live consult would have published it."""
    inversion_live.publish_live_route_provenance(record)
    try:
        yield
    finally:
        inversion_live.publish_live_route_provenance(None)


def _none_record(**over):
    fields = dict(routed_live=False, reason="router_none", confidence=0.9)
    fields.update(over)
    return inversion_live.LiveRouteProvenance(**fields)


def _consult(second, projects=TWO, message=MSG, record="none", block=""):
    calls = []

    async def route(message, session_state=None, **kw):
        calls.append(getattr(session_state, "state_block", None))
        if isinstance(second, Exception):
            raise second
        return second

    async def read(user_id):
        return projects

    async def run():
        with _provenance(_none_record() if record == "none" else record):
            return await pc.consult_projects_on_hidden_landing(
                message,
                block,
                route=route,
                router_snapshot=RouterSnapshot,
                llm_service=None,
                grammar=None,
                user_id=USER,
                session_id="s",
                read_projects=read,
            )

    return asyncio.run(run()), calls


# -- scope ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "record,expected",
    [
        (None, False),
        (inversion_live.LiveRouteProvenance(routed_live=True, reason=None), False),
        (_none_record(reason="router_clarify"), False),
        (_none_record(reason="sub_threshold"), False),
        (_none_record(reason="armed_snapshot"), False),
        (_none_record(), True),
    ],
)
def test_only_a_router_none_turn_is_in_scope(record, expected):
    with _provenance(record):
        assert pc.hidden_landing_in_scope() is expected


@pytest.mark.parametrize(
    "record",
    [
        None,
        inversion_live.LiveRouteProvenance(routed_live=True, reason=None),
        _none_record(reason="router_clarify"),
    ],
)
def test_out_of_scope_makes_no_call(record):
    result, calls = _consult(NAMES_LAUNCH, record=record)
    assert result is None
    assert calls == []


# -- acceptance ----------------------------------------------------------------------


def test_the_read_naming_one_stored_project_returns_the_stored_spelling():
    result, calls = _consult(NAMES_LAUNCH)
    assert result == "Launch"
    assert len(calls) == 1


def test_the_block_sent_is_the_main_block_plus_the_fact_line():
    _, calls = _consult(NAMES_LAUNCH, block="MAIN BLOCK")
    assert calls == ['MAIN BLOCK\nSTORED PROJECTS: "Harbor Pilot", "Launch"']


@pytest.mark.parametrize(
    "second",
    [
        _decision(operation="list_completed_todos", args={"project": "Launch"}),
        _decision(operation="get_project_status", args={"project": "Launch"}),
        _decision(args={}),
        _decision(args={"project": ""}),
        _decision(args={"project": "Lighthouse"}),
        _decision(args={"project": "Laun"}),
        _decision(outcome="clarify"),
        _decision(outcome="none"),
        _decision(outcome="error"),
        RuntimeError("provider down"),
        asyncio.TimeoutError(),
    ],
)
def test_anything_else_returns_none(second):
    result, calls = _consult(second)
    assert result is None
    assert len(calls) == 1


def test_a_write_the_clarify_trigger_accepts_is_refused_here():
    assert pc.accepted_project(WRITE, TWO, WRITE_MSG) == "Launch"
    result, calls = _consult(WRITE, message=WRITE_MSG)
    assert result is None
    assert len(calls) == 1


def test_a_name_two_stored_projects_share_returns_none():
    projects = TWO + [_project("p-3", "LAUNCH")]
    result, _ = _consult(NAMES_LAUNCH, projects=projects)
    assert result is None


def test_a_stored_name_past_the_ones_shown_returns_none():
    projects = [_project(f"p-{i}", f"Alpha {i:02d}") for i in range(pc.MAX_PROJECT_NAMES)]
    projects.append(_project("p-z", "Zulu"))
    result, _ = _consult(_decision(args={"project": "Zulu"}), projects=projects)
    assert result is None


@pytest.mark.parametrize("projects", [[], None])
def test_no_projects_makes_no_call(projects):
    result, calls = _consult(NAMES_LAUNCH, projects=projects)
    assert result is None
    assert calls == []


def test_the_log_line_names_the_trigger_and_no_project_or_message_text():
    with capture_logs() as logs:
        _consult(NAMES_LAUNCH)
        _consult(_decision(outcome="none"))
    lines = [e for e in logs if e["event"] == "inversion_live_project_consult"]
    assert [(e["trigger"], e["outcome"], e["log_level"]) for e in lines] == [
        ("hidden_landing", "accepted", "warning"),
        ("hidden_landing", "kept", "warning"),
    ]
    for e in lines:
        assert "Launch" not in repr(e) and "launch" not in repr(e)
        assert MSG not in repr(e)


def test_the_clarify_trigger_still_accepts_its_write_and_logs_its_own_trigger():
    """The 2425 trigger's acceptance set is unchanged by the shared body."""
    clarify = _decision(outcome="clarify")

    async def route(message, session_state=None, **kw):
        return WRITE

    async def read(user_id):
        return TWO

    with capture_logs() as logs:
        result = asyncio.run(
            pc.consult_projects_on_clarify(
                WRITE_MSG,
                clarify,
                "",
                route=route,
                router_snapshot=RouterSnapshot,
                llm_service=None,
                grammar=None,
                user_id=USER,
                session_id="s",
                read_projects=read,
            )
        )
    assert result.operation == "create_todo"
    assert result.args["project"] == "Launch"
    assert [e["trigger"] for e in logs if e["event"] == "inversion_live_project_consult"] == [
        "clarify"
    ]
    assert pc.CONSULT_OPERATIONS == frozenset({"create_todo", "list_todos_query"})
    assert pc.HIDDEN_LANDING_OPERATIONS == frozenset({"list_todos_query"})


# -- the handler ---------------------------------------------------------------------


def _todo(tid, text):
    return types.SimpleNamespace(
        id=tid, text=text, priority="medium", completed=False, status="pending"
    )


def _handlers(by_project):
    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    reads = []

    async def list_todos(**kwargs):
        reads.append(kwargs)
        return by_project.get(kwargs.get("project_id"), [])

    h.todo_service = MagicMock()
    h.todo_service.list_todos = AsyncMock(side_effect=list_todos)
    h._remember_todo_list_lines = MagicMock()
    h.create_titles_in_project = AsyncMock()
    h.create_titles_without_project = AsyncMock()
    h._reads = reads
    return h


def _assert_nothing_written(h):
    for name in ("create_todo", "update_todo", "delete_todo", "complete_todo"):
        getattr(h.todo_service, name).assert_not_called()
    h.create_titles_in_project.assert_not_called()
    h.create_titles_without_project.assert_not_called()


TODOS = {
    "p-1": [_todo("t-1", "book the venue"), _todo("t-2", "send invites")],
    "p-2": [_todo("t-9", "survey the harbor")],
}


@pytest.fixture
def turn(monkeypatch):
    """One hidden-landing turn: the router's second answer, the stored projects and the
    turn's routing record are set per test; returns the result, the service and the
    blocks the router was sent."""
    state = types.SimpleNamespace(
        second=NAMES_LAUNCH, projects=list(TWO), record=_none_record(), sent=[], recheck=None
    )

    async def route(message, session_state=None, **kw):
        state.sent.append((message, getattr(session_state, "state_block", None)))
        if isinstance(state.second, Exception):
            raise state.second
        return state.second

    async def snap(*a, **k):
        return SessionSnapshot()

    reads = {"n": 0}

    async def active(user_id):
        reads["n"] += 1
        if reads["n"] > 1 and state.recheck is not None:
            if isinstance(state.recheck, Exception):
                raise state.recheck
            return list(state.recheck)
        return list(state.projects)

    monkeypatch.setattr(inversion_router, "route", route)
    monkeypatch.setattr(snapshot_assembly, "assemble_session_snapshot", snap)
    monkeypatch.setattr(attach, "_active_projects", active)

    async def run(action, message=MSG):
        svc = types.SimpleNamespace(
            todo_handlers=_handlers(TODOS),
            workflow_offer_service=MagicMock(),
            intent_classifier=None,
        )
        intent = Intent(
            original_message=message,
            category=IntentCategory.QUERY,
            action=action,
            confidence=0.9,
            context={"original_message": message},
        )
        with _provenance(state.record):
            result = await ptr.run_list_project_todos_workflow(
                "s1", USER, {"intent": intent, "intent_service": svc}
            )
        return result, svc

    state.run = run
    return state


@pytest.mark.parametrize("action", BOTH)
async def test_the_named_projects_todos_are_shown_and_nothing_is_armed_or_written(turn, action):
    result, svc = await turn.run(action)
    assert "book the venue" in result.message and "send invites" in result.message
    assert "survey the harbor" not in result.message
    assert "Which project" not in result.message
    assert result.requires_clarification is False
    assert ptr.PICK_PENDING_FLAG not in result.intent_data
    assert result.intent_data["action"] == action
    svc.workflow_offer_service.set_pending_offer.assert_not_called()
    assert [r.get("project_id") for r in svc.todo_handlers._reads] == ["p-1"]
    _assert_nothing_written(svc.todo_handlers)
    assert turn.sent == [(MSG, 'STORED PROJECTS: "Harbor Pilot", "Launch"')]


async def test_the_reply_is_the_pick_answers_reply_for_the_same_project(turn):
    """2301's render, exactly as the answer turn shows it."""
    result, svc = await turn.run(BOTH[0])
    turn.record = None
    asked, svc2 = await turn.run(BOTH[0])
    record = svc2.workflow_offer_service.set_pending_offer.call_args_list[-1].args[1]
    answered = await ptr.handle_project_todos_pick_turn(
        record, "Launch", session_id="s1", user_id=USER, intent_service=svc2
    )
    assert result.message == answered["message"]


@pytest.mark.parametrize("action", BOTH)
@pytest.mark.parametrize(
    "second",
    [
        _decision(outcome="none"),
        _decision(outcome="clarify"),
        WRITE,
        _decision(args={"project": "Lighthouse"}),
        RuntimeError("provider down"),
    ],
)
async def test_anything_else_asks_todays_question_byte_for_byte(turn, action, second):
    message = WRITE_MSG if second is WRITE else MSG
    turn.record = None
    baseline, base_svc = await turn.run(action, message)
    assert turn.sent == []
    assert baseline.message == QUESTION_TWO

    turn.record = _none_record()
    turn.second = second
    result, svc = await turn.run(action, message)
    assert len(turn.sent) == 1
    assert result.message == baseline.message
    assert result.intent_data == baseline.intent_data
    assert result.requires_clarification is True
    armed = svc.workflow_offer_service.set_pending_offer.call_args_list[-1].args[1]
    base_armed = base_svc.workflow_offer_service.set_pending_offer.call_args_list[-1].args[1]
    assert armed == base_armed
    assert svc.todo_handlers._reads == []
    _assert_nothing_written(svc.todo_handlers)


@pytest.mark.parametrize(
    "record",
    [
        None,
        inversion_live.LiveRouteProvenance(routed_live=True, reason=None),
        _none_record(reason="router_clarify"),
    ],
)
async def test_a_turn_out_of_scope_makes_no_router_call_and_asks(turn, record):
    turn.record = record
    result, svc = await turn.run(BOTH[0])
    assert turn.sent == []
    assert result.message == QUESTION_TWO


async def test_no_projects_says_so_and_makes_no_router_call(turn):
    turn.projects = []
    result, _ = await turn.run(BOTH[0])
    assert turn.sent == []
    assert result.message == ptr.NO_PROJECTS_LINE


@pytest.mark.parametrize("recheck", [[], [TWO[1]], OperationalError("s", {}, Exception("x"))])
async def test_a_project_gone_or_unreadable_at_the_recheck_asks(turn, recheck):
    """The accepted project is re-read under the turn's principal before anything is
    shown, as the pick answer does."""
    turn.recheck = recheck
    result, svc = await turn.run(BOTH[0])
    assert len(turn.sent) == 1
    assert result.message == QUESTION_TWO
    assert svc.todo_handlers._reads == []
