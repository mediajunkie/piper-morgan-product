"""Issue 2928: a due date said as "by friday", "due friday" or "the 30th" is stored.

From issue 2810's run of 2026-12-31: ten dated rows failed on both paths because
``temporal_utils.read_due_date`` returned nothing for these forms, so no day was stored
and issue 2524's rule put the words back into the title.

Rulings: Arch (mails 01MB693SZ0HSB478X4G4QMG4XB and 01MB69Y2A6SDR3XNE8AGZDB14E) on the
mechanism; CXO (mail 01MB69DFYV28HJVCVAQ1VS0C1Y) on a weekday said on that same weekday.

- One or more of "on", "by", "due", then exactly one weekday name: the first such
  weekday on or after the person's today. Said on that weekday it is today, for all
  three markers. "next friday" is the week-out form and is not this step's.
- A bare weekday stays unread (issue 2524's pin, "friday call mom").
- "the" and a day number with its ordinal ending: the first date on or after today with
  that day number; a month without the day is skipped; no recent-past window. "the 30"
  and a bare "30th" stay unread.
- The reminder reader is unchanged.

LAYER: the date reader's own functions with the clock replaced at ``_anchor_now``; the
title guard's function; whole create turns through the handler with the store replaced
(the 2773 fixtures). No model call, no database.
DENOMINATOR: every weekday from each of two clock days; the three markers and their
combinations; what stays unread; "the Nth" on, before and after the day, across a
month end, a year end, a short month and a leap day; the reminder reader on the same
words; the person's zone; the title guard; four whole turns.
"""

import inspect
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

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

# Thursday 2026-12-31, the day issue 2810's run was read.
THURSDAY = datetime(2026, 12, 31, 10, 0, tzinfo=timezone.utc)
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


@pytest.fixture
def clock(monkeypatch):
    """Sets the person's "now". Default: Thursday 2026-12-31."""
    state = {"now": THURSDAY}
    monkeypatch.setattr(tu, "_anchor_now", lambda user_timezone=None: state["now"])

    def at(year, month, day):
        state["now"] = datetime(year, month, day, 10, 0, tzinfo=timezone.utc)

    return at


def _day(phrase):
    read = tu.read_due_date(phrase)
    return None if read is None else read.date()


# --- a weekday said with a marker ----------------------------------------------------


@pytest.mark.parametrize("marker", ["by", "due", "on", "due by", "due on"])
@pytest.mark.parametrize("offset", range(7))
def test_a_marked_weekday_is_the_first_such_day_on_or_after_today(clock, marker, offset):
    """From Thursday 12-31: thursday is today, friday is 01-01, and so on to wednesday
    01-06. Never a week out, never a day in the past."""
    target = THURSDAY.date() + timedelta(days=offset)
    name = WEEKDAYS[target.weekday()]
    assert _day(f"{marker} {name}") == target


@pytest.mark.parametrize(
    "phrase", ["by friday", "due friday", "on friday", "By Friday.", "DUE FRIDAY"]
)
def test_said_on_a_friday_it_is_today(clock, phrase):
    """CXO's ruling: a date a week late is a silent wrong day."""
    clock(2026, 12, 25)  # a Friday
    assert _day(phrase) == date(2026, 12, 25)


def test_next_friday_said_on_a_friday_is_still_a_week_out(clock):
    clock(2026, 12, 25)
    assert _day("next friday") == date(2027, 1, 1)
    assert tu._read_marked_weekday(["next", "friday"], None) is None


@pytest.mark.parametrize(
    "phrase",
    [
        "friday",  # no marker: issue 2524's pin
        "Friday",
        "this friday",
        "friday by",  # the marker has to come first
        "by friday morning",  # a part of the day: storing only the date would drop it
        "by friday or monday",
        "by friday monday",
        "by fri",
        "by",
        "due",
        "on",
        "by the friday",
        "by friday at 5pm",
    ],
)
def test_what_stays_unread_beside_a_weekday(clock, phrase):
    assert _day(phrase) is None


