"""Goal 1, the to-do reader's landing A as it is served: the switch is off.

Written before the build, from Addendum 2 of the create-due design note, ruling 5: "no
model call, no reply or stored value changes, the differential at 0 differences" (see
``test_todo_reader_landing_a_rules.py`` for the layer, the clock and the made world).

Most of this file is TRUE ON MAIN TODAY, and has to be: it says landing A changes
nothing. What keeps it honest is the last test: the same cases, with the switch on,
do come out different, so the comparison can see a reader.
"""

import json
from datetime import datetime, timezone

import pytest

from services.intent_service import todo_project_attach as attach
from tests.unit.services.todo.test_todo_reader_landing_a_calls import confirm_ask, confirm_yes
from tests.unit.services.todo.test_todo_reader_landing_a_rules import (
    ASKED_AT,
    FRIDAY,
    PACIFIC,
    READER_TITLE,
    SAID,
    SAID_LATE,
    USER,
    FakeClient,
    attach_client,
    enter,
    make_world,
    reader_module,
    reply_of,
    rows,
    switch_on,
)

TITLE = "call the dentist"
MESSAGE = f"add a to-do to {READER_TITLE} tomorrow"
ARGS = {"text": TITLE, "due": "tomorrow"}
IN_ATLAS = (f"{MESSAGE} in the Atlas project", {**ARGS, "project": "Atlas"})


class Untouchable:
    """A client nothing may touch: it has no method, and each name asked of it is
    written down as well as raised, so an ``except`` around it cannot hide it."""

    def __init__(self, touched):
        self._touched = touched

    def __getattr__(self, name):
        self._touched.append(name)
        raise AssertionError(f"the model client was touched: {name}")


@pytest.fixture
def world(monkeypatch):
    """The made world with the client nothing may touch. Checked after every test."""
    state = make_world(monkeypatch)
    state.touched = []
    attach_client(state, Untouchable(state.touched))
    yield state
    assert state.touched == []


def test_the_switch_is_off():
    assert reader_module().SERVED is False


async def test_the_function_itself_makes_no_call_with_the_switch_off(world):
    """Landing A is "no model call", whoever calls the function."""
    client = FakeClient(reply_of(READER_TITLE, "tomorrow"))
    await enter(world, MESSAGE, ARGS)
    module = reader_module()
    assert module.SERVED is False
    attach_client(world, client)
    await enter(world, MESSAGE, ARGS)
    assert (client.calls, client.asked_provider_for) == ([], [])


async def test_a_plain_create(world):
    out = await enter(world, MESSAGE, ARGS)
    assert rows(world) == [(TITLE, FRIDAY, None)]
    assert out.message == f"I've added '{TITLE}' to your to-dos{SAID[FRIDAY]}."
    assert [i.reader_asked for i in world.inputs] == [False]


async def test_a_plain_create_with_no_date(world):
    """The row a served reader would change: the router left out words and a date."""
    out = await enter(world, MESSAGE, {"text": TITLE})
    assert rows(world) == [(TITLE, None, None)]
    assert out.message == f"I've added '{TITLE}' to your to-dos."
    assert [i.reader_asked for i in world.inputs] == [False]


async def test_a_create_in_one_matching_project(world):
    world.projects = [("p1", "Atlas")]
    out = await enter(world, *IN_ATLAS)
    assert rows(world) == [(TITLE, FRIDAY, "p1")]
    assert out.message == f"I've added '{TITLE}' to Atlas{SAID[FRIDAY]}."


@pytest.mark.parametrize(
    "projects, question, answer, project_id, where",
    [
        (
            [("p1", "Atlas"), ("p2", "atlas")],
            "I found more than one project that could be the one you mean: 1. Atlas 2. atlas. "
            f"Which one should I add '{TITLE}' to? Say the number.",
            "1",
            "p1",
            "to Atlas",
        ),
        (
            [("p1", "Zephyr"), ("p2", "Launch")],
            "I can't find a project called \"Atlas\", so I haven't added the to-do yet. "
            "Your projects: Zephyr, Launch. Which one did you mean?",
            "Launch",
            "p2",
            "to Launch",
        ),
        (
            [],
            "I can't find a project called \"Atlas\", and I don't see any projects on your "
            "account, so I haven't added the to-do yet. Want it added without a project?",
            None,
            None,
            "without a project",
        ),
    ],
    ids=["several-match", "none-match", "no-projects"],
)
async def test_each_project_question_and_its_answer(
    world, projects, question, answer, project_id, where
):
    world.projects = projects
    out = await enter(world, *IN_ATLAS)
    assert out.message == question
    assert world.stored == []
    record = world.armed[0]
    world.now = datetime(2027, 1, 10, 7, 30, tzinfo=timezone.utc)
    if answer is None:
        turn = await attach.run_create_todo_without_project_workflow(
            "s1",
            USER,
            {"pending_action": record["pending_action"], "intent_service": world.service},
        )
    else:
        turn = await attach.handle_todo_project_pick_turn(record, answer, "s1", USER, world.service)
    assert rows(world) == [(TITLE, FRIDAY, project_id)]
    assert turn["message"] == f"I've added '{TITLE}' {where}{SAID_LATE[FRIDAY]}."


@pytest.mark.parametrize("date", [FRIDAY, None], ids=["dated", "undated"])
async def test_the_consent_question_and_its_yes(world, date):
    intent, ask = await confirm_ask(world, MESSAGE, ARGS if date else {"text": TITLE})
    assert ask.words.question == f'Add "{TITLE}" to your to-dos{SAID[date]}? (yes/no)'
    done = await confirm_yes(world, intent, ask)
    assert rows(world) == [(TITLE, date, None)]
    assert done["message"] == f"I've added '{TITLE}' to your to-dos{SAID[date]}."


