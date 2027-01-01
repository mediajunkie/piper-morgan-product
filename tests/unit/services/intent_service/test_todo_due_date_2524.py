"""Issue 2524: a date word in a todo ask is stored as a due date or stays in the title.

Arch's four rules (2026-12-18, mail 01MA4RWCJC): one parser with two policies; the due
reader reads the router's ``due`` words under the title's honesty guard; the title guard
goes by what was consumed on this turn; the date is stored at 00:00 UTC of the person's
calendar date. CXO's words for the reply (mail 01MA4RGHWY).
"""

import types
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import pytest

from services.domain.models import Intent
from services.intent_service import temporal_utils
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.shared_types import IntentCategory

PACIFIC = "America/Los_Angeles"
USER = "11111111-1111-1111-1111-111111111111"
# A Friday morning on the person's clock.
FRIDAY = datetime(2026, 12, 18, 6, 19, tzinfo=ZoneInfo(PACIFIC))


@pytest.fixture
def friday(monkeypatch):
    monkeypatch.setattr(temporal_utils, "_anchor_now", lambda tz=None: FRIDAY)


def _local(month, day, hour, minute=0):
    return datetime(2026, month, day, hour, minute, tzinfo=ZoneInfo(PACIFIC))


# Lead's ten strings (2026-12-18): what the reminder parser answered before the split.
TOMORROW_9 = _local(12, 19, 9)
TEN = [
    # string, the reminder wrapper's answer, does the core read it
    ("tomorrow", TOMORROW_9, True),
    ("tomorrow at 3pm", _local(12, 19, 15), True),
    ("next week", _local(12, 21, 9), True),
    ("in 2 days", _local(12, 20, 6, 19), True),
    ("friday", TOMORROW_9, False),
    ("by friday", TOMORROW_9, False),
    # Issue 2319 (Arch, mail 01MAWRW5CFYD9AKX6M1TYY3KJE) changed these two: a written
    # date the core does not read gets no fallback time, so the handler asks. Before,
    # the wrapper answered tomorrow at 9 for both.
    ("december 24", None, False),
    ("12/24", None, False),
    ("eod", TOMORROW_9, False),
    ("soon", TOMORROW_9, False),
]


@pytest.mark.parametrize("text, wrapper, core_reads", TEN)
def test_one_parser_two_policies(friday, text, wrapper, core_reads):
    """The wrapper answers as it did before the split on eight of the ten; the two
    written dates are issue 2319's (no time, so the handler asks). The core gives the
    same answer on the four it reads and None on the six it does not."""
    assert temporal_utils.parse_reminder_time(text, PACIFIC)[0] == wrapper
    core = temporal_utils.read_time_expression(text, PACIFIC)
    if core_reads:
        assert core is not None and core[0] == wrapper
    else:
        assert core is None


def test_the_wrapper_is_the_core_plus_the_fallback_and_holds_no_pattern():
    import inspect

    wrapper = inspect.getsource(temporal_utils.parse_reminder_time)
    assert "read_time_expression(" in wrapper
    assert "re." not in wrapper.split('"""')[2]
    # Issue 2843: the relative reading moved, unchanged, into ``_read_relative_due``;
    # the written-date reading beside it holds no pattern either.
    due = inspect.getsource(temporal_utils.read_due_date)
    relative = inspect.getsource(temporal_utils._read_relative_due)
    written = inspect.getsource(temporal_utils._read_written_due)
    assert "_read_relative_due(" in due and "read_time_expression(" in relative
    for src in (due, relative, written):
        assert "re." not in src.split('"""')[2]


