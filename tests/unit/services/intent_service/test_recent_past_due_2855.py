"""Issue 2855: a to-do can be recorded as already late.

Served on beta 2026-12-26: "add a to-do to review prs due Dec 20", sent on Dec 26,
stored December 20, 2027. Arch's rule (2026-12-26): a month and day with no year is the
first such date, starting from last year, on or after the person's today minus 31 days.
A stored day already past is said in the list's own words (CXO): "overdue, was due
Sunday, December 20". The API never refused a past date; that is pinned here too.
"""

from datetime import date, datetime, timezone

import pytest

from services.consciousness.todo_consciousness import due_words, with_due_clause
from services.intent_service import temporal_utils as tu
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
    todos,
)
from tests.unit.services.intent_service.test_todo_no_title_2773 import (  # noqa: F401
    _send,
    _sid,
    created,
)

DEC_26 = datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc)
JAN_5 = datetime(2027, 1, 5, 10, 0, tzinfo=timezone.utc)


def _at(monkeypatch, now, zone="UTC"):
    """The clock, and the zone the person has set (``None`` for a person with none).
    A reply says a day is overdue only against a zone the person set."""
    from unittest.mock import AsyncMock

    import services.utils.user_timezone as tz_mod

    monkeypatch.setattr(tu, "_anchor_now", lambda user_timezone=None: now)
    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value=zone))


def _day(phrase):
    read = tu.read_due_date(phrase)
    return None if read is None else read.date()


@pytest.mark.parametrize(
    "now,phrase,expected",
    [
        (DEC_26, "due Dec 20", date(2026, 12, 20)),  # six days ago: that day, late
        (DEC_26, "due Jan 3", date(2027, 1, 3)),  # the next one
        (DEC_26, "Dec 26", date(2026, 12, 26)),  # today
        (DEC_26, "Nov 25", date(2026, 11, 25)),  # 31 days back, the edge
        (DEC_26, "Nov 24", date(2027, 11, 24)),  # 32 days back: next year's
        (JAN_5, "due Dec 28", date(2026, 12, 28)),  # last year's, late
        (JAN_5, "Dec 4", date(2027, 12, 4)),  # 32 days back: this year's, ahead
        (JAN_5, "Jan 6", date(2027, 1, 6)),
    ],
)
def test_a_month_and_day_with_no_year(monkeypatch, now, phrase, expected):
    _at(monkeypatch, now)
    assert _day(phrase) == expected


def test_an_iso_date_stays_as_written(monkeypatch):
    _at(monkeypatch, DEC_26)
    assert _day("2025-01-02") == date(2025, 1, 2)
    assert _day("2027-12-20") == date(2027, 12, 20)


def _due(year, month, day):
    return datetime(year, month, day, tzinfo=timezone.utc)


def test_a_past_day_is_said_in_the_lists_words():
    """CXO's line, 2026-12-26."""
    today = date(2026, 12, 26)
    assert due_words(_due(2026, 12, 20), 2026, today) == "overdue, was due Sunday, December 20"
    assert due_words(_due(2026, 12, 26), 2026, today) == "due Saturday, December 26"  # today
    assert due_words(_due(2026, 12, 28), 2026, today) == "due Monday, December 28"
    # the year is said when it is not the person's current year
    assert (
        due_words(_due(2026, 12, 28), 2027, date(2027, 1, 5))
        == "overdue, was due Monday, December 28, 2026"
    )
    # with no clock to go by, a day is never called overdue
    assert due_words(_due(2026, 12, 20), 2026) == "due Sunday, December 20"
    assert (
        with_due_clause("I've added 'review prs' to Launch.", _due(2026, 12, 20), 2026, today)
        == "I've added 'review prs' to Launch, overdue, was due Sunday, December 20."
    )


@pytest.mark.asyncio
async def test_due_dec_20_written_on_dec_26_is_stored_this_year_and_said_as_overdue(
    monkeypatch, service, todos, created
):
    _at(monkeypatch, DEC_26)
    out = await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to review prs due Dec 20",
        {"text": "review prs", "due": "Dec 20"},
    )
    assert [c["text"] for c in created] == ["review prs"]
    assert created[0]["due_date"].date() == date(2026, 12, 20)
    assert (
        out.message
        == "I've added 'review prs' to your to-dos, overdue, was due Sunday, December 20."
    )


