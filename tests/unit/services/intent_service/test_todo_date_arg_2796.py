"""Issue 2796: the to-do create reads a date the router names ``date``.

Concept: the router decides which words are the date; the create only needs to know
every name the router gives that argument. Measured 2026-12-26 (table 1 of the
router-argument-rule run, mail 01MATH4EHFNAE2TJ65TQTGDJ4C): with the rule widened to
dates the router answered ``date`` in 15 of 90 samples, 6 of 6 on "add a to-do to oil
the hinges today". Unread, the to-do was stored with a clean title and no date, and
nothing said so. Arch ruled ``date`` into the list, last (mail
01MATHKN06HRYKBW7Y1TEKFZJY).

Layer: whole turns through ``process_intent`` with the router's recorded arguments
stood in. No model, not served.
"""

import pytest

from services.intent_service import todo_no_title
from services.intent_service.temporal_utils import read_due_date
from services.intent_service.todo_handlers import TodoIntentHandlers
from tests.unit.services.intent_service.test_below_floor_create_2851 import (  # noqa: F401
    BELOW,
    _no_record_left_behind,
    _router_says,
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

# The router's arguments as recorded on 2026-12-26 (candidate arm), one per shape.
RECORDED = [
    ("add a to-do to review prs today", {"text": "review prs", "date": "today"}, "review prs"),
    (
        "add a to-do to oil the hinges today",
        {"text": "oil the hinges", "date": "today"},
        "oil the hinges",
    ),
    ("add a to-do to review prs today", {"title": "review prs", "date": "today"}, "review prs"),
]


def test_date_is_the_last_key():
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEYS[-1] == "date"
    assert TodoIntentHandlers.ROUTER_TODO_DUE_KEYS.count("date") == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("message, args, title", RECORDED)
async def test_a_date_under_date_is_stored_and_the_title_is_clean(
    monkeypatch, service, todos, created, message, args, title
):
    out = await _send(monkeypatch, service, _sid(), message, dict(args))
    assert [c["text"] for c in created] == [title]
    assert created[0]["due_date"].date() == read_due_date("today").date()
    assert out.message.startswith(f"I've added '{title}' to your to-dos, due ")


@pytest.mark.asyncio
async def test_reversal_without_the_key_the_date_is_dropped_silently(
    monkeypatch, service, todos, created
):
    """The fault this closes, by taking the key away again: a clean title, no date,
    and a reply that says nothing about the day the person gave."""
    monkeypatch.setattr(
        TodoIntentHandlers, "ROUTER_TODO_DUE_KEYS", ("due", "when", "due_date", "time")
    )
    message, args, title = RECORDED[1]
    out = await _send(monkeypatch, service, _sid(), message, dict(args))
    assert [c["text"] for c in created] == [title]
    assert created[0].get("due_date") is None
    assert " due " not in out.message


@pytest.mark.asyncio
async def test_a_date_under_an_earlier_key_wins_over_date(monkeypatch, service, todos, created):
    message = "add a to-do to call the dentist tomorrow"
    args = {"text": "call the dentist", "due_date": "tomorrow", "date": "today"}
    assert TodoIntentHandlers._due_under_one_key(args, message) == {
        "text": "call the dentist",
        "due": "tomorrow",
    }
    await _send(monkeypatch, service, _sid(), message, dict(args))
    assert created[0]["due_date"].date() == read_due_date("tomorrow").date()


@pytest.mark.asyncio
async def test_words_under_date_that_are_not_a_date_go_back_into_the_title(
    monkeypatch, service, todos, created
):
    """Issue 2524's rule, as for every due key: nothing the person wrote is dropped."""
    message = "add a to-do to call mom at 3pm"
    assert read_due_date("3pm") is None
    out = await _send(monkeypatch, service, _sid(), message, {"text": "call mom", "date": "3pm"})
    assert [c["text"] for c in created] == ["call mom 3pm"]
    assert created[0].get("due_date") is None
    assert " due " not in out.message


@pytest.mark.asyncio
async def test_a_date_the_person_did_not_type_is_refused(monkeypatch, service, todos, created):
    """The honesty guard is unchanged: a ``date`` the router made up dates nothing."""
    message = "add a to-do to call the dentist"
    await _send(
        monkeypatch, service, _sid(), message, {"text": "call the dentist", "date": "tomorrow"}
    )
    assert [c["text"] for c in created] == ["call the dentist"]
    assert created[0].get("due_date") is None


@pytest.mark.asyncio
async def test_row_8_under_the_floor_still_asks_first(monkeypatch, service, todos, created):
    """HOST and PPM: "create a to-do for 12/28" came back as ``date=12/28`` with no
    title at 0.75. Below the floor the turn takes the classifier's road with no router
    arguments, so the key list is not consulted and 2851's question stands."""
    _router_says(monkeypatch, BELOW)
    out = await _send(monkeypatch, service, _sid(), "create a to-do for 12/28", None)
    assert out.message == 'Add "for 12/28" to your to-dos? (yes/no)'
    assert created == []


@pytest.mark.asyncio
async def test_the_no_title_line_quotes_a_date_under_date(monkeypatch, service, todos, created):
    """Above the floor with a date and no title: the no-title statement, and it now
    says the date back (before this change it left the date out)."""
    out = await _send(
        monkeypatch, service, _sid(), "add a to-do for tomorrow", {"date": "tomorrow"}
    )
    assert out.message == todo_no_title.no_title_line("tomorrow")
    assert "say the date (tomorrow) again" in out.message
    assert created == []
