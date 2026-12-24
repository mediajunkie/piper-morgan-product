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
#
# Issue 2794 (Arch 01MAMY9PF8, PPM 01MAMYB6K0, 2026-12-24): a list line is now one title
# AND one due date, so a list can no longer show one line whose copies have different
# dates. Two of this issue's forms (one overdue copy among a line's copies; overdue
# copies of one line on different days) retired with it, as 2735's form 2 did. They are
# kept below for a record armed BEFORE the change, which is still answered from its
# recorded ids for as long as it can live (REMAINDER_MAX_AGE_MINUTES after it was armed).


def _arm_as_before_2794(rows, store):
    """Arm the question the way a list before issue 2794 did: every "review prs" on one
    line, whatever its date."""
    question = tlp.arm_group_line_question(
        "complete", _copies(rows), "todo", "complete the first one", h._SESSION, store, h._USER
    )
    assert question == _Q


@pytest.mark.asyncio
async def test_a_line_armed_before_2794_completes_its_one_overdue_copy_by_id(
    handlers, store, service, rows, intent_service
):
    """PPM's row: only the THIRD copy is overdue; it is the one completed, by id, the
    others stay open, and the line carries its date (CXO)."""
    when = _past(3)
    _copies(rows)[2].due_date = when
    _arm_as_before_2794(rows, store)
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == (
        f'Marked one "review prs" (due {_due_words(when)}) as done. 2 are still open.'
    )
    assert service.completed_ids == [_copies(rows)[2].id]
    assert [r.completed for r in _copies(rows)] == [False, False, True]
    assert store.slot is None


@pytest.mark.asyncio
async def test_a_line_armed_before_2794_with_overdue_copies_on_two_days_asks_the_pick(
    handlers, store, service, rows, intent_service
):
    early, late = _past(5), _past(2)
    _copies(rows)[0].due_date = late
    _copies(rows)[2].due_date = early
    _arm_as_before_2794(rows, store)
    out = await h._answer("the overdue one", intent_service, store)
    assert "More than one of these is overdue:" in out["message"]
    assert f"review prs (due {_due_words(late)})" in out["message"]
    assert f"review prs (due {_due_words(early)})" in out["message"]
    record = store.slot["pending_action"]
    assert sorted(record["pick_ids"]) == sorted([_copies(rows)[0].id, _copies(rows)[2].id])
    assert service.completed_ids == []


# ── issue 2794: the same title on several dated lines ──


def _named_q(tag, count=2):
    every = "both" if count == 2 else f"all {count}"
    return f'"review prs" ({tag}) is on your list {count} times. Complete one, or {every}?'


async def _ask_line(handlers, store, number, question):
    shown = await h._show(handlers)
    out = await h._complete(handlers, store, number)
    assert out[0] == question, shown
    return out


@pytest.mark.asyncio
async def test_several_overdue_on_one_day_ask_the_counted_yes_no_over_the_first_2794(
    handlers, store, service, rows, intent_service
):
    """Two copies overdue on one day are their own line (line 4; the undated copy is
    line 3). The question names the line by its date, never the word "overdue" (CXO)."""
    from services.intent_service.overdue_copy_complete import COMPLETE_COPY_KIND

    when = _past(3)
    _copies(rows)[1].due_date = when
    _copies(rows)[2].due_date = when
    await _ask_line(handlers, store, 4, _named_q(f"due {_due_words(when)}"))
    assert store.slot["pending_action"]["line_ids"] == [r.id for r in _copies(rows)[1:]]
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == 'Mark one of your 2 overdue "review prs" to-dos as done? (yes/no)'
    record = store.slot["pending_action"]
    assert record["kind"] == COMPLETE_COPY_KIND
    assert record["todo_id"] == _copies(rows)[1].id  # the first OVERDUE copy, by id
    assert service.completed_ids == []


@pytest.mark.asyncio
async def test_the_undated_line_is_named_and_the_overdue_one_there_is_answered_truly_2794(
    handlers, store, service, rows, intent_service
):
    """CXO (01MAMYHAPA): the third copy is overdue, so it is line 4 and the two undated
    copies are line 3. "complete 3" counts what its parenthesis names. "The overdue
    one" on that line never says "none of your … to-dos is overdue": one is, on line 4."""
    _copies(rows)[2].due_date = _past(3)
    await _ask_line(handlers, store, 3, _named_q("no due date"))
    record = store.slot["pending_action"]
    assert record["line_ids"] == [r.id for r in _copies(rows)[:2]]
    assert record["line_tag"] == "no due date"
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == (
        'Neither of the 2 "review prs" (no due date) is overdue. Complete one, or both?'
    )
    assert service.completed_ids == []
    assert store.slot["pending_action"]["line_reasked"] is True
    assert store.slot["pending_action"]["line_tag"] == "no due date"
    # "both" then means the two the question named; the overdue row is untouched.
    await h._answer("both", intent_service, store)
    assert service.completed_ids == [r.id for r in _copies(rows)[:2]]
    assert _copies(rows)[2].completed is False


@pytest.mark.asyncio
async def test_three_undated_copies_beside_a_dated_one_say_none_of_the_3_2794(
    handlers, store, service, rows, intent_service
):
    later = h._todo("review prs")
    later.due_date = _NOW + timedelta(days=3)
    service.rows.append(later)
    await _ask_line(handlers, store, 3, _named_q("no due date", 3))
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == (
        'None of the 3 "review prs" (no due date) is overdue. Complete one, or all 3?'
    )
    assert service.completed_ids == []


@pytest.mark.asyncio
async def test_a_dated_line_with_none_overdue_is_named_by_its_date_2794(
    handlers, store, service, rows, intent_service
):
    when = (_NOW + timedelta(days=3)).replace(hour=12, minute=0, second=0, microsecond=0)
    _copies(rows)[1].due_date = when
    _copies(rows)[2].due_date = when
    tag = f"due {_due_words(when)}"
    await _ask_line(handlers, store, 4, _named_q(tag))
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == (
        f'Neither of the 2 "review prs" ({tag}) is overdue. Complete one, or both?'
    )
    assert service.completed_ids == []


@pytest.mark.asyncio
async def test_a_pleasantry_keeps_the_named_question_2794(
    handlers, store, service, rows, intent_service
):
    _copies(rows)[2].due_date = _past(3)
    await _ask_line(handlers, store, 3, _named_q("no due date"))
    out = await h._answer("thanks", intent_service, store)
    assert out["message"] == "You're welcome.\n" + _named_q("no due date")
    assert store.slot["pending_action"]["line_tag"] == "no due date"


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
    question = _named_q(f"due {_due_words(when)}")  # issue 2794: the two are line 4
    await _ask_line(handlers, store, 4, question)
    monkeypatch.setattr(ocn, "narrow_overdue_copies", _none)
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == question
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
