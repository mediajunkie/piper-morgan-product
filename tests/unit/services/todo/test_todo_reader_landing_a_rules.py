"""Goal 1, the to-do reader's landing A: what is stored and said (Addendum 2's rules).

Written BEFORE ``services/intent_service/todo_detail_read.py`` exists, from
``docs/internal/architecture/current/todo-create-due-decision-design-arch-2027-01-01.md``
(Addendum 2), by an agent that was not told how it would be built and has not seen the
earlier attempt. This file holds the whole-reading-or-none table on three routes, the
title guard and the grounding check. ``..._calls.py`` holds who calls the reader and
the confirm road, ``..._custody.py`` HOST's conditions, ``..._switch_off.py`` landing A
as it is served. The other three import the made world from here.

LAYER: the real create entry, project question and answer turn. Replaced: the to-do
store, the person's projects, their zone, the clock and the model client. No router,
no model, no database, no network. The switch is on IN THE TEST ONLY.

THE CLOCK is 23:30 on Thursday 31 December 2026 for the person (Pacific), already 2027
in UTC: "tomorrow" is Friday, January 1, 2027 and "by monday" is Monday, January 4.

READINGS TAKEN where the plan or the contract is open. Each has its own test, so a
different ruling changes one place:

R1. RULED (Arch, "Rulings on the reader's breaking tests" under Addendum 2, mail
    01MB9TF259N0AVYB6BJC79GATV; this file first read it the other way): a reading is
    refused whole when it would leave the router's due words in neither the stored
    title nor a stored date, and today's path goes on, which keeps those words in the
    title (issue 2524). Counted as ``router_due_words_lost``. READING TAKEN BY THE
    BUILDER: "in a stored date" means the words are among the reader's own due words
    and those due words read as a date. ``test_r1_...``
R2. The title-words refusal applies only when the reader was told no project
    (candidate 3's rule, decisions.log 2026-12-31 08:41). ``test_r2_...``
R3. ``checked`` compares word for word, in order: the message's words rearranged are
    not a copy of it. ``test_r3_...``
R4. A reading that ``checked`` refuses was still an answer, so ``reader_asked`` is
    true for it. ``test_r4_...``
"""

import json
import string
import sys
import types
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import pytest

from services.domain.models import Intent
from services.intent_service import temporal_utils, workflow_entries
from services.intent_service import todo_project_attach as attach
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.shared_types import IntentCategory

USER = "11111111-1111-1111-1111-111111111111"
PACIFIC = "America/Los_Angeles"
ASKED_AT = datetime(2027, 1, 1, 7, 30, tzinfo=timezone.utc)
ANSWERED_AT = datetime(2027, 1, 10, 7, 30, tzinfo=timezone.utc)
FRIDAY = datetime(2027, 1, 1, tzinfo=timezone.utc)
MONDAY = datetime(2027, 1, 4, tzinfo=timezone.utc)
SAID = {
    None: "",
    FRIDAY: ", due Friday, January 1, 2027",
    MONDAY: ", due Monday, January 4, 2027",
}
SAID_LATE = {
    None: "",
    FRIDAY: ", overdue, was due Friday, January 1, 2027",
    MONDAY: ", overdue, was due Monday, January 4, 2027",
}

# The router's title and the reader's always differ, so the stored one names its source.
ROUTER_TITLE = "call the dentist"
READER_TITLE = "call the dentist about the crown"


# --- the made world (the other three files import it) ----------------------------------


def reader_module():
    """Imported per test, so each test reports its own failure while it is missing."""
    from services.intent_service import todo_detail_read

    return todo_detail_read


def switch_on(monkeypatch):
    module = reader_module()
    monkeypatch.setattr(module, "SERVED", True)
    return module


def reply_of(title, due):
    return json.dumps({"title": title, "due": due})


