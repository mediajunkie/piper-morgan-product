"""Issue 2720: a to-do is overdue only after the end of its due day on the person's clock.

CXO's rule: on the due day itself a to-do is "due today". Arch's shape: one pure
predicate, ``temporal_utils.read_due_day``, that every surface calls (the general
reply's label in the context assembler, the standup's overdue offer, the attention
list), each resolving the person's today and zone once.

The due day is read two ways. An all-day date is stored as the named date at 00:00 UTC
(issue 2524, ``read_due_date``; the page's ``formatDueDate`` reads it back the same way),
so its day is its own UTC date. Any other value is a timed one, and its day is its local
date in the person's zone. The fixtures below sit at hours where the UTC day and the
person's day differ, west (America/Los_Angeles) and east (Asia/Tokyo) of UTC.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from services.intent_service.temporal_utils import read_due_date, read_due_day

LA = ZoneInfo("America/Los_Angeles")
TOKYO = ZoneInfo("Asia/Tokyo")


def _utc(y, mo, d, h=0, mi=0, s=0):
    return datetime(y, mo, d, h, mi, s, tzinfo=timezone.utc)


def _local(zone, y, mo, d, h, mi=0, s=0):
    return datetime(y, mo, d, h, mi, s, tzinfo=zone).astimezone(timezone.utc)


# ---------------------------------------------------------------------------
# The predicate, at hours where the UTC day and the person's day differ
# ---------------------------------------------------------------------------

# Los Angeles, 2026-12-19 17:30 PST = 2026-12-20 01:30 UTC: UTC is already on the 20th.
LA_NOW = _local(LA, 2026, 12, 19, 17, 30)
LA_TODAY = date(2026, 12, 19)
# Tokyo, 2026-12-20 08:00 JST = 2026-12-19 23:00 UTC: UTC is still on the 19th.
TOKYO_NOW = _local(TOKYO, 2026, 12, 20, 8, 0)
TOKYO_TODAY = date(2026, 12, 20)

CASES = [
    # (zone, today, now, due, bucket, days_overdue, all_day, past_due, why)
    # --- Los Angeles, timed ---
    (
        LA,
        LA_TODAY,
        LA_NOW,
        _local(LA, 2026, 12, 19, 9),
        "due_today",
        0,
        False,
        True,
        "timed, earlier today (09:00 PST, UTC Dec 19)",
    ),
    (
        LA,
        LA_TODAY,
        LA_NOW,
        _local(LA, 2026, 12, 19, 20),
        "due_today",
        0,
        False,
        False,
        "timed, later today (20:00 PST is Dec 20 04:00 UTC)",
    ),
    (
        LA,
        LA_TODAY,
        LA_NOW,
        _local(LA, 2026, 12, 18, 20),
        "overdue",
        1,
        False,
        False,
        "timed, yesterday (Dec 18 20:00 PST is Dec 19 04:00 UTC)",
    ),
    # --- Los Angeles, all-day (00:00 UTC on the named date) ---
    (
        LA,
        LA_TODAY,
        LA_NOW,
        _utc(2026, 12, 19),
        "due_today",
        0,
        True,
        False,
        "all-day today (Dec 18 16:00 PST as an instant, already passed)",
    ),
    (LA, LA_TODAY, LA_NOW, _utc(2026, 12, 18), "overdue", 1, True, False, "all-day yesterday"),
    (
        LA,
        LA_TODAY,
        LA_NOW,
        _utc(2026, 12, 20),
        "due_this_week",
        0,
        True,
        False,
        "all-day tomorrow (Dec 20 00:00 UTC has passed, but it is tomorrow's date)",
    ),
    # --- Tokyo, timed ---
    (
        TOKYO,
        TOKYO_TODAY,
        TOKYO_NOW,
        _local(TOKYO, 2026, 12, 20, 7),
        "due_today",
        0,
        False,
        True,
        "timed, earlier today (07:00 JST is Dec 19 22:00 UTC)",
    ),
    (
        TOKYO,
        TOKYO_TODAY,
        TOKYO_NOW,
        _local(TOKYO, 2026, 12, 20, 18),
        "due_today",
        0,
        False,
        False,
        "timed, later today (18:00 JST, UTC Dec 20)",
    ),
    (
        TOKYO,
        TOKYO_TODAY,
        TOKYO_NOW,
        _local(TOKYO, 2026, 12, 19, 23),
        "overdue",
        1,
        False,
        False,
        "timed, yesterday (Dec 19 23:00 JST)",
    ),
    # --- Tokyo, all-day ---
    (
        TOKYO,
        TOKYO_TODAY,
        TOKYO_NOW,
        _utc(2026, 12, 20),
        "due_today",
        0,
        True,
        False,
        "all-day today (Dec 20 09:00 JST as an instant, still ahead)",
    ),
    (
        TOKYO,
        TOKYO_TODAY,
        TOKYO_NOW,
        _utc(2026, 12, 19),
        "overdue",
        1,
        True,
        False,
        "all-day yesterday",
    ),
]


@pytest.mark.parametrize(
    "zone,today,now,due,bucket,days,all_day,past_due,why",
    CASES,
    ids=[c[-1] for c in CASES],
)
def test_due_day_reading(zone, today, now, due, bucket, days, all_day, past_due, why):
    reading = read_due_day(due, today, zone, now=now)
    assert reading.bucket == bucket, why
    assert reading.days_overdue == days, why
    assert reading.all_day is all_day, why
    assert reading.past_due is past_due, why


def test_served_case_all_day_due_today_then_one_day_overdue():
    """The beta read behind issue 2720: an all-day to-do due 2026-12-19, a person in
    Pacific time. At 07:30 on Dec 19 it is due today; on Dec 20 it is 1 day overdue."""
    due = read_due_date("today", "America/Los_Angeles")  # the stored shape, issue 2524
    assert due is not None and due.time().isoformat() == "00:00:00"
    stored = _utc(2026, 12, 19)  # what read_due_date stores for Dec 19
    morning = _local(LA, 2026, 12, 19, 7, 30)
    reading = read_due_day(stored, morning.astimezone(LA).date(), LA, now=morning)
    assert (reading.bucket, reading.days_overdue, reading.past_due) == ("due_today", 0, False)
    next_day = _local(LA, 2026, 12, 20, 7, 30)
    reading = read_due_day(stored, next_day.astimezone(LA).date(), LA, now=next_day)
    assert (reading.bucket, reading.days_overdue) == ("overdue", 1)


def test_none_and_week_boundaries():
    today = date(2026, 12, 19)
    assert read_due_day(None, today, LA).bucket == "none"
    assert read_due_day(_utc(2026, 12, 20), today, LA).bucket == "due_this_week"
    assert read_due_day(_utc(2026, 12, 26), today, LA).bucket == "due_this_week"
    assert read_due_day(_utc(2026, 12, 27), today, LA).bucket == "later"


def test_naive_value_is_read_as_utc():
    naive_all_day = datetime(2026, 12, 19)
    naive_timed = datetime(2026, 12, 20, 4, 0)  # Dec 19 20:00 PST
    assert read_due_day(naive_all_day, LA_TODAY, LA).all_day is True
    assert read_due_day(naive_all_day, LA_TODAY, LA).bucket == "due_today"
    assert read_due_day(naive_timed, LA_TODAY, LA).bucket == "due_today"


def test_accepted_ambiguity_timed_midnight_utc_reads_as_all_day():
    """Arch's ruling: a timed value exactly at midnight UTC reads as all-day, as the
    page (formatDueDate) and issue 2524 read it. Dec 19 00:00 UTC is Dec 18 16:00 in
    Los Angeles, yet it is read as due on Dec 19."""
    reading = read_due_day(_utc(2026, 12, 19), LA_TODAY, LA)
    assert reading.all_day is True
    assert reading.bucket == "due_today"


def test_no_zero_days_overdue_at_any_hour():
    """Across two days of hourly clocks, both kinds, both zones: overdue always means at
    least 1 day, and a row is never overdue on its own due day."""
    dues = [_utc(2026, 12, 19), _local(LA, 2026, 12, 19, 9), _local(TOKYO, 2026, 12, 19, 9)]
    for zone in (LA, TOKYO):
        for hour in range(48):
            now = _utc(2026, 12, 18) + timedelta(hours=hour)
            today = now.astimezone(zone).date()
            for due in dues:
                reading = read_due_day(due, today, zone, now=now)
                if reading.bucket == "overdue":
                    assert reading.days_overdue >= 1
                else:
                    assert reading.days_overdue == 0
                if reading.bucket == "due_today":
                    assert not (reading.all_day and reading.past_due)


def test_predicate_reads_no_clock():
    """Pure: the same arguments give the same reading whatever the wall clock says."""
    with patch("services.intent_service.temporal_utils.datetime") as fake:
        fake.side_effect = AssertionError("read_due_day touched the datetime class")
        fake.now.side_effect = AssertionError("read_due_day read the clock")
        reading = read_due_day(_utc(2026, 12, 19), LA_TODAY, LA)
    assert reading.bucket == "due_today"


# ---------------------------------------------------------------------------
# The three surfaces agree on the same rows
# ---------------------------------------------------------------------------


def _rows_for(zone):
    """Rows built from the REAL clock on the person's day (the attention handler reads
    the clock inside the function), covering both kinds on both sides of today."""
    now = datetime.now(timezone.utc)
    today = now.astimezone(zone).date()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)

    def local(d, h, mi=0, s=0):
        return datetime(d.year, d.month, d.day, h, mi, s, tzinfo=zone).astimezone(timezone.utc)

    def all_day(d):
        return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)

    specs = [
        ("all-day today", all_day(today)),
        ("all-day yesterday", all_day(yesterday)),
        ("all-day tomorrow", all_day(tomorrow)),
        ("timed today first second", local(today, 0, 0, 1)),
        ("timed today last second", local(today, 23, 59, 59)),
        ("timed yesterday late", local(yesterday, 23, 0)),
        ("timed three days ago", local(today - timedelta(days=3), 12, 0)),
        ("no due date", None),
    ]
    return [
        SimpleNamespace(id=str(uuid4()), text=t, due_date=d, completed=False, priority="medium")
        for t, d in specs
    ]


class _FakeTodoService:
    def __init__(self, todos):
        self.todos = todos

    async def list_todos(self, user_id, include_completed=False, **kwargs):
        return list(self.todos)


def _attention_scope(rows):
    """A session whose dated read applies the statement's own upper bound, as the
    database would; other reads return nothing."""
    session = AsyncMock()

    async def _execute(stmt, *args, **kwargs):
        params = list(stmt.compile().params.values())
        bounds = [v for v in params if isinstance(v, datetime)]
        result = MagicMock()
        if "todos" in str(stmt).lower() and len(bounds) == 1:
            out = [r for r in rows if r.due_date is not None and r.due_date < bounds[0]]
            out.sort(key=lambda r: r.due_date)
        else:
            out = []
        result.scalars.return_value.all.return_value = out
        return result

    session.execute = _execute
    scope = MagicMock()
    scope.__aenter__ = AsyncMock(return_value=session)
    scope.__aexit__ = AsyncMock(return_value=False)
    return scope


@pytest.mark.asyncio
@pytest.mark.parametrize("zone_name", ["America/Los_Angeles", "Asia/Tokyo"])
async def test_general_reply_standup_and_attention_agree(zone_name):
    from services.domain.models import Intent
    from services.intent_service.context_assembler import ContextAssembler
    from services.intent_service.handlers.attention import handle_attention_query
    from services.intent_service.standup_todo_offer import find_overdue_todos
    from services.shared_types import IntentCategory

    zone = ZoneInfo(zone_name)
    rows = _rows_for(zone)
    user_id = str(uuid4())
    tz_getter = AsyncMock(return_value=zone_name)

    # The general reply's label (the floor's pending-todo context).
    with (
        patch(
            "services.todo.todo_management_service.TodoManagementService",
            return_value=_FakeTodoService(rows),
        ),
        patch("services.intent_service.context_assembler.user_timezone_name", new=tz_getter),
    ):
        gathered = await ContextAssembler()._compute_pending_todos(user_id)
    labels = {t["text"]: t["deadline_proximity"] for t in gathered["pending_todos"]}

    # The standup's overdue offer.
    with patch("services.utils.datetime_utils.user_timezone_name", new=tz_getter):
        standup_overdue = {
            t.text for t in await find_overdue_todos(_FakeTodoService(rows), user_id)
        }

    # The attention list.
    svc = MagicMock()
    intent = Intent(
        category=IntentCategory.QUERY,
        action="attention_query",
        context={"original_message": "what needs my attention", "user_id": user_id},
    )
    router = "services.integrations.calendar.calendar_integration_router.CalendarIntegrationRouter"
    with (
        patch(
            "services.intent_service.handlers.attention.AsyncSessionFactory.session_scope",
            return_value=_attention_scope(rows),
        ),
        patch("services.utils.datetime_utils.user_timezone_name", new=tz_getter),
        patch(f"{router}.authenticate", new=AsyncMock(return_value=False)),
    ):
        result = await handle_attention_query(svc, intent, "wf-2720", "session-2720", user_id)
    attention_today = {d["text"] for d in result.intent_data["due_today_todos"]}
    attention_overdue = {o["text"] for o in result.intent_data["overdue_todos"]}

    expected_overdue = {"all-day yesterday", "timed yesterday late", "timed three days ago"}
    expected_today = {"all-day today", "timed today first second", "timed today last second"}
    assert {t for t, b in labels.items() if b == "overdue"} == expected_overdue
    assert {t for t, b in labels.items() if b == "due_today"} == expected_today
    assert labels["all-day tomorrow"] == "due_this_week"
    assert labels["no due date"] == "none"
    assert standup_overdue == expected_overdue
    assert attention_overdue == expected_overdue
    assert attention_today == expected_today
    ages = {o["text"]: o["days_overdue"] for o in result.intent_data["overdue_todos"]}
    assert ages == {"all-day yesterday": 1, "timed yesterday late": 1, "timed three days ago": 3}
    assert "0 days overdue" not in result.message
    # An all-day item has no time, so it is never "due earlier today".
    assert "all-day today (due today)" in result.message


@pytest.mark.asyncio
async def test_unusable_zone_degrades_to_utc_on_every_surface():
    """The attention handler's fallback, shared: an unknown zone name reads the UTC day."""
    from services.intent_service.context_assembler import _resolve_user_today
    from services.intent_service.standup_todo_offer import find_overdue_todos

    bad = AsyncMock(return_value="Not/AZone")
    before = datetime.now(timezone.utc).date()
    with patch("services.intent_service.context_assembler.user_timezone_name", new=bad):
        today, zone = await _resolve_user_today(str(uuid4()))
    after = datetime.now(timezone.utc).date()
    assert zone is timezone.utc
    assert today in {before, after}

    yesterday = datetime.now(timezone.utc).date() - timedelta(days=1)
    rows = [
        SimpleNamespace(
            id=str(uuid4()),
            text="all-day yesterday",
            due_date=datetime(yesterday.year, yesterday.month, yesterday.day, tzinfo=timezone.utc),
            completed=False,
        )
    ]
    with patch("services.utils.datetime_utils.user_timezone_name", new=bad):
        overdue = await find_overdue_todos(_FakeTodoService(rows), str(uuid4()))
    assert [t.text for t in overdue] == ["all-day yesterday"]
