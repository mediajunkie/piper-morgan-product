"""Issue 2843: a due date written as a month and day is stored.

Served on beta b08a72ade0 (Web, 2026-12-25): one create with ``due Dec 28`` was asked
to say the date again, and another kept the date in the title. One cause:
``temporal_utils.read_due_date`` read relative words only.

PPM's scope (issue comment 8079711268): read a month name and day in either order,
full or short; an ISO date; a bare weekday. Slash forms and "the 28th" stay unread.
PPM then took the bare weekday out of scope (comment 8080363367): issue 2524 pins it
as staying in the title. Arch placed the step and set the year (decisions.log
2026-12-25 16:11).
CXO's words for date words nothing reads (mail 01MAQTE1G15ABNCNHGHM1BRM93).

The clock is fixed at Friday 2026-12-25 for every expected date below.
"""

from datetime import date, datetime, timezone

import pytest

from services.intent_service import temporal_utils as tu
from services.intent_service import todo_no_title
from services.intent_service.todo_handlers import TodoIntentHandlers
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
    todos,
)
from tests.unit.services.intent_service.test_todo_no_title_2773 import (  # noqa: F401
    _send,
    _sid,
    created,
)

FRIDAY = datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _clock(monkeypatch):
    monkeypatch.setattr(tu, "_anchor_now", lambda user_timezone=None: FRIDAY)


def _day(phrase):
    read = tu.read_due_date(phrase)
    return None if read is None else read.date()


# --- the forms PPM ruled in ---------------------------------------------------------


@pytest.mark.parametrize(
    "phrase,expected",
    [
        ("Dec 28", date(2026, 12, 28)),
        ("dec 28", date(2026, 12, 28)),
        ("December 28", date(2026, 12, 28)),
        ("28 Dec", date(2026, 12, 28)),
        ("28 December", date(2026, 12, 28)),
        ("due Dec 28", date(2026, 12, 28)),
        ("by Dec. 28,", date(2026, 12, 28)),
        ("on Jan 2", date(2027, 1, 2)),
        ("sept 3", date(2027, 9, 3)),
        # an ordinal ending on the day (PPM, mail 01MAQY4BRZ7613WCGCY81R1PRJ)
        ("Dec 28th", date(2026, 12, 28)),
        ("28th December", date(2026, 12, 28)),
        ("due Dec 31st", date(2026, 12, 31)),
        ("Jan 2nd", date(2027, 1, 2)),
        ("jan 3rd", date(2027, 1, 3)),
        ("2026-12-28", date(2026, 12, 28)),
        ("due 2027-03-01", date(2027, 3, 1)),
    ],
)
def test_a_written_date_is_read(phrase, expected):
    assert _day(phrase) == expected


def test_a_month_and_day_is_the_nearest_such_date_from_31_days_back():
    """Issue 2855 (Arch 2026-12-26) replaced "never one in the past": a day that passed
    within the last 31 days is that day; anything older is the next one ahead."""
    assert _day("Dec 25") == date(2026, 12, 25)  # today counts
    assert _day("Dec 24") == date(2026, 12, 24)  # yesterday is yesterday, already late
    assert _day("Nov 24") == date(2026, 11, 24)  # 31 days back, the edge, still this year's
    assert _day("Nov 23") == date(2027, 11, 23)  # 32 days back is next year's
    assert _day("Feb 29") == date(2028, 2, 29)  # the next year that has one
    assert _day("Feb 30") is None  # a day the month does not have


def test_an_iso_date_is_taken_as_written_even_when_past():
    # The person gave the year, so code does not move it.
    assert _day("2025-01-02") == date(2025, 1, 2)
    assert _day("2026-13-01") is None
    assert _day("2026-02-30") is None


@pytest.mark.parametrize("phrase", ["friday", "Friday", "monday"])
def test_a_bare_weekday_is_still_not_read(phrase):
    """Out of this issue's scope (PPM, issue comment 8080363367): issue 2524 pins a
    bare weekday as staying in the title ("add a todo: friday call mom"). Issue 2928
    keeps that, and takes "by friday" and "due friday" out of this list: with a marker
    the weekday reads. The clock here is a Friday, so "on friday" is today (CXO's
    ruling for 2928); it was a week out, 2027-01-01."""
    assert _day(phrase) is None
    assert _day("on friday") == date(2026, 12, 25)
    assert _day("by friday") == date(2026, 12, 25)
    assert _day("due friday") == date(2026, 12, 25)


