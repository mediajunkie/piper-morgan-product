"""Issue 2843: the create path reads the router's ``title`` argument as the title.

Measured 2026-12-26 (issue comment 8097051082): for "add a to-do to polish the
barometer due Dec 28" the router named the title ``title`` 6 of 6, and 21 of 24 titled
samples over four phrasings. The create path read ``text`` and ``task`` only, so the
turn counted as "the router gave no title" and said "tell me what it should say in one
message, and say the date (Dec 28) again". Served on beta dbaf230b2e (Web).

Arch's ruling (mail 01MASGY4NP7SF39Y59HMSE2C9C): ``title`` joins
``ROUTER_TODO_TEXT_KEYS``, read last, on issue 2411's precedent for ``task``. Same
word-set honesty guard; a value that fails it does not fall through to the next key.
An argument-key alias: nothing here reads the person's words for meaning.

The clock is fixed at Friday 2026-12-25, as in the written-dates pins.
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
SAY_IT_AGAIN = "I haven't added anything yet."


@pytest.fixture(autouse=True)
def _clock(monkeypatch):
    monkeypatch.setattr(tu, "_anchor_now", lambda user_timezone=None: FRIDAY)


def test_the_key_list_and_its_order():
    # Issue 2938 extended the list: ``description`` is read after ``title``.
    assert TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS == ("text", "task", "title", "description")


def test_the_consumed_set_holds_title():
    """The title guard goes by what the create consumes; ``title`` is in that set
    through the tuple."""
    assert "title" in TodoIntentHandlers.create_consumed_router_keys()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "said,title,date_key,date_words",
    [
        # the four titled phrasings of the measurement, with the keys the router gave
        (
            "add a to-do to polish the barometer due Dec 28",
            "polish the barometer",
            "due_date",
            "Dec 28",
        ),
        (
            "add a to-do to wax the oar locks due Dec 28th",
            "wax the oar locks",
            "due_date",
            "Dec 28th",
        ),
        ("add a to-do: quill the ferret due Dec 28", "quill the ferret", "due_date", "Dec 28"),
        (
            "add a to-do to polish the barometer due December 28",
            "polish the barometer",
            "due_date",
            "December 28",
        ),
    ],
)
async def test_a_title_under_the_title_key_is_stored_with_its_date_in_one_turn(
    monkeypatch, service, todos, created, said, title, date_key, date_words
):
    out = await _send(monkeypatch, service, _sid(), said, {"title": title, date_key: date_words})
    assert not out.message.startswith(SAY_IT_AGAIN)
    assert [c["text"] for c in created] == [title]  # clean: the date is not in the title
    assert created[0]["due_date"].date() == date(2026, 12, 28)


@pytest.mark.asyncio
async def test_a_title_with_no_date_is_stored(monkeypatch, service, todos, created):
    out = await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to polish the barometer",
        {"title": "polish the barometer"},
    )
    assert not out.message.startswith(SAY_IT_AGAIN)
    assert [c["text"] for c in created] == ["polish the barometer"]
    assert created[0].get("due_date") is None


def _intent(args):
    from types import SimpleNamespace

    return SimpleNamespace(context={"inversion_args": args}, action="create_todo")


def test_a_turn_with_title_is_not_a_no_title_turn():
    assert not todo_no_title.router_gave_no_title(
        TodoIntentHandlers, _intent({"title": "polish the barometer", "due_date": "Dec 28"})
    )


@pytest.mark.parametrize(
    "args", [{"due_date": "12/28"}, {"when": "friday"}, {"due_date": "friday"}]
)
def test_a_date_alone_is_still_a_no_title_turn(args):
    assert todo_no_title.router_gave_no_title(TodoIntentHandlers, _intent(args))


def test_text_wins_over_title():
    message = "add a to-do to polish the barometer and wax the oar locks"
    args = {"text": "polish the barometer", "title": "wax the oar locks"}
    assert TodoIntentHandlers._router_todo_text(_intent(args), message) == "polish the barometer"


def test_task_wins_over_title():
    message = "add a task to polish the barometer and wax the oar locks"
    args = {"task": "polish the barometer", "title": "wax the oar locks"}
    assert TodoIntentHandlers._router_todo_text(_intent(args), message) == "polish the barometer"


def test_a_title_the_person_never_typed_is_refused_by_the_guard():
    """The word-set honesty guard, as for ``text``: words that are not in the message
    are never stored."""
    message = "add a to-do to polish the barometer"
    assert TodoIntentHandlers._router_todo_text(_intent({"title": "buy a yacht"}), message) == ""


def test_a_text_that_fails_the_guard_does_not_fall_through_to_title():
    message = "add a to-do to polish the barometer"
    args = {"text": "buy a yacht", "title": "polish the barometer"}
    assert TodoIntentHandlers._router_todo_text(_intent(args), message) == ""


# --- the keys the router gave for a date with no title (measured 2026-12-26) --------
# Arch's free trace (mail 01MASGY4NP7SF39Y59HMSE2C9C): the whole turn in process with
# the measured arguments. The written-dates pins hold the same replies for the key
# ``due``; these hold them for ``due_date`` and ``when``, which is what the router gave.


@pytest.mark.asyncio
async def test_a_slash_date_alone_under_due_date_says_cxos_line_and_writes_nothing(
    monkeypatch, service, todos, created
):
    out = await _send(
        monkeypatch, service, _sid(), "create a to-do for 12/28", {"due_date": "12/28"}
    )
    assert out.message == todo_no_title.no_title_line("12/28")
    assert 'I couldn\'t read "12/28" as a date.' in out.message
    assert created == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "args", [{"when": "friday"}, {"due_date": "friday"}, {"due_date": "Friday"}]
)
async def test_a_weekday_alone_says_cxos_weekday_line_and_writes_nothing(
    monkeypatch, service, todos, created, args
):
    out = await _send(monkeypatch, service, _sid(), "create a to-do for friday", args)
    assert out.message.startswith(SAY_IT_AGAIN)
    assert 'say the date as "on ' in out.message
    assert created == []
