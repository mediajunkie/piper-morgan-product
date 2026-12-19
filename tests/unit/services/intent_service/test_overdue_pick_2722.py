"""Issue 2722: "the overdue one" in a to-do pick uses the due-day predicate.

Issue 2720 gave "overdue" one meaning for to-dos: overdue only after the end of the due
day on the person's clock (``temporal_utils.read_due_day``). The "which one do you
mean?" pick (the #1906 clear pick and the #1987 delete/complete pick, both bound by
``reminder_clear._resolve_pick_target``) still compared the stored instant with now, so
an all-day to-do due today read as overdue once UTC had passed midnight (every evening
west of UTC).

Arch's ruling: for the ``todo`` noun the status form asks the shared predicate against
the person's today and zone; the ``reminder`` noun keeps the instant (a reminder carries
a time). The answer turn stays offline: the person's zone name is read at ARM time and
rides the record (``reminder_clear.PICK_ZONE_KEY``); the answer turn reads today on the
clock in that zone (``pick_clock``). A record armed before the field existed reads UTC.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from services.intent_service import delete_todo_pick as dtp
from services.intent_service import reminder_clear as rc

LA = ZoneInfo("America/Los_Angeles")
TOKYO = ZoneInfo("Asia/Tokyo")
_USER = "3f7b8a52-2722-4b00-9e00-000000002722"
_TEXTS = ["pay rent", "file taxes"]

# 2026-12-19 20:00 in Los Angeles is 2026-12-20 04:00 UTC: the UTC day has turned, the
# person's has not.
LA_EVENING = datetime(2026, 12, 20, 4, 0, tzinfo=timezone.utc)
# 2026-12-20 08:00 in Tokyo is 2026-12-19 23:00 UTC: the person's day has turned, UTC's
# has not.
TOKYO_MORNING = datetime(2026, 12, 19, 23, 0, tzinfo=timezone.utc)


def _all_day(y, m, d):
    return datetime(y, m, d, tzinfo=timezone.utc).isoformat()


def _resolve(due, now, zone_name, noun="todo"):
    today, zone = rc.pick_clock(zone_name, now=now)
    return rc._resolve_pick_target("the overdue one", _TEXTS, due, noun, today, zone)


class _Clock(datetime):
    """``datetime`` with a fixed ``now``, for the answer turns (which read the clock)."""

    fixed = LA_EVENING

    @classmethod
    def now(cls, tz=None):
        return cls.fixed if tz is None else cls.fixed.astimezone(tz)


# ---------------------------------------------------------------------------
# The binder: todo noun reads the due day, reminder noun keeps the instant
# ---------------------------------------------------------------------------


def test_all_day_due_today_pacific_evening_is_not_the_overdue_one():
    due = [_all_day(2026, 12, 19), _all_day(2026, 12, 24)]
    assert _resolve(due, LA_EVENING, "America/Los_Angeles") == ("none", None)


def test_all_day_due_yesterday_is_the_overdue_one():
    due = [_all_day(2026, 12, 19), _all_day(2026, 12, 18)]
    assert _resolve(due, LA_EVENING, "America/Los_Angeles") == ("bound", 1)


def test_two_due_before_today_is_ambiguous():
    due = [_all_day(2026, 12, 17), _all_day(2026, 12, 18)]
    assert _resolve(due, LA_EVENING, "America/Los_Angeles") == ("ambiguous", None)


def test_timed_due_earlier_today_is_not_overdue_for_a_todo():
    """A timed to-do whose moment passed today is still due today, not overdue."""
    earlier_today = datetime(2026, 12, 19, 9, 0, tzinfo=LA).astimezone(timezone.utc)
    due = [earlier_today.isoformat(), _all_day(2026, 12, 24)]
    assert _resolve(due, LA_EVENING, "America/Los_Angeles") == ("none", None)


def test_reminder_noun_keeps_the_instant():
    """The same rows under the reminder noun: a moment that has passed is overdue,
    whatever the day (the reminder noun is untouched by this issue)."""
    earlier_today = datetime(2026, 12, 19, 9, 0, tzinfo=LA).astimezone(timezone.utc)
    due = [earlier_today.isoformat(), _all_day(2026, 12, 24)]
    with patch.object(rc, "datetime", _Clock):
        _Clock.fixed = LA_EVENING
        assert rc._resolve_pick_target(
            "the overdue one", _TEXTS, due, "reminder", date(2026, 12, 19), LA
        ) == ("bound", 0)
        # And with no noun at all (the pre-2722 call shape) it is the instant too.
        assert rc._resolve_pick_target("the overdue one", _TEXTS, due) == ("bound", 0)


def test_tokyo_morning_all_day_yesterday_is_overdue():
    """East of UTC the person's day turns first: an all-day row due on the 19th is
    overdue on the morning of the 20th in Tokyo, while UTC still reads the 19th."""
    due = [_all_day(2026, 12, 19), _all_day(2026, 12, 24)]
    assert _resolve(due, TOKYO_MORNING, "Asia/Tokyo") == ("bound", 0)
    assert _resolve(due, TOKYO_MORNING, None) == ("none", None)


def test_tokyo_timed_due_today_is_not_overdue():
    """A timed row due at 01:00 on the 20th in Tokyo (16:00 UTC on the 19th) is due
    today on that Tokyo morning, though its instant has passed."""
    due = [datetime(2026, 12, 20, 1, 0, tzinfo=TOKYO).isoformat(), _all_day(2026, 12, 24)]
    assert _resolve(due, TOKYO_MORNING, "Asia/Tokyo") == ("none", None)


# ---------------------------------------------------------------------------
# The clock the answer turn reads
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("zone_name", [None, "", "Not/AZone", 42])
def test_record_without_a_usable_zone_reads_utc(zone_name):
    today, zone = rc.pick_clock(zone_name, now=LA_EVENING)
    assert zone is timezone.utc
    assert today == date(2026, 12, 20)


def test_record_zone_gives_the_persons_today():
    today, zone = rc.pick_clock("America/Los_Angeles", now=LA_EVENING)
    assert zone == LA
    assert today == date(2026, 12, 19)


# ---------------------------------------------------------------------------
# Arm time: the zone name rides the record
# ---------------------------------------------------------------------------


def test_clear_pick_record_carries_the_zone():
    record = rc._pick_target_offer(
        _USER,
        "clear",
        "todo",
        ["a"],
        ["pay rent"],
        [None],
        "clear my todo",
        "q",
        user_zone="America/Los_Angeles",
    )
    assert record["pending_action"][rc.PICK_ZONE_KEY] == "America/Los_Angeles"


def test_delete_pick_record_carries_the_zone():
    record = dtp._pick_offer(
        _USER,
        "todo",
        ["a"],
        ["pay rent"],
        [None],
        "delete a todo",
        "q",
        user_zone="Asia/Tokyo",
    )
    assert record["pending_action"][rc.PICK_ZONE_KEY] == "Asia/Tokyo"


@pytest.mark.asyncio
async def test_zone_is_read_for_the_todo_noun_only():
    getter = AsyncMock(return_value="America/Los_Angeles")
    with patch("services.utils.datetime_utils.user_timezone_name", new=getter):
        assert await rc.pick_zone_name(_USER, "todo") == "America/Los_Angeles"
        assert await rc.pick_zone_name(_USER, None) == "America/Los_Angeles"
        assert await rc.pick_zone_name(_USER, "reminder") is None
        assert await rc.pick_zone_name(None, "todo") is None
    assert getter.await_count == 2


class _Offers:
    def __init__(self):
        self.stored = None

    def set_pending_offer(self, session_id, offer, user_id=None):
        self.stored = offer


class _Todos:
    def __init__(self, rows):
        self.rows = rows

    async def list_todos(self, user_id, include_completed=False, **kwargs):
        return list(self.rows)


def _row(text, due):
    return SimpleNamespace(
        id=str(uuid4()), text=text, due_date=due, reminder_date=None, completed=False
    )


@pytest.mark.asyncio
async def test_arm_delete_pick_binds_the_zone_at_arm_time():
    rows = [_row("pay rent", datetime(2026, 12, 19, tzinfo=timezone.utc))]
    offers = _Offers()
    getter = AsyncMock(return_value="America/Los_Angeles")
    with (
        patch("services.utils.datetime_utils.user_timezone_name", new=getter),
        patch.object(dtp, "last_numbered_list", return_value=None),
        patch.object(dtp, "_last_list_kind", return_value=None),
    ):
        question = await dtp.arm_delete_pick(
            "delete a todo", "s-2722", _USER, uuid4(), _Todos(rows), offers
        )
    assert question
    assert offers.stored["pending_action"][rc.PICK_ZONE_KEY] == "America/Los_Angeles"


@pytest.mark.asyncio
async def test_arm_named_line_pick_binds_the_zone_at_arm_time():
    rows = [_row("pay rent", None), _row("pay rent online", None)]
    offers = _Offers()
    getter = AsyncMock(return_value="Asia/Tokyo")
    with (
        patch("services.utils.datetime_utils.user_timezone_name", new=getter),
        patch.object(dtp, "_last_list_kind", return_value=None),
    ):
        question = await dtp.arm_named_line_pick(
            dtp.VERB_DELETE,
            "delete pay rent",
            "s-2722",
            _USER,
            uuid4(),
            [[rows[0]], [rows[1]]],
            None,
            offers,
        )
    assert question
    assert offers.stored["pending_action"][rc.PICK_ZONE_KEY] == "Asia/Tokyo"


# ---------------------------------------------------------------------------
# The answer turns read the record's zone, and an old record reads UTC
# ---------------------------------------------------------------------------


def _intent_service():
    return SimpleNamespace(
        workflow_offer_service=_Offers(),
        todo_handlers=SimpleNamespace(todo_service=object()),
    )


def _clear_payload(due, zone_name, with_key=True):
    payload = rc._pick_target_offer(
        _USER,
        "clear",
        "todo",
        ["id-0", "id-1"],
        _TEXTS,
        due,
        "clear my todos",
        "q",
        user_zone=zone_name,
    )["pending_action"]
    if not with_key:
        payload.pop(rc.PICK_ZONE_KEY)
    return payload


async def _clear_turn(payload, acted):
    _Clock.fixed = LA_EVENING
    with (
        patch.object(rc, "datetime", _Clock),
        patch.object(rc, "_act_on_resolved_targets", new=acted),
        patch(
            "services.intent_service.inversion_live.read_op_claims_turn",
            new=AsyncMock(return_value=None),
        ),
    ):
        return await rc._handle_pick_target_turn(
            payload, "the overdue one", "s-2722", _USER, _intent_service()
        )


@pytest.mark.asyncio
async def test_clear_answer_turn_all_day_due_today_is_not_bound():
    acted = AsyncMock(
        return_value=SimpleNamespace(message="done", intent_data={}, requires_clarification=False)
    )
    payload = _clear_payload(
        [_all_day(2026, 12, 19), _all_day(2026, 12, 24)], "America/Los_Angeles"
    )
    await _clear_turn(payload, acted)
    acted.assert_not_awaited()


@pytest.mark.asyncio
async def test_clear_answer_turn_due_yesterday_is_bound():
    acted = AsyncMock(
        return_value=SimpleNamespace(message="done", intent_data={}, requires_clarification=False)
    )
    payload = _clear_payload(
        [_all_day(2026, 12, 19), _all_day(2026, 12, 18)], "America/Los_Angeles"
    )
    out = await _clear_turn(payload, acted)
    acted.assert_awaited_once()
    assert acted.await_args.args[8] == ["id-1"]
    assert out["message"] == "done"


@pytest.mark.asyncio
async def test_clear_answer_turn_record_without_zone_reads_utc():
    """A record armed before the field existed: no crash, UTC's day. On the Pacific
    evening UTC's day has turned, so the row due on the 19th reads overdue there."""
    acted = AsyncMock(
        return_value=SimpleNamespace(message="done", intent_data={}, requires_clarification=False)
    )
    payload = _clear_payload([_all_day(2026, 12, 19), _all_day(2026, 12, 24)], None, with_key=False)
    assert rc.PICK_ZONE_KEY not in payload
    await _clear_turn(payload, acted)
    acted.assert_awaited_once()
    assert acted.await_args.args[8] == ["id-0"]


