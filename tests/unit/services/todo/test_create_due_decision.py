"""Step 0 of goal 1: ``services/todo/create_due.py`` decides a to-do create's due date.

Written from Arch's design note BEFORE the module exists
(``docs/internal/architecture/current/todo-create-due-decision-design-arch-2027-01-01.md``),
by an agent that was not told how it would be built. Every test here fails until the
module exists, by design. This file holds the function's own rules (the note's pins 1
and 2); ``test_create_due_routes.py`` holds the routes and the ratchet.

READINGS TAKEN where the note is not explicit. Each has its own test or table row, so
a different ruling changes one place:

- ``bound`` is the record an earlier question armed: a mapping with ``due`` (ISO text
  or None) and ``this_year``. A record that bound NO date is still present, so nothing
  else is read (issue 2797: a yes stores what the question showed). An empty mapping,
  which ``bound_write_values`` returns for "nothing bound", is not present.
- ``reader_refused`` is never true on a bound turn: the reader was not asked.
- ``due`` is what a to-do stores today: that calendar day at 00:00 UTC.

RULED after these tests were first written (Arch, Addendum 1 of the design note,
2027-01-01). The tests a ruling touched were changed in one commit that cites it:

- Ruling 1: the router "has a date" only when its due words READ as a date. Words that
  do not read count as none, and the reader's date fills in.
- Ruling 2: when both read and differ, the router's stands. The reader never replaces
  it; the overruled date is counted as ``reader_due_overruled``.
- Ruling 3: the inputs carry ``reader_asked``. ``reader_refused`` is true only when the
  reader was asked, the router read a date, and the reader gave none.
- Ruling 4: ``reader_due`` is the reader's WORDS, read by ``read_due_date`` with the
  person's zone, never by ``read_router_due_date``.
"""

import copy
import dataclasses
import inspect
import sys
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from services.intent_service import temporal_utils

PACIFIC = "America/Los_Angeles"
AUCKLAND = "Pacific/Auckland"


def _day(year, month, day):
    return datetime(year, month, day, tzinfo=timezone.utc)


# Friday 2026-12-18, 06:19 for a person in Pacific time.
FRIDAY = datetime(2026, 12, 18, 14, 19, tzinfo=timezone.utc)
# 23:30 on 31 December 2026 in Pacific time; already 07:30 on 1 January 2027 in UTC.
NEW_YEARS_EVE = datetime(2027, 1, 1, 7, 30, tzinfo=timezone.utc)

ROUTER_DATE = _day(2026, 12, 19)  # "tomorrow" on FRIDAY
READER_WORDS = "by thursday"  # the reader's own words (ruling 4)
READER_DATE = _day(2026, 12, 24)  # what ``read_due_date`` makes of them on FRIDAY
BOUND_DATE = _day(2026, 12, 28)


def _module():
    """Imported per test, so each test reports its own failure while it is missing."""
    from services.todo import create_due

    return create_due


def _replace_everywhere(monkeypatch, original, replacement):
    """Replace a function under every name a ``services`` module holds it by, so a
    ``from ... import`` at the top of a module cannot slip past the patch."""
    for name, module in list(sys.modules.items()):
        if not name.startswith("services") or module is None:
            continue
        for attr, value in list(vars(module).items()):
            if value is original:
                monkeypatch.setattr(module, attr, replacement)


@pytest.fixture
def clock(monkeypatch):
    """A fixed instant, still read through the person's zone as ``_anchor_now`` does."""
    try:
        _module()  # loaded before the patch, so it never keeps the replacement
    except ImportError:
        pass  # the test's own call then fails, as a failure and not a fixture error
    state = {"now": FRIDAY}

    def _anchor(user_timezone=None):
        try:
            zone = ZoneInfo(user_timezone) if user_timezone else timezone.utc
        except Exception:
            zone = timezone.utc
        return state["now"].astimezone(zone)

    _replace_everywhere(monkeypatch, temporal_utils._anchor_now, _anchor)
    return state


