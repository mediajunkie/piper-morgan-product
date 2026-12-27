"""Issue 2788: a to-do's date word is read whichever key the router names it under.

Served on beta 71f3b29ec1 (Web's read, 2026-12-22): ``add a to-do to call the dentist
tomorrow`` stored ``call the dentist`` with no date and said nothing about the word.
The create path read the router's date words from ``due`` only; the router also uses
``when`` and ``due_date`` (measured the same day for a neighbouring sentence: ``when``
11 of 12, ``due_date`` 1).

Arch's ruling (mail 01MAGCM9HAB6V2QEBD73G9DPK2): the three keys, one shared reader, the
order the no-title step already used; the words still go to the date reader only,
under issue 2524's rule (a date is stored when the whole phrase reads as one, else the
title keeps the words). A date word the router names under NO key is not read from the
message by code: that case is pinned here as it is, and is the router's to fix.

Layer: the real ``IntentService.process_intent`` and handlers, with the classifier's
result fixed (the router's arguments are given, not read from a model). Replaced: the
to-do store. Not covered: what the real router sends for these sentences (a measured
read, its own PLANNED), and the served reply.
"""

import inspect
from uuid import uuid4

import pytest

from services.intent_service import todo_no_title
from services.intent_service.temporal_utils import read_due_date
from services.intent_service.todo_handlers import TodoIntentHandlers
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
    todos,
)
from tests.unit.services.intent_service.test_todo_no_title_2773 import (  # noqa: F401
    _send,
    created,
)

DENTIST = "add a to-do to call the dentist tomorrow"
FERN = "add a to-do to water the fern tomorrow"
# Issue 2797 (Arch, mail 01MAJQV0R0PAXCKT60R67Q0624): ``time`` joins the list, last.
KEYS = ("due", "when", "due_date", "time", "date")


def _sid():
    return f"sess-2788-{uuid4()}"


def test_one_list_of_keys_in_the_ruled_order():
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEYS == KEYS
    # One list (Arch at review): the no-title step holds no copy of it.
    assert not hasattr(todo_no_title, "DATE_WORD_KEYS")
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEY == KEYS[0]


def test_ratchet_the_no_title_step_uses_the_create_paths_reader():
    """One shared reader (Arch): the no-title step does not loop the keys itself."""
    source = inspect.getsource(todo_no_title.date_words_of)
    assert "_due_under_one_key" in source
    assert "for key in" not in source


@pytest.mark.asyncio
@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize(
    "message, title", [(DENTIST, "call the dentist"), (FERN, "water the fern")]
)
async def test_the_date_is_stored_under_each_key(
    monkeypatch, service, todos, created, key, message, title
):
    """The served sentence and its neighbour. Before: under ``when`` or ``due_date`` the
    row had no date and the word was gone."""
    out = await _send(monkeypatch, service, _sid(), message, {"text": title, key: "tomorrow"})

    assert [c["text"] for c in created] == [title]
    assert created[0]["due_date"].date() == read_due_date("tomorrow").date()
    assert out.message.startswith(f"I've added '{title}' to your to-dos, due ")


@pytest.mark.asyncio
@pytest.mark.parametrize("key", ("when", "due_date"))
async def test_reversal_with_only_due_read_the_word_is_lost(
    monkeypatch, service, todos, created, key
):
    """The served fault, by putting the one-key reading back."""
    monkeypatch.setattr(TodoIntentHandlers, "_due_under_one_key", staticmethod(lambda a, m: a))
    out = await _send(
        monkeypatch, service, _sid(), DENTIST, {"text": "call the dentist", key: "tomorrow"}
    )

    assert [c["text"] for c in created] == ["call the dentist"]
    assert "due_date" not in created[0]
    assert out.message == "I've added 'call the dentist' to your to-dos."


@pytest.mark.asyncio
@pytest.mark.parametrize("key", KEYS)
async def test_words_that_do_not_read_as_a_date_stay_in_the_title(
    monkeypatch, service, todos, created, key
):
    """Issue 2524's rule, now under each key: nothing is stored as a date and no word
    the person typed is lost."""
    message = "add a to-do to call the dentist tomorrow at 3pm"
    await _send(
        monkeypatch, service, _sid(), message, {"text": "call the dentist", key: "tomorrow at 3pm"}
    )

    assert [c["text"] for c in created] == ["call the dentist tomorrow at 3pm"]
    assert "due_date" not in created[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("key", KEYS)
async def test_date_words_the_person_did_not_type_are_refused(
    monkeypatch, service, todos, created, key
):
    """The honesty guard is unchanged: a date the router made up stores nothing."""
    await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to call the dentist",
        {"text": "call the dentist", key: "tomorrow"},
    )

    assert [c["text"] for c in created] == ["call the dentist"]
    assert "due_date" not in created[0]


@pytest.mark.asyncio
async def test_the_first_key_whose_words_are_the_persons_own_wins(
    monkeypatch, service, todos, created
):
    """``due`` holds words the person did not type; ``when`` holds theirs."""
    await _send(
        monkeypatch,
        service,
        _sid(),
        DENTIST,
        {"text": "call the dentist", "due": "next friday", "when": "tomorrow"},
    )

    assert [c["text"] for c in created] == ["call the dentist"]
    assert created[0]["due_date"].date() == read_due_date("tomorrow").date()


@pytest.mark.asyncio
async def test_a_date_word_under_no_key_is_not_read_from_the_message(
    monkeypatch, service, todos, created
):
    """Arch's ruling 2: code does not read the person's message for a date (ADR-080).
    Pinned as it is today: the word is lost. If the measured read shows the router
    doing this, the fix is the router's (a corpus row, then the argument description)."""
    out = await _send(monkeypatch, service, _sid(), DENTIST, {"text": "call the dentist"})

    assert [c["text"] for c in created] == ["call the dentist"]
    assert "due_date" not in created[0]
    assert out.message == "I've added 'call the dentist' to your to-dos."