@pytest.mark.asyncio
async def test_clear_reask_keeps_the_zone():
    payload = _clear_payload([None, None], "America/Los_Angeles")
    service = _intent_service()
    with patch(
        "services.intent_service.inversion_live.read_op_claims_turn",
        new=AsyncMock(return_value=None),
    ):
        await rc._handle_pick_target_turn(payload, "the zebra one", "s-2722", _USER, service)
    stored = service.workflow_offer_service.stored
    assert stored["pending_action"]["pick_target_reasked"] is True
    assert stored["pending_action"][rc.PICK_ZONE_KEY] == "America/Los_Angeles"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "zone_name,with_key,expected",
    [
        ("America/Los_Angeles", True, None),  # due today on the person's day
        (None, False, 0),  # an old record reads UTC, whose day has turned
    ],
)
async def test_delete_answer_turn_reads_the_record_zone(zone_name, with_key, expected):
    record = dtp._pick_offer(
        _USER,
        "todo",
        ["id-0", "id-1"],
        _TEXTS,
        [_all_day(2026, 12, 19), _all_day(2026, 12, 24)],
        "delete a todo",
        "q",
        user_zone=zone_name,
    )
    if not with_key:
        record["pending_action"].pop(rc.PICK_ZONE_KEY)
    bound = AsyncMock(return_value={"message": "confirm?"})
    _Clock.fixed = LA_EVENING
    with (
        patch.object(rc, "datetime", _Clock),
        patch.object(dtp, "_arm_bound_delete", new=bound),
        patch(
            "services.intent_service.inversion_live.read_op_claims_turn",
            new=AsyncMock(return_value=None),
        ),
    ):
        await dtp.handle_delete_todo_pick_turn(
            record, "the overdue one", "s-2722", _USER, _intent_service()
        )
    if expected is None:
        bound.assert_not_awaited()
    else:
        bound.assert_awaited_once()
        assert bound.await_args.args[0] == f"id-{expected}"