class FakeClient:
    """The model client at ``intent_classifier._llm``. It answers with ``reply``, or
    raises ``error``, and keeps everything it was handed."""

    def __init__(self, reply="", *, provider="anthropic", served=None, error=None, wait=None):
        self.reply, self.provider, self.served = reply, provider, served or provider
        self.error, self.wait = error, wait
        self.calls, self.asked_provider_for, self.served_at_call = [], [], []
        self.events = []

    def primary_provider_for(self, user_id):
        self.asked_provider_for.append(user_id)
        return self.provider

    async def complete(self, **kwargs):
        self.calls.append(kwargs)
        self.served_at_call.append(dict(kwargs.get("served") or {}))
        self.events.append("reader")
        if self.wait is not None:
            await self.wait()
        if self.error is not None:
            raise self.error
        if isinstance(kwargs.get("served"), dict):
            kwargs["served"].update({"provider": self.served, "model": "a-model"})
        return self.reply


def replace_everywhere(monkeypatch, original, replacement):
    """Replace a function under every name a ``services`` module holds it by."""
    for name, module in list(sys.modules.items()):
        if not name.startswith("services") or module is None:
            continue
        for attr, value in list(vars(module).items()):
            if value is original:
                monkeypatch.setattr(module, attr, replacement)


def make_world(monkeypatch):
    """The person, their projects, the store, the clock, and every decision made with
    the inputs it was made from. ``client`` is attached with ``attach_client``."""
    from services.todo import create_due

    state = types.SimpleNamespace(
        now=ASKED_AT,
        zone=PACIFIC,
        projects=[],
        armed=[],
        stored=[],
        decisions=[],
        inputs=[],
        events=[],
        monkeypatch=monkeypatch,
    )

    async def _create(**kwargs):
        state.stored.append(kwargs)
        return types.SimpleNamespace(
            id=f"t-{len(state.stored)}",
            text=kwargs["text"],
            priority=kwargs.get("priority", "medium"),
            completed=False,
        )

    handlers = TodoIntentHandlers.__new__(TodoIntentHandlers)
    handlers.todo_service = MagicMock()
    handlers.todo_service.create_todo = AsyncMock(side_effect=_create)
    state.handlers = handlers
    state.service = types.SimpleNamespace(todo_handlers=handlers)

    async def _active(user_id):
        return [types.SimpleNamespace(id=i, name=n) for i, n in state.projects]

    async def _zone(user_id):
        return state.zone

    def _arm(intent_service, record, session_id, user_id):
        state.armed.append(record)
        return True

    def _anchor(user_timezone=None):
        zone = ZoneInfo(user_timezone) if user_timezone else timezone.utc
        return state.now.astimezone(zone)

    monkeypatch.setattr(attach, "_active_projects", _active)
    monkeypatch.setattr("services.utils.user_timezone.get_user_timezone", _zone)
    monkeypatch.setattr(attach, "arm_pick", _arm)
    monkeypatch.delenv("PIPER_INVERSION_LOG_UTTERANCE", raising=False)
    replace_everywhere(monkeypatch, temporal_utils._anchor_now, _anchor)

    real = create_due.decide_create_due

    def _spy(inputs):
        decision = real(inputs)
        state.inputs.append(inputs)
        state.decisions.append(decision)
        state.events.append("decision")
        return decision

    replace_everywhere(monkeypatch, real, _spy)
    return state


def attach_client(world, client):
    """Put the client where the create entry finds it. Its calls and the decisions go
    on one list, in the order they happen."""
    world.client = client
    if isinstance(client, FakeClient):
        client.events = world.events
    world.service.intent_classifier = types.SimpleNamespace(_llm=client)
    return client


def days_later_and_nothing_reads(world):
    """The answer turn: nine days on, and any reading of date words is a failure."""
    world.now = ANSWERED_AT
    world.decisions.clear()

    def _fail(*args, **kwargs):
        raise AssertionError("date words were read again on the answer turn")

    for name in ("read_router_due_date", "read_due_date"):
        replace_everywhere(world.monkeypatch, getattr(temporal_utils, name), _fail)