def _decide(
    *,
    due_words=None,
    bound=None,
    reader_due=None,
    reader_asked=True,
    router_args=None,
    message=None,
    user_tz=PACIFIC,
    person_today=date(2026, 12, 18),
):
    module = _module()
    if router_args is None:
        router_args = {"text": "call the dentist"}
        if due_words is not None:
            router_args["due"] = due_words
    if message is None:
        message = f"add a to-do to call the dentist {due_words or ''}".strip()
    return module.decide_create_due(
        module.CreateDueInputs(
            router_args=router_args,
            bound=bound,
            reader_due=reader_due,
            reader_asked=reader_asked,
            message=message,
            user_tz=user_tz,
            person_today=person_today,
        )
    )


def _bound(due, this_year=2026):
    return {
        "op": "create_todo",
        "text": "call the dentist",
        "due": due.isoformat() if due else None,
        "this_year": this_year if due else None,
    }


# --- pin 1: the order ------------------------------------------------------------------

_BOUND = {"no-bound": None, "bound-dated": _bound(BOUND_DATE), "bound-undated": _bound(None)}
_ROUTER = {"no-router": None, "router-reads": "tomorrow", "router-unreadable": "this friday"}
_READER = {"no-reader": None, "reader-differs": READER_WORDS}

ORDER = [
    # bound, router, reader, due, source, reader_refused
    ("no-bound", "no-router", "no-reader", None, "none", False),
    ("no-bound", "no-router", "reader-differs", READER_DATE, "reader", False),
    ("no-bound", "router-reads", "no-reader", ROUTER_DATE, "router", True),
    ("no-bound", "router-reads", "reader-differs", ROUTER_DATE, "router", False),
    # Ruling 3: no date is lost when the router's words did not read, so no refusal.
    ("no-bound", "router-unreadable", "no-reader", None, "none", False),
    # Ruling 1: words that do not read count as none, so the reader's date fills in.
    ("no-bound", "router-unreadable", "reader-differs", READER_DATE, "reader", False),
    ("bound-dated", "no-router", "no-reader", BOUND_DATE, "bound", False),
    ("bound-dated", "no-router", "reader-differs", BOUND_DATE, "bound", False),
    ("bound-dated", "router-reads", "no-reader", BOUND_DATE, "bound", False),
    ("bound-dated", "router-reads", "reader-differs", BOUND_DATE, "bound", False),
    ("bound-dated", "router-unreadable", "no-reader", BOUND_DATE, "bound", False),
    ("bound-dated", "router-unreadable", "reader-differs", BOUND_DATE, "bound", False),
    ("bound-undated", "no-router", "no-reader", None, "bound", False),
    ("bound-undated", "no-router", "reader-differs", None, "bound", False),
    ("bound-undated", "router-reads", "no-reader", None, "bound", False),
    ("bound-undated", "router-reads", "reader-differs", None, "bound", False),
    ("bound-undated", "router-unreadable", "no-reader", None, "bound", False),
    ("bound-undated", "router-unreadable", "reader-differs", None, "bound", False),
]


def test_the_order_table_holds_every_combination_once():
    _module()
    rows = [row[:3] for row in ORDER]
    assert sorted(rows) == sorted((b, r, d) for b in _BOUND for r in _ROUTER for d in _READER)


@pytest.mark.parametrize(
    "bound, router, reader, due, source, refused", ORDER, ids=["+".join(r[:3]) for r in ORDER]
)
def test_the_order(clock, bound, router, reader, due, source, refused):
    """The reader was asked on every row (``reader_asked`` true), so "no-reader" means
    it ran and gave no due words."""
    got = _decide(bound=_BOUND[bound], due_words=_ROUTER[router], reader_due=_READER[reader])
    assert (got.due, got.source, got.reader_refused) == (due, source, refused)


# --- rulings 2 and 3 (Addendum 1) ------------------------------------------------------


@pytest.mark.parametrize("due_words", [None, "tomorrow", "this friday"])
def test_a_reader_that_was_not_asked_is_never_refused(clock, due_words):
    """Ruling 3. Today's main has no reader, so ``reader_asked`` is false on every
    create and a dated create is not a refusal."""
    got = _decide(due_words=due_words, reader_asked=False)
    assert got.reader_refused is False


