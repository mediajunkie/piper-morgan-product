"""Issue 2743: the one-or-all question ("… is on your list 3 times. Complete one, or
all 3?") and a qualified answer.

Arch (mail 01MAAXETJKV156CWFW7WY86N7A): a scope word binds only when it is the whole
answer; "the overdue one" is resolved over the line's copies by id, before the scope
words; any other qualified answer re-asks, and two misses release.
CXO: the completed line carries the date of the copy the person chose by date.

The harness (rows, store, handlers) is test_todo_list_ordinals_2219's.
"""

from datetime import datetime, timedelta, timezone

import pytest

from services.intent_service import todo_line_pick as tlp
from tests.unit.services.intent_service import test_todo_list_ordinals_2219 as h
from tests.unit.services.intent_service.test_todo_list_ordinals_2219 import (  # noqa: F401 fixtures
    _fresh_context,
    _no_router,
    handlers,
    intent_service,
    rows,
    service,
    store,
)

_Q = '"review prs" is on your list 3 times. Complete one, or all 3?'
_NOW = datetime.now(timezone.utc)


def _past(days):
    return (_NOW - timedelta(days=days)).replace(hour=12, minute=0, second=0, microsecond=0)


def _due_words(when):
    from services.intent_service.reminder_copy import due_short

    return due_short(when.date())


async def _ask(handlers, store):
    await h._show(handlers)
    out = await h._complete(handlers, store, 3)
    assert out[0] == _Q
    return out


def _copies(rows):
    return rows[2:]  # the three "review prs"


# ── "the overdue one": resolved over the copies, by id ──


@pytest.mark.asyncio
async def test_the_overdue_copy_is_completed_even_when_it_is_not_first(
    handlers, store, service, rows, intent_service
):
    """PPM's row: only the THIRD copy is overdue; it is the one completed, by id, the
    others stay open, and the line carries its date (CXO)."""
    when = _past(3)
    _copies(rows)[2].due_date = when
    await _ask(handlers, store)
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == (
        f'Marked one "review prs" (due {_due_words(when)}) as done. 2 are still open.'
    )
    assert service.completed_ids == [_copies(rows)[2].id]
    assert [r.completed for r in _copies(rows)] == [False, False, True]
    assert store.slot is None


@pytest.mark.asyncio
async def test_several_overdue_on_one_day_ask_the_counted_yes_no_over_the_first(
    handlers, store, service, rows, intent_service
):
    from services.intent_service.overdue_copy_complete import COMPLETE_COPY_KIND

    when = _past(3)
    _copies(rows)[1].due_date = when
    _copies(rows)[2].due_date = when
    await _ask(handlers, store)
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == 'Mark one of your 2 overdue "review prs" to-dos as done? (yes/no)'
    record = store.slot["pending_action"]
    assert record["kind"] == COMPLETE_COPY_KIND
    assert record["todo_id"] == _copies(rows)[1].id  # the first OVERDUE copy, by id
    assert service.completed_ids == []


@pytest.mark.asyncio
async def test_overdue_copies_on_different_days_ask_the_pick_over_copies(
    handlers, store, service, rows, intent_service
):
    early, late = _past(5), _past(2)
    _copies(rows)[0].due_date = late
    _copies(rows)[2].due_date = early
    await _ask(handlers, store)
    out = await h._answer("the overdue one", intent_service, store)
    assert "More than one of these is overdue:" in out["message"]
    assert f"review prs (due {_due_words(late)})" in out["message"]
    assert f"review prs (due {_due_words(early)})" in out["message"]
    record = store.slot["pending_action"]
    assert sorted(record["pick_ids"]) == sorted([_copies(rows)[0].id, _copies(rows)[2].id])
    assert service.completed_ids == []


@pytest.mark.asyncio
async def test_no_overdue_copy_says_so_asks_again_and_completes_nothing(
    handlers, store, service, intent_service
):
    await _ask(handlers, store)
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == f'None of your "review prs" to-dos is overdue.\n\n{_Q}'
    assert store.slot["pending_action"]["kind"] == tlp.GROUP_LINE_KIND
    assert service.completed_ids == []
    assert store.slot["pending_action"]["line_reasked"] is True
    # the no-loop rule: a second unresolved answer in a row releases
    assert await h._answer("the overdue one", intent_service, store) is None
    assert store.slot is None and service.completed_ids == []


@pytest.mark.asyncio
async def test_overdue_copies_the_narrowing_cannot_resolve_never_say_none_overdue(
    handlers, store, service, rows, intent_service, monkeypatch
):
    """Arch's condition: two copies are overdue but the narrowing returns None. The
    reply is the plain question, never "None of your ... is overdue."."""
    from services.intent_service import overdue_copy_narrowing as ocn

    async def _none(*args, **kwargs):
        return None

    when = _past(3)
    _copies(rows)[1].due_date = when
    _copies(rows)[2].due_date = when
    await _ask(handlers, store)
    monkeypatch.setattr(ocn, "narrow_overdue_copies", _none)
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == _Q
    assert "overdue" not in out["message"]
    assert store.slot["pending_action"]["line_reasked"] is True
    assert service.completed_ids == []


# ── any other qualified answer is not a scope answer ──


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["the newest one", "the second one", "not that one"])
async def test_a_qualified_answer_re_asks_and_completes_nothing(
    handlers, store, service, intent_service, answer
):
    await _ask(handlers, store)
    out = await h._answer(answer, intent_service, store)
    assert out["message"] == _Q
    assert store.slot["pending_action"]["line_reasked"] is True
    assert service.completed_ids == []
    assert await h._answer(answer, intent_service, store) is None  # two misses release
    assert store.slot is None and service.completed_ids == []


# ── the plain answers are unchanged ──


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["one", "just one", "one please", "1"])
async def test_the_bare_one_still_completes_the_first_copy(
    handlers, store, service, rows, intent_service, answer
):
    await _ask(handlers, store)
    out = await h._answer(answer, intent_service, store)
    assert out["message"] == 'Marked one "review prs" as done. 2 are still open.'
    assert service.completed_ids == [_copies(rows)[0].id]


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["all", "all 3", "both", "all of them"])
async def test_the_bare_all_still_completes_every_copy(
    handlers, store, service, rows, intent_service, answer
):
    await _ask(handlers, store)
    await h._answer(answer, intent_service, store)
    assert service.completed_ids == [r.id for r in _copies(rows)]