# --- what stays unread --------------------------------------------------------------


@pytest.mark.parametrize(
    "phrase",
    [
        "12/28",  # which number is the month depends on where the person is
        "28/12",
        "the 28",  # issue 2928 reads "the 28th"; without the ending it stays unread
        "28th",
        "Dec 28thh",
        "Dec th",
        "Feb 30th",
        "Dec 28 at 3pm",  # a time: storing only the date would drop it
        "Dec 28 2026",
        "Dec",
        "may",
        "28",
        "Dec Jan 5",
        "Dec 5 6",
        "sometime in December",
        "",
    ],
)
def test_other_forms_stay_unread(phrase):
    assert _day(phrase) is None


# --- every phrase that read before reads the same -----------------------------------


@pytest.mark.parametrize(
    "phrase,expected",
    [
        ("today", date(2026, 12, 25)),
        ("tomorrow", date(2026, 12, 26)),
        ("by tomorrow", date(2026, 12, 26)),
        ("in 3 days", date(2026, 12, 28)),
        ("next week", date(2026, 12, 28)),
        ("next friday", date(2027, 1, 1)),
        ("on monday", date(2026, 12, 28)),
        ("tomorrow afternoon", None),
        ("in 2 weeks", None),
    ],
)
def test_the_relative_reading_is_unchanged(phrase, expected):
    assert _day(phrase) == expected


def test_no_pattern_was_added_for_it():
    import inspect

    src = inspect.getsource(tu._read_written_due)
    assert "re." not in src and "regex" not in src.lower()


# --- the title guard goes by the same reading ---------------------------------------


def test_a_read_written_date_comes_out_of_the_title():
    message = "add a to-do to mend the glimmer due Dec 28"
    args = {"text": "mend the glimmer", "due": "Dec 28"}
    consumed = TodoIntentHandlers.consumed_keys_this_turn(args, message)
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEY in consumed


def test_an_unread_form_stays_in_the_title():
    message = "add a to-do to mend the glimmer due 12/28"
    args = {"text": "mend the glimmer", "due": "12/28"}
    consumed = TodoIntentHandlers.consumed_keys_this_turn(args, message)
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEY not in consumed


# --- whole turns --------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "said,due_words,expected",
    [
        ("add a to-do to mend the glimmer due Dec 28", "Dec 28", date(2026, 12, 28)),
        ("add a to-do to mend the glimmer by 28 December", "28 December", date(2026, 12, 28)),
        ("add a to-do to mend the glimmer due 2026-12-28", "2026-12-28", date(2026, 12, 28)),
        ("add a to-do to mend the glimmer due Dec 28th", "Dec 28th", date(2026, 12, 28)),
    ],
)
async def test_a_create_stores_the_title_and_the_written_date(
    monkeypatch, service, todos, created, said, due_words, expected
):
    out = await _send(
        monkeypatch, service, _sid(), said, {"text": "mend the glimmer", "due": due_words}
    )
    assert not out.message.startswith("I haven't added anything yet.")
    assert [c["text"] for c in created] == ["mend the glimmer"]  # the date is not in the title
    assert created[0]["due_date"].date() == expected


# --- CXO's line for date words nothing reads ----------------------------------------

UNREAD = (
    "I haven't added anything yet. I couldn't read \"{w}\" as a date. Tell me what it "
    'should say in one message, with the date as a day or like "Dec 28", '
    "for example: 'add a to-do to call the dentist tomorrow'."
)
AGAIN = (
    "I haven't added anything yet. Tell me what it should say in one message, "
    "and say the date ({w}) again, for example: 'add a to-do to call the dentist tomorrow'."
)


@pytest.mark.parametrize("words", ["12/28", "the 28", "28/12", "sometime"])
def test_words_nothing_reads_get_the_line_that_names_the_forms(words):
    assert todo_no_title.no_title_line(words) == UNREAD.format(w=words)


