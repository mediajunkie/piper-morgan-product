"""Issue 2938: the create path reads the router's ``description`` argument as the title.

Measured 2026-12-31: for "I need a to-do to read the contract due friday" the router
returned the task under ``description`` and no other title argument, 6 of 6 (and only
for that sentence, in 240 recorded creates). The create path read ``text``, ``task``
and ``title``, so the turn counted as "the router gave no title", nothing was written,
and the person was asked for the to-do again.

Arch's ruling (mail 01MB7ACWK2JM31ERNSGCEQ904A): ``description`` joins
``ROUTER_TODO_TEXT_KEYS``, read LAST, on the precedent of ``task`` (issue 2411) and
``title`` (issue 2843). The same word-set guard; the first non-empty key wins and a
value that fails the guard does not fall through. An argument-name alias: nothing here
reads the person's words for meaning.

LAYER: the title reader and the no-title test as functions; whole create turns through
the handler with the store replaced (the 2773 fixtures); the project consult's
acceptance. No model call, no database.
The clock is fixed at Thursday 2026-12-31, the day of the recording.
"""

from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from services.intent_service import temporal_utils as tu
from services.intent_service import todo_no_title
from services.intent_service.todo_handlers import TodoIntentHandlers
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
    todos,
)
from tests.unit.services.intent_service.test_project_consult_2425 import (
    _CLARIFY,
    _consult,
    _Router,
    _todo,
)
from tests.unit.services.intent_service.test_todo_due_date_2524 import _intent as _title_intent
from tests.unit.services.intent_service.test_todo_no_title_2773 import (  # noqa: F401
    _send,
    _sid,
    created,
)

THURSDAY = datetime(2026, 12, 31, 10, 0, tzinfo=timezone.utc)
SAID = "I need a to-do to read the contract due friday"


@pytest.fixture(autouse=True)
def _clock(monkeypatch):
    monkeypatch.setattr(tu, "_anchor_now", lambda user_timezone=None: THURSDAY)


def _title(message, args, **kwargs):
    return TodoIntentHandlers._router_todo_text(_title_intent(message, args), message, **kwargs)


# --- the list ------------------------------------------------------------------------------


def test_the_key_list_and_its_order():
    assert TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS == ("text", "task", "title", "description")


def test_the_consumed_set_holds_description():
    assert "description" in TodoIntentHandlers.create_consumed_router_keys()


# --- the title reader ------------------------------------------------------------------------


def test_a_description_alone_is_the_title():
    assert _title("I need a to-do to read the contract", {"description": "read the contract"}) == (
        "read the contract"
    )


@pytest.mark.parametrize("earlier", ["text", "task", "title"])
def test_an_earlier_key_wins_and_the_description_is_left_alone(earlier):
    """Arch's condition: last in order, no fall-through. A turn that carries a title and
    also a description (a note about it, say) keeps the title's."""
    message = "add a to-do to read the contract, it is the long one"
    args = {earlier: "read the contract", "description": "it is the long one"}
    assert _title(message, args) == "read the contract"


def test_an_earlier_key_that_fails_the_guard_does_not_fall_through_to_the_description():
    """The rule issue 2843 pinned for ``title``, unchanged: the first non-empty key is
    the one read, and when its words are not the person's the answer is no router title
    (the create then takes the title from the message, as it always has)."""
    message = "add a to-do to read the contract"
    args = {"text": "review the agreement", "description": "read the contract"}
    assert _title(message, args) == ""


def test_a_description_with_a_word_the_person_did_not_say_is_not_a_title():
    assert _title("I need a to-do to read the contract", {"description": "read the lease"}) == ""


@pytest.mark.parametrize("empty", ["", "   ", None, 7, ["read the contract"]])
def test_an_unusable_description_is_no_title(empty):
    assert _title("I need a to-do to read the contract", {"description": empty}) == ""


def test_the_colon_restore_works_under_the_new_name():
    """Arch's condition: with ``description`` a title key, a turn whose only title is
    under it enters the typed-after-colon walk as ``text`` does (issue 2512): a leading
    word the router dropped from a title typed after a colon is kept."""
    message = "new to-do: zz read the contract"
    assert _title(message, {"description": "read the contract"}) == "zz read the contract"
    assert _title(message, {"text": "read the contract"}) == "zz read the contract"


def test_a_turn_with_a_description_is_not_a_no_title_turn():
    handlers = TodoIntentHandlers.__new__(TodoIntentHandlers)
    assert todo_no_title.args_hold_no_title(handlers, {"description": "read the contract"}) is False
    assert todo_no_title.args_hold_no_title(handlers, {"description": "  "}) is True
    intent = SimpleNamespace(
        context={"inversion_args": {"description": "read the contract", "due": "friday"}},
        action="create_todo",
    )
    assert todo_no_title.router_gave_no_title(handlers, intent) is False


# --- whole create turns ------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("due_key", ["due", "due_date"])
async def test_the_recorded_sentence_gets_the_dated_question_not_a_request_to_say_it_again(
    monkeypatch, service, todos, created, due_key
):
    """The arguments recorded 2026-12-31: ``description`` with ``due=friday`` on three
    samples and ``due_date=friday`` on three. "I need a to-do to ..." is confirmed with
    a question before it is stored (issue 2797). Until this change the turn had no
    title, so the person was asked to say the to-do again. Now it is the same question
    the turn gets when the router names the title ``text``, with the Friday that issue
    2937's change reads from the bare weekday."""
    out = await _send(
        monkeypatch, service, _sid(), SAID, {"description": "read the contract", due_key: "friday"}
    )
    as_text = await _send(
        monkeypatch, service, _sid(), SAID, {"text": "read the contract", due_key: "friday"}
    )
    assert not out.message.startswith("I haven't added anything yet.")
    assert out.message.endswith(
        'Add "read the contract" to your to-dos, due Friday, January 1, 2027? (yes/no)'
    )
    assert out.message == as_text.message
    assert created == []  # asking writes nothing


@pytest.mark.asyncio
@pytest.mark.parametrize("due_key", ["due", "due_date"])
async def test_a_plain_ask_with_a_description_is_stored_with_its_title_and_its_friday(
    monkeypatch, service, todos, created, due_key
):
    out = await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to read the contract due friday",
        {"description": "read the contract", due_key: "friday"},
    )
    assert (
        out.message == "I've added 'read the contract' to your to-dos, due Friday, January 1, 2027."
    )
    assert [c["text"] for c in created] == ["read the contract"]
    assert created[0]["due_date"].date() == date(2027, 1, 1)


@pytest.mark.asyncio
async def test_a_description_with_no_date_is_stored(monkeypatch, service, todos, created):
    await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to read the contract",
        {"description": "read the contract"},
    )
    assert [c["text"] for c in created] == ["read the contract"]
    assert created[0].get("due_date") is None


@pytest.mark.asyncio
async def test_a_title_and_a_description_store_the_title(monkeypatch, service, todos, created):
    await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to read the contract, it is the long one",
        {"text": "read the contract", "description": "it is the long one"},
    )
    assert [c["text"] for c in created] == ["read the contract"]


# --- the project consult (issue 2425) ------------------------------------------------------------


def test_the_consult_accepts_a_title_under_description():
    """Arch's condition: the consult copies its second answer only when the handler's
    own reader returns a non-empty title. It calls that reader, so the new name reaches
    it the same way ``task`` does."""
    out = _consult(
        _CLARIFY, _Router([_todo({"project": "Launch", "description": "book the venue"})])
    )
    assert out.args["project"] == "Launch" and out.args["description"] == "book the venue"
