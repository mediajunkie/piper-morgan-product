"""Issue 2424: the to-do list read uses the project the router supplied.

Arch 2026-12-17 (mails 01MA2829FA, 01MA29DFR6), CXO's bar (01MA0646A5, 01MA27Z6FJ).
Measured the same day: for "show me the todos in my Launch project" main's router
names ``list_todos_query`` with ``project=Launch`` 6 of 6, and the list read dropped it.
"""

import types
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import SQLAlchemyError

from services.domain.models import Intent
from services.intent_service import project_status_todos as pst
from services.intent_service import project_todos_read as ptr
from services.intent_service import todo_project_attach as attach
from services.intent_service import workflow_entries
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.shared_types import IntentCategory

USER = "3f8a8d6e-7c1b-4b8e-9a51-0c2d5e6f7a81"
ASK = "show me the todos in my Launch project"
WHOLE_LIST = "THE WHOLE LIST"


def _project(pid, name):
    return types.SimpleNamespace(id=pid, name=name, created_at=None)


def _todo(tid, text, priority="medium"):
    return types.SimpleNamespace(
        id=tid, text=text, priority=priority, completed=False, due_date=None, project_id=None
    )


def _service(by_project=None, todo_fail=None):
    calls = []

    async def list_todos(user_id=None, include_completed=False, project_id=None, **kw):
        calls.append(project_id)
        if todo_fail is not None:
            raise todo_fail
        return list((by_project or {}).get(project_id, []))

    from services.intent_service.todo_handlers import TodoIntentHandlers

    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    h.todo_service = MagicMock()
    h.todo_service.list_todos = AsyncMock(side_effect=list_todos)
    h._record_last_shown = MagicMock()
    svc = types.SimpleNamespace(todo_handlers=h, workflow_offer_service=MagicMock())
    svc._handle_execution_intent = AsyncMock(return_value=WHOLE_LIST)
    svc._calls = calls
    return svc


def _intent(message=ASK, args=None, action="list_todos_query"):
    ctx = {"original_message": message}
    if args is not None:
        ctx["inversion_args"] = args
    return Intent(
        original_message=message,
        category=IntentCategory.QUERY,
        action=action,
        confidence=0.95,
        context=ctx,
    )


@pytest.fixture
def projects(monkeypatch):
    table = {USER: []}

    async def _active(user_id):
        rows = table.get(str(user_id), [])
        if isinstance(rows, Exception):
            raise rows
        return list(rows)

    monkeypatch.setattr(attach, "_active_projects", _active)
    return table


async def _run(intent, svc, user=USER, session="s1"):
    return await ptr.run_list_todos_query_workflow(
        session, user, {"intent": intent, "intent_service": svc}
    )


def _armed(svc):
    calls = svc.workflow_offer_service.set_pending_offer.call_args_list
    return calls[-1].args[1] if calls else None


class TestOneMatch:
    @pytest.mark.parametrize("key", attach.ROUTER_PROJECT_ARGS)
    async def test_the_named_projects_open_todos_are_shown(self, projects, key):
        projects[USER] = [_project("p1", "Launch"), _project("p2", "Harbor Pilot")]
        svc = _service({"p1": [_todo("a", "book the venue"), _todo("b", "draft the brief")]})
        result = await _run(_intent(args={key: "Launch"}), svc)
        assert result.message == "Open to-dos in Launch:\n1. book the venue\n2. draft the brief"
        assert result.requires_clarification is False
        assert svc._calls == ["p1"]
        # The whole-list read never ran and no question was armed.
        svc._handle_execution_intent.assert_not_awaited()
        assert _armed(svc) is None

    async def test_the_header_names_the_stored_project_not_the_arg(self, projects):
        projects[USER] = [_project("p1", "Launch")]
        svc = _service({"p1": [_todo("a", "x")]})
        result = await _run(
            _intent("show me the todos in my launch project", {"project": "launch"}), svc
        )
        assert result.message.startswith("Open to-dos in Launch:")

    async def test_the_trailing_word_project_is_2297s_lookup(self, projects):
        projects[USER] = [_project("p1", "Launch")]
        svc = _service({"p1": [_todo("a", "x")]})
        result = await _run(_intent(args={"project": "Launch project"}), svc)
        assert result.message == "Open to-dos in Launch:\n1. x"

    async def test_a_project_with_none_says_2413s_standalone_line(self, projects):
        projects[USER] = [_project("p1", "Launch")]
        result = await _run(_intent(args={"project": "Launch"}), _service({}))
        assert result.message == "Launch has no open to-dos."

    async def test_a_failed_todo_read_says_the_couldnt_check_line(self, projects):
        projects[USER] = [_project("p1", "Launch")]
        svc = _service(todo_fail=SQLAlchemyError("down"))
        result = await _run(_intent(args={"project": "Launch"}), svc)
        assert result.message == pst.TODOS_READ_FAILED_LINE
        svc._handle_execution_intent.assert_not_awaited()


