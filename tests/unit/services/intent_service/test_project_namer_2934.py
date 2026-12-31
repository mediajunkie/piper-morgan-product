"""Issue 2934: the project namer at the hidden project-to-do entry.

A person with a short project list was asked "which project?" after naming it: the
router answered NONE or CLARIFY, its project consult (a second routing call with the
stored names attached) answered NONE for the person's own two names, and the hidden
entry asked. Arch's ruling (mail 01MB6E00MZX4TGDXBNGTQCEQYX): before that question is
armed, one small call is asked only which stored project the message names; code
accepts an exact match to exactly one stored name, re-checks the project under the
turn's principal and shows its to-dos by 2301's render; anything else asks today's
question byte for byte. CXO's bar: ``project-namer-2934-bar-cxo-2026-12-31.md``.

LAYER: the namer's own functions and the hidden entry through its own function, with
the model call, the project read and the to-do service each replaced at one seam. No
model call, no router call, no database.
DENOMINATOR: scope (no record, routed live, NONE, CLARIFY, three other reasons); the
reply's shape (a name, null, a fenced object, seven wrong shapes); acceptance (exact,
other case, the stored spelling, unknown, partial, two that share a name, a near-name
pair both ways, a name past the ones listed); the call (the request's two parts and
nothing else, the task type, no call out of scope or with nothing to ask, five failure
classes, the ceiling, cancellation, the log line); the entry for both hidden names on
both roads (named, kept five ways, out of scope, no projects, gone or unreadable at the
re-check, nothing armed or written); the module's own rules (no router, no session
block, no project name in its prompt).
"""

import asyncio
import inspect
import json
import re
import types
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import OperationalError
from structlog.testing import capture_logs

from services.domain.models import Intent
from services.intent_service import inversion_live, inversion_router
from services.intent_service import project_consult as pc
from services.intent_service import project_namer as namer
from services.intent_service import project_todos_read as ptr
from services.intent_service import todo_project_attach as attach
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.llm.config import MODEL_CONFIGS
from services.llm.spend_cap import SpendCapReached
from services.shared_types import IntentCategory

REPO = Path(__file__).resolve().parents[4]
USER = "29340000-0000-4000-8000-000000002934"
MSG = "Show me the todos in the One Job project, please."
BOTH = list(ptr.CLASSIFIER_ACTION_NAMES)


def _project(pid, name):
    return types.SimpleNamespace(id=pid, name=name, created_at=None)


L2 = [_project("p-1", "Launch"), _project("p-2", "One Job")]
LN = [_project("p-1", "Launch"), _project("p-3", "Launch Prep")]
QUESTION_L2 = (
    "Which project's to-dos do you want? Your projects: Launch, One Job. "
    "Tell me the name and I'll show them."
)


def _reply(project):
    return json.dumps({"project": project})


def _llm(reply=None, *, raises=None):
    llm = MagicMock()
    llm.complete = (
        AsyncMock(side_effect=raises) if raises is not None else AsyncMock(return_value=reply)
    )
    return llm


@contextmanager
def _provenance(record):
    """This turn's routing record, as the live consult would have published it."""
    inversion_live.publish_live_route_provenance(record)
    try:
        yield
    finally:
        inversion_live.publish_live_route_provenance(None)


def _record(reason="router_none", **over):
    fields = dict(routed_live=False, reason=reason, confidence=0.9)
    fields.update(over)
    return inversion_live.LiveRouteProvenance(**fields)


def _name(llm, stored=L2, message=MSG, record="none"):
    async def run():
        with _provenance(_record() if record == "none" else record):
            return await namer.name_project(
                message, stored, llm_service=llm, user_id=USER, session_id="s"
            )

    return asyncio.run(run())


