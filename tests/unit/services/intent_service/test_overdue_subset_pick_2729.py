"""Issue 2729: "the overdue one" with several rows overdue re-arms a pick over those rows.

Before, the answer bound nothing and took the ordinary ask-again over the whole list
(``_overdue_status`` returned ambiguous). Arch's ruling (01MA9XTTWMPW5Z1RP9YK6PP17T)
and CXO's words (01MA9XX0CT7H4YG8NVXGAQJTAG): re-arm a FRESH pick over only the
overdue rows, bound by id, saying more than one is overdue, in both pick carriers
(the numbered delete/complete/clear pick and the prose clear pick). One line still
binds per answer; delete still meets the cap; the subset pick never re-arms itself.
"""

from __future__ import annotations

from datetime import timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest

from services.intent_service import delete_todo_pick as dtp
from services.intent_service import reminder_clear as rc
from tests.unit.services.intent_service.test_overdue_pick_2722 import (
    _USER,
    _ZONE_GETTER,
    LA,
    LA_EVENING,
    _all_day,
    _Clock,
    _intent_service,
)

_SUBSET_HEAD = "More than one of these is overdue:"  # CXO's draft words
_TAIL = "Say the number or the name, or 'never mind' to leave them alone."
_IDS = ["id-0", "id-1", "id-2"]
_TEXTS3 = ["pay rent", "walk dog", "file taxes"]
# 2026-12-19 is the person's today (LA_EVENING): rows 0 and 2 are overdue, row 1 is not.
_TWO_OF_THREE = [_all_day(2026, 12, 17), _all_day(2026, 12, 19), _all_day(2026, 12, 18)]
_ONE_OF_THREE = [_all_day(2026, 12, 19), _all_day(2026, 12, 18), _all_day(2026, 12, 24)]
_NONE_OF_THREE = [_all_day(2026, 12, 19), _all_day(2026, 12, 20), _all_day(2026, 12, 24)]
_ALL_TWO = [_all_day(2026, 12, 17), _all_day(2026, 12, 18)]


def _patches(extra):
    _Clock.fixed = LA_EVENING
    return [
        patch(_ZONE_GETTER, new=AsyncMock(return_value="America/Los_Angeles")),
        patch.object(rc, "datetime", _Clock),
        patch(
            "services.intent_service.inversion_live.read_op_claims_turn",
            new=AsyncMock(return_value=None),
        ),
        *extra,
    ]


# ---------------------------------------------------------------------------
# (d) The helper is the one loop behind _overdue_status
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "due, expected_indices, expected_status",
    [
        (_NONE_OF_THREE, [], ("none", None)),
        (_ONE_OF_THREE, [1], ("bound", 1)),
        (_TWO_OF_THREE, [0, 2], ("ambiguous", None)),
    ],
)
def test_helper_agrees_with_overdue_status(due, expected_indices, expected_status):
    today = LA_EVENING.astimezone(LA).date()
    assert rc.overdue_indices(due, "todo", today, LA) == expected_indices
    assert rc._overdue_status("the overdue one", due, "todo", today, LA) == expected_status


def test_helper_keeps_the_instant_for_a_reminder():
    past = (LA_EVENING - timedelta(hours=1)).isoformat()
    future = (LA_EVENING + timedelta(hours=1)).isoformat()
    with patch.object(rc, "datetime", _Clock):
        _Clock.fixed = LA_EVENING
        assert rc.overdue_indices([past, future, past], "reminder") == [0, 2]
        assert rc._overdue_status("the overdue one", [past, future, past], "reminder") == (
            "ambiguous",
            None,
        )


# ---------------------------------------------------------------------------
# The numbered carrier (delete_todo_pick): delete, complete, clear
# ---------------------------------------------------------------------------


def _record(due, verb=dtp.VERB_DELETE, labels=None, copies=None, display=None, line_ids=None):
    return dtp._pick_offer(
        _USER,
        "todo",
        _IDS[: len(due)],
        _TEXTS3[: len(due)],
        due,
        "delete a todo",
        "q",
        copies=copies,
        display=display,
        verb=verb,
        line_ids=line_ids,
        labels=labels,
    )


async def _numbered_turn(record, answer):
    bound = AsyncMock(return_value={"message": "confirm?"})
    completed = AsyncMock(return_value={"message": "done"})
    cleared = AsyncMock(return_value={"message": "which verb?"})
    service = _intent_service()
    ps = _patches(
        [
            patch.object(dtp, "_arm_bound_delete", new=bound),
            patch.object(dtp, "_complete_bound", new=completed),
            patch.object(dtp, "_clear_bound", new=cleared),
        ]
    )
    for p in ps:
        p.start()
    try:
        out = await dtp.handle_delete_todo_pick_turn(record, answer, "s-2729", _USER, service)
    finally:
        for p in reversed(ps):
            p.stop()
    return out, (bound, completed, cleared), service.workflow_offer_service.stored