@pytest.mark.parametrize(
    "phrase, date",
    [
        ("tomorrow", (12, 19)),
        ("due tomorrow", (12, 19)),
        ("Tomorrow.", (12, 19)),
        ("today", (12, 18)),
        ("next week", (12, 21)),
        ("in 2 days", (12, 20)),
        ("next monday", (12, 21)),
        # Issue 2928 (CXO's ruling, mail 01MB69DFYV28HJVCVAQ1VS0C1Y): a weekday said on
        # that same weekday is today, for "on", "by" and "due". This row was (12, 25),
        # a week out, while only the core read it. "next friday" is the week-out form.
        ("on friday", (12, 18)),
        ("by friday", (12, 18)),
        ("due friday", (12, 18)),
        ("by monday", (12, 21)),
        ("the 30th", (12, 30)),
        ("on the 18th", (12, 18)),
    ],
)
def test_a_due_phrase_reads_as_a_calendar_date_at_midnight_utc(friday, phrase, date):
    assert temporal_utils.read_due_date(phrase, PACIFIC) == datetime(
        2026, date[0], date[1], tzinfo=timezone.utc
    )


@pytest.mark.parametrize(
    "phrase",
    [
        "friday",
        # Issue 2928: "by friday" left this list (it reads now). These stay unread.
        "this friday",
        "friday by",
        "the 30",
        "30th",
        "12/24",
        "eod",
        "soon",
        # A time of day or a part of the day: storing only the date would drop it.
        "tomorrow at 3pm",
        "tomorrow afternoon",
        "tonight",
        "in 2 hours",
        "at 5pm",
        "5",
        "in 5",
        "",
        "   ",
    ],
)
def test_anything_else_is_not_a_due_date_and_never_a_default(friday, phrase):
    assert temporal_utils.read_due_date(phrase, PACIFIC) is None


def test_late_friday_pacific_tomorrow_is_saturday_at_midnight_utc(monkeypatch):
    """Arch's pin. At 23:30 Pacific on Friday it is already Saturday in UTC. The person's
    zone decides the date; the stored value is that date at 00:00 UTC, not local midnight
    converted (which the page would show as the day with a time)."""
    late = datetime(2026, 12, 18, 23, 30, tzinfo=ZoneInfo(PACIFIC))
    monkeypatch.setattr(temporal_utils, "_anchor_now", lambda tz=None: late)
    stored = temporal_utils.read_due_date("tomorrow", PACIFIC)
    assert stored == datetime(2026, 12, 19, 0, 0, tzinfo=timezone.utc)
    assert (stored.hour, stored.minute, stored.utcoffset().total_seconds()) == (0, 0, 0)


# --- the title guard: consumed on this turn -------------------------------------------


def _intent(message, args=None, bound=None):
    ctx = {"original_message": message}
    if args is not None:
        ctx["inversion_args"] = args
    if bound is not None:
        from services.intent_service.write_confirm_words import WRITE_ASK_BOUND_KEY

        ctx[WRITE_ASK_BOUND_KEY] = bound
    return Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        original_message=message,
        confidence=0.9,
        context=ctx,
    )


def _title(message, args, **kwargs):
    return TodoIntentHandlers._router_todo_text(_intent(message, args), message, **kwargs)


def test_a_due_that_reads_is_consumed_and_the_routers_title_stands():
    args = {"text": "call mom", "due": "tomorrow"}
    message = "add a todo: tomorrow call mom"
    assert "due" in TodoIntentHandlers.consumed_keys_this_turn(args, message)
    assert _title(message, args) == "call mom"


@pytest.mark.parametrize(
    "message, due",
    [
        # a form the reader does not take (issue 2937: a bare "friday" in the router's
        # due slot reads now, so this row uses a phrase that still does not)
        ("add a todo: this friday call mom", "this friday"),
        ("add a todo: asap call mom", "tomorrow"),  # a word the person did not say
        ("add a todo: zz call mom", ""),
        ("add a todo: zz call mom", None),
        ("add a todo: zz call mom", ["tomorrow"]),
    ],
)
def test_a_due_that_does_not_read_is_not_consumed_and_the_word_stays(message, due):
    args = {"text": "call mom", "due": due}
    assert "due" not in TodoIntentHandlers.consumed_keys_this_turn(args, message)
    assert _title(message, args) == message.partition(":")[2].strip()