def test_a_reader_that_was_not_asked_changes_nothing_else(clock):
    got = _decide(due_words="tomorrow", reader_asked=False)
    assert (got.due, got.source, got.reader_refused) == (ROUTER_DATE, "router", False)


@pytest.mark.parametrize(
    "bound, due_words, reader_due, overruled",
    [
        (None, "tomorrow", READER_WORDS, True),  # both read and differ
        (None, "tomorrow", "tomorrow", False),  # both read and agree
        (None, "tomorrow", None, False),  # the reader gave none: a refusal, not this
        (None, "this friday", READER_WORDS, False),  # the router read nothing
        (None, None, READER_WORDS, False),
        ("dated", "tomorrow", READER_WORDS, False),  # a bound turn reads no reader
    ],
)
def test_a_readers_date_the_router_overrules_is_counted(
    clock, bound, due_words, reader_due, overruled
):
    """Ruling 2: the router's readable date stands and the reader's differing date is
    counted by name, so a measured run shows how often it happens."""
    got = _decide(
        bound=_bound(BOUND_DATE) if bound else None, due_words=due_words, reader_due=reader_due
    )
    assert got.reader_due_overruled is overruled
    if due_words == "tomorrow" and not bound:
        assert (got.due, got.source) == (ROUTER_DATE, "router")


def test_the_readers_words_are_read_by_the_due_reader_not_the_routers(clock):
    """Ruling 4. A bare weekday reads in the ROUTER's slot only (issue 2937). As the
    reader's words it does not read, so it is not a date."""
    assert temporal_utils.read_router_due_date("thursday", user_timezone=PACIFIC) is not None
    got = _decide(reader_due="thursday")
    assert (got.due, got.this_year, got.source) == (None, None, "none")


def test_reader_words_that_do_not_read_count_as_none_beside_a_router_date(clock):
    """Arch's review of the build (01MB9KKW9EGSN3WNXXKTBCK0EC), on ruling 3: a reader
    that was asked and gave due words that are not a date has none. Beside a router
    date it is refused, and the router's date is stored."""
    got = _decide(due_words="tomorrow", reader_due="thursday")
    assert (got.due, got.source) == (ROUTER_DATE, "router")
    assert got.reader_refused is True
    assert got.reader_due_overruled is False


class _Untouchable:
    """Stands for the reader's answer. Any use of it at all is a failure."""

    def _fail(self, *args, **kwargs):
        raise AssertionError("the reader's due was touched on a bound turn")

    __bool__ = __str__ = __eq__ = __len__ = __iter__ = __call__ = __getattr__ = _fail
    __hash__ = None


@pytest.mark.parametrize("due", [BOUND_DATE, None], ids=["dated", "undated"])
def test_a_bound_turn_touches_no_reader_no_parser_and_no_clock(monkeypatch, due):
    _module()

    def _fail(*args, **kwargs):
        raise AssertionError("a date or the clock was read on a bound turn")

    for name in ("read_router_due_date", "read_due_date", "_anchor_now"):
        _replace_everywhere(monkeypatch, getattr(temporal_utils, name), _fail)
    got = _decide(bound=_bound(due), due_words="tomorrow", reader_due=_Untouchable())
    assert got.due == due
    assert got.source == "bound"
    assert got.reader_refused is False


def test_an_empty_bound_record_is_not_a_bound_value(clock):
    """``bound_write_values`` returns ``{}`` when no question bound anything."""
    got = _decide(bound={}, due_words="tomorrow", reader_due=READER_WORDS)
    assert (got.due, got.source) == (ROUTER_DATE, "router")


@pytest.mark.parametrize("raw", ["tomorrow", "", 20261228, {"d": 1}])
def test_a_bound_value_that_is_not_a_date_stores_none_and_reads_nothing_else(clock, raw):
    bound = {**_bound(BOUND_DATE), "due": raw}
    got = _decide(bound=bound, due_words="tomorrow", reader_due=READER_WORDS)
    assert (got.due, got.this_year, got.source) == (None, None, "bound")


