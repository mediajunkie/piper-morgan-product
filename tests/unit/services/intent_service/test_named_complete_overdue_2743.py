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


def _person_year():
    """The year on the clock of a person with no stored zone, which is the clock the
    product reads for these rows (``datetime_utils.DEFAULT_USER_TIMEZONE``)."""
    from zoneinfo import ZoneInfo

    from services.utils.datetime_utils import DEFAULT_USER_TIMEZONE

    return datetime.now(ZoneInfo(DEFAULT_USER_TIMEZONE)).year


def _due_words(when):
    """The date words the product says for this row. The year rule (issue 2794) goes by
    the PERSON's year, so the expected words must too. Left to its default, ``due_short``
    reads the UTC year outside a turn, and for the eight hours each 31 December when UTC
    is already in the new year and the person is not, the two differed and three tests
    here failed (seen 2026-12-31 after 16:00 Pacific)."""
    from services.intent_service.reminder_copy import due_short

    return due_short(when.date(), this_year=_person_year())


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
# copies of one line on different days) retired with it, as 2735's form 2 did.
#
# Issue 2807 (Arch's ruling on the issue, 2026-12-24): those two forms are removed. A
# recorded line whose copies no longer fall on one due day (the person's zone changed
# between the list and the answer) gets the list-changed reply, and nothing is
# completed. The two tests below armed such a line "as before 2794" and asserted the
# removed forms; they now assert the ruled reply on the same lines.


# The one-or-all question's own answer when no copy is overdue, in the noun the person
# used. (A reminder's overdue test reads its reminder date; these rows have none.)
REMINDER_LINE_ANSWER = (
    'None of your "review prs" reminders is overdue.\n\n'
    '"review prs" is on your list 2 times. Complete one, or both?'
)


def _arm_one_line(rows, store, copies=None):
    """Arm the question over these copies as ONE line, whatever their dates."""
    copies = copies or _copies(rows)
    question = tlp.arm_group_line_question(
        "complete", copies, "todo", "complete the first one", h._SESSION, store, h._USER
    )
    assert question == _Q.replace("3 times", f"{len(copies)} times").replace(
        "all 3", "both" if len(copies) == 2 else "all 3"
    )


def _is_the_list_changed_reply(out):
    from services.intent_service.line_day_check import LINE_DAY_CHANGED_FLAG
    from services.intent_service.reminder_copy import LIST_CHANGED_OPENING

    return (
        out["message"].startswith(LIST_CHANGED_OPENING)
        and out["intent_data"][LINE_DAY_CHANGED_FLAG] is True
    )


@pytest.mark.asyncio
async def test_a_line_with_one_overdue_copy_among_others_gets_the_list_changed_reply_2807(
    handlers, store, service, rows, intent_service
):
    """Only the THIRD copy is overdue. Before 2807 it was completed by id; now the
    line's copies are on different days, so the list is shown again and nothing is
    completed."""
    _copies(rows)[2].due_date = _past(3)
    _arm_one_line(rows, store)
    out = await h._answer("the overdue one", intent_service, store)
    assert _is_the_list_changed_reply(out)
    assert service.completed_ids == []
    assert [r.completed for r in _copies(rows)] == [False, False, False]


@pytest.mark.asyncio
async def test_a_line_with_overdue_copies_on_two_days_gets_the_list_changed_reply_2807(
    handlers, store, service, rows, intent_service
):
    """Before 2807 this asked a pick over the two overdue copies."""
    _copies(rows)[0].due_date = _past(2)
    _copies(rows)[2].due_date = _past(5)
    _arm_one_line(rows, store)
    out = await h._answer("the overdue one", intent_service, store)
    assert _is_the_list_changed_reply(out)
    assert "More than one of these is overdue:" not in out["message"]
    assert service.completed_ids == []