def test_the_undated_confirm_question_keeps_the_word_because_its_yes_stores_no_date():
    args = {"text": "call mom", "due": "tomorrow"}
    message = "add a todo: tomorrow call mom"
    assert _title(message, args, consume_due=False) == "tomorrow call mom"
    import inspect

    from services.intent_service import write_confirm_words

    assert "consume_due=False" in inspect.getsource(write_confirm_words.create_todo_write_ask)


# --- the handler: what is stored and what is said --------------------------------------


def _handlers(monkeypatch, tz=PACIFIC):
    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    calls = []

    async def create_todo(user_id, text, priority="medium", **kwargs):
        calls.append({"text": text, "priority": priority, **kwargs})
        return types.SimpleNamespace(id="t-1", text=text, priority=priority, completed=False)

    h.todo_service = MagicMock()
    h.todo_service.create_todo = AsyncMock(side_effect=create_todo)
    h._remember_created_todo = MagicMock()
    import services.utils.user_timezone as tz_mod

    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value=tz))
    return h, calls


@pytest.mark.asyncio
async def test_tomorrow_is_stored_as_a_due_date_and_said_as_a_date(friday, monkeypatch):
    h, calls = _handlers(monkeypatch)
    message = "add a todo: tomorrow call mom"
    reply = await h.handle_create_todo(
        _intent(message, {"text": "call mom", "due": "tomorrow"}), "s-2524", USER
    )
    assert calls == [
        {
            "text": "call mom",
            "priority": "medium",
            "due_date": datetime(2026, 12, 19, tzinfo=timezone.utc),
        }
    ]
    assert "reminder_date" not in calls[0]
    assert reply == "I've added 'call mom' to your to-dos, due Saturday, December 19."


@pytest.mark.asyncio
async def test_a_word_the_reader_does_not_take_stays_in_the_title_with_no_due_clause(
    friday, monkeypatch
):
    h, calls = _handlers(monkeypatch)
    # Issue 2937: the word was a bare "friday", which the router's due slot reads now.
    message = "add a todo: this friday call mom"
    reply = await h.handle_create_todo(
        _intent(message, {"text": "call mom", "due": "this friday"}), "s-2524", USER
    )
    assert calls == [{"text": "this friday call mom", "priority": "medium"}]
    assert reply == "I've added 'this friday call mom' to your to-dos."
    assert "due" not in reply and "couldn't" not in reply


@pytest.mark.asyncio
async def test_a_plain_add_is_unchanged(friday, monkeypatch):
    h, calls = _handlers(monkeypatch)
    message = "add a todo: call mom"
    reply = await h.handle_create_todo(_intent(message, {"text": "call mom"}), "s-2524", USER)
    assert calls == [{"text": "call mom", "priority": "medium"}]
    assert reply == "I've added 'call mom' to your to-dos."


@pytest.mark.asyncio
async def test_a_title_bound_by_a_confirmed_question_writes_no_date(friday, monkeypatch):
    h, calls = _handlers(monkeypatch)
    message = "add a todo: tomorrow call mom"
    intent = _intent(
        message,
        {"text": "call mom", "due": "tomorrow"},
        bound={"op": "create_todo", "text": "tomorrow call mom"},
    )
    reply = await h.handle_create_todo(intent, "s-2524", USER)
    assert calls == [{"text": "tomorrow call mom", "priority": "medium"}]
    assert "due" not in reply


@pytest.mark.asyncio
async def test_the_reply_never_says_reminder_or_a_time_of_day(friday, monkeypatch):
    h, _ = _handlers(monkeypatch)
    message = "add a todo: next week file the report"
    reply = await h.handle_create_todo(
        _intent(message, {"text": "file the report", "due": "next week"}), "s-2524", USER
    )
    assert reply == "I've added 'file the report' to your to-dos, due Monday, December 21."
    assert "remind" not in reply.lower() and ":" not in reply and "AM" not in reply