def test_the_project_questions_record_is_a_bound_value(clock):
    """It carries ``titles``, never ``text``; testing for ``text`` would re-read (2820)."""
    record = {
        "kind": "todo_project_pick",
        "titles": ["call the dentist"],
        "due": BOUND_DATE.isoformat(),
        "this_year": 2026,
    }
    got = _decide(bound=record, due_words="tomorrow")
    assert (got.due, got.this_year, got.source) == (BOUND_DATE, 2026, "bound")


# --- empty and wrong-typed values ------------------------------------------------------


@pytest.mark.parametrize("blank", [None, "", "   ", "\t\n"])
def test_a_blank_router_due_is_no_due_so_the_reader_is_used(clock, blank):
    args = {"text": "call the dentist", "due": blank}
    got = _decide(router_args=args, reader_due=READER_WORDS)
    assert (got.due, got.source, got.reader_refused) == (READER_DATE, "reader", False)


@pytest.mark.parametrize("blank", [None, "", "   ", "\t\n"])
def test_a_blank_reader_due_is_no_due_so_the_reader_is_refused(clock, blank):
    got = _decide(due_words="tomorrow", reader_due=blank)
    assert (got.due, got.source, got.reader_refused) == (ROUTER_DATE, "router", True)


@pytest.mark.parametrize("blank", [None, "", "   "])
def test_blank_everywhere_is_none_and_refuses_nothing(clock, blank):
    got = _decide(router_args={"text": "call the dentist", "due": blank}, reader_due=blank)
    assert (got.due, got.this_year, got.source, got.reader_refused) == (None, None, "none", False)


@pytest.mark.parametrize("junk", [20261219, 1.5, True, ["tomorrow"], {"d": "tomorrow"}])
def test_a_router_due_that_is_not_text_is_never_a_date(clock, junk):
    got = _decide(
        router_args={"text": "call the dentist", "due": junk},
        message="add a to-do to call the dentist tomorrow",
    )
    assert (got.due, got.this_year, got.source) == (None, None, "none")


@pytest.mark.parametrize("args", [None, [], "tomorrow"])
def test_router_args_that_are_not_a_mapping_leave_the_reader(clock, args):
    """The classifier's road has no router arguments at all."""
    module = _module()
    got = module.decide_create_due(
        module.CreateDueInputs(
            router_args=args,
            bound=None,
            reader_due=READER_WORDS,
            reader_asked=True,
            message="add a to-do to call the dentist tomorrow",
            user_tz=PACIFIC,
            person_today=date(2026, 12, 18),
        )
    )
    assert (got.due, got.source, got.reader_refused) == (READER_DATE, "reader", False)


# --- pin 2: the reader rule ------------------------------------------------------------


@pytest.mark.parametrize("key", ["due", "when", "due_date", "time", "date"])
def test_the_reader_is_refused_whichever_key_held_the_routers_due(clock, key):
    """The router names its date five ways (issue 2788). Each is "a due value"."""
    got = _decide(
        router_args={"text": "call the dentist", key: "tomorrow"},
        message="add a to-do to call the dentist tomorrow",
    )
    assert (got.due, got.source, got.reader_refused) == (ROUTER_DATE, "router", True)


def test_a_reader_that_agrees_with_the_router_is_not_refused(clock):
    got = _decide(due_words="tomorrow", reader_due="tomorrow")
    assert (got.due, got.source, got.reader_refused) == (ROUTER_DATE, "router", False)


def test_the_readers_date_never_goes_through_the_routers_parser(clock, monkeypatch):
    """decisions.log, 2026-12-31 (2937 review): the reader's due must not reach
    ``read_router_due_date``, whose bare-weekday rule is for the router's slot only."""
    seen = []
    original = temporal_utils.read_router_due_date

    def _spy(due, user_timezone=None):
        seen.append(due)
        return original(due, user_timezone)

    _replace_everywhere(monkeypatch, original, _spy)
    got = _decide(reader_due=READER_WORDS)
    assert (got.due, got.source) == (READER_DATE, "reader")
    assert seen == []


# --- the router's words, read exactly as today -----------------------------------------