@pytest.mark.asyncio
@pytest.mark.parametrize("verb", [dtp.VERB_DELETE, dtp.VERB_COMPLETE, dtp.VERB_CLEAR])
async def test_numbered_two_overdue_rearms_a_pick_over_only_those_rows(verb):
    out, mocks, stored = await _numbered_turn(_record(_TWO_OF_THREE, verb), "the overdue one")
    for m in mocks:
        m.assert_not_awaited()
    assert out["message"] == (f"{_SUBSET_HEAD}\n\n(1) pay rent\n\n(3) file taxes\n\n{_TAIL}")
    assert out["requires_clarification"] is True
    assert out["intent_data"]["pick_overdue_subset"] is True
    assert out["intent_data"][dtp.PICK_PENDING_FLAG] is True
    assert out["intent_data"]["action"] == dtp.CLARIFY_DELETE_PICK_WORKFLOW
    pa = stored["pending_action"]
    assert stored["question"] == out["message"]
    assert pa["pick_ids"] == ["id-0", "id-2"]  # bound by id, the subset only
    assert pa["pick_texts"] == ["pay rent", "file taxes"]
    assert pa["pick_due"] == [_TWO_OF_THREE[0], _TWO_OF_THREE[2]]
    assert pa["pick_labels"] == [1, 3]  # the numbers the person saw in the first pick
    assert pa["verb"] == verb
    assert pa["pick_reasked"] is False  # (c) a fresh pick for the release rule
    assert pa["pick_overdue_subset"] is True
    assert pa["original_message"] == "delete a todo"
    assert pa["user_id"] == _USER
    assert "both" not in out["message"].lower()


@pytest.mark.asyncio
async def test_numbered_subset_carries_labels_copies_display_and_line_ids_by_index():
    record = _record(
        _TWO_OF_THREE,
        labels=[4, 7, 9],
        copies=[2, 1, 1],
        display=["pay rent (×2)", "walk dog", "file taxes"],
        line_ids=[["a", "b"], ["c"], ["d"]],
    )
    out, _, stored = await _numbered_turn(record, "the overdue one")
    pa = stored["pending_action"]
    assert pa["pick_labels"] == [4, 9]
    assert pa["pick_copies"] == [2, 1]
    assert pa["pick_display"] == ["pay rent (×2)", "file taxes"]
    assert pa["pick_line_ids"] == [["a", "b"], ["d"]]
    assert out["message"] == f"{_SUBSET_HEAD}\n\n(4) pay rent (×2)\n\n(9) file taxes\n\n{_TAIL}"


@pytest.mark.asyncio
async def test_numbered_every_candidate_overdue_still_gets_the_new_sentence():
    out, mocks, stored = await _numbered_turn(_record(_ALL_TWO), "the overdue one")
    for m in mocks:
        m.assert_not_awaited()
    assert out["message"].startswith(_SUBSET_HEAD)
    assert stored["pending_action"]["pick_ids"] == ["id-0", "id-1"]
    assert stored["pending_action"]["pick_reasked"] is False


async def _subset(verb=dtp.VERB_DELETE):
    _, _, stored = await _numbered_turn(_record(_TWO_OF_THREE, verb), "the overdue one")
    return stored


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["3", "second", "file taxes"])
async def test_numbered_follow_up_on_subset_delete_binds_the_right_row_id(answer):
    out, (bound, _, _), _ = await _numbered_turn(await _subset(), answer)
    bound.assert_awaited_once()
    assert bound.await_args.args[0] == "id-2"
    assert out["message"] == "confirm?"


@pytest.mark.asyncio
async def test_numbered_follow_up_on_subset_complete_binds_one_line():
    out, (_, completed, _), _ = await _numbered_turn(await _subset(dtp.VERB_COMPLETE), "3")
    completed.assert_awaited_once()
    assert completed.await_args.args[0] == ["id-2"]
    assert completed.await_args.args[1] == "file taxes"


@pytest.mark.asyncio
async def test_numbered_follow_up_on_subset_clear_binds_one_line():
    out, (_, _, cleared), _ = await _numbered_turn(await _subset(dtp.VERB_CLEAR), "1")
    cleared.assert_awaited_once()
    assert cleared.await_args.args[0] == ["id-0"]
    assert cleared.await_args.args[1] == ["pay rent"]


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["1 and 3", "both"])
async def test_numbered_subset_delete_still_meets_the_cap(answer):
    """(b) Issue 2019: an answer naming several lines arms no delete."""
    out, (bound, _, _), stored = await _numbered_turn(await _subset(), answer)
    bound.assert_not_awaited()
    assert out["message"].startswith("I can delete one to-do at a time for now.")
    assert stored["pending_action"]["pick_ids"] == ["id-0", "id-2"]