def test_the_due_clause_goes_before_the_full_stop_and_only_when_there_is_a_date():
    from services.consciousness.todo_consciousness import with_due_clause

    due = datetime(2026, 12, 19, tzinfo=timezone.utc)
    assert with_due_clause("I've added 'x' to Launch.", due) == (
        "I've added 'x' to Launch, due Saturday, December 19."
    )
    assert with_due_clause("I've added 'x' to Launch.", None) == "I've added 'x' to Launch."


# --- the year, and the clause order (CXO 2026-12-18, 01MA4V18ZD) ----------------------


@pytest.mark.asyncio
async def test_a_date_in_another_year_says_the_year(friday, monkeypatch):
    h, calls = _handlers(monkeypatch)
    message = "add a todo: renew the lease in 20 days"
    reply = await h.handle_create_todo(
        _intent(message, {"text": "renew the lease", "due": "in 20 days"}), "s-2524", USER
    )
    assert calls[0]["due_date"] == datetime(2027, 1, 7, tzinfo=timezone.utc)
    assert reply == "I've added 'renew the lease' to your to-dos, due Thursday, January 7, 2027."


def test_a_date_in_this_year_never_says_the_year():
    from services.consciousness.todo_consciousness import said_date

    due = datetime(2026, 12, 19, tzinfo=timezone.utc)
    assert said_date(due, 2026) == "Saturday, December 19"
    assert said_date(due) == "Saturday, December 19"
    assert said_date(due, 2025) == "Saturday, December 19, 2026"


@pytest.mark.asyncio
async def test_the_date_is_said_before_the_priority(friday, monkeypatch):
    h, calls = _handlers(monkeypatch)
    message = "add a high priority todo: tomorrow call mom"
    reply = await h.handle_create_todo(
        _intent(message, {"text": "call mom", "due": "tomorrow"}), "s-2524", USER
    )
    assert calls[0]["priority"] == "high"
    assert reply == (
        "I've added 'call mom' to your to-dos, due Saturday, December 19, "
        "and I've marked it as high priority."
    )


# --- one reading per turn (Arch's condition, 2026-12-18, 01MA4VCNCX) -------------------

EVERY_PHRASE = sorted(
    {row[0] for row in TEN}
    | {"today", "due tomorrow", "next monday", "on friday", "in 1 week", "in 20 days"}
    | {"tomorrow afternoon", "tonight", "in 2 hours", "at 5pm", "5", "in 5", "", "next", "on"}
)


@pytest.mark.parametrize("phrase", EVERY_PHRASE)
@pytest.mark.parametrize("zone", [PACIFIC, "Pacific/Kiritimati", "UTC", "not/a-zone"])
def test_whether_a_phrase_reads_does_not_depend_on_the_zone(phrase, zone):
    """The title guard reads with no zone and the store reads with the person's. If the
    two ever disagreed, the title would drop the word and no date would be stored."""
    unzoned = temporal_utils.read_due_date(phrase)
    zoned = temporal_utils.read_due_date(phrase, zone)
    assert (unzoned is None) == (zoned is None)


@pytest.mark.asyncio
async def test_the_store_follows_the_guards_reading_even_if_the_zoned_read_fails(
    friday, monkeypatch
):
    """By construction: a phrase the guard consumed always stores a date."""
    h, calls = _handlers(monkeypatch)
    real = temporal_utils.read_due_date
    monkeypatch.setattr(
        temporal_utils,
        "read_due_date",
        lambda phrase, user_timezone=None: None if user_timezone else real(phrase),
    )
    message = "add a todo: tomorrow call mom"
    await h.handle_create_todo(
        _intent(message, {"text": "call mom", "due": "tomorrow"}), "s-2524", USER
    )
    assert calls[0]["text"] == "call mom"
    assert calls[0]["due_date"] == datetime(2026, 12, 19, tzinfo=timezone.utc)


# --- the title keys (Arch 2026-12-18, 01MA50AY4J) --------------------------------------