@pytest.mark.asyncio
async def test_due_jan_3_written_on_dec_26_is_next_year_and_said_as_due(
    monkeypatch, service, todos, created
):
    _at(monkeypatch, DEC_26)
    out = await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to review prs due Jan 3",
        {"text": "review prs", "due": "Jan 3"},
    )
    assert created[0]["due_date"].date() == date(2027, 1, 3)
    assert out.message == "I've added 'review prs' to your to-dos, due Sunday, January 3, 2027."


@pytest.mark.asyncio
async def test_due_dec_28_written_on_jan_5_is_last_year_and_said_as_overdue(
    monkeypatch, service, todos, created
):
    _at(monkeypatch, JAN_5)
    out = await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to review prs due Dec 28",
        {"text": "review prs", "due": "Dec 28"},
    )
    assert created[0]["due_date"].date() == date(2026, 12, 28)
    assert (
        out.message
        == "I've added 'review prs' to your to-dos, overdue, was due Monday, December 28, 2026."
    )


# --- no zone: never overdue (Arch's condition) ------------------------------------------


@pytest.mark.asyncio
async def test_with_no_zone_a_day_is_said_as_due_even_when_the_server_clock_is_past_it(
    monkeypatch, service, todos, created
):
    """A person with no zone set writes at 17:00 Pacific on Dec 26; the server (UTC) is
    already on Dec 27. The day has not ended for the person, and the only clock left is
    the server's, so the reply says "due". The stored date is unchanged."""
    server = datetime(2026, 12, 27, 1, 0, tzinfo=timezone.utc)
    _at(monkeypatch, server, zone=None)
    out = await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to review prs due Dec 26",
        {"text": "review prs", "due": "Dec 26"},
    )
    assert created[0]["due_date"].date() == date(2026, 12, 26)
    assert out.message == "I've added 'review prs' to your to-dos, due Saturday, December 26."
    assert "overdue" not in out.message


@pytest.mark.asyncio
@pytest.mark.parametrize("zone", [None, "", "Not/AZone"])
async def test_person_today_is_none_without_a_zone_that_builds(monkeypatch, zone):
    from unittest.mock import AsyncMock

    import services.utils.user_timezone as tz_mod
    from services.intent_service.todo_handlers import TodoIntentHandlers

    asked = []
    monkeypatch.setattr(tu, "_anchor_now", lambda z=None: asked.append(z) or DEC_26)
    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value=zone))
    assert await TodoIntentHandlers._person_today("u", date(2026, 12, 20)) is None
    assert asked == []  # the server clock is never read for this


@pytest.mark.asyncio
async def test_person_today_reads_the_clock_in_the_zone_the_person_set(monkeypatch):
    from unittest.mock import AsyncMock

    import services.utils.user_timezone as tz_mod
    from services.intent_service.todo_handlers import TodoIntentHandlers

    asked = []
    monkeypatch.setattr(tu, "_anchor_now", lambda z=None: asked.append(z) or DEC_26)
    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value="America/Los_Angeles"))
    assert await TodoIntentHandlers._person_today("u", date(2026, 12, 20)) == DEC_26.date()
    assert asked == ["America/Los_Angeles"]
    assert await TodoIntentHandlers._person_today("u", None) is None


@pytest.mark.asyncio
async def test_the_dated_question_with_no_zone_says_due(monkeypatch):
    from tests.unit.services.intent_service.test_dated_consent_2797 import _ask
    from tests.unit.services.intent_service.test_floor_category_write_2219 import _service

    _at(monkeypatch, DEC_26, zone=None)
    _, ask = await _ask(
        _service(action="create_todo"),
        "add a to-do to review prs due Dec 20",
        {"text": "review prs", "due": "Dec 20"},
    )
    assert ask.words.question == (
        'Add "review prs" to your to-dos, due Sunday, December 20? (yes/no)'
    )


# --- the consent question shows the same words ----------------------------------------


@pytest.mark.asyncio
async def test_the_dated_question_says_a_past_day_as_overdue(monkeypatch):
    """Where a create asks first, the question shows the day the yes will store, in the
    same words the reply then uses."""
    from unittest.mock import AsyncMock

    import services.utils.user_timezone as tz_mod
    from tests.unit.services.intent_service.test_dated_consent_2797 import _ask
    from tests.unit.services.intent_service.test_floor_category_write_2219 import _service

    _at(monkeypatch, DEC_26)
    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value="UTC"))
    _, ask = await _ask(
        _service(action="create_todo"),
        "add a to-do to review prs due Dec 20",
        {"text": "review prs", "due": "Dec 20"},
    )
    assert ask.words.question == (
        'Add "review prs" to your to-dos, overdue, was due Sunday, December 20? (yes/no)'
    )
    _, ask = await _ask(
        _service(action="create_todo"),
        "add a to-do to review prs due Jan 3",
        {"text": "review prs", "due": "Jan 3"},
    )
    assert ask.words.question == (
        'Add "review prs" to your to-dos, due Sunday, January 3, 2027? (yes/no)'
    )