@pytest.mark.asyncio
async def test_numbered_subset_complete_with_several_numbers_binds_none():
    out, (_, completed, _), _ = await _numbered_turn(await _subset(dtp.VERB_COMPLETE), "1 and 3")
    completed.assert_not_awaited()
    assert out["message"] == dtp.COMPLETE_ONE_AT_A_TIME_QUESTION


@pytest.mark.asyncio
async def test_numbered_overdue_on_subset_takes_the_ordinary_reask_then_releases():
    """The loop guard: the subset pick never re-arms itself."""
    out, mocks, stored = await _numbered_turn(await _subset(), "the overdue one")
    for m in mocks:
        m.assert_not_awaited()
    assert out["message"].startswith("Still not sure which to-do you mean")
    assert _SUBSET_HEAD not in out["message"]
    assert stored["pending_action"]["pick_reasked"] is True
    assert stored["pending_action"]["pick_ids"] == ["id-0", "id-2"]
    assert stored["pending_action"]["pick_overdue_subset"] is True
    again, _, _ = await _numbered_turn(stored, "the overdue one")
    assert again is None  # a second unresolved answer releases


@pytest.mark.asyncio
async def test_numbered_one_overdue_still_binds():
    out, (bound, _, _), _ = await _numbered_turn(_record(_ONE_OF_THREE), "the overdue one")
    bound.assert_awaited_once()
    assert bound.await_args.args[0] == "id-1"


@pytest.mark.asyncio
async def test_numbered_none_overdue_still_gets_the_2723_line():
    out, _, stored = await _numbered_turn(_record(_NONE_OF_THREE), "the overdue one")
    assert out["message"].startswith("None of these is overdue.")
    assert stored["pending_action"]["pick_reasked"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["the one that isn't overdue", "anything but the overdue one"])
async def test_numbered_negated_answer_takes_the_ordinary_ask_again(answer):
    out, mocks, stored = await _numbered_turn(_record(_TWO_OF_THREE), answer)
    for m in mocks:
        m.assert_not_awaited()
    assert out["message"].startswith("Still not sure which to-do you mean")
    assert _SUBSET_HEAD not in out["message"]
    assert stored["pending_action"]["pick_ids"] == _IDS


def test_render_pick_question_overdue_subset_reuses_the_tail():
    q = dtp.render_pick_question(
        "todo", ["pay rent", "file taxes"], 0, labels=[1, 3], overdue_subset=True
    )
    assert q == f"{_SUBSET_HEAD}\n\n(1) pay rent\n\n(3) file taxes\n\n{_TAIL}"
    assert dtp.OVERDUE_SUBSET_PICK_HEAD == _SUBSET_HEAD  # the one place the words live


# ---------------------------------------------------------------------------
# The prose carrier (reminder_clear._handle_pick_target_turn)
# ---------------------------------------------------------------------------

_PROSE_LINE = (
    "More than one of these is overdue — you have: 'pay rent', 'file taxes'. "
    "Tell me which one you mean (first, second, or by name), "
    "or say 'never mind' to drop it."
)


def _prose_payload(due, noun="todo", ids=None, texts=None):
    return rc._pick_target_offer(
        _USER,
        "clear",
        noun,
        ids or _IDS[: len(due)],
        texts or _TEXTS3[: len(due)],
        due,
        "clear my todos",
        "q",
        candidate_effect="WRITE",
    )["pending_action"]


async def _prose_turn(payload, answer):
    acted = AsyncMock()
    service = _intent_service()
    ps = _patches([patch.object(rc, "_act_on_resolved_targets", new=acted)])
    for p in ps:
        p.start()
    try:
        out = await rc._handle_pick_target_turn(payload, answer, "s-2729", _USER, service)
    finally:
        for p in reversed(ps):
            p.stop()
    return out, acted, service.workflow_offer_service.stored


