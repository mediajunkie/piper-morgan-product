"""Issue 2797: a to-do's date word is read when the router names it ``time``.

Served on beta ``e34baeb1ef`` (Web, mails 01MAJMV3DQ8NKHNGRSMHYZ6B6R and
01MAJP8XKMXT4SDDNPN9NBKTWN): ``I'd like to add a to-do to call the dentist tomorrow``
got ``Add "call the dentist" to your to-dos? (yes/no)``, and a yes stored the to-do
with no due date. The date was typed and never shown.

Measured the same day on main's code (18 whole turns, mail 01MAJQNZ6G6NXHZADJX2JX3RWR):
the router sent ``{"task": "call the dentist", "time": "tomorrow"}`` 6 of 6 for that
sentence, and ``{"text": "water the fern", "time": "tomorrow"}`` 2 of 6 for ``maybe add
a to-do to water the fern tomorrow``. The to-do reader took ``due``, ``when`` and
``due_date`` only.

Arch's ruling (mail 01MAJQV0R0PAXCKT60R67Q0624): ``time`` is the last of the to-do
due keys, through the one guarded reading, with his four pins below. Words under it
that do not read as a date go back into the title (issue 2524's rule). ``date`` is not
added (never seen). Only the to-do create reads the list.

Layer: the real question builder, the real yes, and the real ``process_intent`` for
the direct create, with the router's arguments given. Replaced: the to-do store and
the clock. Not covered: what the router sends on a served turn.
"""

import pytest

from services.intent_service.temporal_utils import read_due_date
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.intent_service.write_confirm_words import WRITE_ASK_BOUND_KEY
from tests.unit.services.intent_service.test_dated_consent_2797 import (  # noqa: F401
    SATURDAY_UTC,
    _ask,
    _yes,
    clock,
    stored,
)
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _service,
    boundary,
)
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
    todos,
)
from tests.unit.services.intent_service.test_todo_date_key_2788 import _sid
from tests.unit.services.intent_service.test_todo_no_title_2773 import (  # noqa: F401
    _send,
    created,
)

DENTIST = "I'd like to add a to-do to call the dentist tomorrow"
FERN = "maybe add a to-do to water the fern tomorrow"
# The router's arguments as recorded on 2026-12-23, one row per measured shape.
MEASURED = [
    (DENTIST, {"task": "call the dentist", "time": "tomorrow"}, "call the dentist"),
    (FERN, {"text": "water the fern", "time": "tomorrow"}, "water the fern"),
]


def test_time_comes_after_the_first_three_keys_and_before_date():
    """Until issue 2796 this asserted ``time`` was the last key and that ``date`` was
    not in the list ("never seen: not added"). ``date`` was seen on 2026-12-26 (15 of
    90 samples) and Arch ruled it in, last. ``time`` keeps its place after the first
    three."""
    keys = TodoIntentHandlers.ROUTER_TODO_DUE_KEYS
    assert keys[:4] == ("due", "when", "due_date", "time")
    assert keys[4:] == ("date",)


# --- the consent question (the served road) --------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("message, args, title", MEASURED)
async def test_the_question_shows_and_binds_the_date(clock, stored, message, args, title):
    """Before: ``Add "call the dentist" to your to-dos? (yes/no)`` and nothing bound
    but the title. The clock fixture's tomorrow is Saturday, December 19."""
    intent, ask = await _ask(_service(action="create_todo"), message, dict(args))
    assert (
        ask.words.question == f'Add "{title}" to your to-dos, due Saturday, December 19? (yes/no)'
    )
    assert intent.context[WRITE_ASK_BOUND_KEY] == {
        "op": "create_todo",
        "text": title,
        "due": SATURDAY_UTC.isoformat(),
        "this_year": 2026,
    }
    assert stored == []


@pytest.mark.asyncio
@pytest.mark.parametrize("message, args, title", MEASURED)
async def test_yes_stores_the_date_the_question_showed(clock, stored, message, args, title):
    svc = _service(action="create_todo")
    intent, ask = await _ask(svc, message, dict(args))
    result = await _yes(svc, intent, ask)
    assert stored == [{"text": title, "due_date": SATURDAY_UTC}]
    assert result["message"] == f"I've added '{title}' to your to-dos, due Saturday, December 19."


