"""Goal 1, the to-do reader's landing A: who calls the reader, when, and the confirm road.

Written before the build, from Addendum 2 of the create-due design note (see
``test_todo_reader_landing_a_rules.py`` for the layer, the clock and the made world).
The switch is on IN THE TEST ONLY.

READINGS TAKEN where the plan or the contract is open, each with its own test:

R5. The consent question is asked before the create entry runs (``create_todo_write_ask``
    at the rail), so on an asking turn the one reader call is made for that question
    and the client is found in the same place. ``test_r5_...``
R6. A turn that saves nothing yet because it asks which project still calls the reader
    once: it is a create turn through the entry. ``test_r6_...``
R7. Several titles from the router, or none at all: the reader is not called (the seam
    note of 2026-12: "with one title from the router"). ``test_r7_...``
R8. ``READ_TIMEOUT_SECONDS`` is read when the call is made. ``test_a_slow_...``
R9. A reply that is not the JSON object asked for is a failure, not an answer, so
    ``reader_asked`` is false. ``test_r9_...``
R10. The consent question for a named project shows no date today. Which date a reading
    would show there is not ruled; what is pinned is that the yes stores what was
    shown. ``test_r10_...``
"""

import asyncio

import pytest

from services.intent_service import todo_project_attach as attach
from services.intent_service import workflow_entries
from services.intent_service.consent_gate import build_consent_check_offer
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.write_confirm_words import (
    WriteAskRequest,
    bind_write_values,
    resolve_write_ask,
)
from tests.unit.services.todo.test_todo_reader_landing_a_rules import (
    FRIDAY,
    MONDAY,
    READER_TITLE,
    ROUTER_TITLE,
    SAID,
    SAID_LATE,
    TABLE,
    TABLE_IDS,
    USER,
    FakeClient,
    attach_client,
    days_later_and_nothing_reads,
    enter,
    expected,
    intent_of,
    made_turn,
    make_world,
    reply_of,
    rows,
    switch_on,
)

GOOD = reply_of(READER_TITLE, "by monday")
MESSAGE = f"add a to-do to {READER_TITLE} by monday"
ARGS = {"text": ROUTER_TITLE}


@pytest.fixture
def world(monkeypatch):
    return make_world(monkeypatch)


async def confirm_ask(world, message, args):
    workflow_entries.register_default_workflows()
    intent = intent_of(message, args)
    ask = await resolve_write_ask(
        get_action_workflows()["create_todo"],
        WriteAskRequest(
            intent=intent,
            message=message,
            intent_service=world.service,
            principal=USER,
            session_id="s1",
            user_id=USER,
        ),
    )
    return intent, ask


async def confirm_yes(world, intent, ask):
    offer = build_consent_check_offer(intent, ask.words)
    return await workflow_entries.run_confirm_pending_action_workflow(
        "s1",
        USER,
        context={
            "pending_action": offer.offer["pending_action"],
            "intent_service": world.service,
        },
    )


# --- one call, before the one decision -------------------------------------------------


@pytest.mark.parametrize(
    "projects, project", [([], None), ([("p1", "Atlas")], "p1")], ids=["no-project", "one-project"]
)
async def test_a_create_turn_calls_the_reader_once_and_then_decides_once(world, projects, project):
    switch_on(world.monkeypatch)
    world.projects = projects
    client = attach_client(world, FakeClient(GOOD))
    args = {**ARGS, "project": "Atlas"} if project else ARGS
    await enter(world, f"{MESSAGE} for Atlas" if project else MESSAGE, args)
    assert rows(world) == [(READER_TITLE, MONDAY, project)]
    assert world.events == ["reader", "decision"]
    assert [i.reader_asked for i in world.inputs] == [True]
    assert len(client.calls) == 1