# ---------------------------------------------------------------------------
# The pick agrees with the standup's overdue offer on the same rows
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("zone_name", ["America/Los_Angeles", "Asia/Tokyo"])
async def test_pick_and_standup_agree(zone_name):
    """The rows of the 2720 agreement pin, on the real clock: the set the pick reads as
    overdue (each row bound at arm time by ``_due_iso``, the zone read by
    ``pick_zone_name``, today by ``pick_clock``) is the standup offer's set."""
    from services.intent_service.standup_todo_offer import find_overdue_todos
    from tests.unit.services.intent_service.test_due_day_predicate_2720 import (
        _FakeTodoService,
        _rows_for,
    )

    rows = _rows_for(ZoneInfo(zone_name))
    getter = AsyncMock(return_value=zone_name)
    with patch("services.utils.datetime_utils.user_timezone_name", new=getter):
        standup = {t.text for t in await find_overdue_todos(_FakeTodoService(rows), _USER)}
        zone = await rc.pick_zone_name(_USER, "todo")
    today, tz = rc.pick_clock(zone)
    pick = {
        r.text
        for r in rows
        if rc._resolve_pick_target(
            "the overdue one", [r.text], [rc._due_iso(r, "todo")], "todo", today, tz
        )
        == ("bound", 0)
    }
    assert pick == standup
    assert pick == {"all-day yesterday", "timed yesterday late", "timed three days ago"}