@pytest.mark.parametrize("zone_now, changed", [("America/Los_Angeles", False), ("UTC", True)])
@pytest.mark.asyncio
async def test_a_zone_change_between_the_list_and_the_answer_2807(
    handlers, store, service, rows, intent_service, monkeypatch, zone_now, changed
):
    """Arch's test. Two copies due either side of midnight UTC are one line for a
    person west of UTC (both fall on Dec 19 in Los Angeles). Answered in that zone,
    "the overdue one" asks the counted yes/no about the line's two copies. Answered
    after the zone changed to UTC they fall on Dec 19 and Dec 20: the list-changed
    reply. No row changes either way."""
    from services.utils import datetime_utils

    async def _zone(user_id):
        return zone_now

    monkeypatch.setattr(datetime_utils, "user_timezone_name", _zone)
    two = _copies(rows)[:2]
    two[0].due_date = datetime(2020, 12, 19, 20, 0, tzinfo=timezone.utc)  # 12:00 on Dec 19 in LA
    two[1].due_date = datetime(2020, 12, 20, 4, 0, tzinfo=timezone.utc)  # 20:00 on Dec 19 in LA
    _arm_one_line(rows, store, two)
    out = await h._answer("the overdue one", intent_service, store)
    if changed:
        assert _is_the_list_changed_reply(out)
    else:
        assert out["message"] == 'Mark one of your 2 overdue "review prs" to-dos as done? (yes/no)'
        assert "line_day_changed" not in out["intent_data"]
    assert service.completed_ids == []
    assert [r.completed for r in _copies(rows)] == [False, False, False]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "turn_zone,changed",
    [("America/Los_Angeles", False), ("UTC", True), (None, True)],
    ids=["the_lists_zone", "utc", "no_turn_zone_reads_utc_as_the_grouping_does"],
)
async def test_a_reminder_line_is_checked_in_the_zone_the_list_grouped_it_in_2807(
    handlers, store, service, rows, intent_service, turn_zone, changed
):
    """Arch's review condition (mail 01MASGXDE0JKQ89FQQFBAN14D0). The person said
    "reminder", so ``answer_day`` gives no zone (a reminder's overdue test compares
    instants). A line of several copies can only have come from the to-do list, which
    groups by day in the turn's zone whatever noun the person uses next (the reminders
    list is one row a line). Two copies either side of midnight UTC are one line for a
    person in Los Angeles, and "the overdue one" gets the question's ordinary answer
    there, not a false list-changed reply. In UTC they are two lines, so the turn takes
    the list-changed road; with no zone set for the turn the check reads UTC, as
    ``group_todo_lines`` does itself. On that road the list shown again is the
    reminders list (the person's noun), and these rows have no reminder date, so it
    says the existing no-reminders sentence. Nothing is written in any case."""
    from zoneinfo import ZoneInfo

    from services.consciousness import todo_consciousness as tc

    two = _copies(rows)[:2]
    two[0].due_date = datetime(2020, 12, 19, 20, 0, tzinfo=timezone.utc)  # 12:00 Dec 19 in LA
    two[1].due_date = datetime(2020, 12, 20, 4, 0, tzinfo=timezone.utc)  # 20:00 Dec 19 in LA
    tlp.arm_group_line_question(
        "complete", two, "reminder", "complete the first one", h._SESSION, store, h._USER
    )
    token = tc._TURN_DAY.set(
        (datetime(2020, 12, 21).date(), ZoneInfo(turn_zone)) if turn_zone else None
    )
    try:
        out = await h._answer("the overdue one", intent_service, store)
    finally:
        tc._TURN_DAY.reset(token)
    if changed:
        from services.intent_service.delete_todo_pick import no_reminders_statement

        assert out["intent_data"]["line_day_changed"] is True
        assert out["message"] == no_reminders_statement("complete")
    else:
        assert "line_day_changed" not in out["intent_data"]
        assert out["message"] == REMINDER_LINE_ANSWER
    assert service.completed_ids == []
    assert [r.completed for r in _copies(rows)] == [False, False, False]


def _zone_is(monkeypatch, name):
    from services.utils import datetime_utils

    async def _zone(user_id):
        return name

    monkeypatch.setattr(datetime_utils, "user_timezone_name", _zone)