@pytest.mark.parametrize(
    "projects",
    [[("p1", "Atlas"), ("p2", "atlas")], [("p1", "Zephyr"), ("p2", "Launch")], []],
    ids=["several-match", "none-match", "no-projects"],
)
async def test_r6_a_turn_that_asks_which_project_calls_the_reader_once(world, projects):
    switch_on(world.monkeypatch)
    world.projects = projects
    attach_client(world, FakeClient(GOOD))
    await enter(world, f"{MESSAGE} in the Atlas project", {**ARGS, "project": "Atlas"})
    assert world.stored == []
    bound = world.armed[0]["pending_action"]
    assert (bound["titles"], bound["due"]) == ([READER_TITLE], MONDAY.isoformat())
    assert bound["this_year"] == 2026
    assert world.events == ["reader", "decision"]


@pytest.mark.parametrize(
    "message, args, titles",
    [
        (
            "add to-dos: water the plants, buy milk",
            {"items": ["water the plants", "buy milk"]},
            ["water the plants", "buy milk"],
        ),
        ("add a to-do for tomorrow", {"due": "tomorrow"}, []),
    ],
    ids=["several-titles", "no-title"],
)
async def test_r7_the_reader_is_for_one_title_from_the_router(world, message, args, titles):
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(reply_of("buy milk", None)))
    await enter(world, message, args)
    assert [title for title, _date, _project in rows(world)] == titles
    assert client.calls == []


async def test_several_titles_beside_a_text_still_make_no_call(world):
    """Arch's break 3, which got past the test above: with a list only, the later
    title check also stops the call. Here the router gave a list AND a text."""
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(reply_of("water the plants", None)))
    await enter(
        world,
        "add to-dos: water the plants, buy milk",
        {"items": ["water the plants", "buy milk"], "text": "water the plants"},
    )
    assert [title for title, _date, _project in rows(world)] == ["water the plants", "buy milk"]
    assert (client.calls, client.asked_provider_for) == ([], [])


# --- turns that never call it ----------------------------------------------------------


async def test_a_turn_with_a_bound_record_never_calls_the_reader(world):
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(GOOD))
    intent = intent_of(MESSAGE, ARGS)
    bind_write_values(
        intent, "create_todo", text="buy milk", due=FRIDAY.isoformat(), this_year=2026
    )
    await workflow_entries.run_create_todo_workflow(
        "s1", USER, {"intent": intent, "intent_service": world.service}
    )
    assert rows(world) == [("buy milk", FRIDAY, None)]
    assert client.calls == []
    assert [(d.source, d.due) for d in world.decisions] == [("bound", FRIDAY)]
    assert [i.reader_asked for i in world.inputs] == [False]


@pytest.mark.parametrize(
    "projects, answer, project_id, where",
    [
        ([("p1", "Atlas"), ("p2", "atlas")], "2", "p2", "to atlas"),
        ([("p1", "Zephyr"), ("p2", "Launch")], "Zephyr", "p1", "to Zephyr"),
        ([], None, None, "without a project"),
    ],
    ids=["number", "name", "yes-without-a-project"],
)
async def test_a_project_answer_stores_the_bound_reading_and_never_calls_the_reader(
    world, projects, answer, project_id, where
):
    switch_on(world.monkeypatch)
    world.projects = projects
    attach_client(world, FakeClient(GOOD))
    await enter(world, f"{MESSAGE} in the Atlas project", {**ARGS, "project": "Atlas"})
    record = world.armed[0]

    days_later_and_nothing_reads(world)
    second = attach_client(world, FakeClient(reply_of("buy milk", "tomorrow")))
    if answer is None:
        turn = await attach.run_create_todo_without_project_workflow(
            "s1",
            USER,
            {"pending_action": record["pending_action"], "intent_service": world.service},
        )
    else:
        turn = await attach.handle_todo_project_pick_turn(record, answer, "s1", USER, world.service)
    assert rows(world) == [(READER_TITLE, MONDAY, project_id)]
    assert turn["message"] == f"I've added '{READER_TITLE}' {where}{SAID_LATE[MONDAY]}."
    assert second.calls == []
    assert [d.source for d in world.decisions] == ["bound"]


# --- called but not answered: today's path, and the person sees no error ---------------


async def _never_ends():
    await asyncio.sleep(3600)


DATED_TODAY = f"I've added '{ROUTER_TITLE}' to your to-dos{SAID[FRIDAY]}."