def intent_of(message, args, **context):
    return Intent(
        original_message=message,
        category=IntentCategory.EXECUTION,
        action="create_todo",
        confidence=0.95,
        context={
            "original_message": message,
            "user_id": USER,
            "inversion_args": dict(args),
            **context,
        },
    )


async def enter(world, message, args, **context):
    return await workflow_entries.run_create_todo_workflow(
        "s1",
        USER,
        {"intent": intent_of(message, args, **context), "intent_service": world.service},
    )


def rows(world):
    """What was stored: (title, date, project) for each to-do."""
    return [(c["text"], c.get("due_date"), c.get("project_id")) for c in world.stored]


def words_of(text):
    return {w.strip(string.punctuation).lower() for w in (text or "").split()} - {""}


@pytest.fixture
def world(monkeypatch):
    return make_world(monkeypatch)


# --- the table: router's date x reader's answer ----------------------------------------

ROUTER = {"router-none": None, "router-reads": "tomorrow", "router-unread": "this friday"}
READER = {
    # the reader's title, its due words, and whether its reading may be used at all
    "no-title": (None, None, False),
    "title-only": (READER_TITLE, None, True),
    "agrees": (READER_TITLE, "tomorrow", True),
    "differs": (READER_TITLE, "by monday", True),
    "due-unread": (READER_TITLE, "this friday", True),
    "title-not-in-message": ("call the orthodontist", "by monday", False),
    "due-not-in-message": (READER_TITLE, "on sunday", False),
    "router-title-word-lost": ("the dentist about the crown", "by monday", False),
}
DATE_OF = {None: None, "tomorrow": FRIDAY, "by monday": MONDAY, "this friday": None}
# Main's own answer for each router row, with no reader (issue 2524: words that do not
# read as a date stay in the title).
TODAY = {
    "router-none": (ROUTER_TITLE, None),
    "router-reads": (ROUTER_TITLE, FRIDAY),
    "router-unread": (f"{ROUTER_TITLE} this friday", None),
}
TABLE = [(r, a) for r in ROUTER for a in READER]
TABLE_IDS = [f"{r}+{a}" for r, a in TABLE]


def made_turn(router, reader):
    """(message, router's arguments, the model's reply) for one row."""
    due_words = ROUTER[router]
    title, reader_due, _usable = READER[reader]
    said = [due_words] if due_words else []
    if reader_due and reader_due not in said and reader != "due-not-in-message":
        said.append(reader_due)
    message = f"add a to-do to {READER_TITLE} {' or '.join(said)}".strip()
    args = {"text": ROUTER_TITLE}
    if due_words:
        args["due"] = due_words
    return message, args, reply_of(title, reader_due)


def _router_due_words_lost(router, reader):
    """R1 as ruled: the router's unread due words would be in neither the reader's
    title nor a date its own due words read as."""
    title, reader_due, _usable = READER[reader]
    kept = words_of(title) | (words_of(reader_due) if DATE_OF.get(reader_due) else set())
    return bool(words_of(ROUTER[router]) - kept)


def expected(router, reader):
    """(title, date, source): the one rule. The router read a date: today's. It read
    none, the reading is usable and it loses none of the router's due words: the
    reader's, whole. Otherwise: today's."""
    title, reader_due, usable = READER[reader]
    if router == "router-reads":
        return (*TODAY[router], "router")
    # Arch's review of the build (mail 01MB9XYYQ9DD9AK22ART3M9QE1): a reading whose own
    # due words were not used as the date is not used at all.
    if reader_due and DATE_OF.get(reader_due) is None:
        usable = False
    if usable and not _router_due_words_lost(router, reader):
        date = DATE_OF[reader_due]
        return title, date, "reader" if date else "none"
    return (*TODAY[router], "none")


