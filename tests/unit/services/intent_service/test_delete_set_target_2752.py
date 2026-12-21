"""Issue 2752: a delete that names shown rows as a set is not read as a title.

Served on beta ``da2de0a713`` (Web, 2026-12-20), after "show my to-dos" with 29 rows:

- "delete to-dos 1 through 12" replied ``I couldn't find a to-do called "dos 1 through
  12", so nothing was changed.``

The path (router read of 2026-12-20, issue 2745 comment 7902349582; code trace, issue
2752 comment 7902579764): the router returns ONE target for the range, ``1-12``, 6 of 6
in both spellings. The delete confirm gate handed a turn to the targets hook only when
the router named more than one target, so this turn stayed in the gate, whose own
readers find no single number and then read the rest of the message as a name.

The change: one router target that is a set by itself (``all``, a range) goes to the
targets hook, as several targets already do (issue 2748). The hook resolves the set
against the lines shown and asks; it never deletes on that turn.

Layer: the real ``IntentService.process_intent`` with the classifier's result fixed per
turn and the to-do service a list in memory (the 2675 file's harness). Not a served
chat, and the router model is not called: its targets are given.
"""

import pytest

from services.domain.models import Intent
from services.intent_service.destructive_confirm import _router_named_several
from services.intent_service.todo_handlers import router_target_names_a_set
from services.shared_types import IntentCategory
from tests.unit.services.intent_service import test_numbered_delete_always_asks_2675 as h
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401 fixtures
    service,
    todos,
)

_TWELVE = [f"item {i}" for i in range(1, 13)]


def _twelve(state):
    state["todos"] = [h._todo(t) for t in _TWELVE]


def _intent(targets):
    return Intent(
        category=IntentCategory.EXECUTION,
        action="delete_todo",
        original_message="delete",
        confidence=0.95,
        context={"inversion_args": {"targets": targets}} if targets is not None else {},
    )


@pytest.mark.parametrize(
    "token,is_set",
    [
        ("1-12", True),
        ("#1-#12", True),
        ("3 - 5", True),
        ("2–4", True),
        ("all", True),
        ("ALL", True),
        ('"1-3"', True),
        ("3", False),
        ("#3", False),
        ("last", False),
        ("name:call mom", False),
        ("name:items 1-3", False),  # a title that holds a range is a name
        ("name:all", False),
        ("all of them", False),  # not the grammar's token; resolved as a name
        ("", False),
    ],
)
def test_which_single_targets_are_a_set(token, is_set):
    assert router_target_names_a_set(token) is is_set


@pytest.mark.parametrize(
    "targets,several",
    [
        (["1-12"], True),
        (["all"], True),
        (["1", "99"], True),  # issue 2748, unchanged
        (["3"], False),
        (["last"], False),
        (["name:urgent task"], False),
        ([], False),
        (None, False),
    ],
)
def test_the_gate_hands_over_for_several_rows_only(targets, several):
    assert _router_named_several(_intent(targets)) is several


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["delete to-dos 1 through 12", "delete todos 1 through 12"])
async def test_a_range_of_shown_lines_reaches_the_delete_list(monkeypatch, service, todos, message):
    """Fails before the fix: the reply was ``I couldn't find a to-do called "dos 1
    through 12"`` (or "1 through 12")."""
    _twelve(todos)
    sid = h._session()
    h._show_the_list(sid, todos)
    out = await h._say(monkeypatch, service, sid, message, router_targets=["1-12"])
    assert "couldn't find a to-do called" not in out.message
    lines = out.message.splitlines()
    assert lines[0] == "I can delete one to-do at a time for now. You asked about these:"
    assert [line.split('"')[1] for line in lines[1:11]] == _TWELVE[:10]
    assert "…and 2 more." in lines
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_short_range_lists_exactly_its_lines(monkeypatch, service, todos):
    _twelve(todos)
    sid = h._session()
    h._show_the_list(sid, todos)
    out = await h._say(
        monkeypatch, service, sid, "delete to-dos 3 through 5", router_targets=["3-5"]
    )
    for title in ("item 3", "item 4", "item 5"):
        assert f'"{title}"' in out.message
    for title in ("item 2", "item 6"):
        assert f'"{title}"' not in out.message
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_all_of_them_with_the_routers_all_reaches_the_delete_list(
    monkeypatch, service, todos
):
    """When the router names ``all``, the turn reaches the capped one-at-a-time list
    (issues 2019 and 2744). Fails before the fix: ``I couldn't find a to-do called
    "them"``. What the router returns for this message with a list shown is a
    measured read, not this test."""
    _twelve(todos)
    sid = h._session()
    h._show_the_list(sid, todos)
    out = await h._say(monkeypatch, service, sid, "delete all of them", router_targets=["all"])
    assert "couldn't find a to-do called" not in out.message
    assert out.message.splitlines()[0].startswith("I can delete one to-do at a time for now.")
    assert "…and 2 more." in out.message
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_range_past_the_shown_list_deletes_nothing(monkeypatch, service, todos):
    """The hook's own reply for a target it cannot find: it says so, shows the list and
    asks which. Before the fix the gate looked up "dos 40 through 50" as a title."""
    _twelve(todos)
    sid = h._session()
    h._show_the_list(sid, todos)
    out = await h._say(
        monkeypatch, service, sid, "delete to-dos 40 through 50", router_targets=["40-50"]
    )
    assert todos["deleted"] == []
    # CXO's head for a range (mail 01MACMXG0W9GBMNJP110EYDH1M): no number is named.
    assert out.message.startswith("I can't find that number in your to-dos. Here they are:")
    assert "40-50" not in out.message
    assert "couldn't find a to-do called" not in out.message
    armed = service.workflow_offer_service.peek_pending_offer(sid, user_id=h._USER)
    assert armed["pending_action"]["kind"] == "delete_todo_pick_question"


@pytest.mark.asyncio
async def test_one_number_still_gets_the_one_row_confirm(monkeypatch, service, todos):
    _twelve(todos)
    sid = h._session()
    h._show_the_list(sid, todos)
    out = await h._say(monkeypatch, service, sid, "delete to-do 3", router_targets=["3"])
    assert out.message == 'Delete the to-do "item 3"? (yes/no)'
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_one_name_still_gets_the_one_row_confirm(monkeypatch, service, todos):
    _twelve(todos)
    sid = h._session()
    out = await h._say(
        monkeypatch, service, sid, "delete the item 7 to-do", router_targets=["name:item 7"]
    )
    assert out.message == 'Delete the to-do "item 7"? (yes/no)'
    assert todos["deleted"] == []
