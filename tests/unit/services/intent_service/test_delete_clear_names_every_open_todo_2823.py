"""Issue 2823: a to-do named in a delete or a clear ask is found among every open to-do.

Reproduced on 2026-12-24 at the handler: with one reminder due, ``delete sort the
plinth`` and ``clear sort the plinth`` were both answered ``I couldn't find "sort the
plinth" in your due reminders. You have: …`` while the to-do sat open. It is issue
2822's fault in the two other verbs: each took the due reminders as the only rows a
name could match.

Arch's 2822 rule (mail 01MANGJX2ZA05ADBKABJWWNHE7), applied here by one shared
function, ``TodoIntentHandlers._name_pools``:

- a name is looked up among every open to-do;
- ``all`` is unchanged: it still means the due reminders when any are due (a position
  read them too until issue 2867; it now reads every open to-do);
- delete keeps its confirm;
- the clear ask and the concrete op it re-enters choose their rows by the same rule,
  so what the ask binds is what the re-entry resolves (issue 2785).

Handler and dispatcher layer: the rail registry and ``dispatch_workflow`` are real;
the to-do store, the offer store, the session context and the stored clear verb are
replaced. No model call, no database.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from services.domain.models import Intent, IntentCategory, Todo
from services.intent_service import clear_todos as ct
from services.intent_service import reminder_clear as rc
from services.intent_service import workflow_entries as we
from services.intent_service.todo_handlers import TodoIntentHandlers

we.register_default_workflows()  # idempotent: the rail must be populated

PLINTH = "sort the plinth"
MOM = "call mom"
USER = str(uuid4())
MISS_HEAD = 'I couldn\'t find a to-do called "feed the heron". You have:'


def _todo(text: str, due: bool = False) -> Todo:
    t = Todo(text=text, priority="medium")
    t.id = str(uuid4())
    t.completed = False
    if due:
        t.reminder_date = datetime.now(timezone.utc) - timedelta(minutes=30)
    return t


@pytest.fixture
def rows():
    """An open to-do with no date, and a reminder that is due."""
    return [_todo(PLINTH), _todo(MOM, due=True)]


@pytest.fixture
def service(rows, monkeypatch):
    from services.intent_service.soft_invocation import WorkflowOfferService

    svc = MagicMock()
    handlers = TodoIntentHandlers()
    handlers.todo_service = AsyncMock()
    handlers.todo_service.list_todos = AsyncMock(return_value=rows)
    handlers.todo_service.complete_todo = AsyncMock(
        side_effect=lambda todo_id, user_id: next(t for t in rows if t.id == str(todo_id))
    )
    handlers.todo_service.delete_todo = AsyncMock(return_value=True)
    svc.todo_handlers = handlers
    real = WorkflowOfferService()
    offers = MagicMock(wraps=real)
    offers.set_pending_offer = MagicMock(side_effect=real.set_pending_offer)
    offers.peek_pending_offer = MagicMock(side_effect=real.peek_pending_offer)
    offers.get_and_clear_pending_offer = MagicMock(side_effect=real.get_and_clear_pending_offer)
    svc.workflow_offer_service = offers
    ctx = MagicMock()
    ctx.last_numbered_list = None
    monkeypatch.setattr(
        "services.intent_service.conversation_context.get_or_create_context",
        lambda session_id, user_id=None: ctx,
    )
    monkeypatch.setattr(ct, "_op_is_live_eligible", lambda op: True)
    return svc


def _intent(action: str, message: str, targets, exclude=None) -> Intent:
    args = {"targets": targets}
    if exclude:
        args["exclude"] = exclude
    return Intent(
        category=IntentCategory.EXECUTION,
        action=action,
        original_message=message,
        confidence=0.9,
        context={"original_message": message, "inversion_args": args},
    )


def _stored_verb(monkeypatch, value):
    monkeypatch.setattr(
        "services.intent_service.verified_inference.get_verified_inference",
        AsyncMock(return_value=None if value is None else {"value": value}),
    )


async def _delete(service, message, targets, exclude=None):
    return await service.todo_handlers.handle_delete_todo_targets(
        _intent("delete_todo", message, targets, exclude),
        "s1",
        uuid4(),
        service.workflow_offer_service,
        "u",
    )


class TestDeleteByName:
    @pytest.mark.asyncio
    async def test_an_open_todo_is_found_while_another_reminder_is_due(self, service):
        """The reported case. It gets delete's own confirm, and nothing is deleted yet."""
        msg, armed = await _delete(service, f"delete {PLINTH}", [f"name:{PLINTH}"])
        assert msg == f'Delete the to-do "{PLINTH}"? (yes/no)'
        assert armed is True
        service.todo_handlers.todo_service.delete_todo.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_a_name_that_matches_nothing_lists_every_open_todo(self, service):
        msg, _armed = await _delete(service, "delete feed the heron", ["name:feed the heron"])
        assert msg.splitlines()[0] == MISS_HEAD
        assert "due reminders" not in msg and "active to-dos" not in msg
        assert PLINTH in msg and MOM in msg
        service.todo_handlers.todo_service.delete_todo.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_all_still_means_the_due_reminders(self, service):
        """CXO 2026-10-06, unchanged: with a reminder due, "all" is the due reminders."""
        msg, _armed = await _delete(service, "delete all my reminders", ["all"])
        assert MOM in msg and PLINTH not in msg

    @pytest.mark.asyncio
    async def test_all_except_a_name_finds_the_name_among_every_open_todo(self, service):
        """The excluded name is not due, so it was "not found" before. Now it resolves,
        and it was never in the due set, so the set is the one due reminder."""
        msg, _armed = await _delete(
            service, f"delete all except {PLINTH}", ["all"], exclude=[f"name:{PLINTH}"]
        )
        assert "couldn't find" not in msg
        assert MOM in msg


