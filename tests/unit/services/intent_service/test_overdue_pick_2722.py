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


# ---------------------------------------------------------------------------
# The "was due" dates: the person's due day, never the raw UTC instant
# (issue 2722, second part; Arch 01MA7QT5DTAMN916ZRJR8KKZ54)
# ---------------------------------------------------------------------------

# A timed to-do due 2026-12-18 at 21:00 in Los Angeles is 2026-12-19 05:00 UTC:
# its UTC date is a day later than the day the person set.
_TIMED_LA_EVENING_18TH = datetime(2026, 12, 18, 21, 0, tzinfo=LA).astimezone(timezone.utc)
_ALL_DAY_18TH = datetime(2026, 12, 18, tzinfo=timezone.utc)


def test_due_day_of_reads_the_two_kinds():
    from services.intent_service.temporal_utils import due_day_of

    assert due_day_of(None, LA) is None
    # All-day: its own UTC date, whatever the zone.
    assert due_day_of(_ALL_DAY_18TH, LA) == date(2026, 12, 18)
    assert due_day_of(_ALL_DAY_18TH, TOKYO) == date(2026, 12, 18)
    # Timed: the local date.
    assert due_day_of(_TIMED_LA_EVENING_18TH, LA) == date(2026, 12, 18)
    assert due_day_of(_TIMED_LA_EVENING_18TH, timezone.utc) == date(2026, 12, 19)
    # Naive values are UTC.
    assert due_day_of(datetime(2026, 12, 18), LA) == date(2026, 12, 18)


def test_due_day_of_is_the_day_read_due_day_counts_from():
    from datetime import timedelta

    from services.intent_service.temporal_utils import due_day_of, read_due_day

    today = date(2026, 12, 20)
    for due in (_ALL_DAY_18TH, _TIMED_LA_EVENING_18TH):
        for zone in (LA, TOKYO, timezone.utc):
            reading = read_due_day(due, today, zone)
            assert due_day_of(due, zone) == today - timedelta(days=reading.days_overdue)


def test_standup_offer_names_the_persons_due_day():
    from services.intent_service.standup_todo_offer import offer_question

    todo = SimpleNamespace(text="pay rent", due_date=_TIMED_LA_EVENING_18TH)
    assert "(was due 2026-12-18)" in offer_question(todo, 0, LA)
    assert "(was due 2026-12-18)" in offer_question(todo, 2, LA)
    # With no zone it reads UTC, as before this change.
    assert "(was due 2026-12-19)" in offer_question(todo, 0)
    # An all-day row shows its own date in any zone.
    all_day = SimpleNamespace(text="pay rent", due_date=_ALL_DAY_18TH)
    assert "(was due 2026-12-18)" in offer_question(all_day, 0, LA)
    assert "(was due 2026-12-18)" in offer_question(all_day, 0, TOKYO)


def test_built_offer_carries_the_same_question_with_the_persons_day():
    from services.intent_service.standup_todo_offer import build_overdue_todo_offer

    todo = SimpleNamespace(id="t-1", text="pay rent", due_date=_TIMED_LA_EVENING_18TH)
    built = build_overdue_todo_offer(_USER, "s-2722", todo, more_overdue=0, user_zone=LA)
    assert built is not None
    assert "(was due 2026-12-18)" in built.question
    assert built.offer["question"] == built.question


@pytest.mark.asyncio
async def test_overdue_todos_and_zone_returns_the_zone_it_read():
    from services.intent_service.standup_todo_offer import (
        find_overdue_todos,
        overdue_todos_and_zone,
    )
    from tests.unit.services.intent_service.test_due_day_predicate_2720 import (
        _FakeTodoService,
        _rows_for,
    )

    rows = _rows_for(LA)
    with patch(_ZONE_GETTER, new=AsyncMock(return_value="America/Los_Angeles")):
        both, zone = await overdue_todos_and_zone(_FakeTodoService(rows), _USER)
        alone = await find_overdue_todos(_FakeTodoService(rows), _USER)
    assert zone == LA
    assert [t.text for t in both] == [t.text for t in alone]
    assert await overdue_todos_and_zone(_FakeTodoService(rows), None) == ([], timezone.utc)


def test_todo_dict_carries_the_due_day_and_age():
    from services.intent_service.context_assembler import _todo_to_dict

    todo = SimpleNamespace(text="pay rent", priority="high", due_date=_TIMED_LA_EVENING_18TH)
    out = _todo_to_dict(todo, date(2026, 12, 20), LA)
    assert out["due_day"] == "2026-12-18"
    assert out["days_overdue"] == 2
    assert out["deadline_proximity"] == "overdue"
    assert out["due_date"] == _TIMED_LA_EVENING_18TH.isoformat()  # the stored instant, unchanged
    undated = _todo_to_dict(SimpleNamespace(text="x", due_date=None), date(2026, 12, 20), LA)
    assert undated["due_day"] is None and undated["days_overdue"] == 0


def test_general_reply_gets_the_due_day_and_age_not_the_utc_instant():
    from services.intent_service.context_assembler import _todo_to_dict
    from services.intent_service.conversational_floor import ConversationalFloor

    rows = [
        SimpleNamespace(text="pay rent", priority="high", due_date=_TIMED_LA_EVENING_18TH),
        SimpleNamespace(text="file taxes", priority="high", due_date=_ALL_DAY_18TH),
        SimpleNamespace(
            text="book flights",
            priority="low",
            due_date=datetime(2026, 12, 23, tzinfo=timezone.utc),
        ),
    ]
    todos = [_todo_to_dict(t, date(2026, 12, 19), LA) for t in rows]
    block = ConversationalFloor(llm_client=object())._format_domain_context(
        {"pending_todos": todos, "pending_todo_count": len(todos)}
    )
    assert "Pending todo (OVERDUE, was due 2026-12-18, 1 day overdue): pay rent" in block
    assert "Pending todo (OVERDUE, was due 2026-12-18, 1 day overdue): file taxes" in block
    assert "Pending todo (due 2026-12-23): book flights" in block
    assert "T05:00" not in block and "+00:00" not in block, "no raw UTC instant reaches the model"
    assert "2026-12-19" not in block, "the UTC date of the Pacific evening is never named"


def test_attention_keeps_its_age_label_name():
    from services.intent_service.handlers.attention import _overdue_age_label
    from services.intent_service.temporal_utils import overdue_age_label

    assert _overdue_age_label is overdue_age_label
    assert overdue_age_label(1) == "1 day overdue"
    assert overdue_age_label(3) == "3 days overdue"