@pytest.mark.asyncio
async def test_prose_two_overdue_rearms_a_pick_over_only_those_rows():
    out, acted, stored = await _prose_turn(_prose_payload(_TWO_OF_THREE), "the overdue one")
    acted.assert_not_awaited()
    assert out["message"] == _PROSE_LINE
    assert "'the overdue one'" not in out["message"]
    assert "both" not in out["message"].lower()
    assert out["requires_clarification"] is True
    assert out["intent_data"]["pick_overdue_subset"] is True
    assert out["intent_data"]["action"] == rc.CLEAR_PICK_TARGET_WORKFLOW
    pa = stored["pending_action"]
    assert stored["question"] == _PROSE_LINE
    assert pa["clear_target_ids"] == ["id-0", "id-2"]
    assert pa["clear_target_texts"] == ["pay rent", "file taxes"]
    assert pa["clear_target_due"] == [_TWO_OF_THREE[0], _TWO_OF_THREE[2]]
    assert pa["pick_target_reasked"] is False
    assert pa["pick_overdue_subset"] is True
    assert pa["clear_verb"] == "clear" and pa["clear_noun"] == "todo"
    assert pa["clear_candidate_effect"] == "WRITE"
    assert pa["original_message"] == "clear my todos"
    assert pa["user_id"] == _USER


@pytest.mark.asyncio
async def test_prose_every_candidate_overdue_still_gets_the_new_sentence():
    out, _, stored = await _prose_turn(_prose_payload(_ALL_TWO), "the overdue one")
    assert out["message"].startswith("More than one of these is overdue")
    assert stored["pending_action"]["clear_target_ids"] == ["id-0", "id-1"]


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["second", "2", "file taxes"])
async def test_prose_follow_up_on_subset_binds_the_right_row_id(answer):
    _, _, stored = await _prose_turn(_prose_payload(_TWO_OF_THREE), "the overdue one")
    out, acted, _ = await _prose_turn(stored["pending_action"], answer)
    acted.assert_awaited_once()
    assert acted.await_args.args[8] == ["id-2"]
    assert acted.await_args.args[9] == ["file taxes"]


@pytest.mark.asyncio
async def test_prose_overdue_on_subset_takes_the_ordinary_reask_then_releases():
    _, _, stored = await _prose_turn(_prose_payload(_TWO_OF_THREE), "the overdue one")
    out, acted, stored2 = await _prose_turn(stored["pending_action"], "the overdue one")
    acted.assert_not_awaited()
    # CXO (mail 01MAA0CZ3C96SSQET9EJM8BM4P): the person has just tried the phrase, so the
    # ask-again on a subset pick does not offer it.
    assert out["message"] == (
        "Still not sure which one — you have: 'pay rent', 'file taxes'. "
        "Tell me which one you mean (first, second, or by name), "
        "or say 'never mind' to drop it."
    )
    assert "the overdue one" not in out["message"]
    assert stored2["question"] == out["message"]
    assert stored2["pending_action"]["pick_overdue_subset"] is True
    assert stored2["pending_action"]["pick_target_reasked"] is True
    assert stored2["pending_action"]["clear_target_ids"] == ["id-0", "id-2"]
    again, _, _ = await _prose_turn(stored2["pending_action"], "the overdue one")
    assert again is None


@pytest.mark.asyncio
async def test_prose_one_overdue_still_binds():
    out, acted, _ = await _prose_turn(_prose_payload(_ONE_OF_THREE), "the overdue one")
    acted.assert_awaited_once()
    assert acted.await_args.args[8] == ["id-1"]


@pytest.mark.asyncio
async def test_prose_none_overdue_still_gets_the_2723_line():
    out, _, _ = await _prose_turn(_prose_payload(_NONE_OF_THREE), "the overdue one")
    assert out["message"].startswith("None of these is overdue")


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["the one that isn't overdue", "anything but the overdue one"])
async def test_prose_negated_answer_takes_the_ordinary_ask_again(answer):
    out, acted, stored = await _prose_turn(_prose_payload(_TWO_OF_THREE), answer)
    acted.assert_not_awaited()
    assert out["message"].startswith("Still not sure which one")
    assert "More than one of these is overdue" not in out["message"]
    # The first pick's ask-again is unchanged: it still offers the phrase.
    assert "'the overdue one')" in out["message"]
    assert stored["pending_action"]["clear_target_ids"] == _IDS


@pytest.mark.asyncio
async def test_prose_reminders_use_the_instant_rule():
    past = (LA_EVENING - timedelta(hours=2)).astimezone(timezone.utc).isoformat()
    future = (LA_EVENING + timedelta(hours=2)).astimezone(timezone.utc).isoformat()
    payload = _prose_payload([past, future, past], noun="reminder")
    out, acted, stored = await _prose_turn(payload, "the overdue one")
    acted.assert_not_awaited()
    assert out["message"] == _PROSE_LINE
    assert stored["pending_action"]["clear_target_ids"] == ["id-0", "id-2"]
    assert stored["pending_action"]["clear_noun"] == "reminder"


def test_prose_sentence_lives_in_one_function():
    assert rc.overdue_subset_question(["pay rent", "file taxes"]) == _PROSE_LINE
