"""Issue 2862: the complete entry's own ask reads the router's targets first.

Concept: a turn the consent check wants asked first ("I finished dust the blinds",
"check off dust the blinds") reached ``complete_todo_write_ask``, which looked for the
row in the message's words only. Its extractor starts from "complete", "finish" and
"mark", so it found nothing and showed the whole list under "I haven't shown you a
numbered list yet", though the router had named the exact title 6 of 6. Arch's ruling
(mail 01MATQQXT7E6XN6JRB001034WW), part 1:

- one row the router named exactly, in the person's own words, gets the existing
  confirm, bound by id; nothing is written without the yes;
- anything less (a partial name, a title the person did not type, several rows, a
  position) takes the path as it was;
- "I haven't shown you a numbered list yet" opens the reply only when the person
  gave a number or a position;
- a number binds only a line on a list the person was shown (issue 2854's rule on
  this road): with no list shown it never asks about a stored row.
"""

from types import SimpleNamespace

import pytest

from services.intent_service import floor_write_ask
from services.intent_service.reminder_copy import NO_LIST_OPENING
from tests.unit.services.intent_service import test_floor_category_write_2219 as marked
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _no_mark_left_behind,
    boundary,
)
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _classified,
    _session,
    _todo,
    service,
    todos,
)

TITLE = "dust the blinds"
CONFIRM = f'Mark "{TITLE}" as done? (yes/no)'
NOT_SURE = "I'm not sure which to-do you mean to complete. Here they are:"
NUMBERED = NO_LIST_OPENING.format(plural="to-dos")
ASKED_FIRST = [
    "I finished dust the blinds",
    "dust the blinds is done",
    "check off dust the blinds",
    "tick off dust the blinds",
]


def _three(todos):
    todos["todos"] = [_todo("call mom"), _todo(TITLE), _todo("book the venue")]


async def _turn(monkeypatch, service, message, targets, session):
    _classified(monkeypatch, service, message, router_targets=targets, action="complete_todo")
    return await service.process_intent(message=message, session_id=session, user_id=_USER)


# ── the served phrasings: the router's exact title gets the confirm ──


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ASKED_FIRST)
async def test_the_routers_exact_title_gets_the_confirm_and_writes_nothing(
    monkeypatch, service, todos, message
):
    _three(todos)
    out = await _turn(monkeypatch, service, message, [f"name:{TITLE}"], _session())
    assert out.message.endswith(CONFIRM)
    assert "numbered list" not in out.message
    assert "call mom" not in out.message
    assert todos["completed"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ASKED_FIRST)
async def test_the_yes_completes_exactly_that_row(monkeypatch, service, todos, message):
    _three(todos)
    session = _session()
    await _turn(monkeypatch, service, message, [f"name:{TITLE}"], session)
    await service.process_intent(message="yes", session_id=session, user_id=_USER)
    assert todos["completed"] == [TITLE]


@pytest.mark.asyncio
async def test_a_no_writes_nothing(monkeypatch, service, todos):
    _three(todos)
    session = _session()
    await _turn(monkeypatch, service, ASKED_FIRST[0], [f"name:{TITLE}"], session)
    await service.process_intent(message="no", session_id=session, user_id=_USER)
    assert todos["completed"] == []


# ── anything less than one exact row: the path as it was, with a true opening ──


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,targets",
    [
        ("I finished dust the blinds", None),  # no router arguments at all
        ("I finished dust the blinds", []),  # arguments, no targets
        ("I finished the blinds", ["name:blinds"]),  # a partial name
        ("I finished the blinds job", [f"name:{TITLE}"]),  # a title the person did not type
        ("I finished dust the blinds", [f"name:{TITLE}", "name:call mom"]),  # two rows
        ("I finished dust the blinds", ["2"]),  # a position: no list was shown
        ("I finished dust the blinds", [f"name:{TITLE}", "9"]),  # one target unresolved
        ("I finished dust the blinds", ["name:water the ferns"]),  # matches nothing
    ],
)
async def test_less_than_one_exact_row_shows_the_rows_and_asks_which(
    monkeypatch, service, todos, message, targets
):
    _three(todos)
    out = await _turn(monkeypatch, service, message, targets, _session())
    assert 'Mark "' not in out.message
    assert out.message.startswith(NOT_SURE)
    assert "numbered list" not in out.message
    assert f'2. "{TITLE}"' in out.message
    assert "Which one should I complete?" in out.message
    assert todos["completed"] == []