@pytest.mark.asyncio
async def test_reversal_without_the_time_key_the_date_is_dropped(clock, stored, monkeypatch):
    """The served fault, by taking the key away again."""
    monkeypatch.setattr(TodoIntentHandlers, "ROUTER_TODO_DUE_KEYS", ("due", "when", "due_date"))
    svc = _service(action="create_todo")
    intent, ask = await _ask(svc, DENTIST, {"task": "call the dentist", "time": "tomorrow"})
    assert ask.words.question == 'Add "call the dentist" to your to-dos? (yes/no)'
    await _yes(svc, intent, ask)
    assert stored == [{"text": "call the dentist"}]


@pytest.mark.asyncio
async def test_arch_pin_1_a_date_under_an_earlier_key_wins_over_time(clock, stored):
    """``when: tomorrow`` and ``time: 3pm``: ``when`` wins, the question shows the date
    and never the hour (CXO: a to-do has no time of day)."""
    message = "I'd like to add a to-do to call the dentist tomorrow at 3pm"
    args = {"text": "call the dentist", "when": "tomorrow", "time": "3pm"}
    assert TodoIntentHandlers._due_under_one_key(args, message) == {
        "text": "call the dentist",
        "due": "tomorrow",
    }
    svc = _service(action="create_todo")
    intent, ask = await _ask(svc, message, dict(args))
    assert ask.words.question == (
        'Add "call the dentist" to your to-dos, due Saturday, December 19? (yes/no)'
    )
    assert "3pm" not in ask.words.question
    result = await _yes(svc, intent, ask)
    assert stored == [{"text": "call the dentist", "due_date": SATURDAY_UTC}]
    assert "3pm" not in result["message"]


@pytest.mark.asyncio
async def test_arch_pin_2_time_words_that_are_not_a_date_go_back_into_the_title(clock, stored):
    """``time: 3pm`` does not read as a date, so nothing is dated and the word is kept
    in the title (issue 2524's invariant). Before this change ``time`` was unread and
    the title was ``call mom``: the word was dropped with nothing said. The title is
    the router's two fields joined in message order (``call mom 3pm``); the ``at``
    between them belongs to neither field and is not restored without a colon."""
    message = "I'd like to add a to-do to call mom at 3pm"
    args = {"task": "call mom", "time": "3pm"}
    assert read_due_date("3pm") is None
    svc = _service(action="create_todo")
    intent, ask = await _ask(svc, message, dict(args))
    assert ask.words.question == 'Add "call mom 3pm" to your to-dos? (yes/no)'
    await _yes(svc, intent, ask)
    assert stored == [{"text": "call mom 3pm"}]


@pytest.mark.asyncio
async def test_arch_pin_3_a_date_with_an_hour_is_refused_whole_and_kept_in_the_title(clock, stored):
    """``read_due_date("tomorrow at 3pm")`` is None (the strict reader takes a date and
    nothing else), so the whole phrase returns to the title and no date is shown or
    stored. Neither the question nor the reply claims an hour was kept."""
    message = "I'd like to add a to-do to call mom tomorrow at 3pm"
    args = {"task": "call mom", "time": "tomorrow at 3pm"}
    assert read_due_date("tomorrow at 3pm") is None
    svc = _service(action="create_todo")
    intent, ask = await _ask(svc, message, dict(args))
    assert ask.words.question == 'Add "call mom tomorrow at 3pm" to your to-dos? (yes/no)'
    assert " due " not in ask.words.question
    await _yes(svc, intent, ask)
    assert stored == [{"text": "call mom tomorrow at 3pm"}]


def test_arch_pin_4_the_no_title_line_quotes_a_date_under_time():
    """The list is shared by import: a no-title turn with ``time: tomorrow`` now says
    the date words back."""
    from services.domain.models import Intent
    from services.intent_service import todo_no_title
    from services.shared_types import IntentCategory

    message = "add a to-do for tomorrow"
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        confidence=0.9,
        original_message=message,
        context={"original_message": message, "inversion_args": {"time": "tomorrow"}},
    )
    words = todo_no_title.date_words_of(TodoIntentHandlers, intent, message)
    assert words == "tomorrow"
    assert "say the date (tomorrow) again" in todo_no_title.no_title_line(words)