# --- scope -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "record,expected",
    [
        (None, False),
        (inversion_live.LiveRouteProvenance(routed_live=True, reason=None), False),
        (_record("router_none"), True),
        (_record("router_clarify"), True),
        (_record("sub_threshold"), False),
        (_record("armed_snapshot"), False),
        (_record("multi_intent_split_stand_down"), False),
    ],
)
def test_only_a_turn_the_router_judged_and_did_not_route_is_in_scope(record, expected):
    with _provenance(record):
        assert namer.in_scope() is expected


@pytest.mark.parametrize(
    "record",
    [
        None,
        inversion_live.LiveRouteProvenance(routed_live=True, reason=None),
        _record("armed_snapshot"),
    ],
)
def test_out_of_scope_makes_no_call(record):
    llm = _llm(_reply("One Job"))
    assert _name(llm, record=record) is None
    llm.complete.assert_not_awaited()


# --- the reply's shape -------------------------------------------------------------


def test_a_name_or_null_parses():
    assert namer.parse_reply('{"project": "One Job"}') == "One Job"
    assert namer.parse_reply('{"project": "  One   Job "}') == "One Job"
    assert namer.parse_reply('{"project": null}') is None
    assert namer.parse_reply('{"project": ""}') is None
    assert namer.parse_reply('```json\n{"project": "Launch"}\n```') == "Launch"


@pytest.mark.parametrize(
    "reply",
    [
        "One Job",
        '["One Job"]',
        '{"project": "One Job", "confidence": 0.9}',
        '{"name": "One Job"}',
        '{"project": 3}',
        '{"project": ["One Job"]}',
        "",
    ],
)
def test_anything_else_is_refused(reply):
    with pytest.raises((ValueError, json.JSONDecodeError)):
        namer.parse_reply(reply)


# --- acceptance --------------------------------------------------------------------


@pytest.mark.parametrize(
    "named,stored,accepted",
    [
        ("One Job", L2, "One Job"),
        ("one job", L2, "One Job"),  # the stored spelling is what comes back
        ("ONE JOB", L2, "One Job"),
        ("Launch", L2, "Launch"),
        ("Zebra", L2, None),
        ("One", L2, None),  # never a part of a name
        ("One Job project", L2, None),
        ("", L2, None),
        (None, L2, None),
        # CXO's near-name list: "Launch" is an exact name and is Launch, not Launch Prep.
        ("Launch", LN, "Launch"),
        ("Launch Prep", LN, "Launch Prep"),
        ("Launch P", LN, None),
    ],
)
def test_only_an_exact_match_to_one_stored_name_is_accepted(named, stored, accepted):
    assert namer.accepted_name(named, stored) == accepted


def test_a_name_two_stored_projects_share_is_not_accepted():
    stored = L2 + [_project("p-9", "LAUNCH")]
    assert namer.accepted_name("Launch", stored) is None
    assert namer.accepted_name("One Job", stored) == "One Job"


def test_a_stored_name_past_the_ones_listed_is_not_accepted():
    stored = [_project(f"p-{i}", f"Alpha {i:02d}") for i in range(pc.MAX_PROJECT_NAMES)]
    stored.append(_project("p-z", "Zulu"))
    assert "Zulu" not in pc.project_fact_line(stored)
    assert namer.accepted_name("Zulu", stored) is None
    assert namer.accepted_name("Alpha 03", stored) == "Alpha 03"


# --- the call ----------------------------------------------------------------------


def test_the_request_is_the_sentence_and_the_fact_line_and_nothing_else():
    """CXO's free check: no session block, no earlier turn, no other text."""
    llm = _llm(_reply("One Job"))
    assert _name(llm) == "One Job"
    llm.complete.assert_awaited_once()
    kwargs = llm.complete.await_args.kwargs
    assert set(kwargs) == {"task_type", "prompt", "system", "response_format", "user_id", "served"}
    assert kwargs["task_type"] == "project_namer"
    assert kwargs["prompt"] == f'Message: {MSG}\nSTORED PROJECTS: "Launch", "One Job"'
    assert kwargs["system"] == namer.NAMER_SYSTEM_PROMPT
    assert kwargs["response_format"] == {"type": "json_object"}
    assert kwargs["user_id"] == USER


