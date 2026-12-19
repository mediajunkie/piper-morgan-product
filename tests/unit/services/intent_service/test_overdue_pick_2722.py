"""Issue 2722: "the overdue one" in a to-do pick uses the due-day predicate.

Issue 2720 gave "overdue" one meaning for to-dos: overdue only after the end of the due
day on the person's clock (``temporal_utils.read_due_day``). The "which one do you
mean?" pick (the #1906 clear pick and the #1987 delete/complete pick, both bound by
``reminder_clear._resolve_pick_target``) still compared the stored instant with now, so
an all-day to-do due today read as overdue once UTC had passed midnight (every evening
west of UTC).

Arch's ruling (01MA7QT5DTAMN916ZRJR8KKZ54): for the ``todo`` noun the status form asks
the shared predicate against the person's today and zone; the ``reminder`` noun keeps
the instant (a reminder carries a time). The zone is resolved on the ANSWER turn
(``reminder_clear.answer_day``), once, by the async turn. Nothing is bound at arm time:
the pick record binds the candidates, not the clock, so no arm path can forget it.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo

import pytest

from services.intent_service import delete_todo_pick as dtp
from services.intent_service import reminder_clear as rc

LA = ZoneInfo("America/Los_Angeles")
TOKYO = ZoneInfo("Asia/Tokyo")
_USER = "3f7b8a52-2722-4b00-9e00-000000002722"
_TEXTS = ["pay rent", "file taxes"]
_ZONE_GETTER = "services.utils.datetime_utils.user_timezone_name"

# 2026-12-19 20:00 in Los Angeles is 2026-12-20 04:00 UTC: the UTC day has turned, the
# person's has not.
LA_EVENING = datetime(2026, 12, 20, 4, 0, tzinfo=timezone.utc)
# 2026-12-20 08:00 in Tokyo is 2026-12-19 23:00 UTC: the person's day has turned, UTC's
# has not.
TOKYO_MORNING = datetime(2026, 12, 19, 23, 0, tzinfo=timezone.utc)


def _all_day(y, m, d):
    return datetime(y, m, d, tzinfo=timezone.utc).isoformat()


def _resolve(due, now, zone, noun="todo"):
    return rc._resolve_pick_target(
        "the overdue one", _TEXTS, due, noun, now.astimezone(zone).date(), zone
    )


class _Clock(datetime):
    """``datetime`` with a fixed ``now``, for the code that reads the clock."""

    fixed = LA_EVENING

    @classmethod
    def now(cls, tz=None):
        return cls.fixed if tz is None else cls.fixed.astimezone(tz)


class _Offers:
    def __init__(self):
        self.stored = None

    def set_pending_offer(self, session_id, offer, user_id=None):
        self.stored = offer


def _intent_service():
    return SimpleNamespace(
        workflow_offer_service=_Offers(),
        todo_handlers=SimpleNamespace(todo_service=object()),
    )


# ---------------------------------------------------------------------------
# The binder: todo noun reads the due day, reminder noun keeps the instant
# ---------------------------------------------------------------------------


def test_all_day_due_today_pacific_evening_is_not_the_overdue_one():
    due = [_all_day(2026, 12, 19), _all_day(2026, 12, 24)]
    assert _resolve(due, LA_EVENING, LA) == ("none", None)


def test_all_day_due_yesterday_is_the_overdue_one():
    due = [_all_day(2026, 12, 19), _all_day(2026, 12, 18)]
    assert _resolve(due, LA_EVENING, LA) == ("bound", 1)


def test_two_due_before_today_is_ambiguous():
    due = [_all_day(2026, 12, 17), _all_day(2026, 12, 18)]
    assert _resolve(due, LA_EVENING, LA) == ("ambiguous", None)


def test_timed_due_earlier_today_is_not_overdue_for_a_todo():
    """A timed to-do whose moment passed today is still due today, not overdue."""
    earlier_today = datetime(2026, 12, 19, 9, 0, tzinfo=LA).astimezone(timezone.utc)
    due = [earlier_today.isoformat(), _all_day(2026, 12, 24)]
    assert _resolve(due, LA_EVENING, LA) == ("none", None)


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
    assert _resolve(due, TOKYO_MORNING, TOKYO) == ("bound", 0)
    assert _resolve(due, TOKYO_MORNING, timezone.utc) == ("none", None)


def test_tokyo_timed_due_today_is_not_overdue():
    """A timed row due at 01:00 on the 20th in Tokyo (16:00 UTC on the 19th) is due
    today on that Tokyo morning, though its instant has passed."""
    due = [datetime(2026, 12, 20, 1, 0, tzinfo=TOKYO).isoformat(), _all_day(2026, 12, 24)]
    assert _resolve(due, TOKYO_MORNING, TOKYO) == ("none", None)


def test_todo_noun_without_today_or_zone_reads_utc():
    """A caller that passes the noun but no day reads UTC's day: never a crash."""
    due = [_all_day(2026, 12, 19), _all_day(2026, 12, 24)]
    with patch.object(rc, "datetime", _Clock):
        _Clock.fixed = LA_EVENING  # the 20th in UTC
        assert rc._resolve_pick_target("the overdue one", _TEXTS, due, "todo") == ("bound", 0)