class TestNoneOrSeveral:
    async def test_an_unknown_name_gets_2413s_question_and_no_list(self, projects):
        """CXO's row 2 (the Zebra row): never another project's list."""
        message = "show me the todos in the Zebra project"
        projects[USER] = [_project("p1", "Launch"), _project("p2", "Harbor Pilot")]
        svc = _service({"p1": [_todo("a", "book the venue")]})
        result = await _run(_intent(message, {"project": "Zebra"}), svc)
        assert result.message == (
            "Which project's to-dos do you want? Your projects: Launch, Harbor Pilot. "
            "Tell me the name and I'll show them."
        )
        assert result.requires_clarification is True
        assert svc._calls == []
        svc._handle_execution_intent.assert_not_awaited()
        assert _armed(svc)["pending_action"]["kind"] == ptr.PROJECT_TODOS_PICK_KIND

    async def test_the_question_is_byte_for_byte_2413s_own(self, projects):
        projects[USER] = [_project("p1", "Launch"), _project("p2", "Harbor Pilot")]
        ours = await _run(
            _intent("show me the todos in the Zebra project", {"project": "Zebra"}), _service()
        )
        theirs = await ptr.run_list_project_todos_workflow(
            "s1",
            USER,
            {"intent": _intent(action="list_project_todos"), "intent_service": _service()},
        )
        assert ours.message == theirs.message

    async def test_two_projects_with_the_name_get_the_question_not_a_pick(self, projects):
        projects[USER] = [_project("p1", "Launch"), _project("p2", "launch")]
        svc = _service({"p1": [_todo("a", "x")]})
        result = await _run(_intent(args={"project": "Launch"}), svc)
        assert result.message.startswith("Which project's to-dos do you want?")
        assert svc._calls == []

    async def test_no_projects_says_2413s_line(self, projects):
        result = await _run(_intent(args={"project": "Launch"}), _service())
        assert result.message == ptr.NO_PROJECTS_LINE

    async def test_a_failed_project_read_never_shows_the_whole_list(self, projects):
        projects[USER] = SQLAlchemyError("down")
        svc = _service()
        result = await _run(_intent(args={"project": "Launch"}), svc)
        assert result.message == ptr.PROJECTS_READ_FAILED_LINE
        svc._handle_execution_intent.assert_not_awaited()


class TestEverythingElseIsUnchanged:
    @pytest.mark.parametrize(
        "message, args",
        [
            ("show me my todos", None),
            ("show me my todos", {}),
            ("what todos are pending?", {"project": ""}),
            # The word guard: a name with a word the person did not type is no arg.
            ("show me my todos", {"project": "Launch"}),
        ],
    )
    async def test_no_usable_arg_is_todays_list(self, projects, message, args):
        projects[USER] = [_project("p1", "Launch")]
        svc = _service({"p1": [_todo("a", "x")]})
        assert await _run(_intent(message, args), svc) == WHOLE_LIST
        svc._handle_execution_intent.assert_awaited_once()
        assert svc._calls == []

    @pytest.mark.parametrize("action", ["list_completed_todos", "next_todo_query"])
    async def test_the_other_two_keys_never_read_the_project(self, projects, action):
        projects[USER] = [_project("p1", "Launch")]
        svc = _service({"p1": [_todo("a", "x")]})
        assert await _run(_intent(args={"project": "Launch"}, action=action), svc) == WHOLE_LIST
        assert svc._calls == []

    async def test_no_principal_is_todays_path(self, projects):
        svc = _service()
        assert await _run(_intent(args={"project": "Launch"}), svc, user=None) == WHOLE_LIST

    async def test_the_delegate_is_called_as_before(self, projects):
        svc = _service()
        intent = _intent("show me my todos")
        await _run(intent, svc, session="s9")
        svc._handle_execution_intent.assert_awaited_once_with(intent, None, "s9", USER)


class TestRegistry:
    def test_the_three_keys_reach_this_entry_and_stay_reads(self):
        workflow_entries.register_default_workflows()
        registry = get_action_workflows()
        for key in ("list_todos_query", "list_completed_todos", "next_todo_query"):
            entry = registry[key]
            assert entry.entry_point is ptr.run_list_todos_query_workflow
            assert entry.effect.name == "READ"

    def test_the_create_reminder_entry_keeps_the_old_delegate(self):
        workflow_entries.register_default_workflows()
        assert (
            get_action_workflows()["create_reminder"].entry_point
            is workflow_entries.run_todo_query_workflow
        )