class TestClearByName:
    @pytest.mark.asyncio
    async def test_an_open_todo_is_found_while_another_reminder_is_due(
        self, service, rows, monkeypatch
    ):
        """The reported case: the clear ask binds the named open to-do."""
        _stored_verb(monkeypatch, None)
        result = await ct.run_clear_todos(
            _intent("clear_todos", f"clear {PLINTH}", [f"name:{PLINTH}"]), "s1", USER, service
        )
        assert "couldn't find" not in result.message
        assert PLINTH in result.message
        _sid, offer = service.workflow_offer_service.set_pending_offer.call_args.args[:2]
        assert offer["pending_action"]["clear_target_ids"] == [rows[0].id]

    @pytest.mark.asyncio
    async def test_a_name_that_matches_nothing_lists_every_open_todo(self, service, monkeypatch):
        _stored_verb(monkeypatch, None)
        result = await ct.run_clear_todos(
            _intent("clear_todos", "clear feed the heron", ["name:feed the heron"]),
            "s1",
            USER,
            service,
        )
        assert result.message.splitlines()[0] == MISS_HEAD
        assert "due reminders" not in result.message and "active to-dos" not in result.message
        assert PLINTH in result.message and MOM in result.message

    @pytest.mark.asyncio
    async def test_all_still_means_the_due_reminders(self, service, rows, monkeypatch):
        _stored_verb(monkeypatch, None)
        result = await ct.run_clear_todos(
            _intent("clear_todos", "clear my reminders", ["all"]), "s1", USER, service
        )
        _sid, offer = service.workflow_offer_service.set_pending_offer.call_args.args[:2]
        assert offer["pending_action"]["clear_target_ids"] == [rows[1].id]
        assert PLINTH not in result.message

    @pytest.mark.asyncio
    async def test_all_except_a_name_finds_the_name_among_every_open_todo(
        self, service, rows, monkeypatch
    ):
        """The excluded name is not due, so it was "not found" before. Now it resolves;
        it was never in the due set, so the set is the one due reminder."""
        _stored_verb(monkeypatch, None)
        result = await ct.run_clear_todos(
            _intent(
                "clear_todos", f"clear all except {PLINTH}", ["all"], exclude=[f"name:{PLINTH}"]
            ),
            "s1",
            USER,
            service,
        )
        assert "couldn't find" not in result.message
        _sid, offer = service.workflow_offer_service.set_pending_offer.call_args.args[:2]
        assert offer["pending_action"]["clear_target_ids"] == [rows[1].id]

    @pytest.mark.asyncio
    async def test_a_stored_done_completes_the_named_open_todo_through_the_rail(
        self, service, rows, monkeypatch
    ):
        """Issue 2785's constraint: the clear ask binds the open to-do, and its
        re-entry into complete resolves the same row by the same rule and finishes
        it. Before, the re-entry looked among the due reminders only."""
        _stored_verb(monkeypatch, rc.VALUE_COMPLETE)
        result = await ct.run_clear_todos(
            _intent("clear_todos", f"clear {PLINTH}", [f"name:{PLINTH}"]), "s1", USER, service
        )
        done = service.todo_handlers.todo_service.complete_todo
        assert done.await_count == 1, result.message
        assert str(done.await_args.kwargs.get("todo_id") or done.await_args.args[0]) == rows[0].id
        assert PLINTH in result.message

    @pytest.mark.asyncio
    async def test_a_stored_done_clear_all_asks_about_only_the_due_reminder_through_the_rail(
        self, service, rows, monkeypatch
    ):
        """Arch 01MANSDWQQ6: a re-entry that carries no name, with a reminder due.
        The ask bound the due reminder; the re-entry's "all" still means the due
        reminders, so it resolves that one row. One item bound by "all" gets the
        one-item confirm (issue 2506, unchanged here), so nothing is completed yet,
        and the open to-do is not in the question."""
        _stored_verb(monkeypatch, rc.VALUE_COMPLETE)
        result = await ct.run_clear_todos(
            _intent("clear_todos", "clear my reminders", ["all"]), "s1", USER, service
        )
        assert service.todo_handlers.todo_service.complete_todo.await_count == 0
        assert result.message == f'Mark "{MOM}" as done? (yes/no)'