@pytest.mark.parametrize("router, reader", TABLE, ids=TABLE_IDS)
async def test_the_table_with_no_project(world, router, reader):
    switch_on(world.monkeypatch)
    message, args, reply = made_turn(router, reader)
    client = attach_client(world, FakeClient(reply))
    title, date, source = expected(router, reader)

    out = await enter(world, message, args)
    assert rows(world) == [(title, date, None)]
    assert out.message == f"I've added '{title}' to your to-dos{SAID[date]}."
    assert [(d.source, d.due) for d in world.decisions] == [(source, date)]
    assert len(client.calls) == 1


# The title-words refusal is for a turn with no project (reading R2, tested below).
PROJECT_TABLE = [(r, a) for r, a in TABLE if a != "router-title-word-lost"]


@pytest.mark.parametrize(
    "router, reader", PROJECT_TABLE, ids=[f"{r}+{a}" for r, a in PROJECT_TABLE]
)
async def test_the_table_with_one_matching_project(world, router, reader):
    switch_on(world.monkeypatch)
    world.projects = [("p1", "Atlas")]
    message, args, reply = made_turn(router, reader)
    client = attach_client(world, FakeClient(reply))
    title, date, source = expected(router, reader)

    out = await enter(world, f"{message} in the Atlas project", {**args, "project": "Atlas"})
    assert rows(world) == [(title, date, "p1")]
    assert out.message == f"I've added '{title}' to Atlas{SAID[date]}."
    assert [(d.source, d.due) for d in world.decisions] == [(source, date)]
    assert len(client.calls) == 1


@pytest.mark.parametrize("router, reader", TABLE, ids=TABLE_IDS)
async def test_the_table_through_the_which_project_question_and_its_answer(world, router, reader):
    """The question binds what the decision chose, and the answer stores exactly that."""
    switch_on(world.monkeypatch)
    world.projects = [("p1", "Atlas"), ("p2", "atlas")]
    message, args, reply = made_turn(router, reader)
    client = attach_client(world, FakeClient(reply))
    title, date, source = expected(router, reader)

    asked = await enter(world, f"{message} in the Atlas project", {**args, "project": "Atlas"})
    assert world.stored == []
    assert f"Which one should I add '{title}' to?" in asked.message
    assert [(d.source, d.due) for d in world.decisions] == [(source, date)]

    days_later_and_nothing_reads(world)
    turn = await attach.handle_todo_project_pick_turn(
        world.armed[0], "1", "s1", USER, world.service
    )
    assert rows(world) == [(title, date, "p1")]
    assert turn["message"] == f"I've added '{title}' to Atlas{SAID_LATE[date]}."
    assert len(client.calls) == 1


async def test_no_row_joins_one_sides_title_to_the_other_sides_date(world):
    """Ruling 1, over the whole table at once: every stored pair is the router's own
    pair or the reader's own pair. And CXO's pin: a stored date's words are not in the
    stored title."""
    switch_on(world.monkeypatch)
    dated = 0
    for router, reader in TABLE:
        message, args, reply = made_turn(router, reader)
        attach_client(world, FakeClient(reply))
        world.stored.clear()
        await enter(world, message, args)
        [(title, date, _project)] = rows(world)
        reader_title, reader_due, _usable = READER[reader]
        assert (title, date) in (TODAY[router], (reader_title, DATE_OF.get(reader_due))), (
            router,
            reader,
        )
        if date is not None:
            dated += 1
            from_words = ROUTER[router] if router == "router-reads" else reader_due
            assert not words_of(title) & words_of(from_words), (router, reader)
    # 8 rows where the router read, and agrees + differs where the router gave no due
    # words. Where its due words did not read, every reading here loses them (R1).
    assert dated == 10