# --- the API ------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("due", ["2026-12-20", "2026-12-20T00:00:00+00:00", "2020-01-02"])
async def test_the_api_accepts_a_past_iso_due_date(due):
    """Arch, 2026-12-26: ``POST /api/v1/todos`` does not refuse a past date. (Web's 422
    on beta came from a body that sent ``text`` where the route requires ``title``.)"""
    from unittest.mock import AsyncMock, MagicMock

    from web.api.routes import todos as route

    async def _keep(todo):
        return todo

    repo = MagicMock()
    repo.create_todo = AsyncMock(side_effect=_keep)
    repo.create = AsyncMock(side_effect=_keep)
    user = MagicMock()
    user.sub = user.user_id = "3f7b8a52-2855-4b00-9e00-000000002855"
    await route.create_todo(
        route.CreateTodoRequest(title="pin 2855", due_date=due), current_user=user, todo_repo=repo
    )
    calls = repo.create_todo.await_args_list or repo.create.await_args_list
    assert len(calls) == 1
    assert calls[0].args[0].due_date.date().isoformat() == due[:10]


def test_the_api_requires_a_title():
    from pydantic import ValidationError

    from web.api.routes import todos as route

    with pytest.raises(ValidationError) as raised:
        route.CreateTodoRequest(text="no title", due_date="2026-12-20")
    assert raised.value.errors()[0]["loc"] == ("title",)


# --- what the stored row then is on every other surface --------------------------------


def test_the_stored_day_is_overdue_by_the_one_predicate(monkeypatch):
    """The list's "(overdue, was due Sun, Dec 20)" (issue 2794) and "the overdue one"
    (issue 2808) both go by ``read_due_day``. The value a create stores for "due Dec 20"
    on Dec 26 reads there as six days overdue; "due Jan 3" does not."""
    _at(monkeypatch, DEC_26)
    today = DEC_26.date()
    late = tu.read_due_day(tu.read_due_date("due Dec 20"), today, timezone.utc)
    assert (late.bucket, late.days_overdue, late.all_day) == ("overdue", 6, True)
    ahead = tu.read_due_day(tu.read_due_date("due Jan 3"), today, timezone.utc)
    assert ahead.bucket != "overdue" and ahead.days_overdue == 0


@pytest.mark.asyncio
async def test_a_yes_given_after_the_shown_day_has_passed_says_it_is_overdue(monkeypatch):
    """The yes stores the date the question bound (issue 2797, unchanged). The reply's
    words go by the clock at the reply, so they are true when they are said."""
    from unittest.mock import AsyncMock, MagicMock
    from zoneinfo import ZoneInfo

    import services.utils.user_timezone as tz_mod
    from services.todo.todo_management_service import TodoManagementService
    from tests.unit.services.intent_service.test_dated_consent_2797 import (
        DATE_FIRST,
        FRIDAY,
        PACIFIC,
        ROUTER_ARGS,
        SATURDAY_UTC,
        _ask,
        _yes,
    )
    from tests.unit.services.intent_service.test_floor_category_write_2219 import _service

    state = {"now": FRIDAY}
    stored = []

    async def _create(self, user_id, text, priority="medium", **kwargs):
        stored.append({"text": text, **kwargs})
        return MagicMock(id="t-2855", text=text, priority=priority, completed=False)

    monkeypatch.setattr(tu, "_anchor_now", lambda tz=None: state["now"])
    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value=PACIFIC))
    monkeypatch.setattr(TodoManagementService, "create_todo", _create)
    service = _service(action="create_todo")
    intent, ask = await _ask(service, DATE_FIRST, ROUTER_ARGS)
    assert (
        ask.words.question == 'Add "buy milk" to your to-dos, due Saturday, December 19? (yes/no)'
    )
    state["now"] = datetime(2026, 12, 22, 9, 0, tzinfo=ZoneInfo(PACIFIC))
    result = await _yes(service, intent, ask)
    assert stored == [{"text": "buy milk", "due_date": SATURDAY_UTC}]
    assert result["message"] == (
        "I've added 'buy milk' to your to-dos, overdue, was due Saturday, December 19."
    )