# ---------------------------------------------------------------------------
# answer_day: the person's today and zone, read on the answer turn
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_answer_day_reads_the_persons_zone_for_a_todo():
    getter = AsyncMock(return_value="America/Los_Angeles")
    with patch(_ZONE_GETTER, new=getter), patch.object(rc, "datetime", _Clock):
        _Clock.fixed = LA_EVENING
        today, zone = await rc.answer_day(_USER, "todo")
    getter.assert_awaited_once_with(_USER)
    assert zone == LA
    assert today == date(2026, 12, 19)


@pytest.mark.asyncio
async def test_answer_day_reads_nothing_for_a_reminder():
    getter = AsyncMock(return_value="America/Los_Angeles")
    with patch(_ZONE_GETTER, new=getter):
        assert await rc.answer_day(_USER, "reminder") == (None, None)
        assert await rc.answer_day(_USER, None) == (None, None)
    getter.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "getter",
    [AsyncMock(return_value="Not/AZone"), AsyncMock(side_effect=RuntimeError("store down"))],
)
async def test_answer_day_degrades_to_utc(getter):
    with patch(_ZONE_GETTER, new=getter), patch.object(rc, "datetime", _Clock):
        _Clock.fixed = LA_EVENING
        today, zone = await rc.answer_day(_USER, "todo")
    assert zone is timezone.utc
    assert today == date(2026, 12, 20)


# ---------------------------------------------------------------------------
# The answer turns: a record armed with NO zone information reads the person's
# zone on the answer turn (the property the answer-turn read buys)
# ---------------------------------------------------------------------------


def _clear_payload(due):
    payload = rc._pick_target_offer(
        _USER, "clear", "todo", ["id-0", "id-1"], _TEXTS, due, "clear my todos", "q"
    )["pending_action"]
    assert not [k for k in payload if "zone" in k], "nothing about the zone is bound at arm time"
    return payload


async def _clear_turn(payload, acted, zone_name):
    _Clock.fixed = LA_EVENING
    with (
        patch(_ZONE_GETTER, new=AsyncMock(return_value=zone_name)),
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


def _acted():
    return AsyncMock(
        return_value=SimpleNamespace(message="done", intent_data={}, requires_clarification=False)
    )


@pytest.mark.asyncio
async def test_clear_answer_turn_all_day_due_today_is_not_bound():
    acted = _acted()
    payload = _clear_payload([_all_day(2026, 12, 19), _all_day(2026, 12, 24)])
    await _clear_turn(payload, acted, "America/Los_Angeles")
    acted.assert_not_awaited()


@pytest.mark.asyncio
async def test_clear_answer_turn_due_yesterday_is_bound():
    acted = _acted()
    payload = _clear_payload([_all_day(2026, 12, 19), _all_day(2026, 12, 18)])
    out = await _clear_turn(payload, acted, "America/Los_Angeles")
    acted.assert_awaited_once()
    assert acted.await_args.args[8] == ["id-1"]
    assert out["message"] == "done"


@pytest.mark.asyncio
async def test_clear_answer_turn_same_record_reads_whichever_zone_the_person_has():
    """One record, two people's clocks: the answer turn's zone decides, not the record.
    On the Pacific evening of the 19th the row due on the 19th is due today; for a
    person on UTC the day has turned and it is the overdue one."""
    due = [_all_day(2026, 12, 19), _all_day(2026, 12, 24)]
    pacific = _acted()
    await _clear_turn(_clear_payload(due), pacific, "America/Los_Angeles")
    pacific.assert_not_awaited()
    utc = _acted()
    await _clear_turn(_clear_payload(due), utc, "UTC")
    utc.assert_awaited_once()
    assert utc.await_args.args[8] == ["id-0"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "zone_name,expected",
    [
        ("America/Los_Angeles", None),  # due today on the person's day
        ("UTC", 0),  # UTC's day has turned: overdue there
    ],
)
async def test_delete_answer_turn_reads_the_persons_zone(zone_name, expected):
    record = dtp._pick_offer(
        _USER,
        "todo",
        ["id-0", "id-1"],
        _TEXTS,
        [_all_day(2026, 12, 19), _all_day(2026, 12, 24)],
        "delete a todo",
        "q",
    )
    assert not [k for k in record["pending_action"] if "zone" in k]
    bound = AsyncMock(return_value={"message": "confirm?"})
    _Clock.fixed = LA_EVENING
    with (
        patch(_ZONE_GETTER, new=AsyncMock(return_value=zone_name)),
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
    overdue (each row bound by ``_due_iso``, today and zone from ``answer_day``) is the
    standup offer's set."""
    from services.intent_service.standup_todo_offer import find_overdue_todos
    from tests.unit.services.intent_service.test_due_day_predicate_2720 import (
        _FakeTodoService,
        _rows_for,
    )

    rows = _rows_for(ZoneInfo(zone_name))
    with patch(_ZONE_GETTER, new=AsyncMock(return_value=zone_name)):
        standup = {t.text for t in await find_overdue_todos(_FakeTodoService(rows), _USER)}
        today, zone = await rc.answer_day(_USER, "todo")
    pick = {
        r.text
        for r in rows
        if rc._resolve_pick_target(
            "the overdue one", [r.text], [rc._due_iso(r, "todo")], "todo", today, zone
        )
        == ("bound", 0)
    }
    assert pick == standup
    assert pick == {"all-day yesterday", "timed yesterday late", "timed three days ago"}
