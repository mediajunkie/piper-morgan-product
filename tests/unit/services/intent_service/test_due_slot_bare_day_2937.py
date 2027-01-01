"""Issue 2937: a bare weekday or day ordinal that is the router's whole due phrase is
read as the due day.

Measured 2026-12-31: for "add a to-do to file the report by friday" the router returns
the title and ``due: "Friday"``. It drops "by", "due" and "on the" from the due slot
(42 of 42 samples on seven sentences). A bare weekday was unread everywhere, so the
word went back on the end of the title and no date was stored.

CXO's ruling and decision (option 1) and Arch's shape: the router has made the meaning
call by putting the word in the due slot; code reads it, on or after today, by issue
2928's rules. ONE function, ``read_router_due_date``, is the reading for both the
store and the title guard. ``read_due_date`` is unchanged, so a bare weekday in a
person's own words is still unread.

LAYER: the reading function; the title guard's function; whole create turns through the
handler with the store replaced (the 2773 fixtures). No model call, no database.
NOT COVERED: what the router returns for a sentence. Each turn below is handed the
arguments recorded for that sentence on 2026-12-31, or a shape named in its comment.
"""

import inspect
from datetime import date

import pytest

from services.intent_service import temporal_utils as tu
from services.intent_service import todo_handlers
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.todo import create_due
from tests.unit.services.intent_service.test_by_weekday_the_nth_2928 import (  # noqa: F401
    WEEKDAYS,
    clock,
)
from tests.unit.services.intent_service.test_dated_consent_2797 import (  # noqa: F401
    WRITE_ASK_BOUND_KEY,
    _ask,
    _service,
    _yes,
    stored,
)
from tests.unit.services.intent_service.test_dated_consent_2797 import (  # noqa: F401
    clock as consent_clock,
)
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


def _day(phrase):
    read = tu.read_router_due_date(phrase)
    return None if read is None else read.date()


# --- the reading -----------------------------------------------------------------------


@pytest.mark.parametrize("offset", range(7))
def test_a_bare_weekday_is_the_first_such_day_on_or_after_today(clock, offset):
    """From Thursday 2026-12-31: thursday is today, friday is tomorrow, wednesday is six
    days on. The same day ``by <weekday>`` reads (issue 2928)."""
    from datetime import timedelta

    word = WEEKDAYS[(3 + offset) % 7]
    assert _day(word) == date(2026, 12, 31) + timedelta(days=offset)
    assert _day(word) == tu.read_due_date(f"by {word}").date()


@pytest.mark.parametrize("word", ["friday", "Friday", "FRIDAY", "friday,", " friday "])
def test_the_word_reads_however_the_router_wrote_it(clock, word):
    assert _day(word) == date(2027, 1, 1)


def test_a_weekday_said_on_that_weekday_is_today(clock):
    clock(2027, 1, 1)  # a Friday
    assert _day("friday") == date(2027, 1, 1)


@pytest.mark.parametrize(
    "word, expected",
    [
        ("30th", date(2027, 1, 30)),  # December's 30th has passed
        ("31st", date(2026, 12, 31)),  # today
        ("1st", date(2027, 1, 1)),
        ("3rd", date(2027, 1, 3)),
    ],
)
def test_a_bare_ordinal_is_the_next_such_day_on_or_after_today(clock, word, expected):
    assert _day(word) == expected
    assert _day(word) == tu.read_due_date(f"the {word}").date()


def test_an_ordinal_the_month_lacks_skips_to_a_month_that_has_it(clock):
    clock(2027, 2, 3)
    assert _day("31st") == date(2027, 3, 31)


@pytest.mark.parametrize(
    "phrase",
    [
        "",
        "30",  # a bare number has no ordinal ending
        "fri",
        "this friday",
        "friday afternoon",
        "friday meeting",
        "friday friday",
        "the 30",
        "weekend",
        "32nd",
        "0th",
    ],
)
def test_anything_else_is_still_not_read(clock, phrase):
    assert _day(phrase) is None


@pytest.mark.parametrize(
    "phrase", ["tomorrow", "today", "next tuesday", "by friday", "due friday", "the 30th", "Dec 28"]
)
def test_what_the_date_reader_takes_reads_the_same_through_this_function(clock, phrase):
    assert tu.read_router_due_date(phrase) == tu.read_due_date(phrase)
    assert tu.read_router_due_date(phrase) is not None


@pytest.mark.parametrize("word", ["friday", "30th", "Friday"])
def test_the_date_reader_itself_still_does_not_take_a_bare_day(clock, word):
    """Unchanged: a person's own words, the no-title reply and every other caller of
    ``read_due_date`` read as before."""
    assert tu.read_due_date(word) is None


def test_the_persons_zone_decides_which_day_today_is(monkeypatch):
    """23:30 on Thursday in Los Angeles is already Friday in UTC. "friday" said then is
    the next day for that person, not the same day."""
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo

    instant = datetime(2027, 1, 1, 7, 30, tzinfo=timezone.utc)

    def anchor(user_timezone=None):
        return instant.astimezone(ZoneInfo(user_timezone)) if user_timezone else instant

    monkeypatch.setattr(tu, "_anchor_now", anchor)
    assert tu.read_router_due_date("friday").date() == date(2027, 1, 1)
    assert tu.read_router_due_date("thursday", "America/Los_Angeles").date() == date(2026, 12, 31)


# --- one reading for the store and the title guard (Arch's condition) ---------------------