def test_name_is_not_a_title_key_until_its_own_ruling():
    """OpenAI's router names the title ``name`` and puts a time beside it
    (``{"name": "call mom", "time": "tomorrow at 3pm"}``, 6 of 6 on 12-18). Reading
    ``name`` as the title without the consumed-this-turn check would store "call mom"
    and drop the person's words: the 2524 defect again. Adding it is its own ruling."""
    from services.intent_service.todo_handlers import TodoIntentHandlers

    # Issue 2843: ``title`` joined on its own ruling (Arch, 2026-12-26). ``name`` has not.
    # Issue 2938 extended the list: ``description`` is read last.
    assert tuple(TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS) == (
        "text",
        "task",
        "title",
        "description",
    )
    assert "name" not in TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS
    message = "add a todo: call mom tomorrow at 3pm"
    intent = _intent(message, {"name": "call mom", "time": "tomorrow at 3pm"})
    assert TodoIntentHandlers._router_todo_text(intent, message) == ""


# --- a due the turn does not consume goes back in the title (2026-12-18) ---------------
# The shapes are ones a router returns: main's router lifts a leading date into ``due``
# today, and both providers lifted a trailing one under a catalog wording that was
# screened and dropped on 12-18. Before this step the handler stored "call mom" for the third
# and fourth: the person's words gone, nothing said.


@pytest.mark.parametrize(
    "message, args, stored",
    [
        # read as a date: consumed, the router's title stands
        ("add a todo: call mom tomorrow", {"text": "call mom", "due": "tomorrow"}, "call mom"),
        ("add a todo: call mom on friday", {"text": "call mom", "due": "on friday"}, "call mom"),
        # not read: every word of it stays, in the person's order
        (
            "add a todo: call mom tomorrow at 3pm",
            {"text": "call mom", "due": "tomorrow at 3pm"},
            "call mom tomorrow at 3pm",
        ),
        # Issue 2937: a bare weekday that is the router's whole due phrase reads, so the
        # field is consumed and the router's title stands. These two rows stored
        # "call mom on friday" and "call mom friday" while it went unread.
        ("add a todo: call mom on friday", {"text": "call mom", "due": "friday"}, "call mom"),
        ("add a todo to call mom on friday", {"text": "call mom", "due": "friday"}, "call mom"),
        # the restore they pinned, on a due that still does not read:
        # with a colon the typed words stand whole: "on" is kept (CXO, Arch)
        (
            "add a todo: call mom on friday afternoon",
            {"text": "call mom", "due": "friday afternoon"},
            "call mom on friday afternoon",
        ),
        # no colon: the join, and "on" is the router's drop
        (
            "add a todo to call mom on friday afternoon",
            {"text": "call mom", "due": "friday afternoon"},
            "call mom friday afternoon",
        ),
        # the colon nearest the end that holds both fields
        (
            "note: add a todo: call mom tomorrow at 3pm",
            {"text": "call mom", "due": "tomorrow at 3pm"},
            "call mom tomorrow at 3pm",
        ),
        ("add a todo: call mom", {"text": "call mom", "due": "   "}, "call mom"),
        # Issue 2937: read now, as "tomorrow call mom" always was. It stored
        # "friday call mom".
        ("add a todo: friday call mom", {"text": "call mom", "due": "friday"}, "call mom"),
        (
            "add a todo: this friday call mom",
            {"text": "call mom", "due": "this friday"},
            "this friday call mom",
        ),
        (
            "add a todo: tonight call mom",
            {"text": "call mom", "due": "tonight"},
            "tonight call mom",
        ),
        # no colon: the same rule, from the router's two fields
        (
            "add a todo to call mom tomorrow at 3pm",
            {"text": "call mom", "due": "tomorrow at 3pm"},
            "call mom tomorrow at 3pm",
        ),
        # a colon inside a time: the walk passes "3:" and takes the colon after "todo"
        # (Arch's review row, 01MA55E49C4KKB0RPC3Q3GR8WG)
        (
            "add a todo: call mom tomorrow at 3:00pm",
            {"text": "call mom", "due": "tomorrow at 3:00pm"},
            "call mom tomorrow at 3:00pm",
        ),
        # an empty due is no due
        ("add a todo: call mom", {"text": "call mom", "due": ""}, "call mom"),
        # the 2512 mark, with and without a stray due
        (
            "add a todo: zz handle the vendor call",
            {"text": "handle the vendor call", "due": "zz"},
            "zz handle the vendor call",
        ),
        # a due whose words the person did not say adds nothing
        ("add a todo: call mom", {"text": "call mom", "due": "next week"}, "call mom"),
    ],
)
def test_an_unconsumed_due_stays_in_the_title(friday, message, args, stored):
    assert _title(message, args) == stored