@pytest.mark.parametrize(
    "reader, refused, overruled",
    [
        ("title-only", True, False),
        ("due-unread", True, False),
        ("agrees", False, False),
        # Arch's ruling on R1's place (mail 01MB9V0NHYN3A8MYAGDA4V7MVX): the refusal is
        # one words-only rule BEFORE the decision, so a reading that differs from a
        # router date that read is refused there and reaches the decision with no due.
        # It was (False, True). The "overruled" case is now counted from the log line
        # asserted below: the refusal's name with ``source = router``.
        ("differs", True, False),
    ],
)
async def test_a_dropped_reading_is_still_counted_by_name(world, reader, refused, overruled):
    from structlog.testing import capture_logs

    switch_on(world.monkeypatch)
    message, args, reply = made_turn("router-reads", reader)
    attach_client(world, FakeClient(reply))
    with capture_logs() as lines:
        await enter(world, message, args)
    assert rows(world) == [(ROUTER_TITLE, FRIDAY, None)]
    [decision] = world.decisions
    assert (decision.reader_refused, decision.reader_due_overruled) == (refused, overruled)
    # One line a turn names the refusal (or None) and the decision's source together.
    outcomes = [line for line in lines if line.get("event") == "todo_detail_read_outcome"]
    assert [(o["refusal"], o["source"]) for o in outcomes] == [
        (None if reader == "agrees" else "router_due_words_lost", "router")
    ]


async def test_due_words_that_do_not_read_keep_nothing_and_the_refusal_is_named(world):
    """Arch's break 4, which got past every test above: the stored title is today's
    either way (a reading whose due words do not read never stands), so only the
    count can tell. The router's "this friday" is in the reader's due words, and they
    are not a date, so they keep nothing: the refusal is named."""
    from structlog.testing import capture_logs

    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(reply_of("buy milk", "this friday")))
    with capture_logs() as lines:
        await enter(
            world, "add a to-do: this friday buy milk", {"text": "buy milk", "due": "this friday"}
        )
    assert rows(world) == [("this friday buy milk", None, None)]
    outcomes = [line for line in lines if line.get("event") == "todo_detail_read_outcome"]
    assert [(o["refusal"], o["source"]) for o in outcomes] == [("router_due_words_lost", "none")]


async def test_a_refusal_that_prevented_a_hybrid_is_counted_with_source_none(world):
    """The same ruling: ``router_due_words_lost`` with ``source = none`` is the hybrid
    prevented (the router's words did not read, and the reading would have lost them)."""
    from structlog.testing import capture_logs

    switch_on(world.monkeypatch)
    message, args, reply = made_turn("router-unread", "differs")
    attach_client(world, FakeClient(reply))
    with capture_logs() as lines:
        await enter(world, message, args)
    outcomes = [line for line in lines if line.get("event") == "todo_detail_read_outcome"]
    assert [(o["refusal"], o["source"]) for o in outcomes] == [("router_due_words_lost", "none")]


async def test_the_readers_words_are_read_on_the_persons_clock(world):
    """The router gave no date words, so main fetches no zone on this turn. Read on the
    server's clock, "tomorrow" would be January 2."""
    switch_on(world.monkeypatch)
    message, args, reply = made_turn("router-none", "agrees")
    attach_client(world, FakeClient(reply))
    await enter(world, message, args)
    assert rows(world) == [(READER_TITLE, FRIDAY, None)]
    assert [d.this_year for d in world.decisions] == [2026]


# --- the title guard (ruling 3) --------------------------------------------------------


@pytest.mark.parametrize(
    "message, args, title, due, date",
    [
        (
            "add a to-do: zz order the new filters by monday",
            {"text": "order the new filters by monday"},
            "zz order the new filters",
            "by monday",
            MONDAY,
        ),
        (
            "add a to-do: water the friday fern tomorrow",
            {"text": "water the friday fern tomorrow"},
            "water the friday fern",
            "tomorrow",
            FRIDAY,
        ),
    ],
    ids=["sort-mark-kept", "a-day-word-in-the-task-kept"],
)
async def test_the_readers_title_is_stored_as_it_is(world, message, args, title, due, date):
    """Each row is one where the router's own guard would store something else."""
    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(reply_of(title, due)))
    out = await enter(world, message, args)
    assert rows(world) == [(title, date, None)]
    assert out.message == f"I've added '{title}' to your to-dos{SAID[date]}."