# --- "the Nth" -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "today,phrase,expected",
    [
        ((2026, 12, 31), "the 30th", date(2027, 1, 30)),  # passed this month: next month
        ((2026, 12, 31), "on the 30th", date(2027, 1, 30)),
        ((2026, 12, 31), "by the 30th", date(2027, 1, 30)),
        ((2026, 12, 31), "due the 30th", date(2027, 1, 30)),
        ((2026, 12, 31), "the 31st", date(2026, 12, 31)),  # said on the day: today
        ((2026, 12, 31), "the 1st", date(2027, 1, 1)),  # across the year's end
        ((2026, 12, 10), "the 30th", date(2026, 12, 30)),  # still ahead this month
        ((2026, 12, 10), "the 10th", date(2026, 12, 10)),
        ((2026, 12, 10), "the 9th", date(2027, 1, 9)),  # yesterday is never read as past
        ((2027, 2, 3), "the 31st", date(2027, 3, 31)),  # February has none: skipped
        ((2027, 1, 31), "the 30th", date(2027, 3, 30)),  # February has none: skipped
        ((2027, 2, 1), "the 29th", date(2027, 3, 29)),  # 2027 is not a leap year
        ((2028, 2, 1), "the 29th", date(2028, 2, 29)),  # 2028 is
        ((2026, 12, 31), "the 2nd", date(2027, 1, 2)),
        ((2026, 12, 31), "the 3rd", date(2027, 1, 3)),
        ((2026, 12, 31), "The 30th.", date(2027, 1, 30)),
    ],
)
def test_the_nth_is_the_first_such_date_on_or_after_today(clock, today, phrase, expected):
    clock(*today)
    assert _day(phrase) == expected


@pytest.mark.parametrize(
    "phrase",
    [
        "the 30",  # the ordinal ending is required
        "30th",  # "the" is required
        "30",
        "the 32nd",
        "the 0th",
        "the 30th day",
        "the 30th at noon",
        "the thirtieth",
        "the 30th 31st",
        "the th",
        "the",
    ],
)
def test_what_stays_unread_beside_the_nth(clock, phrase):
    assert _day(phrase) is None


def test_a_month_word_still_wins_and_keeps_its_recent_past_window(clock):
    """Issue 2855 is unchanged: with a month word a day just passed is that day."""
    clock(2026, 12, 31)
    assert _day("Dec 30th") == date(2026, 12, 30)
    assert _day("the 30th") == date(2027, 1, 30)


# --- the reminder reader, the zone, no pattern ---------------------------------------


@pytest.mark.parametrize("phrase", ["by friday", "due friday", "the 30th", "on the 30th"])
def test_the_core_reader_still_does_not_read_these(clock, phrase):
    """A reminder never takes the due-date step (Arch): the core is unchanged."""
    assert tu.read_time_expression(phrase, None) is None


def test_the_core_still_reads_on_friday_as_a_week_out_on_a_friday(clock):
    """The reminder's reading of "on friday" on a Friday is not changed here (issue
    2929 asks whether it should be)."""
    clock(2026, 12, 25)
    when, _label = tu.read_time_expression("on friday", None)
    assert when.date() == date(2027, 1, 1)


def test_the_persons_zone_decides_which_day_today_is(monkeypatch):
    """At 23:30 Pacific on Thursday it is already Friday in UTC. "by friday" is
    tomorrow for this person, and "by thursday" is today."""
    late = datetime(2026, 12, 31, 23, 30, tzinfo=ZoneInfo("America/Los_Angeles"))
    monkeypatch.setattr(tu, "_anchor_now", lambda user_timezone=None: late)
    pacific = "America/Los_Angeles"
    assert tu.read_due_date("by friday", pacific) == datetime(2027, 1, 1, tzinfo=timezone.utc)
    assert tu.read_due_date("by thursday", pacific) == datetime(2026, 12, 31, tzinfo=timezone.utc)
    assert tu.read_due_date("the 31st", pacific) == datetime(2026, 12, 31, tzinfo=timezone.utc)