def test_the_confirm_question_keeps_a_trailing_due_too():
    message = "add a todo: call mom tomorrow"
    assert (
        _title(message, {"text": "call mom", "due": "tomorrow"}, consume_due=False)
        == "call mom tomorrow"
    )


@pytest.mark.asyncio
async def test_a_time_of_day_is_never_dropped_and_never_stored_as_a_date(friday, monkeypatch):
    h, calls = _handlers(monkeypatch)
    message = "add a todo: call mom tomorrow at 3pm"
    reply = await h.handle_create_todo(
        _intent(message, {"text": "call mom", "due": "tomorrow at 3pm"}), "s-2524", USER
    )
    assert calls == [{"text": "call mom tomorrow at 3pm", "priority": "medium"}]
    assert reply == "I've added 'call mom tomorrow at 3pm' to your to-dos."


SHAPES_RETURNED_2026_12_18 = [
    ("add a todo: call mom tomorrow", {"text": "call mom", "due": "tomorrow"}),
    ("add a todo: call mom on friday", {"text": "call mom", "due": "on friday"}),
    ("add a todo: call mom on friday", {"text": "call mom", "due": "friday"}),
    ("add a todo: tomorrow call mom", {"text": "call mom", "due": "tomorrow"}),
    ("add a todo: call mom", {"text": "call mom", "due": ""}),
    ("add a todo: call mom", {"text": "call mom"}),
    ("add a todo: call mom tomorrow at 3pm", {"text": "call mom", "due": "tomorrow at 3pm"}),
    ("add a todo: zz handle the vendor call", {"text": "handle the vendor call"}),
    ("add a todo: zz handle the vendor call", {"text": "handle the vendor call", "due": "zz"}),
    ("add a todo: zz call the florist", {"text": "call the florist"}),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("message, args", SHAPES_RETURNED_2026_12_18)
async def test_the_invariant_over_every_shape_the_router_returned(
    friday, monkeypatch, message, args
):
    """Arch's pin (01MA52C8PMG5T8SNQXJDGSMZ4W), over every argument shape either provider
    returned for the create rows in the 12-18 screen. No date stored: every word
    of ``text`` and ``due`` is in the stored title, in the typed order. A date stored:
    the title is the router's ``text``."""
    h, calls = _handlers(monkeypatch)
    await h.handle_create_todo(_intent(message, args), "s-2524", USER)
    stored = calls[0]["text"]
    typed = message.split(":", 1)[1].split()
    if "due_date" in calls[0]:
        assert stored == args["text"]
        return
    words = stored.split()
    for word in (args["text"] + " " + args.get("due", "")).split():
        assert word in words
    positions = [typed.index(w) for w in words]
    assert positions == sorted(positions)


@pytest.mark.asyncio
@pytest.mark.parametrize("due", ["", "   "])
async def test_an_empty_due_stores_no_date_and_leaves_the_routers_title(friday, monkeypatch, due):
    """An empty ``due`` (Anthropic returned ``due: ""`` on a plain add in the 12-18
    screen) is no due: no date, and the router's title stands (Arch)."""
    h, calls = _handlers(monkeypatch)
    message = "add a todo: call mom"
    reply = await h.handle_create_todo(
        _intent(message, {"text": "call mom", "due": due}), "s-2524", USER
    )
    assert calls == [{"text": "call mom", "priority": "medium"}]
    assert reply == "I've added 'call mom' to your to-dos."