def test_the_fact_line_is_the_consults_own():
    llm = _llm(_reply("Launch"))
    stored = [_project("p-2", "One\nJob"), _project("p-1", "Launch")]
    _name(llm, stored=stored)
    sent = llm.complete.await_args.kwargs["prompt"]
    assert sent.splitlines()[1] == pc.project_fact_line(stored)
    assert sent.count("\n") == 1  # a stored name cannot add a line


@pytest.mark.parametrize(
    "message,stored,llm_is_none",
    [("", L2, False), ("   ", L2, False), (MSG, [], False), (MSG, None, False), (MSG, L2, True)],
)
def test_nothing_to_ask_makes_no_call(message, stored, llm_is_none):
    llm = None if llm_is_none else _llm(_reply("One Job"))
    assert _name(llm, stored=stored, message=message) is None
    if llm is not None:
        llm.complete.assert_not_awaited()


@pytest.mark.parametrize(
    "raises,name",
    [
        (RuntimeError("provider down"), "RuntimeError"),
        (asyncio.TimeoutError(), "TimeoutError"),
        (SpendCapReached("at the cap"), "SpendCapReached"),
        (ValueError("anything"), "ValueError"),
    ],
)
def test_a_failed_call_names_nothing_and_is_not_retried(raises, name):
    llm = _llm(raises=raises)
    with capture_logs() as logs:
        assert _name(llm) is None
    llm.complete.assert_awaited_once()
    line = [e for e in logs if e["event"] == "project_namer_call"]
    assert [(e["outcome"], e["failed"], e["answered"]) for e in line] == [("kept", name, False)]


def test_a_reply_out_of_shape_names_nothing():
    with capture_logs() as logs:
        assert _name(_llm("not an object")) is None
    line = [e for e in logs if e["event"] == "project_namer_call"]
    assert line[0]["outcome"] == "kept" and line[0]["failed"] is not None


def test_a_slow_call_is_cut_off_at_the_ceiling(monkeypatch):
    monkeypatch.setattr(namer, "NAMER_CEILING_S", 0.05)

    async def slow(**kwargs):
        await asyncio.sleep(5)
        return _reply("One Job")

    llm = MagicMock()
    llm.complete = AsyncMock(side_effect=slow)
    with capture_logs() as logs:
        assert _name(llm) is None
    assert [e["failed"] for e in logs if e["event"] == "project_namer_call"] == ["TimeoutError"]


def test_cancellation_is_not_swallowed():
    llm = _llm(raises=asyncio.CancelledError())
    with pytest.raises(asyncio.CancelledError):
        _name(llm)


def test_the_log_line_holds_counts_and_flags_and_no_word_or_name():
    with capture_logs() as logs:
        _name(_llm(_reply("one job")))
        _name(_llm(_reply(None)))
        _name(_llm(_reply("Zebra")))
    lines = [e for e in logs if e["event"] == "project_namer_call"]
    assert [(e["outcome"], e["answered"], e["log_level"]) for e in lines] == [
        ("accepted", True, "warning"),
        ("kept", False, "warning"),
        ("kept", True, "warning"),
    ]
    for entry in lines:
        assert entry["project_count"] == 2
        text = repr(entry).lower()
        for word in ("one job", "launch", "zebra", "todos", "show me"):
            assert word not in text, word


def test_the_task_has_its_own_name_and_a_light_tier_config():
    assert namer.TASK_TYPE == "project_namer"
    assert MODEL_CONFIGS["project_namer"]["model_tier"] == "light"
    assert namer.NAMER_CEILING_S == pc.PROJECT_CONSULT_CEILING_S == 2.0


# --- the module's own rules --------------------------------------------------------