def test_no_pattern_was_added_for_either_form():
    for function in (tu._read_marked_weekday, tu._read_the_nth, tu._ordinal_day_number):
        body = inspect.getsource(function).split('"""')[2]
        assert "re." not in body and "regex" not in body.lower()


# --- the title guard and the no-title line go by the same reading -------------------


@pytest.mark.parametrize("due_words", ["by friday", "due friday", "on the 30th", "the 30th"])
def test_a_read_form_comes_out_of_the_title(clock, due_words):
    message = f"add a to-do to mend the glimmer {due_words}"
    args = {"text": "mend the glimmer", "due": due_words}
    consumed = TodoIntentHandlers.consumed_keys_this_turn(args, message)
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEY in consumed


def test_a_bare_weekday_in_the_persons_words_is_still_unread_and_the_routers_slot_reads(clock):
    """Issue 2937 changed this pin. It was: with ``due: "friday"`` from the router the
    key is not consumed. A bare weekday that is the router's WHOLE due phrase is read
    now (CXO's decision, option 1), so the key is consumed. What this issue pinned
    about a person's own words still holds: ``read_due_date`` does not take a bare
    weekday."""
    assert tu.read_due_date("friday") is None
    message = "add a todo: friday call mom"
    args = {"text": "call mom", "due": "friday"}
    consumed = TodoIntentHandlers.consumed_keys_this_turn(args, message)
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEY in consumed


def test_the_weekday_line_still_offers_a_form_that_reads(clock):
    """A create with no title and a bare weekday is told to say "on friday"; that form
    reads, and so does "by friday" now."""
    line = todo_no_title.no_title_line("friday")
    assert '"on friday"' in line
    assert _day("on friday") is not None


# --- whole turns ---------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "said,due_words,expected",
    [
        ("add a to-do to mend the glimmer by friday", "by friday", date(2027, 1, 1)),
        # Issue 2937: the router's bare weekday reads now. This row expected no day.
        ("add a to-do to mend the glimmer due friday", "friday", date(2027, 1, 1)),
        # A due phrase nothing reads still goes back into the title.
        ("add a to-do to mend the glimmer this friday", "this friday", None),
        ("add a to-do to mend the glimmer due friday", "due friday", date(2027, 1, 1)),
        ("add a to-do to mend the glimmer on the 30th", "on the 30th", date(2027, 1, 30)),
        ("add a to-do to mend the glimmer by thursday", "by thursday", date(2026, 12, 31)),
    ],
)
async def test_a_create_stores_the_title_and_the_day(
    monkeypatch, clock, service, todos, created, said, due_words, expected
):
    """The router's title and due words as given. When the router hands over the bare
    weekday with no marker (row 2), nothing reads it: no day is stored and the word
    stays in the title, as before."""
    out = await _send(
        monkeypatch, service, _sid(), said, {"text": "mend the glimmer", "due": due_words}
    )
    assert not out.message.startswith("I haven't added anything yet.")
    assert len(created) == 1
    if expected is None:
        assert created[0]["text"] == f"mend the glimmer {due_words}"
        assert created[0].get("due_date") is None
    else:
        assert created[0]["text"] == "mend the glimmer"
        assert created[0]["due_date"].date() == expected


@pytest.mark.asyncio
async def test_friday_call_mom_is_still_stored_as_typed_with_no_day(
    monkeypatch, clock, service, todos, created
):
    """Acceptance row 4 (issue 2524's pin), with the arguments the router returns for
    this sentence today (recorded 2026-12-31, 6 of 6: the whole title, no due). Issue
    2937 changed what this test hands the handler: it used to hand ``due: "friday"``,
    the shape the router returned when 2524 was written. That shape is read as a due
    day now; its pin is in test_due_slot_bare_day_2937."""
    await _send(
        monkeypatch,
        service,
        _sid(),
        "add a todo: friday call mom",
        {"text": "friday call mom"},
    )
    assert [c["text"] for c in created] == ["friday call mom"]
    assert created[0].get("due_date") is None
