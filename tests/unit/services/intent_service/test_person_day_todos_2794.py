"""Issue 2794, the seam (Arch's rulings, mails 01MAMRQ2AT and 01MAMSH1CX): the
person's today and zone are set on a turn's first load of their to-dos, read by
everything that groups or words a line in that turn, and reset at the turn's top.
"""

from datetime import date, datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
import structlog

from services.consciousness import todo_consciousness as tc
from services.domain.models import Todo
from services.intent_service import person_day_todos
from services.intent_service.person_day_todos import PersonDayTodoService

LA = ZoneInfo("America/Los_Angeles")
TOKYO = ZoneInfo("Asia/Tokyo")
UTC = timezone.utc


def _todo(text, due=None):
    return Todo(
        id=str(uuid4()),
        text=text,
        priority="medium",
        status="pending",
        completed=False,
        due_date=due,
    )


class _Inner:
    """The real service's place: returns its rows untouched and counts calls."""

    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    async def list_todos(self, user_id, include_completed=False):
        self.calls.append((user_id, include_completed))
        return self.rows

    async def delete_todo(self, todo_id, user_id):
        return "deleted"


@pytest.fixture(autouse=True)
def _unset():
    token = tc._TURN_DAY.set(None)
    yield
    tc._TURN_DAY.reset(token)


@pytest.fixture
def zones(monkeypatch):
    """Each person's zone, and a count of zone reads."""
    seen = []
    by_user = {"ann": (date(2026, 12, 24), LA), "ben": (date(2026, 12, 25), TOKYO)}

    async def _resolve(user_id):
        seen.append(user_id)
        return by_user[user_id]

    from services.intent_service import context_assembler

    monkeypatch.setattr(context_assembler, "_resolve_user_today", _resolve)
    return seen


class TestTheWrapper:
    @pytest.mark.asyncio
    async def test_rows_are_the_services_own_and_arguments_pass_through(self, zones):
        rows = [_todo("a"), _todo("b")]
        inner = _Inner(rows)
        got = await PersonDayTodoService(inner).list_todos(user_id="ann", include_completed=True)
        assert got is rows
        assert inner.calls == [("ann", True)]

    @pytest.mark.asyncio
    async def test_the_first_load_sets_the_day_and_a_second_does_not_read_the_zone_again(
        self, zones
    ):
        service = PersonDayTodoService(_Inner([]))
        assert not tc.turn_day_is_set()
        await service.list_todos(user_id="ann")
        assert tc.turn_day() == (date(2026, 12, 24), LA)
        await service.list_todos(user_id="ann")
        await service.list_todos("ann")
        assert zones == ["ann"]

    @pytest.mark.asyncio
    async def test_everything_else_is_the_real_service(self, zones):
        service = PersonDayTodoService(_Inner([]))
        assert await service.delete_todo("t", "ann") == "deleted"
        assert zones == []  # only a load sets the day

    @pytest.mark.asyncio
    async def test_a_failed_zone_read_is_logged_by_type_and_the_rows_still_come_back(
        self, monkeypatch
    ):
        async def _boom(user_id):
            raise RuntimeError("the person's words must not be logged")

        from services.intent_service import context_assembler

        monkeypatch.setattr(context_assembler, "_resolve_user_today", _boom)
        rows = [_todo("a")]
        with structlog.testing.capture_logs() as logs:
            got = await PersonDayTodoService(_Inner(rows)).list_todos(user_id="ann")
        assert got is rows and not tc.turn_day_is_set()
        assert logs == [
            {
                "event": "person_day_resolve_failed",
                "error_type": "RuntimeError",
                "log_level": "warning",
            }
        ]

    def test_the_intent_layers_service_is_the_wrapper(self):
        from services.intent_service.todo_handlers import TodoIntentHandlers

        assert isinstance(TodoIntentHandlers().todo_service, PersonDayTodoService)