def test_the_handler_reads_the_routers_due_through_this_one_function():
    # Step 0 (issue 2945) moved the reading into the one decision's module. The
    # assertions are the same ones, on that module; the handler now reads nothing.
    source = inspect.getsource(create_due)
    assert "read_router_due_date(" not in inspect.getsource(todo_handlers)
    assert "read_router_due_date(phrase)" in source
    assert "read_router_due_date(phrase, user_timezone=user_tz)" in source
    # The store and the guard no longer call the general reader on the router's due.
    assert "read_due_date(phrase" not in source.replace("read_router_due_date(phrase", "")


@pytest.mark.parametrize("due", ["friday", "Friday", "30th"])
def test_the_title_guard_consumes_a_bare_day_in_the_slot(clock, due):
    message = f"add a to-do to mend the glimmer by {due}"
    args = {"text": "mend the glimmer", "due": due}
    consumed = TodoIntentHandlers.consumed_keys_this_turn(args, message)
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEY in consumed


def test_a_bare_day_the_person_did_not_say_is_not_consumed(clock):
    """The honesty guard comes first, as for every due phrase (issue 2524)."""
    message = "add a to-do to mend the glimmer"
    args = {"text": "mend the glimmer", "due": "friday"}
    consumed = TodoIntentHandlers.consumed_keys_this_turn(args, message)
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEY not in consumed


# --- whole create turns --------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "said, args, title, day",
    [
        # the arguments recorded for these sentences on 2026-12-31 (6 of 6 each)
        (
            "add a to-do to file the report by friday",
            {"task": "file the report", "due": "Friday"},
            "file the report",
            date(2027, 1, 1),
        ),
        (
            "add a to-do to renew the passport due friday",
            {"title": "renew the passport", "due": "friday"},
            "renew the passport",
            date(2027, 1, 1),
        ),
        (
            "add a to-do to pay rent on the 30th",
            {"task": "pay rent", "date": "30th"},
            "pay rent",
            date(2027, 1, 30),
        ),
        # CXO's decision: the day typed last, which the router puts in the slot
        (
            "add a to-do to call mom friday",
            {"text": "call mom", "due": "friday"},
            "call mom",
            date(2027, 1, 1),
        ),
        # the shape issue 2524 pinned as a title; read now, as "tomorrow call mom" is
        (
            "add a todo: friday call mom",
            {"text": "call mom", "due": "friday"},
            "call mom",
            date(2027, 1, 1),
        ),
    ],
)
async def test_a_bare_day_in_the_slot_stores_the_day_and_a_title_without_it(
    monkeypatch, clock, service, todos, created, said, args, title, day
):
    await _send(monkeypatch, service, _sid(), said, args)
    assert [c["text"] for c in created] == [title]
    assert created[0]["due_date"].date() == day


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "said, args",
    [
        # recorded 2026-12-31, 6 of 6 each: the router passes no due for these
        ("add a todo: friday call mom", {"text": "friday call mom"}),
        ("add a to-do to plan the friday meeting", {"text": "plan the friday meeting"}),
    ],
)
async def test_a_weekday_the_router_left_in_the_title_stays_there_with_no_day(
    monkeypatch, clock, service, todos, created, said, args
):
    """CXO's neighbours. With no due from the router nothing is read, whatever the
    title holds."""
    await _send(monkeypatch, service, _sid(), said, args)
    assert [c["text"] for c in created] == [args["text"]]
    assert created[0].get("due_date") is None


@pytest.mark.asyncio
async def test_a_due_phrase_that_is_more_than_the_bare_day_still_goes_back_into_the_title(
    monkeypatch, clock, service, todos, created
):
    await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to call mom friday afternoon",
        {"text": "call mom", "due": "friday afternoon"},
    )
    assert [c["text"] for c in created] == ["call mom friday afternoon"]
    assert created[0].get("due_date") is None


# --- day first: the dated question (issue 2797's road) -------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "said, args, title, day",
    [
        # the arguments stage 1 of issue 2797 (b) recorded for these sentences once the
        # router reads them as a to-do (6 of 6 each). The clock here is Friday 2026-12-18.
        (
            "friday, add a to-do to send the invoice",
            {"text": "send the invoice", "due": "friday"},
            "send the invoice",
            date(2026, 12, 18),  # said on a Friday: today
        ),
        (
            "by Friday, add a to-do to send the invoice",
            {"text": "send the invoice", "due": "Friday"},
            "send the invoice",
            date(2026, 12, 18),
        ),
        (
            "on Thursday add a to-do to water the fern",
            {"text": "water the fern", "due_date": "Thursday"},
            "water the fern",
            date(2026, 12, 24),
        ),
    ],
)
async def test_a_day_first_ask_gets_the_dated_question_and_yes_stores_the_day(
    consent_clock, stored, said, args, title, day
):
    """A day-first to-do ask is confirmed first (issue 2797). With the bare day read,
    the question binds the date and the title has no day word; before, the title kept
    the weekday and no date was bound."""
    svc = _service(action="create_todo")
    intent, ask = await _ask(svc, said, args)
    bound = intent.context[WRITE_ASK_BOUND_KEY]
    assert bound["text"] == title
    assert bound["due"][:10] == day.isoformat()
    assert ", due " in ask.words.question
    assert stored == []  # asking writes nothing
    await _yes(svc, intent, ask)
    assert [(c["text"], c["due_date"].date()) for c in stored] == [(title, day)]