class TestOneRuleForAllThree:
    @pytest.mark.asyncio
    async def test_names_read_every_open_todo_and_all_reads_the_due_ones(self, service, rows):
        handlers = service.todo_handlers
        pool, kind, named = await handlers._name_pools(uuid4(), [f"name:{PLINTH}"])
        assert (pool, kind, named) == (rows, "active todos", rows)
        pool, kind, named = await handlers._name_pools(uuid4(), ["all"])
        assert (pool, kind, named) == ([rows[1]], "due reminders", rows)
        # Issue 2867 (CXO 2026-12-27, mail 01MAW1V761CZDYVQ0P6RC6E481): a position reads
        # every open to-do. This line asserted ``([rows[1]], "due reminders")`` until
        # then: the rule that showed one due reminder under "Here are your to-dos".
        pool, kind, named = await handlers._name_pools(uuid4(), ["2"])
        assert (pool, kind, named) == (rows, "active todos", rows)
        pool, kind, named = await handlers._name_pools(uuid4(), ["1-2"])
        assert (pool, kind) == (rows, "active todos")
        # An ask that names nothing (the clear ask's own list) is unchanged.
        pool, kind, named = await handlers._name_pools(uuid4(), [])
        assert (pool, kind, named) == ([rows[1]], "due reminders", rows)
        pool, kind, named = await handlers._name_pools(uuid4(), ["all", "2"])
        assert (pool, kind) == ([rows[1]], "due reminders")

    def test_the_three_callers_use_the_one_function(self):
        """A fourth copy of the pool choice is how complete, delete and clear came to
        differ. Each reads ``_name_pools``; none chooses from the due reminders itself."""
        import inspect

        from services.intent_service import todo_handlers as th

        for fn in (
            th.TodoIntentHandlers.handle_complete_todo_targets,
            th.TodoIntentHandlers.handle_delete_todo_targets,
            ct._candidate_pools,
        ):
            src = inspect.getsource(fn)
            assert "_name_pools(" in src, fn.__qualname__
            assert "_due_reminder_todos(" not in src, fn.__qualname__
