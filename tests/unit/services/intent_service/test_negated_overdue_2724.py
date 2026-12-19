"""Issue 2724 (Arch's rulings of 12-19): only a crisp whole-answer shape asks for
the overdue one.

``_overdue_status`` used to test only for the word, so "the one that isn't overdue"
was read as "the overdue one" and bound the overdue item. In the clear pick a person
with a stored "complete" default then had the wrong to-do completed before anyone
asked. A list of negators would default to bind for the phrase nobody listed, so the
test is inverted (Arch 01MA82W2NRYM4W111XGSBG68EE, on the #1650 precedent): the whole
answer must be one of a closed set of shapes (``_OVERDUE_ASK_RE``). Anything else that
mentions "overdue" fails closed to the ordinary ask-again. The one predicate,
``_asks_for_overdue``, is shared by what binds and by the 2723 line. Code only shrinks
what it binds (ADR-080): no complement resolution.
"""

from __future__ import annotations

import pytest

from services.intent_service import reminder_clear as rc
from tests.unit.services.intent_service.test_none_overdue_2723 import (
    _DUE_TODAY,
    _NONE_LINE,
    _ONE_OVERDUE,
    _TWO_OVERDUE,
    _clear_turn,
    _delete_turn,
    _none,
)
from tests.unit.services.intent_service.test_overdue_pick_2722 import LA, LA_EVENING
from tests.unit.services.intent_service.test_reminder_clear_pick_target_1906 import (  # noqa: F401
    _USER,
    _arm_pick_target,
    _pending_offers,
    _seed_verb_default,
    live_service,
    pref_store,
    todo_boundary,
)

# Lead's eight negated phrasings.
_NEGATED = [
    "the one that isn't overdue",
    "the one that is not overdue",
    "not the overdue one",
    "the one that isnt overdue",
    "the ones that aren't overdue",
    "the one that's no longer overdue",
    "the one that was never overdue",
    "the one that isn\u2019t overdue",
]
# PPM's five exclusion words (01MA82S25BFBBK63CVSHSEH24P), and one mixed phrasing.
_EXCLUDING = [
    "anything but the overdue one",
    "except the overdue one",
    "other than the overdue one",
    "besides the overdue one",
    "the first, but not the overdue one",
    "not that one, the overdue one isn't it",
]
# A negator after the word.
_AFTER = [
    "overdue? no",
    "the overdue one? no",
]
# The accepted cost (Arch 01MA82W2NRYM4W111XGSBG68EE): these plainly mean the overdue
# one, and still take the ordinary ask-again, because the answer is not a crisp shape.
# One more turn; nothing wrong is bound. A shape served reads show common is added to
# the closed list by review.
_COST = [
    "not sure, the overdue one",
    "hmm I guess the overdue one, thanks",
    "I don't know. The overdue one",
    "the overdue one, not the other one",
    "the overdue one. No rush",
    "mark the overdue one done",
]
_NOT_AN_ASK = _NEGATED + _EXCLUDING + _AFTER + _COST
# Every accepted shape: lead-in, verb, shape, please.
_ASKS = [
    "overdue",
    "the overdue one",
    "The overdue one.",
    "the overdue one?",
    "the overdue ones",
    "the overdue todo",
    "the overdue to-do",
    "the overdue reminder",
    "the overdue task",
    "the overdue item",
    "the one that's overdue",
    "the one that\u2019s overdue",
    "the one that is overdue",
    "the one which is overdue",
    "whichever is overdue",
    "no, the overdue one",
    "oh sorry, the overdue one",
    "actually the overdue one",
    "I meant the overdue one",
    "wait, I actually meant the overdue one",
    "delete the overdue one",
    "remove the overdue todo",
    "clear the overdue one please",
    "please complete the overdue one",
    "finish the overdue task",
    "mark the overdue one",
    "do the overdue one, please",
]


# Two accepted shapes neither pick hands to the status form: the answer turn reads a
# leading "no" as a decline and a trailing "?" as a question before any binding (older
# behaviour, unchanged here). The predicate accepts both; the turn exits earlier.
_PICK_EARLIER_EXIT = ["the overdue one?", "no, the overdue one"]


# ---------------------------------------------------------------------------
# The shared predicate
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("text", _NOT_AN_ASK)
def test_anything_but_a_crisp_shape_does_not_ask_for_overdue(text):
    assert rc._asks_for_overdue(text) is False


@pytest.mark.parametrize("text", _ASKS)
def test_each_accepted_shape_asks_for_overdue(text):
    assert rc._asks_for_overdue(text) is True


@pytest.mark.parametrize("text", ["the first one", "", "   ", "never mind"])
def test_an_answer_without_the_word_does_not_ask(text):
    assert rc._asks_for_overdue(text) is False