@pytest.mark.asyncio
async def test_a_zone_change_that_keeps_the_line_whole_says_the_day_as_it_is_now_2807(
    handlers, store, service, rows, intent_service, monkeypatch
):
    """CXO's condition (mail 01MASE8X0V35HA8X0P9F5P2TCT). Two copies due at 04:00 and
    05:00 UTC on Jan 2, 2099 are one line on Jan 1 for a person in Los Angeles, and the
    question armed there says so. The zone then changes to UTC: both copies move to
    Jan 2, so they are still one line and the question is kept, but the words stored
    with it ("due Jan 1, 2099") are no longer true. The reply says the day computed
    this turn, and the record that is stored back carries it."""
    two = _copies(rows)[:2]  # the third copy stays undated: another line of the title
    two[0].due_date = datetime(2099, 1, 2, 4, 0, tzinfo=timezone.utc)
    two[1].due_date = datetime(2099, 1, 2, 5, 0, tzinfo=timezone.utc)
    _zone_is(monkeypatch, "America/Los_Angeles")
    question = tlp.arm_group_line_question(
        "complete",
        two,
        "todo",
        "complete the first one",
        h._SESSION,
        store,
        h._USER,
        tag="due Jan 1, 2099",
    )
    assert question == _named_q("due Jan 1, 2099")
    _zone_is(monkeypatch, "UTC")
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == (
        'Neither of the 2 "review prs" (due Jan 2, 2099) is overdue. Complete one, or both?'
    )
    assert "Jan 1" not in out["message"]
    assert store.slot["pending_action"]["line_tag"] == "due Jan 2, 2099"
    assert store.slot["pending_action"]["line_ids"] == [r.id for r in two]
    assert service.completed_ids == []


@pytest.mark.asyncio
async def test_the_line_tag_is_the_same_words_when_the_zone_has_not_changed_2807(
    handlers, store, service, rows, intent_service, monkeypatch
):
    """The other side of the test above: same rows, no zone change, the same words."""
    two = _copies(rows)[:2]
    two[0].due_date = datetime(2099, 1, 2, 4, 0, tzinfo=timezone.utc)
    two[1].due_date = datetime(2099, 1, 2, 5, 0, tzinfo=timezone.utc)
    _zone_is(monkeypatch, "America/Los_Angeles")
    tlp.arm_group_line_question(
        "complete",
        two,
        "todo",
        "complete the first one",
        h._SESSION,
        store,
        h._USER,
        tag="due Jan 1, 2099",
    )
    out = await h._answer("the overdue one", intent_service, store)
    assert out["message"] == (
        'Neither of the 2 "review prs" (due Jan 1, 2099) is overdue. Complete one, or both?'
    )
    assert store.slot["pending_action"]["line_tag"] == "due Jan 1, 2099"


@pytest.mark.asyncio
async def test_a_plain_number_on_a_line_whose_copies_moved_apart_still_asks_about_its_ids_2807(
    handlers, store, service, rows, intent_service
):
    """Arch's third test (mail 01MASEACB6TXX00FPWRYP1TYHV): the check runs only where
    an answer used to branch on a line's days. A plain "complete 3" binds the line the
    list recorded, by its ids: after the list is shown, two of line 3's copies come to
    fall on other days (what a zone change does to copies either side of midnight; the
    dates are set here directly), and the one-or-all question is still asked about the
    three ids the person was shown. Nothing is completed by asking."""
    await h._show(handlers)
    _copies(rows)[1].due_date = _past(2)
    _copies(rows)[2].due_date = _past(5)
    out = await h._complete(handlers, store, 3)
    assert out[0] == _Q
    assert store.slot["pending_action"]["line_ids"] == [r.id for r in _copies(rows)]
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
    # Issue 2808: this is the case that issue was filed for. Until it, the reply ended
    # "… is overdue. Complete one, or both?" and re-armed line 3's question (this test
    # asserted that, with ``line_reasked`` True). Line 4 is the one other line of the
    # title and it is overdue, so 2794's sentence is now followed by the offer of it.
    # 2794's reply with no offer is still pinned by the two tests below and by
    # test_overdue_line_offer_2808.py (two other overdue lines; none overdue).
    from services.intent_service import grouped_confirm_ordinal as gco
    from services.intent_service.overdue_line_offer import OVERDUE_LINE_OFFER_KIND

    assert out["message"] == (
        'Neither of the 2 "review prs" (no due date) is overdue. '
        "Line 4 is the overdue one. Complete it? (yes/no)"
    )
    assert service.completed_ids == []
    assert store.slot["pending_action"]["kind"] == OVERDUE_LINE_OFFER_KIND
    # "no" asks line 3's question again, over the ids it recorded.
    out = await gco.handle_group_answer_turn(
        store.get_and_clear_pending_offer(h._SESSION),
        "no",
        session_id=h._SESSION,
        user_id=h._USER,
        intent_service=intent_service,
    )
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