@pytest.mark.asyncio
async def test_two_rows_with_the_same_exact_title_are_not_one_row(monkeypatch, service, todos):
    todos["todos"] = [_todo(TITLE), _todo(TITLE)]
    out = await _turn(monkeypatch, service, ASKED_FIRST[0], [f"name:{TITLE}"], _session())
    assert not out.message.endswith(CONFIRM)
    assert todos["completed"] == []


# ── a number binds only a line the person was shown (issue 2854's rule) ──


@pytest.mark.asyncio
async def test_a_number_with_no_list_shown_never_asks_about_a_stored_row(boundary):
    out = await marked._service().process_intent(
        message="complete 2", session_id=marked._SID + "-2862-nolist", user_id=marked._USER
    )
    assert 'Mark "' not in out.message
    assert out.message.startswith(NUMBERED)
    assert marked._wrote(boundary) == []


@pytest.mark.asyncio
async def test_a_position_with_no_list_shown_keeps_the_numbered_opening(boundary):
    out = await marked._service().process_intent(
        message="complete the second one",
        session_id=marked._SID + "-2862-pos",
        user_id=marked._USER,
    )
    assert out.message.startswith(NUMBERED)
    assert marked._wrote(boundary) == []


@pytest.mark.asyncio
async def test_cxos_pin_the_thing_gets_the_new_opening_and_a_number_the_old(
    monkeypatch, service, todos, boundary
):
    """CXO (mail 01MATRCYTMMEEPST50DGGY6XY6): "I finished the thing" gets the new
    opening, and the old opener appears only with a number."""
    _three(todos)
    out = await _turn(monkeypatch, service, "I finished the thing", None, _session())
    assert out.message.startswith(NOT_SURE)
    assert "numbered list" not in out.message
    numbered = await marked._service().process_intent(
        message="complete 2", session_id=marked._SID + "-2862-cxo", user_id=marked._USER
    )
    assert numbered.message.startswith(NUMBERED)
    assert NOT_SURE not in numbered.message


def test_the_reminder_opening_follows_the_kind():
    line = floor_write_ask.NO_ROW_NAMED_OPENING.format(noun="reminder")
    assert line == "I'm not sure which reminder you mean to complete. Here they are:"


# ── the function itself ──


def _intent(args):
    return SimpleNamespace(context={} if args is None else {"inversion_args": args})


def test_exact_router_row_is_the_resolvers_firm_binding_only():
    rows = [_todo("call mom"), _todo(TITLE)]
    said = "I finished dust the blinds"
    pick = floor_write_ask._exact_router_row
    assert pick(_intent({"targets": [f"name:{TITLE}"]}), rows, said) is rows[1]
    assert pick(_intent({"targets": ["name:DUST the blinds "]}), rows, said) is rows[1]
    assert pick(_intent(None), rows, said) is None
    assert pick(_intent({"targets": "name:dust the blinds"}), rows, said) is None
    assert pick(_intent({"targets": [7]}), rows, said) is None
    assert pick(_intent({"targets": ["all"]}), rows, said) is None
    assert pick(_intent({"targets": ["last"]}), rows, said) is None
    assert pick(_intent({"targets": ["1"]}), rows, said) is None
    assert pick(_intent({"targets": ["name:blinds"]}), rows, said) is None
    assert pick(_intent({"targets": [f"name:{TITLE}"]}), rows, "I finished the blinds") is None


def test_the_not_sure_opening_is_the_proposed_line():
    assert floor_write_ask.NO_ROW_NAMED_OPENING.format(noun="to-do") == NOT_SURE
