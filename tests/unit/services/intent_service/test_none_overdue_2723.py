"""Issue 2723 (CXO): "the overdue one" with nothing overdue says so.

Before, the ask-again read "Still not sure which to-do you mean", as if the phrase had
not been understood. The phrase is understood; the answer is that none of the listed
to-dos is overdue by the rule the pick itself uses (issue 2722: the due day has ended
on the person's calendar). The list and the exits stay, and nothing is picked.
"""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest

from services.intent_service import delete_todo_pick as dtp
from services.intent_service import reminder_clear as rc
from tests.unit.services.intent_service.test_overdue_pick_2722 import (
    _TEXTS,
    _USER,
    _ZONE_GETTER,
    LA,
    LA_EVENING,
    _all_day,
    _Clock,
    _intent_service,
)

_NONE_LINE = "None of these is overdue"
_DUE_TODAY = [_all_day(2026, 12, 19), _all_day(2026, 12, 24)]
_ONE_OVERDUE = [_all_day(2026, 12, 19), _all_day(2026, 12, 18)]
_TWO_OVERDUE = [_all_day(2026, 12, 17), _all_day(2026, 12, 18)]


# ---------------------------------------------------------------------------
# The predicate
# ---------------------------------------------------------------------------


def _none(text, due, noun="todo"):
    today = LA_EVENING.astimezone(LA).date()
    return rc.none_overdue(text, due, noun, today, LA)


def test_none_overdue_is_true_only_when_the_word_is_there_and_nothing_qualifies():
    assert _none("the overdue one", _DUE_TODAY) is True
    assert _none("the overdue one", [None, None]) is True  # no due dates at all
    assert _none("the overdue one", _ONE_OVERDUE) is False  # one binds
    assert _none("the overdue one", _TWO_OVERDUE) is False  # several: the ordinary ask-again
    assert _none("the zebra one", _DUE_TODAY) is False  # the word is not there
    assert _none("never mind", _DUE_TODAY) is False


def test_none_overdue_keeps_the_instant_for_a_reminder():
    """The same rule the pick uses per noun: a reminder whose moment has passed is
    overdue, so the line must not appear for it."""
    passed = datetime(2026, 12, 19, 9, 0, tzinfo=LA).astimezone(timezone.utc).isoformat()
    with patch.object(rc, "datetime", _Clock):
        _Clock.fixed = LA_EVENING
        assert rc.none_overdue("the overdue one", [passed, None], "reminder") is False
        assert rc.none_overdue("the overdue one", [None, None], "reminder") is True


# ---------------------------------------------------------------------------
# The delete pick's question
# ---------------------------------------------------------------------------


def test_render_pick_question_none_overdue_wording():
    q = dtp.render_pick_question("todo", _TEXTS, 0, reasked=True, none_overdue=True)
    assert q == (
        "None of these is overdue.\n1. pay rent\n2. file taxes\n\n"
        "Say the number or the name, or 'never mind' to leave them alone."
    )
    # Only an ask-again can carry it: the first ask is unchanged.
    first = dtp.render_pick_question("todo", _TEXTS, 0, none_overdue=True)
    assert first.startswith("Which to-do should I delete?")


def test_render_pick_question_ordinary_reask_is_unchanged():
    q = dtp.render_pick_question("todo", _TEXTS, 0, reasked=True)
    assert q.startswith("Still not sure which to-do you mean — you have:")
    assert _NONE_LINE not in q


async def _delete_turn(due, answer):
    record = dtp._pick_offer(_USER, "todo", ["id-0", "id-1"], _TEXTS, due, "delete a todo", "q")
    bound = AsyncMock(return_value={"message": "confirm?"})
    service = _intent_service()
    _Clock.fixed = LA_EVENING
    with (
        patch(_ZONE_GETTER, new=AsyncMock(return_value="America/Los_Angeles")),
        patch.object(rc, "datetime", _Clock),
        patch.object(dtp, "_arm_bound_delete", new=bound),
        patch(
            "services.intent_service.inversion_live.read_op_claims_turn",
            new=AsyncMock(return_value=None),
        ),
    ):
        out = await dtp.handle_delete_todo_pick_turn(record, answer, "s-2723", _USER, service)
    return out, bound, service.workflow_offer_service.stored