@pytest.mark.parametrize("due", [None, "this friday"], ids=["no-due", "due-unread"])
async def test_r1_a_reading_that_loses_the_routers_due_words_is_refused_whole(world, due):
    """Main stores "this friday buy milk" (issue 2524). The reader's "buy milk" would
    leave "this friday" in neither field."""
    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(reply_of("buy milk", due)))
    out = await enter(
        world, "add a to-do: this friday buy milk", {"text": "buy milk", "due": "this friday"}
    )
    assert rows(world) == [("this friday buy milk", None, None)]
    assert out.message == "I've added 'this friday buy milk' to your to-dos."


async def test_r1_another_date_read_by_the_reader_does_not_make_up_for_the_lost_words(world):
    """The reader read "by monday" right. The router's "this friday" would still be
    gone, so nothing of the reading is kept."""
    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(reply_of("buy milk", "by monday")))
    await enter(
        world,
        "add a to-do: this friday or by monday buy milk",
        {"text": "buy milk", "due": "this friday"},
    )
    assert rows(world) == [("this friday or by monday buy milk", None, None)]


async def test_r1_a_title_that_keeps_the_routers_due_words_is_taken(world):
    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(reply_of("this friday buy oat milk", None)))
    await enter(
        world,
        "add a to-do: this friday buy oat milk",
        {"text": "buy milk", "due": "this friday"},
    )
    assert rows(world) == [("this friday buy oat milk", None, None)]


async def test_a_reading_whose_own_due_words_do_not_read_is_not_used(world):
    """Arch's review of the build (01MB9XYYQ9DD9AK22ART3M9QE1), his measured case. The
    reader moved "someday" out of the title into its due words, and they are not a
    date. Taking its title would store "buy milk" and lose a word main keeps."""
    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(reply_of("buy milk", "someday")))
    out = await enter(world, "add a to-do to buy milk someday", {"text": "buy milk someday"})
    assert rows(world) == [("buy milk someday", None, None)]
    assert out.message == "I've added 'buy milk someday' to your to-dos."


async def test_the_same_with_a_project_told(world):
    """The title-words check is skipped when a project is told, so this turn is held
    by the whole-or-none rule alone."""
    switch_on(world.monkeypatch)
    world.projects = [("p1", "Atlas")]
    attach_client(world, FakeClient(reply_of("buy milk", "someday")))
    await enter(
        world,
        "add a to-do to buy milk someday in the Atlas project",
        {"text": "buy milk someday", "project": "Atlas"},
    )
    assert rows(world) == [("buy milk someday", None, "p1")]


async def test_the_same_on_the_consent_question(world):
    from tests.unit.services.todo.test_todo_reader_landing_a_calls import confirm_ask

    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(reply_of("buy milk", "someday")))
    _intent, ask = await confirm_ask(
        world, "add a to-do to buy milk someday", {"text": "buy milk someday"}
    )
    assert ask.words.question == 'Add "buy milk someday" to your to-dos? (yes/no)'


async def test_r2_with_a_project_the_reader_may_leave_out_the_projects_words(world):
    switch_on(world.monkeypatch)
    world.projects = [("p1", "Atlas")]
    attach_client(world, FakeClient(reply_of("write the report", "by monday")))
    await enter(
        world,
        "add a to-do to Atlas: write the report by monday",
        {"text": "Atlas: write the report", "project": "Atlas"},
    )
    assert rows(world) == [("write the report", MONDAY, "p1")]


async def test_a_typed_word_lost_with_no_project_refuses_the_whole_reading(world):
    """Candidate 2's row u19 in other words: nothing of the reader's is kept, not even
    the date it read right."""
    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(reply_of("email the plumber", "by monday")))
    await enter(
        world,
        "add a to-do to email the plumber about the leak by monday",
        {"text": "email the plumber about the leak"},
    )
    assert rows(world) == [("email the plumber about the leak", None, None)]