def test_router_words_the_person_never_said_are_not_a_date(clock):
    got = _decide(due_words="tomorrow", message="add a to-do to call the dentist")
    assert (got.due, got.source) == (None, "none")


def test_a_due_with_no_router_title_is_not_a_date(clock):
    """Today's reading: with no title of the router's own, the title comes from the
    message and keeps the words, so storing them as a date would say them twice."""
    got = _decide(router_args={"due": "tomorrow"}, message="add a to-do for tomorrow")
    assert (got.due, got.source) == (None, "none")


def test_one_router_item_counts_as_a_title(clock):
    got = _decide(
        router_args={"items": ["call the dentist"], "due": "tomorrow"},
        message="add a to-do to call the dentist tomorrow",
    )
    assert (got.due, got.source) == (ROUTER_DATE, "router")


def test_a_bare_weekday_in_the_routers_slot_reads(clock):
    """Issue 2937. ``read_due_date`` refuses it; ``read_router_due_date`` takes it."""
    got = _decide(due_words="monday")
    assert (got.due, got.source) == (_day(2026, 12, 21), "router")


def test_a_date_word_inside_the_title_is_not_a_due_date(clock):
    got = _decide(
        router_args={"text": "buy the friday paper"}, message="add a to-do to buy the friday paper"
    )
    assert (got.due, got.source, got.reader_refused) == (None, "none", False)


def test_the_due_words_win_over_a_date_word_inside_the_title(clock):
    got = _decide(
        router_args={"text": "plan the monday party", "due": "tomorrow"},
        message="add a to-do to plan the monday party tomorrow",
    )
    assert (got.due, got.source) == (ROUTER_DATE, "router")


# --- zones and the year boundary -------------------------------------------------------


@pytest.mark.parametrize(
    "instant, zone, today, words, due, this_year",
    [
        (NEW_YEARS_EVE, PACIFIC, date(2026, 12, 31), "tomorrow", _day(2027, 1, 1), 2026),
        (NEW_YEARS_EVE, PACIFIC, date(2026, 12, 31), "today", _day(2026, 12, 31), 2026),
        (NEW_YEARS_EVE, "UTC", date(2027, 1, 1), "tomorrow", _day(2027, 1, 2), 2027),
        # 31 December is Thursday: today in Pacific time, yesterday in UTC.
        (NEW_YEARS_EVE, PACIFIC, date(2026, 12, 31), "on thursday", _day(2026, 12, 31), 2026),
        (NEW_YEARS_EVE, "UTC", date(2027, 1, 1), "on thursday", _day(2027, 1, 7), 2027),
        # A day just past keeps its own year (issue 2855).
        (NEW_YEARS_EVE, "UTC", date(2027, 1, 1), "Dec 31", _day(2026, 12, 31), 2027),
        # Ahead of UTC: noon UTC on 31 December is 01:00 on 1 January in Auckland.
        (
            datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc),
            AUCKLAND,
            date(2027, 1, 1),
            "tomorrow",
            _day(2027, 1, 2),
            2027,
        ),
    ],
)
def test_the_day_and_the_year_are_the_persons_not_utcs(
    clock, instant, zone, today, words, due, this_year
):
    clock["now"] = instant
    got = _decide(due_words=words, user_tz=zone, person_today=today)
    assert (got.due, got.this_year, got.source) == (due, this_year, "router")


@pytest.mark.parametrize("zone", [None, "Not/A_Zone"])
def test_with_no_usable_zone_the_date_and_year_still_come(clock, zone):
    """``_person_today`` gives None here, so ``person_today.year`` would crash."""
    clock["now"] = NEW_YEARS_EVE
    got = _decide(due_words="tomorrow", user_tz=zone, person_today=None)
    assert (got.due, got.this_year, got.source) == (_day(2027, 1, 2), 2027, "router")


def test_the_readers_date_carries_the_persons_year(clock):
    clock["now"] = NEW_YEARS_EVE
    got = _decide(reader_due="due the 8th", person_today=date(2026, 12, 31))
    assert (got.due, got.this_year, got.source) == (_day(2027, 1, 8), 2026, "reader")