def test_the_namer_is_not_a_path_into_the_router_and_reads_no_session_state():
    source = inspect.getsource(namer)
    code = source.split('"""', 2)[2]
    assert "inversion_router" not in source
    assert "route(" not in code
    for name in (
        "assemble_session_snapshot",
        "serialize_for_prompt",
        "state_block",
        "consult_block",
    ):
        assert name not in code, name


def test_the_namers_prompt_names_no_project_from_a_sample_or_a_bar():
    """Arch's rule for prompt examples (mail 01MB6FMNJHQCMFEKPYK0M9M5DM): no project
    name from the test lists or the bar files stands in a prompt."""
    bar = (
        REPO / "docs/internal/architecture/current/project-namer-2934-bar-cxo-2026-12-31.md"
    ).read_text(encoding="utf-8")
    names = set(re.findall(r'"([^"]+)"', bar.split("## Stored lists", 1)[1].split("## ", 1)[0]))
    names |= {
        "One Job",
        "Launch",
        "Launch Prep",
        "Aquarium",
        "Zebra",
        "Kestrel",
        "Harbor Pilot",
        "Harbor Survey",
        "Mobile Redesign",
        "Piper Test Activity",
        "zz share-hide project",
    }
    prompt = namer.NAMER_SYSTEM_PROMPT.lower()
    for name in sorted(names):
        assert name.lower() not in prompt, name


# --- the hidden entry --------------------------------------------------------------


def _todo(tid, text):
    return types.SimpleNamespace(
        id=tid, text=text, priority="medium", completed=False, status="pending"
    )


TODOS = {
    "p-1": [_todo("t-1", "book the venue"), _todo("t-2", "send the invites")],
    "p-2": [_todo("t-5", "renew the passport"), _todo("t-6", "call the plumber")],
    "p-3": [_todo("t-9", "draft the run sheet")],
}


def _handlers():
    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    reads = []

    async def list_todos(**kwargs):
        reads.append(kwargs)
        return TODOS.get(kwargs.get("project_id"), [])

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


