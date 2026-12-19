"""Issue 2724 (Arch's ruling 12-19): a negated "overdue" answer never binds.

``_overdue_status`` used to test only for the word, so "the one that isn't overdue"
was read as "the overdue one" and bound the overdue item. In the clear pick a person
with a stored "complete" default then had the wrong to-do completed before anyone
asked. The word test now lives in one predicate, ``_asks_for_overdue``, shared by
what binds and by the 2723 line. Code only shrinks what it binds (ADR-080): a negated
answer is not resolved to the complement; it takes the ordinary ask-again.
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

_NEGATED = [
    "the one that isn't overdue",
    "the one that is not overdue",
    "not the overdue one",
    "the one that isnt overdue",
    "the ones that aren't overdue",
    "the one that's no longer overdue",
    "the one that was never overdue",
    # PPM 12-19 (01MA82S25BFBBK63CVSHSEH24P): exclusions before the word
    "anything but the overdue one",
    "except the overdue one",
    "other than the overdue one",
    "besides the overdue one",
    "all but the overdue one",
    "the first, but not the overdue one",
    "not that one, the overdue one isn't it",
    # ... and a negator straight after it
    "overdue? no",
    "the overdue one? no",
    "the overdue one? nope",
    "the overdue one is not it",
    "the overdue one isnt the one",
    "the one that isn’t overdue",
]
_ASKS = [
    "the overdue one",
    "overdue",
    "the one that's overdue",
    "clear the overdue one please",
    "not sure, the overdue one",
    "I don't know. The overdue one",
    "the overdue one, not the other one",
    "the overdue one?",
    "no, the overdue one",
    "the overdue one. No rush",
]


# ---------------------------------------------------------------------------
# The shared predicate
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("text", _NEGATED)
def test_a_negated_answer_does_not_ask_for_overdue(text):
    assert rc._asks_for_overdue(text) is False


@pytest.mark.parametrize("text", _ASKS)
def test_a_plain_answer_still_asks_for_overdue(text):
    assert rc._asks_for_overdue(text) is True


def test_an_answer_without_the_word_does_not_ask():
    assert rc._asks_for_overdue("the first one") is False


def _status(text, due):
    today = LA_EVENING.astimezone(LA).date()
    return rc._overdue_status(text, due, "todo", today, LA)


@pytest.mark.parametrize("text", _NEGATED)
def test_negated_with_one_overdue_candidate_does_not_bind(text):
    """The bug: this returned ('bound', 1)."""
    assert _status(text, _ONE_OVERDUE) == ("none", None)


@pytest.mark.parametrize("text", _NEGATED)
def test_negated_is_never_the_2723_line(text):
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