@pytest.mark.parametrize(
    "words",
    [
        "tomorrow",
        "Dec 28",
        "on friday",
        "by 5",
        "tomorrow at 3pm",
        # Issue 2928: these three read now, so they get this line. "the 28th" had the
        # could-not-read line; "by friday" and "due Monday" had the weekday line.
        "the 28th",
        "by friday",
        "due Monday",
    ],
)
def test_words_a_reader_takes_keep_the_say_it_again_line(words):
    assert todo_no_title.no_title_line(words) == AGAIN.format(w=words)


def test_the_example_form_in_the_unread_line_is_one_the_reader_takes():
    # CXO's condition: `like "Dec 28"` may be in the line only while it is true.
    assert 'like "Dec 28"' in UNREAD
    assert _day("Dec 28") is not None
    assert _day("tomorrow") is not None  # "as a day", and the example's own date word


@pytest.mark.asyncio
async def test_a_create_with_no_title_and_an_unread_date_says_so_and_writes_nothing(
    monkeypatch, service, todos, created
):
    out = await _send(monkeypatch, service, _sid(), "create a to-do for 12/28", {"due": "12/28"})
    assert out.message == UNREAD.format(w="12/28")
    assert created == []


# --- CXO's line for a bare weekday (mail 01MAQWKWW4546YNJY5G6PNB6PQ) ------------------

WEEKDAY = (
    "I haven't added anything yet. Tell me what it should say in one message, "
    'and say the date as "on {w}" or like "Dec 28", '
    "for example: 'add a to-do to call the dentist tomorrow'."
)


@pytest.mark.parametrize(
    "words,typed",
    [
        ("friday", "friday"),
        ("Friday.", "Friday"),
    ],
)
def test_a_bare_weekday_gets_the_form_that_reads_with_the_persons_own_word(words, typed):
    assert todo_no_title.no_title_line(words) == WEEKDAY.format(w=typed)


@pytest.mark.parametrize("word", ["friday", "Monday", "sunday"])
def test_the_form_the_weekday_line_offers_is_one_the_reader_takes(word):
    assert _day(word) is None  # why the line is needed
    assert _day(f"on {word}") is not None  # why the line is true
    assert _day("Dec 28") is not None


@pytest.mark.parametrize("words", ["next friday", "friday afternoon", "friday or monday", "fri"])
def test_other_words_with_a_weekday_do_not_get_the_weekday_line(words):
    assert '"on ' not in todo_no_title.no_title_line(words)


def test_the_written_step_runs_ahead_of_the_core_and_takes_nothing_the_core_read():
    """Arch's placement (decisions.log 2026-12-25 16:11)."""
    import inspect

    src = inspect.getsource(tu.read_due_date)
    assert src.index("_read_written_due(") < src.index("_read_relative_due(")
    for phrase in (
        "today",
        "tomorrow",
        "by tomorrow",
        "in 3 days",
        "next week",
        "next friday",
    ):
        words = phrase.split()
        assert tu._read_written_due(words, None) is None, phrase
    # Issue 2928 (Arch and CXO): "on <weekday>" is the one form this step now takes
    # from the core, so "on", "by" and "due" share one meaning. It was in the list
    # above. On any other day of the week the two readings are the same day; they
    # differ only when today is that weekday (today here, a week out in the core).
    assert tu._read_written_due(["on", "monday"], None) == date(2026, 12, 28)
    assert tu._read_relative_due(["on", "monday"], None) == date(2026, 12, 28)
    assert tu._read_written_due(["on", "friday"], None) == date(2026, 12, 25)
    assert tu._read_relative_due(["on", "friday"], None) == date(2027, 1, 1)


@pytest.mark.asyncio
async def test_a_create_with_no_title_and_a_bare_weekday_gets_the_weekday_line(
    monkeypatch, service, todos, created
):
    out = await _send(monkeypatch, service, _sid(), "create a to-do for friday", {"due": "friday"})
    assert out.message == WEEKDAY.format(w="friday")
    assert created == []