class TestTheResetAtTheTurnsTop:
    @pytest.mark.asyncio
    async def test_two_people_in_sequence_on_one_task_each_get_their_own_day(self, zones):
        service = PersonDayTodoService(_Inner([]))

        @tc.resets_turn_day
        async def turn(user_id):
            assert not tc.turn_day_is_set()  # nothing left from the turn before
            await service.list_todos(user_id=user_id)
            return tc.turn_day()

        assert await turn("ann") == (date(2026, 12, 24), LA)
        assert await turn("ben") == (date(2026, 12, 25), TOKYO)
        assert not tc.turn_day_is_set()

    @pytest.mark.asyncio
    async def test_a_turn_that_raises_leaves_no_day_behind(self, zones):
        service = PersonDayTodoService(_Inner([]))

        @tc.resets_turn_day
        async def turn(user_id):
            await service.list_todos(user_id=user_id)
            raise ValueError("boom")

        with pytest.raises(ValueError):
            await turn("ann")
        assert not tc.turn_day_is_set()

    def test_the_chat_turn_function_carries_the_reset(self):
        from services.intent.intent_service import IntentService

        wrapped = getattr(IntentService.process_intent, "__wrapped__", None)
        assert wrapped is not None and wrapped.__name__ == "process_intent"
        assert IntentService.process_intent.__qualname__ == wrapped.__qualname__


class TestAnUnsetReadIsVisible:
    def test_a_dated_row_read_unset_uses_utc_and_warns_with_the_site_only(self):
        late = _todo("a title that must not be logged", datetime(2026, 12, 27, 3, 0, tzinfo=UTC))
        with structlog.testing.capture_logs() as logs:
            lines = tc.group_todo_lines([late])
        assert len(lines) == 1
        assert logs == [
            {
                "event": "todo_list_turn_day_unset",
                "site": "group_todo_lines",
                "log_level": "warning",
            }
        ]
        assert tc.due_day(late) == date(2026, 12, 27)  # UTC's day, the honest fallback

    def test_undated_rows_read_unset_warn_nothing(self):
        with structlog.testing.capture_logs() as logs:
            tc.group_todo_lines([_todo("a"), _todo("a")])
            assert tc.due_tag(_todo("a")) == ""
        assert logs == []

    def test_a_set_day_warns_nothing(self):
        tc.set_turn_day(date(2026, 12, 24), LA)
        late = _todo("a", datetime(2026, 12, 27, 3, 0, tzinfo=UTC))
        with structlog.testing.capture_logs() as logs:
            assert tc.due_day(late) == date(2026, 12, 26)
            tc.group_todo_lines([late])
        assert logs == []


class TestANumberBindsTheRecordedLines:
    def test_a_list_shown_with_the_zone_set_is_answered_by_its_recorded_ids_when_unset(self):
        """Arch's condition 1. Two timed copies are one line on the person's clock and
        two on UTC's. The list turn records the line's ids; a later turn with no day
        set reads those ids and never regroups."""
        from services.intent_service.delete_todo_pick import _shown_lines

        a = _todo("call mom", datetime(2026, 12, 26, 17, 0, tzinfo=UTC))
        b = _todo("call mom", datetime(2026, 12, 27, 3, 0, tzinfo=UTC))
        c = _todo("buy milk")
        todos = [a, b, c]

        tc.set_turn_day(date(2026, 12, 24), LA)  # the list turn
        shown_lines = tc.group_todo_lines(todos)
        assert [[t.id for t in line] for line in shown_lines] == [[a.id, b.id], [c.id]]
        shown = SimpleNamespace(groups=[[t.id for t in line] for line in shown_lines])

        tc._TURN_DAY.set(None)  # the answering turn: nothing set
        with structlog.testing.capture_logs() as logs:
            answered = _shown_lines(shown, todos)
        assert [[t.id for t in line] for line in answered] == [[a.id, b.id], [c.id]]
        assert logs == []  # no regroup, so no day was read