async def _todays_dated_turn(world):
    """Main's turn with the router's own date. The reader's reading would differ in
    both title and date, and with no date from the reader the count would show it."""
    return await enter(
        world,
        f"add a to-do to {READER_TITLE} tomorrow or by monday",
        {"text": ROUTER_TITLE, "due": "tomorrow"},
    )


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError("slow"),
        ConnectionError("no line"),
        RuntimeError("All configured LLM providers failed."),
        ValueError("odd"),
        KeyError("odd"),
    ],
    ids=lambda e: type(e).__name__,
)
@pytest.mark.parametrize("dated", [True, False], ids=["router-dated", "router-undated"])
async def test_a_failed_call_is_not_asked_and_today_goes_on(world, error, dated):
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(error=error))
    out = await (_todays_dated_turn(world) if dated else enter(world, MESSAGE, ARGS))
    date = FRIDAY if dated else None
    assert rows(world) == [(ROUTER_TITLE, date, None)]
    assert out.success is True
    assert out.message == f"I've added '{ROUTER_TITLE}' to your to-dos{SAID[date]}."
    assert len(client.calls) == 1  # no retry
    assert [(i.reader_asked, i.reader_due) for i in world.inputs] == [(False, None)]
    assert [d.reader_refused for d in world.decisions] == [False]


async def test_a_slow_call_is_cut_off_and_today_goes_on(world):
    module = switch_on(world.monkeypatch)
    assert 0 < module.READ_TIMEOUT_SECONDS <= 4  # CXO's A-10: "worst at most the 4 s limit"
    world.monkeypatch.setattr(module, "READ_TIMEOUT_SECONDS", 0.05)
    client = attach_client(world, FakeClient(GOOD, wait=_never_ends))
    out = await asyncio.wait_for(_todays_dated_turn(world), timeout=10)
    assert rows(world) == [(ROUTER_TITLE, FRIDAY, None)]
    assert out.message == DATED_TODAY
    assert len(client.calls) == 1
    assert [i.reader_asked for i in world.inputs] == [False]


async def test_an_account_on_another_provider_is_never_sent_the_message(world):
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(GOOD, provider="openai"))
    out = await _todays_dated_turn(world)
    assert rows(world) == [(ROUTER_TITLE, FRIDAY, None)]
    assert out.message == DATED_TODAY
    assert client.calls == []
    assert [i.reader_asked for i in world.inputs] == [False]


async def test_an_answer_another_provider_gave_is_not_used(world):
    """The account is on Anthropic, and the client fell back to another provider."""
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(GOOD, served="openai"))
    out = await enter(world, MESSAGE, ARGS)
    assert rows(world) == [(ROUTER_TITLE, None, None)]
    assert out.message == f"I've added '{ROUTER_TITLE}' to your to-dos."
    assert len(client.calls) == 1
    assert [(i.reader_asked, i.reader_due) for i in world.inputs] == [(False, None)]


async def test_a_provider_that_cannot_be_read_sends_nothing(world):
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(GOOD))

    def _raise(user_id):
        raise RuntimeError("the provider could not be read")

    client.primary_provider_for = _raise
    out = await _todays_dated_turn(world)
    assert rows(world) == [(ROUTER_TITLE, FRIDAY, None)]
    assert out.message == DATED_TODAY
    assert client.calls == []


@pytest.mark.parametrize(
    "reply",
    ["", "sure, done", "[]", '"call the dentist"', '{"title": 7, "due": null}', "{"],
    ids=["empty", "prose", "list", "string", "title-a-number", "cut-off"],
)
async def test_r9_a_reply_out_of_shape_is_not_an_answer(world, reply):
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(reply))
    out = await _todays_dated_turn(world)
    assert rows(world) == [(ROUTER_TITLE, FRIDAY, None)]
    assert out.message == DATED_TODAY
    assert len(client.calls) == 1
    assert [i.reader_asked for i in world.inputs] == [False]