def test_the_pattern_is_applied_to_the_whole_answer():
    """HOST's read: no unanchored search is left on the answer."""
    assert rc._OVERDUE_ASK_RE.fullmatch("the overdue one")
    assert rc._OVERDUE_ASK_RE.fullmatch("anything but the overdue one") is None
    assert rc._OVERDUE_ASK_RE.fullmatch("the overdue one and the first") is None


def _status(text, due):
    today = LA_EVENING.astimezone(LA).date()
    return rc._overdue_status(text, due, "todo", today, LA)


@pytest.mark.parametrize("text", _NOT_AN_ASK)
def test_not_an_ask_with_one_overdue_candidate_does_not_bind(text):
    """The bug: this returned ('bound', 1) for every phrasing here."""
    assert _status(text, _ONE_OVERDUE) == ("none", None)


@pytest.mark.parametrize("text", _ASKS)
def test_each_accepted_shape_binds_the_single_overdue_candidate(text):
    assert _status(text, _ONE_OVERDUE) == ("bound", 1)
    assert _status(text, _TWO_OVERDUE) == ("ambiguous", None)
    assert _none(text, _DUE_TODAY) is True


@pytest.mark.parametrize("text", _NOT_AN_ASK)
def test_not_an_ask_is_never_the_2723_line(text):
    """Arch: with ZERO overdue candidates a negated ask got 'None of these is
    overdue', untrue framing for that ask."""
    assert _none(text, _DUE_TODAY) is False
    assert _none(text, _ONE_OVERDUE) is False
    assert _none(text, _TWO_OVERDUE) is False


def test_the_overdue_one_is_unchanged():
    assert _status("the overdue one", _ONE_OVERDUE) == ("bound", 1)
    assert _status("the overdue one", _TWO_OVERDUE) == ("ambiguous", None)
    assert _status("the overdue one", _DUE_TODAY) == ("none", None)
    assert _none("the overdue one", _DUE_TODAY) is True


# ---------------------------------------------------------------------------
# Both picks, on the answer turn
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_pick_negated_with_one_overdue_binds_nothing():
    out, bound, stored = await _delete_turn(_ONE_OVERDUE, "the one that isn't overdue")
    bound.assert_not_awaited()
    assert out["message"].startswith("Still not sure which to-do you mean")
    assert _NONE_LINE not in out["message"]
    assert stored["pending_action"]["pick_reasked"] is True


@pytest.mark.asyncio
async def test_delete_pick_negated_with_zero_overdue_takes_the_ordinary_ask_again():
    out, bound, _ = await _delete_turn(_DUE_TODAY, "the one that isn't overdue")
    bound.assert_not_awaited()
    assert out["message"].startswith("Still not sure which to-do you mean")
    assert _NONE_LINE not in out["message"]


@pytest.mark.asyncio
async def test_clear_pick_negated_with_one_overdue_acts_on_nothing():
    out, acted, stored = await _clear_turn(_ONE_OVERDUE, "the one that isn't overdue")
    acted.assert_not_awaited()
    assert out["message"].startswith("Still not sure which one")
    assert _NONE_LINE not in out["message"]
    assert stored["pending_action"]["pick_target_reasked"] is True


@pytest.mark.asyncio
async def test_clear_pick_negated_with_zero_overdue_takes_the_ordinary_ask_again():
    out, acted, _ = await _clear_turn(_DUE_TODAY, "not the overdue one")
    acted.assert_not_awaited()
    assert out["message"].startswith("Still not sure which one")
    assert _NONE_LINE not in out["message"]


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", _NOT_AN_ASK)
async def test_delete_pick_not_an_ask_binds_nothing(answer):
    out, bound, _ = await _delete_turn(_ONE_OVERDUE, answer)
    # Never the overdue item (id-1). "the first, but not the overdue one" may still
    # bind the FIRST by its ordinal, which is what the person said.
    assert all(call.args[0] != "id-1" for call in bound.await_args_list)
    if answer != "the first, but not the overdue one":
        bound.assert_not_awaited()
    if out is not None:  # a released turn (None) binds nothing either
        assert _NONE_LINE not in out["message"]


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", _NOT_AN_ASK)
async def test_clear_pick_not_an_ask_acts_on_nothing(answer):
    out, acted, _ = await _clear_turn(_ONE_OVERDUE, answer)
    assert all(call.args[8] != ["id-1"] for call in acted.await_args_list)
    if answer != "the first, but not the overdue one":
        acted.assert_not_awaited()
    if out is not None:
        assert _NONE_LINE not in out["message"]


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", [a for a in _ASKS if a not in _PICK_EARLIER_EXIT])
async def test_delete_pick_each_accepted_shape_binds_the_overdue_one(answer):
    out, bound, _ = await _delete_turn(_ONE_OVERDUE, answer)
    bound.assert_awaited_once()
    assert bound.await_args.args[0] == "id-1"


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", [a for a in _ASKS if a not in _PICK_EARLIER_EXIT])
async def test_clear_pick_each_accepted_shape_acts_on_the_overdue_one(answer):
    out, acted, _ = await _clear_turn(_ONE_OVERDUE, answer)
    acted.assert_awaited_once()
    assert acted.await_args.args[8] == ["id-1"]


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", _PICK_EARLIER_EXIT)
async def test_both_picks_earlier_exits_bind_nothing(answer):
    out, bound, _ = await _delete_turn(_ONE_OVERDUE, answer)
    bound.assert_not_awaited()
    out, acted, _ = await _clear_turn(_ONE_OVERDUE, answer)
    acted.assert_not_awaited()


