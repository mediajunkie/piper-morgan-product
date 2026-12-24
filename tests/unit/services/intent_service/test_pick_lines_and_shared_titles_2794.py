"""Issue 2794: a pick's lines say their due date as the list does (CXO's acceptance row
4), and the words that depend on another line sharing the title (CXO 01MAMTR5S9,
2026-12-24): the grouped confirm's date, the result's title count, the one-row
confirm's date, and the number-only tail.

Pure functions; no turn is run here. The turns are in the rebuilt 2735 files.
"""

from datetime import date, datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from services.consciousness import todo_consciousness as tc
from services.intent_service.delete_todo_pick import (
    _due_tag_of_iso,
    _line_display,
    capped_pick_question,
    same_title_tail,
)
from services.intent_service.overdue_copy_narrowing import NUMBER_ONLY_TAIL
from services.intent_service.reminder_copy import no_list_reply
from services.intent_service.todo_handlers import (
    grouped_delete_confirm_question,
    one_copy_deleted_from_dated_line,
    shared_title_day,
    shared_title_due,
    shared_title_one_row_due,
)

LA = ZoneInfo("America/Los_Angeles")
UTC = timezone.utc


def _row(text, due=None, priority="medium"):
    return SimpleNamespace(
        id=str(uuid4()), text=text, due_date=due, priority=priority, completed=False
    )


def _d(y, m, d):
    return datetime(y, m, d, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _day():
    token = tc._TURN_DAY.set((date(2026, 12, 24), LA))
    yield
    tc._TURN_DAY.reset(token)


class TestPickLinesSayTheirDate:
    def test_the_pick_line_is_the_lists_own_line_after_the_number(self):
        rows = [_row("call mom", _d(2026, 12, 26), "urgent") for _ in range(3)]
        listed = tc.format_todo_list_grouped(rows, header="h").split("\n")[1]
        assert _line_display(rows) == "call mom (due Sat, Dec 26) (×3) (urgent)"
        assert listed == "1. " + _line_display(rows)

    def test_the_no_list_pick_quotes_the_title_then_the_date_then_the_count(self):
        out = no_list_reply(
            ["call mom", "call mom", "buy milk"],
            "todo",
            "TAIL",
            copies=[2, 1, 1],
            opening="OPEN",
            dues=[" (due Sat, Dec 26)", " (overdue, was due Mon, Dec 21)", ""],
        )
        assert out == (
            "OPEN\n\n"
            '1. "call mom" (due Sat, Dec 26) (×2)\n'
            '2. "call mom" (overdue, was due Mon, Dec 21)\n'
            '3. "buy milk"\n\n'
            "TAIL"
        )

    def test_a_reminder_pick_passes_no_dates_and_reads_as_before(self):
        out = no_list_reply(["call mom"], "reminder", "TAIL", opening="OPEN")
        assert out == 'OPEN\n\n1. "call mom"\n\nTAIL'

    def test_the_capped_pick_says_each_lines_date(self):
        with_dates = capped_pick_question(
            ["call mom", "call mom"],
            "todo",
            copies=[2, 1],
            dues=[" (due Sat, Dec 26)", " (due tomorrow)"],
        )
        plain = capped_pick_question(["call mom", "call mom"], "todo", copies=[2, 1])
        assert '"call mom" (due Sat, Dec 26) (×2)' in with_dates
        assert '"call mom" (due tomorrow)' in with_dates
        # Only the due words differ from the undated form.
        assert with_dates.replace(" (due Sat, Dec 26)", "").replace(" (due tomorrow)", "") == plain

    def test_a_stored_due_instant_becomes_the_lists_words_in_the_persons_day(self):
        # 03:00 UTC on the 25th is the 24th in Los Angeles: due today.
        assert _due_tag_of_iso("2026-12-25T03:00:00+00:00") == " (due today)"
        assert _due_tag_of_iso("2026-12-21T00:00:00+00:00") == " (overdue, was due Mon, Dec 21)"
        assert _due_tag_of_iso(None) == "" and _due_tag_of_iso("not a date") == ""


class TestWordsWhenAnotherLineSharesTheTitle:
    def test_the_date_is_said_only_when_another_line_has_the_title(self):
        a, b = _row("call mom", _d(2026, 12, 19)), _row("call mom", _d(2026, 12, 19))
        other_date = _row("call mom", _d(2026, 12, 26))
        undated = _row("call mom")
        elsewhere = _row("buy milk", _d(2026, 12, 26))
        line = [a.id, b.id]
        assert shared_title_due(a, [a, b, elsewhere], line) == ""
        assert shared_title_due(a, [a, b, other_date], line) == "Dec 19"
        assert shared_title_due(a, [a, b, undated], line) == "Dec 19"
        assert shared_title_due(undated, [a, b, undated], [undated.id]) == ""  # no date to say

    def test_the_lines_own_copies_never_count_as_another_line(self):
        """A line recorded before 2794 may hold copies with different dates."""
        a, b = _row("call mom", _d(2026, 12, 19)), _row("call mom", _d(2026, 12, 26))
        assert shared_title_day(a, [a, b], [a.id, b.id]) is None
        assert shared_title_day(a, [a, b], [a.id]) == date(2026, 12, 19)

    def test_the_year_is_said_when_it_is_not_the_persons_current_year(self):
        a, b = _row("call mom", _d(2020, 12, 19)), _row("call mom", _d(2026, 12, 26))
        assert shared_title_due(a, [a, b], [a.id]) == "Dec 19, 2020"
        assert shared_title_due(b, [a, b], [b.id]) == "Dec 26"
        # The one-row confirm keeps issue 2735's form 3 words: no year.
        assert shared_title_one_row_due(a, [a, b]) == "Dec 19"

    def test_cxos_confirm_and_result_words(self):
        assert grouped_delete_confirm_question("call mom", 2, "todo", "Dec 19") == (
            'Delete one of your 2 "call mom" to-dos (due Dec 19)? (yes/no)'
        )
        assert grouped_delete_confirm_question("call mom", 2, "todo") == (
            'Delete one of your 2 "call mom" to-dos? (yes/no)'
        )
        assert one_copy_deleted_from_dated_line("call mom", "Dec 19", 3, "todo") == (
            'Deleted one "call mom" (due Dec 19). 3 "call mom" to-dos are left.'
        )
        assert one_copy_deleted_from_dated_line("call mom", "Dec 19", 1, "todo") == (
            'Deleted one "call mom" (due Dec 19). 1 "call mom" to-do is left.'
        )

    def test_one_title_in_every_line_offers_the_number_only(self):
        assert same_title_tail(["call mom", "call mom"]) == NUMBER_ONLY_TAIL
        assert NUMBER_ONLY_TAIL == "Say the number, or 'never mind' to leave them alone."
        assert same_title_tail(["call mom", "call mom tomorrow"]) is None
        assert same_title_tail(["call mom"]) is None and same_title_tail([]) is None
