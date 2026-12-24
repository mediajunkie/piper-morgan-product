"""Issue 2794: "show my to-dos" says each dated line's due date, in the person's own
day, and rows are one line only when the title and the shown date match.

CXO's acceptance rows 1, 2, 3, 5 and 6 and the four wording answers (mail
01MAMPKA3Q, 2026-12-24); Arch's key rule (mail 01MAMP7NZ2): the grouping key is what
the line shows, one function makes it, and the rendered line count equals the number
of groups with no two lines equal.
"""

from datetime import date, datetime, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from services.consciousness.todo_consciousness import (
    due_day,
    due_tag,
    format_todo_list_grouped,
    group_todo_lines,
    set_turn_day,
)
from services.domain.models import Todo

TODAY = date(2026, 12, 24)
LA = ZoneInfo("America/Los_Angeles")
UTC = timezone.utc


def _todo(text, due=None, priority="medium", done=False):
    return Todo(
        id=str(uuid4()),
        text=text,
        priority=priority,
        status="completed" if done else "pending",
        completed=done,
        due_date=due,
    )


def _day(y, m, d):
    return datetime(y, m, d, tzinfo=UTC)  # an all-day due date (00:00 UTC)


def _lines(todos, **kw):
    return format_todo_list_grouped(todos, user_today=TODAY, user_zone=LA, **kw).split("\n")[1:]


class TestTheLineSaysItsDate:
    def test_row_1_a_dated_line_and_an_undated_one(self):
        out = _lines([_todo("call the dentist", _day(2026, 12, 26)), _todo("buy milk")])
        assert out == ["1. call the dentist (due Sat, Dec 26)", "2. buy milk"]

    @pytest.mark.parametrize(
        "due, said",
        [
            (_day(2026, 12, 21), " (overdue, was due Mon, Dec 21)"),
            (_day(2026, 12, 24), " (due today)"),
            (_day(2026, 12, 25), " (due tomorrow)"),
            (_day(2026, 12, 26), " (due Sat, Dec 26)"),
            (_day(2027, 1, 8), " (due Fri, Jan 8, 2027)"),  # CXO 2: the year when not this year
            (_day(2025, 12, 30), " (overdue, was due Tue, Dec 30, 2025)"),
        ],
    )
    def test_row_2_the_words(self, due, said):
        assert due_tag(_todo("x", due), TODAY, LA) == said

    def test_cxo_3_a_done_line_says_the_plain_date_never_overdue(self):
        done = _todo("x", _day(2026, 12, 21), done=True)
        assert due_tag(done, TODAY, LA) == " (due Mon, Dec 21)"
        out = format_todo_list_grouped(
            [done], include_completed=True, user_today=TODAY, user_zone=LA
        )
        assert out.endswith("1. x (due Mon, Dec 21) ✓ done")

    def test_cxo_1_the_order_is_date_then_count_then_priority(self):
        d = _day(2026, 12, 26)
        out = _lines([_todo("call the dentist", d, "urgent") for _ in range(3)])
        assert out == ["1. call the dentist (due Sat, Dec 26) (×3) (urgent)"]

    def test_cxo_4_due_today_is_due_today_at_any_hour_of_the_persons_day(self):
        """An all-day value is its own calendar date in every zone: late on the 24th
        in Los Angeles it is still due today, never overdue."""
        assert due_tag(_todo("x", _day(2026, 12, 24)), TODAY, LA) == " (due today)"


class TestRowsAreOneLineOnlyWhenTitleAndDateMatch:
    def test_row_3_same_title_same_date_is_one_line(self):
        d = _day(2026, 12, 26)
        assert _lines([_todo("call mom", d) for _ in range(3)]) == [
            "1. call mom (due Sat, Dec 26) (×3)"
        ]

    def test_row_3_same_title_two_dates_is_two_dated_lines(self):
        out = _lines(
            [
                _todo("call mom", _day(2026, 12, 26)),
                _todo("call mom", _day(2026, 12, 28)),
                _todo("call mom", _day(2026, 12, 26)),
            ]
        )
        assert out == ["1. call mom (due Sat, Dec 26) (×2)", "2. call mom (due Mon, Dec 28)"]

    def test_row_3_a_dated_and_an_undated_copy_are_two_lines(self):
        out = _lines([_todo("call mom"), _todo("call mom", _day(2026, 12, 26))])
        assert out == ["1. call mom", "2. call mom (due Sat, Dec 26)"]

    def test_two_timed_values_on_one_day_of_the_person_are_one_line(self):
        """Arch: the key is the shown date, not the stored instant."""
        a = _todo("call mom", datetime(2026, 12, 26, 17, 0, tzinfo=UTC))  # 9am on the 26th in LA
        b = _todo("call mom", datetime(2026, 12, 27, 3, 0, tzinfo=UTC))  # 7pm on the 26th in LA
        assert _lines([a, b]) == ["1. call mom (due Sat, Dec 26) (×2)"]
        assert len(group_todo_lines([a, b], UTC)) == 2  # two days on UTC's clock

    def test_row_6_a_timed_value_shows_the_persons_day_not_utcs(self):
        late = _todo("x", datetime(2026, 12, 27, 3, 0, tzinfo=UTC))
        assert due_day(late, LA) == date(2026, 12, 26)
        assert due_tag(late, TODAY, LA) == " (due Sat, Dec 26)"

    @pytest.mark.parametrize("zone", [LA, UTC, ZoneInfo("Asia/Tokyo")])
    def test_archs_pin_lines_equal_groups_and_no_two_lines_are_equal(self, zone):
        todos = [
            _todo("call mom"),
            _todo("call mom", _day(2026, 12, 26)),
            _todo("call mom", datetime(2026, 12, 26, 17, 0, tzinfo=UTC)),
            _todo("call mom", datetime(2026, 12, 27, 3, 0, tzinfo=UTC)),
            _todo("call mom", datetime(2026, 12, 27, 20, 0, tzinfo=UTC)),
            _todo("call mom", _day(2026, 12, 26), done=True),
            _todo("buy milk", _day(2026, 12, 26)),
            _todo("buy milk", _day(2027, 12, 26)),
        ]
        out = format_todo_list_grouped(
            todos, include_completed=True, user_today=TODAY, user_zone=zone
        ).split("\n")[1:]
        bodies = [line.split(". ", 1)[1] for line in out]
        assert len(out) == len(group_todo_lines(todos, zone))
        assert len(set(bodies)) == len(bodies)


class TestNothingElseChanges:
    def test_row_5_head_order_numbering_and_undated_groups(self):
        todos = [_todo("review prs") for _ in range(3)] + [_todo("buy milk", priority="high")]
        out = format_todo_list_grouped(todos, user_today=TODAY, user_zone=LA)
        assert out == (
            "You have 4 open to-dos. Here they are:\n1. review prs (×3)\n2. buy milk (high)"
        )


class TestWithoutThePersonsToday:
    def test_a_dated_line_still_says_its_date_with_the_year_and_no_relative_word(self):
        """So two lines that differ only by date never read the same."""
        assert due_tag(_todo("x", _day(2026, 12, 21)), None, UTC) == " (due Mon, Dec 21, 2026)"

    def test_the_turns_day_is_used_when_none_is_passed(self):
        set_turn_day(TODAY, LA)
        try:
            late = _todo("x", datetime(2026, 12, 25, 3, 0, tzinfo=UTC))  # the 24th in LA
            assert due_tag(late) == " (due today)"
            assert due_day(late) == TODAY
        finally:
            from services.consciousness.todo_consciousness import _TURN_DAY

            _TURN_DAY.set(None)