def test_a_bound_date_keeps_the_year_it_was_asked_in(clock):
    """Asked on 31 December, answered in January: the year stays the question's."""
    clock["now"] = datetime(2027, 1, 9, 18, 0, tzinfo=timezone.utc)
    got = _decide(bound=_bound(_day(2027, 1, 1), 2026), person_today=date(2027, 1, 9))
    assert (got.due, got.this_year, got.source) == (_day(2027, 1, 1), 2026, "bound")


@pytest.mark.parametrize("year", [None, "2026"])
def test_a_bound_date_with_no_usable_year_says_none_and_never_guesses(clock, year):
    got = _decide(bound={**_bound(BOUND_DATE), "this_year": year})
    assert (got.due, got.this_year, got.source) == (BOUND_DATE, None, "bound")


@pytest.mark.parametrize("words", [None, "this friday"])
def test_no_date_means_no_year(clock, words):
    got = _decide(due_words=words)
    assert (got.due, got.this_year) == (None, None)


def test_the_stored_value_is_the_day_at_midnight_utc_never_local_midnight(clock):
    """The to-do page reads an all-day due date as 00:00 UTC (issue 2524)."""
    got = _decide(due_words="tomorrow")
    assert isinstance(got.due, datetime)
    assert got.due.isoformat() == "2026-12-19T00:00:00+00:00"


# --- the shapes ------------------------------------------------------------------------


@pytest.mark.parametrize(
    "name, fields",
    [
        (
            "CreateDueInputs",
            {
                "router_args",
                "bound",
                "reader_due",
                "reader_asked",
                "message",
                "user_tz",
                "person_today",
            },
        ),
        ("CreateDue", {"due", "this_year", "source", "reader_refused", "reader_due_overruled"}),
    ],
)
def test_the_two_shapes_hold_the_notes_fields_and_nothing_else(name, fields):
    shape = getattr(_module(), name)
    assert dataclasses.is_dataclass(shape)
    assert {f.name for f in dataclasses.fields(shape)} == fields


def test_a_decision_cannot_be_changed_after_it_is_made(clock):
    got = _decide(due_words="tomorrow")
    for field, value in (
        ("due", READER_DATE),
        ("this_year", 1999),
        ("source", "reader"),
        ("reader_refused", False),
    ):
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(got, field, value)
    assert (got.due, got.source) == (ROUTER_DATE, "router")


def test_the_inputs_cannot_be_changed_after_they_are_gathered():
    inputs = _module().CreateDueInputs(
        router_args={},
        bound=None,
        reader_due=None,
        reader_asked=False,
        message="",
        user_tz=None,
        person_today=None,
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        inputs.bound = _bound(BOUND_DATE)


@pytest.mark.parametrize("bound", [None, _bound(BOUND_DATE)], ids=["router", "bound"])
def test_deciding_leaves_the_callers_mappings_alone(clock, bound):
    """A frozen dataclass does not freeze the dicts in it, and the title code reads
    ``router_args`` after the decision."""
    args = {"text": "call the dentist", "when": "tomorrow", "project": "Atlas"}
    args_before, bound_before = copy.deepcopy(args), copy.deepcopy(bound)
    got = _decide(router_args=args, bound=bound, message="add a to-do to call the dentist tomorrow")
    assert got.source == ("bound" if bound else "router")
    assert args == args_before
    assert bound == bound_before


def test_reader_refused_is_a_real_bool(clock):
    """Not the words that made it true: it is counted by name."""
    assert _decide(due_words="tomorrow").reader_refused is True
    assert _decide(due_words="tomorrow", reader_due=READER_WORDS).reader_refused is False
    assert _decide().reader_refused is False


def test_the_module_has_one_public_function_and_it_is_not_async():
    module = _module()
    public = [
        name
        for name, value in vars(module).items()
        if inspect.isfunction(value)
        and value.__module__ == module.__name__
        and not name.startswith("_")
    ]
    assert public == ["decide_create_due"]
    assert not inspect.iscoroutinefunction(module.decide_create_due)