@pytest.mark.asyncio
async def test_delete_pick_says_none_is_overdue_and_picks_nothing():
    out, bound, stored = await _delete_turn(_DUE_TODAY, "the overdue one")
    bound.assert_not_awaited()
    assert out["message"].startswith("None of these is overdue.\n1. pay rent\n2. file taxes")
    assert "Still not sure" not in out["message"]
    assert out["message"].endswith(
        "Say the number or the name, or 'never mind' to leave them alone."
    )
    # The pick stays armed on the same candidates, so a number or a name still works.
    assert stored["pending_action"]["pick_reasked"] is True
    assert stored["question"] == out["message"]


@pytest.mark.asyncio
async def test_delete_pick_unknown_answer_keeps_still_not_sure():
    out, bound, _ = await _delete_turn(_DUE_TODAY, "the zebra one")
    bound.assert_not_awaited()
    assert out["message"].startswith("Still not sure which to-do you mean")
    assert _NONE_LINE not in out["message"]


@pytest.mark.asyncio
async def test_delete_pick_one_overdue_binds_it_and_never_says_none():
    out, bound, _ = await _delete_turn(_ONE_OVERDUE, "the overdue one")
    bound.assert_awaited_once()
    assert bound.await_args.args[0] == "id-1"
    assert _NONE_LINE not in out["message"]


@pytest.mark.asyncio
async def test_delete_pick_two_overdue_never_says_none():
    out, bound, _ = await _delete_turn(_TWO_OVERDUE, "the overdue one")
    assert out is not None
    assert _NONE_LINE not in out["message"]


# ---------------------------------------------------------------------------
# The clear pick's question
# ---------------------------------------------------------------------------


async def _clear_turn(due, answer):
    payload = rc._pick_target_offer(
        _USER, "clear", "todo", ["id-0", "id-1"], _TEXTS, due, "clear my todos", "q"
    )["pending_action"]
    acted = AsyncMock()
    service = _intent_service()
    _Clock.fixed = LA_EVENING
    with (
        patch(_ZONE_GETTER, new=AsyncMock(return_value="America/Los_Angeles")),
        patch.object(rc, "datetime", _Clock),
        patch.object(rc, "_act_on_resolved_targets", new=acted),
        patch(
            "services.intent_service.inversion_live.read_op_claims_turn",
            new=AsyncMock(return_value=None),
        ),
    ):
        out = await rc._handle_pick_target_turn(payload, answer, "s-2723", _USER, service)
    return out, acted, service.workflow_offer_service.stored


@pytest.mark.asyncio
async def test_clear_pick_says_none_is_overdue_and_acts_on_nothing():
    out, acted, stored = await _clear_turn(_DUE_TODAY, "the overdue one")
    acted.assert_not_awaited()
    assert out["message"] == (
        "None of these is overdue — you have: 'pay rent', 'file taxes'. "
        "Tell me which one you mean (first, second, or by name), "
        "or say 'never mind' to drop it."
    )
    assert stored["pending_action"]["pick_target_reasked"] is True


@pytest.mark.asyncio
async def test_clear_pick_unknown_answer_keeps_still_not_sure():
    out, acted, _ = await _clear_turn(_DUE_TODAY, "the zebra one")
    acted.assert_not_awaited()
    assert out["message"].startswith("Still not sure which one — you have: 'pay rent'")
    assert "'the overdue one'" in out["message"]
    assert _NONE_LINE not in out["message"]


@pytest.mark.asyncio
async def test_clear_pick_two_overdue_never_says_none():
    out, acted, _ = await _clear_turn(_TWO_OVERDUE, "the overdue one")
    assert out is not None
    assert _NONE_LINE not in out["message"]


# ---------------------------------------------------------------------------
# CXO's pin (01MA8025FJKXHT9DZVYJ04HRB7): a negated answer with overdue candidates
# ---------------------------------------------------------------------------

_NEGATED = "the one that isn't overdue"


def test_negated_answer_with_overdue_candidates_is_not_none_overdue():
    assert _none(_NEGATED, _ONE_OVERDUE) is False
    assert _none(_NEGATED, _TWO_OVERDUE) is False


@pytest.mark.asyncio
async def test_delete_pick_negated_answer_with_two_overdue_takes_the_ordinary_ask_again():
    out, bound, _ = await _delete_turn(_TWO_OVERDUE, _NEGATED)
    bound.assert_not_awaited()
    assert out["message"].startswith("Still not sure which to-do you mean")
    assert _NONE_LINE not in out["message"]


@pytest.mark.asyncio
async def test_clear_pick_negated_answer_with_two_overdue_takes_the_ordinary_ask_again():
    out, acted, _ = await _clear_turn(_TWO_OVERDUE, _NEGATED)
    acted.assert_not_awaited()
    assert out["message"].startswith("Still not sure which one")
    assert _NONE_LINE not in out["message"]