async def test_a_date_word_the_router_left_in_its_title_is_not_a_lost_word(world):
    """The words missing from the reader's title are its own checked due words."""
    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(reply_of("renew the passport", "by monday")))
    await enter(
        world,
        "add a to-do to renew the passport by monday",
        {"text": "renew the passport by monday"},
    )
    assert rows(world) == [("renew the passport", MONDAY, None)]


async def test_r4_a_reading_that_failed_the_check_was_still_an_answer(world):
    switch_on(world.monkeypatch)
    message, args, reply = made_turn("router-none", "title-not-in-message")
    attach_client(world, FakeClient(reply))
    await enter(world, message, args)
    assert rows(world) == [(ROUTER_TITLE, None, None)]
    [inputs] = world.inputs
    assert (inputs.reader_asked, inputs.reader_due) == (True, None)


# --- the gathering step takes the reader's answer as an argument (ruling 2) ------------


async def test_the_gathering_step_decides_from_the_answer_it_is_handed(world):
    details = reader_module().TodoDetails(title=READER_TITLE, due="tomorrow", error_class=None)
    message = f"add a to-do to {READER_TITLE} tomorrow"
    intent = intent_of(message, {"text": ROUTER_TITLE})
    decision = await world.handlers._decide_create_due(intent, message, USER, reader=details)
    assert (decision.due, decision.this_year, decision.source) == (FRIDAY, 2026, "reader")
    assert [i.reader_asked for i in world.inputs] == [True]


async def test_the_gathering_step_with_no_answer_did_not_ask(world):
    message = f"add a to-do to {ROUTER_TITLE} tomorrow"
    intent = intent_of(message, {"text": ROUTER_TITLE, "due": "tomorrow"})
    decision = await world.handlers._decide_create_due(intent, message, USER, reader=None)
    assert (decision.due, decision.source, decision.reader_refused) == (FRIDAY, "router", False)
    assert [(i.reader_asked, i.reader_due) for i in world.inputs] == [(False, None)]


# --- the grounding check ---------------------------------------------------------------

SAID_BY_THE_PERSON = "add a to-do to renew the passport by monday"


@pytest.mark.parametrize("due", ["by monday", None], ids=["title-and-due", "title-only"])
def test_a_reading_copied_from_the_message_is_usable(due):
    got = reader_module().checked(SAID_BY_THE_PERSON, "renew the passport", due)
    assert (got.title, got.due, got.usable) == ("renew the passport", due, True)


@pytest.mark.parametrize(
    "title, due",
    [
        ("renew the licence", "by monday"),
        ("renew the passport", "by tuesday"),
        ("renew the passport by monday", "by monday"),
        (None, "by monday"),
        ("", "by monday"),
        ("   ", None),
        (None, None),
    ],
    ids=[
        "title-not-said",
        "due-not-said",
        "title-keeps-the-due-words",
        "no-title",
        "empty-title",
        "blank-title",
        "nothing",
    ],
)
def test_a_reading_that_fails_the_check_is_refused_whole(title, due):
    """Title and due are checked together: a bad due never leaves a title behind."""
    got = reader_module().checked(SAID_BY_THE_PERSON, title, due)
    assert (got.usable, got.title, got.due) == (False, None, None)


def test_a_title_that_holds_the_due_words_is_refused_even_when_they_are_said_twice():
    """Arch's break 8, which got past every test above: with the due words twice in
    the message, the title still stands in it after one copy is taken out, so only the
    rule itself refuses it. CXO's pin: a stored date's words are never in the title."""
    got = reader_module().checked(
        "add a to-do to email by monday the report by monday",
        "email by monday the report",
        "by monday",
    )
    assert (got.usable, got.title, got.due) == (False, None, None)


def test_r3_the_messages_words_rearranged_are_not_a_copy():
    got = reader_module().checked(SAID_BY_THE_PERSON, "passport the renew", "by monday")
    assert got.usable is False


def test_part_of_a_word_is_not_a_word_of_the_message():
    got = reader_module().checked("add a to-do to repaint the carport", "paint the car", None)
    assert got.usable is False