async def test_the_consent_question_for_a_project_and_its_yes(world):
    world.projects = [("p1", "Atlas")]
    intent, ask = await confirm_ask(world, IN_ATLAS[0], {"text": TITLE, "project": "Atlas"})
    assert ask.words.question == f'Add "{TITLE}" to Atlas? (yes/no)'
    done = await confirm_yes(world, intent, ask)
    assert rows(world) == [(TITLE, None, "p1")]
    assert done["message"] == f"I've added '{TITLE}' to Atlas."


# --- the differential, with reader answers ---------------------------------------------
#
# ``create_due_differential.py`` compares two trees. This compares one tree with itself:
# a client that is ready to answer, against no client at all.

# message, the router's arguments, and what a served reader would have answered
CASES = {
    "undated": ("add a to-do to water the fern", {"text": "water the fern"}, ("the fern", None)),
    "date-in-due": (MESSAGE, ARGS, (READER_TITLE, "tomorrow")),
    "date-left-out": (
        f"add a to-do to {READER_TITLE} by monday",
        {"text": TITLE},
        (READER_TITLE, "by monday"),
    ),
    "date-left-in-title": (
        "add a to-do to pay rent on the 30th",
        {"text": "pay rent on the 30th"},
        ("pay rent", "on the 30th"),
    ),
    "date-unread": (
        "add a to-do: this friday buy milk",
        {"text": "buy milk", "due": "this friday"},
        ("buy milk", "this friday"),
    ),
    "date-under-when": (
        f"add a to-do to {TITLE} tomorrow",
        {"task": TITLE, "when": "tomorrow"},
        (TITLE, "tomorrow"),
    ),
    "two-dates": (
        f"add a to-do to {READER_TITLE} tomorrow or by monday",
        {"text": TITLE, "due": "tomorrow"},
        (READER_TITLE, "by monday"),
    ),
    "sort-mark": (
        "add a to-do: zz order the new filters by monday",
        {"text": "order the new filters by monday"},
        ("zz order the new filters", "by monday"),
    ),
    "in-a-project": (
        f"add a to-do to {READER_TITLE} by monday for Atlas",
        {"text": TITLE, "project": "Atlas"},
        (READER_TITLE, "by monday"),
    ),
    "several": (
        "add to-dos: water the plants, buy milk tomorrow",
        {"items": ["water the plants", "buy milk"], "due": "tomorrow"},
        ("water the plants", "tomorrow"),
    ),
    "no-title": ("add a to-do for tomorrow", {"due": "tomorrow"}, ("to-do", "tomorrow")),
    "title-not-said": ("add a to-do to buy milk", {"text": "buy bread"}, ("buy milk", None)),
}
PROJECTS = {
    "no-projects": [],
    "one": [("p1", "Atlas")],
    "two": [("p1", "Atlas"), ("p2", "atlas")],
    "others": [("p1", "Zephyr")],
}
ZONES = [PACIFIC, None, "Pacific/Auckland"]
CLOCKS = [ASKED_AT, datetime(2026, 12, 18, 14, 19, tzinfo=timezone.utc)]


async def _everything(monkeypatch, case, projects, zone, now, client):
    """One case through the create, the consent question and its yes, as plain text."""
    message, args, _answer = CASES[case]
    out = {}
    for road in ("create", "consent"):
        with monkeypatch.context() as patch:
            state = make_world(patch)
            state.projects, state.zone, state.now = PROJECTS[projects], zone, now
            if client is not None:
                attach_client(state, client)
            if road == "create":
                said = (await enter(state, message, args)).message
                bound = [record["pending_action"] for record in state.armed]
            else:
                intent, ask = await confirm_ask(state, message, args)
                said = [ask.reply, ask.passthrough, ask.words and ask.words.question]
                bound = (intent.context or {}).get("write_ask_bound")
                if ask.words is not None:
                    said.append((await confirm_yes(state, intent, ask))["message"])
            stored = [{k: v for k, v in row.items() if k != "user_id"} for row in state.stored]
            decided = [(d.source, d.due, d.this_year) for d in state.decisions]
            out[road] = [said, bound, stored, decided]
    return json.dumps(out, sort_keys=True, default=str)


@pytest.mark.parametrize("projects", PROJECTS)
@pytest.mark.parametrize("case", CASES)
async def test_the_differential_is_zero_with_the_switch_off(monkeypatch, case, projects):
    for zone in ZONES:
        for now in CLOCKS:
            client = FakeClient(reply_of(*CASES[case][2]))
            without = await _everything(monkeypatch, case, projects, zone, now, None)
            with_it = await _everything(monkeypatch, case, projects, zone, now, client)
            assert with_it == without
            assert (client.calls, client.asked_provider_for) == ([], [])


async def test_the_differential_can_see_a_reader(monkeypatch):
    """The same comparison with the switch on. The cases that differ are the ones where
    the router read no date and the reading is usable, and no others."""
    switch_on(monkeypatch)
    differ = set()
    for case in CASES:
        client = FakeClient(reply_of(*CASES[case][2]))
        without = await _everything(monkeypatch, case, "one", PACIFIC, ASKED_AT, None)
        with_it = await _everything(monkeypatch, case, "one", PACIFIC, ASKED_AT, client)
        if with_it != without:
            differ.add(case)
    assert {"date-left-out", "date-left-in-title", "sort-mark", "in-a-project"} <= differ
    assert not differ & {"undated", "date-in-due", "date-under-when", "two-dates", "several"}