@pytest.fixture
def turn(monkeypatch):
    """One turn that lands on the hidden entry. The namer's reply, the stored projects
    and the turn's routing record are set per test."""
    state = types.SimpleNamespace(
        reply=_reply("One Job"), raises=None, projects=list(L2), record=_record(), recheck=None
    )

    async def route(*args, **kwargs):  # the namer must never reach the router
        raise AssertionError("the router was called from the hidden entry")

    monkeypatch.setattr(inversion_router, "route", route)
    reads = {"n": 0}

    async def active(user_id):
        reads["n"] += 1
        if reads["n"] > 1 and state.recheck is not None:
            if isinstance(state.recheck, Exception):
                raise state.recheck
            return list(state.recheck)
        return list(state.projects)

    monkeypatch.setattr(attach, "_active_projects", active)

    async def run(action, message=MSG):
        reads["n"] = 0
        llm = _llm(state.reply, raises=state.raises)
        svc = types.SimpleNamespace(
            todo_handlers=_handlers(),
            workflow_offer_service=MagicMock(),
            intent_classifier=types.SimpleNamespace(_llm=llm),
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
        return result, svc, llm

    state.run = run
    return state


@pytest.mark.parametrize("action", BOTH)
@pytest.mark.parametrize("reason", ["router_none", "router_clarify"])
async def test_the_named_projects_todos_are_shown_on_both_roads(turn, action, reason):
    """After a NONE, and after a CLARIFY whose consult kept it (Arch's two roads)."""
    turn.record = _record(reason)
    result, svc, llm = await turn.run(action)
    assert "renew the passport" in result.message and "call the plumber" in result.message
    assert "book the venue" not in result.message
    assert "Which project" not in result.message
    assert result.requires_clarification is False
    assert ptr.PICK_PENDING_FLAG not in result.intent_data
    assert result.intent_data["action"] == action
    svc.workflow_offer_service.set_pending_offer.assert_not_called()
    assert [r.get("project_id") for r in svc.todo_handlers._reads] == ["p-2"]
    _assert_nothing_written(svc.todo_handlers)
    llm.complete.assert_awaited_once()
    assert llm.complete.await_args.kwargs["prompt"] == (
        f'Message: {MSG}\nSTORED PROJECTS: "Launch", "One Job"'
    )


async def test_the_reply_is_the_pick_answers_reply_for_the_same_project(turn):
    """2301's render, exactly as the answer turn shows it."""
    result, _svc, _llm_ = await turn.run(BOTH[0])
    turn.record = None
    _asked, svc2, _ = await turn.run(BOTH[0])
    record = svc2.workflow_offer_service.set_pending_offer.call_args_list[-1].args[1]
    answered = await ptr.handle_project_todos_pick_turn(
        record, "One Job", session_id="s1", user_id=USER, intent_service=svc2
    )
    assert result.message == answered["message"]


async def test_on_the_near_name_list_launch_is_launch_and_not_launch_prep(turn):
    turn.projects = list(LN)
    turn.reply = _reply("Launch")
    result, svc, _ = await turn.run(BOTH[0], "show me the todos in the Launch project")
    assert "book the venue" in result.message and "draft the run sheet" not in result.message
    assert [r.get("project_id") for r in svc.todo_handlers._reads] == ["p-1"]
    turn.reply = _reply("Launch Prep")
    result, svc, _ = await turn.run(BOTH[0], "show me the todos in the Launch Prep project")
    assert "draft the run sheet" in result.message and "book the venue" not in result.message
    assert [r.get("project_id") for r in svc.todo_handlers._reads] == ["p-3"]


@pytest.mark.parametrize("action", BOTH)
@pytest.mark.parametrize(
    "reply,raises",
    [
        (_reply(None), None),
        (_reply("Zebra"), None),
        (_reply("One"), None),
        ("not an object", None),
        (None, RuntimeError("provider down")),
        (None, asyncio.TimeoutError()),
    ],
)
async def test_anything_else_asks_todays_question_byte_for_byte(turn, action, reply, raises):
    turn.record = None
    baseline, base_svc, base_llm = await turn.run(action)
    base_llm.complete.assert_not_awaited()
    assert baseline.message == QUESTION_L2

    turn.record = _record()
    turn.reply, turn.raises = reply, raises
    result, svc, llm = await turn.run(action)
    llm.complete.assert_awaited_once()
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
        _record("armed_snapshot"),
        _record("multi_intent_split_stand_down"),
    ],
)
async def test_a_turn_out_of_scope_makes_no_call_and_asks(turn, record):
    turn.record = record
    result, _svc, llm = await turn.run(BOTH[0])
    llm.complete.assert_not_awaited()
    assert result.message == QUESTION_L2


async def test_no_projects_says_so_and_makes_no_call(turn):
    turn.projects = []
    result, _svc, llm = await turn.run(BOTH[0])
    llm.complete.assert_not_awaited()
    assert result.message == ptr.NO_PROJECTS_LINE


@pytest.mark.parametrize("recheck", [[], [L2[0]], OperationalError("s", {}, Exception("x"))])
async def test_a_project_gone_or_unreadable_at_the_recheck_asks(turn, recheck):
    """The accepted project is re-read under the turn's principal before anything is
    shown, as the pick answer does."""
    turn.recheck = recheck
    result, svc, llm = await turn.run(BOTH[0])
    llm.complete.assert_awaited_once()
    assert result.message == QUESTION_L2
    assert svc.todo_handlers._reads == []


def test_2426s_consult_and_the_live_consult_are_main_s_own():
    """Arch: 2426's CLARIFY consult is unchanged, and the router-call version of this
    fix (issue 2683's branch) does not land."""
    assert not hasattr(pc, "consult_projects_on_hidden_landing")
    assert not hasattr(inversion_live, "consult_hidden_project_landing")
    assert pc.CONSULT_OPERATIONS == frozenset({"create_todo", "list_todos_query"})