async def test_a_turn_with_no_router_arguments_never_calls_the_reader(world):
    """Arch's ruling on the breaking tests (01MB9TF259N0AVYB6BJC79GATV): the classifier's
    road has no router arguments, and landing A makes no call there."""
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(reply_of("buy milk", None)))
    intent = intent_of("add todo: buy milk", {})
    del intent.context["inversion_args"]
    await workflow_entries.run_create_todo_workflow(
        "s1", USER, {"intent": intent, "intent_service": world.service}
    )
    assert rows(world) == [("buy milk", None, None)]
    assert (client.calls, client.asked_provider_for) == ([], [])


async def test_an_answer_with_no_provider_reported_is_not_used(world):
    """The same ruling: a client that reports no provider is another provider."""
    switch_on(world.monkeypatch)
    client = attach_client(world, FakeClient(GOOD))

    async def _complete(**kwargs):
        client.calls.append(kwargs)
        return GOOD  # ``served`` is left empty

    client.complete = _complete
    out = await enter(world, MESSAGE, ARGS)
    assert rows(world) == [(ROUTER_TITLE, None, None)]
    assert out.message == f"I've added '{ROUTER_TITLE}' to your to-dos."
    assert len(client.calls) == 1
    assert [(i.reader_asked, i.reader_due) for i in world.inputs] == [(False, None)]


@pytest.mark.parametrize("classifier", ["absent", "no-client"])
async def test_with_no_client_to_find_the_create_goes_on_as_today(world, classifier):
    switch_on(world.monkeypatch)
    if classifier == "no-client":
        attach_client(world, None)
    out = await _todays_dated_turn(world)
    assert rows(world) == [(ROUTER_TITLE, FRIDAY, None)]
    assert out.message == DATED_TODAY
    assert [i.reader_asked for i in world.inputs] == [False]


# --- the confirm road (ruling 4) -------------------------------------------------------


@pytest.mark.parametrize("router, reader", TABLE, ids=TABLE_IDS)
async def test_r5_the_question_shows_the_decision_and_the_yes_stores_it(world, router, reader):
    """The whole table again, over two turns nine days apart. On the second, every
    date reader and the to-do reader fail if they are called."""
    switch_on(world.monkeypatch)
    message, args, reply = made_turn(router, reader)
    asked = attach_client(world, FakeClient(reply))
    title, date, source = expected(router, reader)

    intent, ask = await confirm_ask(world, message, args)
    assert ask.words.question == f'Add "{title}" to your to-dos{SAID[date]}? (yes/no)'
    assert world.stored == []
    assert [(d.source, d.due) for d in world.decisions] == [(source, date)]
    assert len(asked.calls) == 1

    days_later_and_nothing_reads(world)
    second = attach_client(world, FakeClient(reply_of("buy milk", "tomorrow")))
    done = await confirm_yes(world, intent, ask)
    assert rows(world) == [(title, date, None)]
    assert done["message"] == f"I've added '{title}' to your to-dos{SAID_LATE[date]}."
    assert second.calls == []
    assert [(d.source, d.due) for d in world.decisions] == [("bound", date)]


async def test_a_question_whose_reader_failed_is_todays_question(world):
    switch_on(world.monkeypatch)
    attach_client(world, FakeClient(error=TimeoutError("slow")))
    _intent, ask = await confirm_ask(world, MESSAGE, ARGS)
    assert ask.words.question == f'Add "{ROUTER_TITLE}" to your to-dos? (yes/no)'


async def test_r10_the_question_for_a_named_project_stores_what_it_showed(world):
    switch_on(world.monkeypatch)
    world.projects = [("p1", "Atlas")]
    asked = attach_client(world, FakeClient(GOOD))
    intent, ask = await confirm_ask(
        world, f"{MESSAGE} in the Atlas project", {**ARGS, "project": "Atlas"}
    )
    assert len(asked.calls) <= 1

    days_later_and_nothing_reads(world)
    second = attach_client(world, FakeClient(reply_of("buy milk", "tomorrow")))
    await confirm_yes(world, intent, ask)
    [(title, date, project)] = rows(world)
    assert project == "p1"
    assert title in (ROUTER_TITLE, READER_TITLE)
    assert ask.words.question == f'Add "{title}" to Atlas{SAID[date]}? (yes/no)'
    assert second.calls == []