@pytest.mark.asyncio
async def test_the_cost_not_sure_the_overdue_one_takes_the_ordinary_ask_again():
    """Arch 01MA82W2NRYM4W111XGSBG68EE, the accepted cost: this plainly means the
    overdue one and no longer binds. One more turn; nothing wrong is bound."""
    out, bound, _ = await _delete_turn(_ONE_OVERDUE, "not sure, the overdue one")
    bound.assert_not_awaited()
    assert out["message"].startswith("Still not sure which to-do you mean")
    out, acted, _ = await _clear_turn(_ONE_OVERDUE, "not sure, the overdue one")
    acted.assert_not_awaited()
    assert out["message"].startswith("Still not sure which one")


@pytest.mark.asyncio
async def test_delete_pick_the_overdue_one_still_binds():
    out, bound, _ = await _delete_turn(_ONE_OVERDUE, "the overdue one")
    bound.assert_awaited_once()
    assert bound.await_args.args[0] == "id-1"


# ---------------------------------------------------------------------------
# The write path (HOST): a stored "complete" default, through process_intent
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "answer",
    ["anything but the overdue one", "except the overdue one", "the overdue one? no"],
)
async def test_excluding_answer_with_stored_complete_default_writes_nothing(
    answer,
    live_service,
    monkeypatch,
    pref_store,
    todo_boundary,  # noqa: F811
):
    """PPM's added acceptance: the exclusion phrasings carry the same harm as the
    negated ones, so they get the same write-path pin."""
    sid = "e2e-2724-excluding"
    _seed_verb_default(pref_store, "complete")
    await _arm_pick_target(monkeypatch, live_service, sid, todo_boundary)
    result = await live_service.process_intent(message=answer, session_id=sid, user_id=_USER)
    assert todo_boundary["completed"] == [] and todo_boundary["deleted"] == []
    assert result.message.startswith("Still not sure which one")
    assert _NONE_LINE not in result.message


@pytest.mark.asyncio
async def test_negated_answer_with_stored_complete_default_writes_nothing(
    live_service,
    monkeypatch,
    pref_store,
    todo_boundary,  # noqa: F811
):
    """The harm 2724 names. The 1906 harness: three candidates, exactly one overdue,
    a stored 'complete' default (variant 2: apply, then disclose). ``complete_todo``
    and ``delete_todo`` raise if they fire, so a write on this turn fails the test
    even if the reply looks right."""
    sid = "e2e-2724-negated"
    _seed_verb_default(pref_store, "complete")
    await _arm_pick_target(monkeypatch, live_service, sid, todo_boundary)
    result = await live_service.process_intent(
        message="the one that isn't overdue", session_id=sid, user_id=_USER
    )
    assert todo_boundary["completed"] == [] and todo_boundary["deleted"] == []
    assert result.message.startswith("Still not sure which one")
    assert _NONE_LINE not in result.message
    stored = _pending_offers(live_service).get(sid)
    assert stored is not None and stored["pending_action"]["pick_target_reasked"] is True


@pytest.mark.asyncio
async def test_the_overdue_one_with_stored_complete_default_still_completes_one(
    live_service,
    monkeypatch,
    pref_store,
    todo_boundary,  # noqa: F811
):
    sid = "e2e-2724-plain"
    _seed_verb_default(pref_store, "complete")
    await _arm_pick_target(monkeypatch, live_service, sid, todo_boundary)
    todo_boundary["allow_complete"] = True
    result = await live_service.process_intent(
        message="the overdue one", session_id=sid, user_id=_USER
    )
    assert len(todo_boundary["completed"]) == 1
    assert "check the test card" in result.message