@pytest.mark.asyncio
async def test_time_words_the_person_did_not_type_are_refused(clock, stored):
    """The honesty guard is unchanged: a ``time`` the router made up dates nothing and
    adds nothing to the title."""
    message = "I'd like to add a to-do to call the dentist"
    args = {"task": "call the dentist", "time": "tomorrow"}
    svc = _service(action="create_todo")
    intent, ask = await _ask(svc, message, dict(args))
    assert ask.words.question == 'Add "call the dentist" to your to-dos? (yes/no)'
    await _yes(svc, intent, ask)
    assert stored == [{"text": "call the dentist"}]


@pytest.mark.asyncio
async def test_the_title_key_reads_as_text_does_on_the_same_sentence(clock, stored):
    """Measured 1 of 6 on the fern sentence: ``{"title": …, "time": "tomorrow"}``.
    Until issue 2843 ``title`` was not a title key, so the title came from the message
    and kept the word, with no date shown or stored (this test then asserted
    ``Add "water the fern tomorrow" to your to-dos? (yes/no)``). Since Arch's ruling
    of 2026-12-26 ``title`` is read, and the turn is the ``text`` row of MEASURED: the
    same question, the date shown and stored."""
    args = {"title": "water the fern", "time": "tomorrow"}
    svc = _service(action="create_todo")
    intent, ask = await _ask(svc, FERN, dict(args))
    assert (
        ask.words.question
        == 'Add "water the fern" to your to-dos, due Saturday, December 19? (yes/no)'
    )
    await _yes(svc, intent, ask)
    assert [row["text"] for row in stored] == ["water the fern"]
    assert stored[0]["due_date"] == SATURDAY_UTC


# --- the direct create (the same reading) ----------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message, args, title",
    [
        (
            "add a to-do to call the dentist tomorrow",
            {"task": "call the dentist", "time": "tomorrow"},
            "call the dentist",
        ),
        (
            "add a to-do to water the fern tomorrow",
            {"text": "water the fern", "time": "tomorrow"},
            "water the fern",
        ),
    ],
)
async def test_the_direct_create_stores_the_date_too(
    monkeypatch, service, todos, created, message, args, title
):
    """The two measured argument shapes on a sentence the gate lets through (a command
    verb at the head; the measured lead-ins are held for the question above). The
    direct create reads the date by the same one reading."""
    out = await _send(monkeypatch, service, _sid(), message, dict(args))
    assert [c["text"] for c in created] == [title]
    assert created[0]["due_date"].date() == read_due_date("tomorrow").date()
    assert out.message.startswith(f"I've added '{title}' to your to-dos, due ")


@pytest.mark.asyncio
async def test_the_direct_create_keeps_a_clock_time_in_the_title(
    monkeypatch, service, todos, created
):
    """Arch's pin 2 on the direct road: no date stored, and the word is not lost."""
    message = "add a to-do to call mom at 3pm"
    await _send(monkeypatch, service, _sid(), message, {"task": "call mom", "time": "3pm"})
    assert [c["text"] for c in created] == ["call mom 3pm"]
    assert "due_date" not in created[0]


@pytest.mark.asyncio
async def test_the_direct_create_stores_today_under_time(monkeypatch, service, todos, created):
    """Arch's ask on issue 2796 (2026-12-26): the pins above cover ``time: tomorrow``
    only, and "add a to-do to oil the hinges today" drew ``time=today`` 2 of 6 on main.
    ``today`` under ``time`` is a date like any other: stored, and the title is clean."""
    message = "add a to-do to oil the hinges today"
    out = await _send(
        monkeypatch, service, _sid(), message, {"task": "oil the hinges", "time": "today"}
    )
    assert [c["text"] for c in created] == ["oil the hinges"]
    assert created[0]["due_date"].date() == read_due_date("today").date()
    assert out.message.startswith("I've added 'oil the hinges' to your to-dos, due ")
