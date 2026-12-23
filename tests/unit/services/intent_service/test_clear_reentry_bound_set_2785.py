"""Issue 2785: a clear ask's re-entry acts on exactly the set it showed, never wider.

Measured on main, 2026-12-22 (the 2750 flip screen, both arms, 6 of 6): with four
``call mom`` and two ``call mom tomorrow``, ``clear the call mom todos`` said it would
clear the four and leave the two. ``mark them done`` then gave a pick over BOTH lines.
Traced: the re-entry's name token went to complete's named-target reply (issue 2315's
word-set reading, written for a name the person said), and every word of ``call mom``
is in ``call mom tomorrow`` too.

Arch (issue 2785; decisions.log 2026-12-22): the re-entry resolves to exactly the bound
to-dos; if what it resolves differs from the bound ids it fails closed, never widens;
the operation's own confirm still renders before any write.

Layer: the real ``IntentService.process_intent``, clear flow, rail and complete and
delete handlers. Replaced: the to-do service (a list in memory), the classifier's
result, the router (a fixed reading per test) and the preference store. No model is
called. Not a served chat.
"""

from unittest.mock import AsyncMock

import pytest

from services.intent_service import clear_todos as ct
from services.intent_service import reminder_clear as rc
from services.intent_service import todo_handlers as th
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _say,
    _session,
    _todo,
    service,
    todos,
)

LIVE = "complete_todo,delete_todo"
ASK = "clear the call mom todos"
VERB_LEAD = (
    'You want to clear 4 to-dos: "call mom" (4 items). Leaving "call mom tomorrow" (2 items) as is.'
)
CONFIRM = (
    'Complete 4 to-dos: "call mom" (4 items)? Leaving "call mom tomorrow" (2 items) as is. (yes/no)'
)
CHANGED = (
    "Those to-dos have changed since I asked. Nothing has been changed. "
    "Say it again and I'll look at them afresh."
)


@pytest.fixture(autouse=True)
def _setup(monkeypatch, todos):
    monkeypatch.setenv("PIPER_INVERSION_LIVE_CATEGORIES", LIVE)
    todos["todos"][:] = [_todo("call mom") for _ in range(4)] + [
        _todo("call mom tomorrow") for _ in range(2)
    ]
    monkeypatch.setattr(
        "services.intent_service.verified_inference.store_verified_inference",
        AsyncMock(return_value=True),
    )


def _no_stored_verb(monkeypatch):
    monkeypatch.setattr(
        "services.intent_service.verified_inference.get_verified_inference",
        AsyncMock(return_value=None),
    )


def _router_says(monkeypatch, outcome, operation=None, confidence=None):
    """The armed-turn consult's router, fixed. ``clarify`` is what the real router said
    for ``mark them done`` in the measured run (0.3, 6 of 6)."""
    from services.intent_service import inversion_router as ir
    from services.intent_service.inversion_router import RoutingDecision

    async def _route(message, session_state=None, **kwargs):
        return RoutingDecision(
            outcome=outcome,
            operation=operation if outcome == "operation" else None,
            confidence=confidence,
            args={},
        )

    monkeypatch.setattr(ir, "route", _route)


def _armed(service, sid):
    return service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)


async def _ask_the_verb_question(monkeypatch, service, sid):
    _no_stored_verb(monkeypatch)
    out = await _say(
        monkeypatch, service, sid, ASK, router_targets=["name:call mom"], action="clear_todos"
    )
    assert out.message.startswith(VERB_LEAD), out.message
    assert (_armed(service, sid)["pending_action"] or {}).get(ct.CLEAR_TODOS_RESOLVER_MARKER)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reading",
    [("clarify", None, 0.3), ("operation", "complete_todo", 0.95)],
    ids=["the regex fallback binds", "the router names complete"],
)
async def test_mark_them_done_confirms_exactly_the_four(monkeypatch, service, todos, reading):
    """Fails before the fix: the reply was ``Which to-do should I complete?`` over both
    lines, the one the person was told would be left among them."""
    sid = _session()
    await _ask_the_verb_question(monkeypatch, service, sid)
    _router_says(monkeypatch, *reading)

    out = await service.process_intent(message="mark them done", session_id=sid, user_id=_USER)

    assert out.message == CONFIRM
    assert "Which to-do should I complete?" not in out.message
    assert "have changed since I asked" not in out.message  # the set is the bound one
    assert todos["completed"] == [] and todos["deleted"] == []  # the confirm renders first


@pytest.mark.asyncio
async def test_yes_completes_the_four_and_leaves_the_two(monkeypatch, service, todos):
    sid = _session()
    await _ask_the_verb_question(monkeypatch, service, sid)
    _router_says(monkeypatch, "clarify", None, 0.3)
    await service.process_intent(message="mark them done", session_id=sid, user_id=_USER)

    await service.process_intent(message="yes", session_id=sid, user_id=_USER)

    assert todos["completed"] == ["call mom"] * 4
    assert [t.text for t in todos["todos"] if not t.completed] == ["call mom tomorrow"] * 2
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_without_the_bound_ids_the_reentry_widens(monkeypatch, service, todos):
    """Reversal: with the ids taken off the re-entry, main's two-line pick is back."""
    monkeypatch.setattr(th, "_clear_bound_ids", lambda ctx: None)
    sid = _session()
    await _ask_the_verb_question(monkeypatch, service, sid)
    _router_says(monkeypatch, "clarify", None, 0.3)

    out = await service.process_intent(message="mark them done", session_id=sid, user_id=_USER)

    assert out.message.startswith("Which to-do should I complete?")
    assert "call mom tomorrow" in out.message
    assert todos["completed"] == []


@pytest.mark.asyncio
async def test_a_bound_to_do_gone_by_the_answer_fails_closed(monkeypatch, service, todos):
    """One of the four is completed between the question and the answer. Nothing is
    armed and nothing is written; the three that remain are not completed on a set
    the person was not shown."""
    sid = _session()
    await _ask_the_verb_question(monkeypatch, service, sid)
    todos["todos"][0].completed = True
    _router_says(monkeypatch, "clarify", None, 0.3)

    out = await service.process_intent(message="mark them done", session_id=sid, user_id=_USER)

    assert out.message == CHANGED
    assert todos["completed"] == [] and todos["deleted"] == []
    assert _armed(service, sid) is None


@pytest.mark.asyncio
async def test_a_new_to_do_with_the_same_title_fails_closed(monkeypatch, service, todos):
    """A fifth ``call mom`` added after the question would be swept in by its title."""
    sid = _session()
    await _ask_the_verb_question(monkeypatch, service, sid)
    todos["todos"].append(_todo("call mom"))
    _router_says(monkeypatch, "clarify", None, 0.3)

    out = await service.process_intent(message="mark them done", session_id=sid, user_id=_USER)

    assert out.message == CHANGED
    assert todos["completed"] == []
    assert _armed(service, sid) is None


@pytest.mark.asyncio
async def test_a_remembered_verb_reenters_on_the_same_set(monkeypatch, service, todos):
    """With ``clear`` already remembered as mark done, no verb question is asked: the
    clear ask re-enters complete at once. Same set, same confirm."""
    monkeypatch.setattr(
        "services.intent_service.verified_inference.get_verified_inference",
        AsyncMock(return_value={"value": "complete"}),
    )
    sid = _session()

    out = await _say(
        monkeypatch, service, sid, ASK, router_targets=["name:call mom"], action="clear_todos"
    )

    assert out.message.startswith(CONFIRM), out.message
    assert "Which to-do should I complete?" not in out.message
    assert todos["completed"] == []


@pytest.mark.asyncio
async def test_delete_them_still_lists_only_the_four(monkeypatch, service, todos):
    """Delete's re-entry did not widen on main (dry run, 2026-12-22). Pinned so it
    cannot start to unseen."""
    sid = _session()
    await _ask_the_verb_question(monkeypatch, service, sid)
    _router_says(monkeypatch, "operation", "delete_todo", 0.95)

    out = await service.process_intent(message="delete them", session_id=sid, user_id=_USER)

    assert "call mom tomorrow" not in out.message
    assert out.message.count('"call mom"') == 4
    assert todos["deleted"] == [] and todos["completed"] == []


@pytest.mark.asyncio
async def test_a_name_the_person_says_keeps_2315s_pick(monkeypatch, service, todos):
    """Not a re-entry: ``complete call mom`` typed by the person still gets the pick
    over both lines, as CXO ruled for issue 2315. This change does not touch it."""
    sid = _session()

    out = await _say(
        monkeypatch,
        service,
        sid,
        "complete call mom",
        router_targets=["name:call mom"],
        action="complete_todo",
    )

    assert "call mom tomorrow" in out.message
    assert todos["completed"] == []


def test_the_line_takes_the_sets_own_noun():
    """CXO (mail 01MAG48YM8ZHM9294JCQ9WP3ZT): both nouns, the house line in the middle."""
    assert ct.bound_set_changed_line("active todos") == CHANGED
    assert ct.bound_set_changed_line("due reminders") == (
        "Those reminders have changed since I asked. Nothing has been changed. "
        "Say it again and I'll look at them afresh."
    )


@pytest.mark.parametrize(
    "ctx",
    [
        {ct.CLEAR_BOUND_IDS_KEY: ["a"]},
        {ct.CLEAR_BOUND_IDS_KEY: ["a"], ct.VIA_CLEAR_VERB_CONTEXT_KEY: "clear"},
        {ct.CLEAR_BOUND_IDS_KEY: ["a"], rc.CLEAR_FAMILY_RESOLVED_KEY: True},
        {
            ct.CLEAR_BOUND_IDS_KEY: ["a"],
            ct.VIA_CLEAR_VERB_CONTEXT_KEY: "clear",
            rc.CLEAR_FAMILY_RESOLVED_KEY: "yes",
        },
        {"inversion_args": {ct.CLEAR_BOUND_IDS_KEY: ["a"], "targets": ["name:x"]}},
        {ct.VIA_CLEAR_VERB_CONTEXT_KEY: "clear", rc.CLEAR_FAMILY_RESOLVED_KEY: True},
    ],
    ids=[
        "the key alone",
        "one marker",
        "the other marker",
        "a marker that is not True",
        "inside the router's arguments",
        "both markers and no ids",
    ],
)
def test_the_ids_count_only_beside_both_reentry_markers(ctx):
    """Arch (mail 01MAG475P0HTQRJVQRRSR9X1N5): a turn with the key and no re-entry
    marker ignores it, and nothing in the router's arguments can supply it."""
    assert th._clear_bound_ids(ctx) is None


def test_with_both_markers_the_ids_are_read():
    ctx = {
        ct.CLEAR_BOUND_IDS_KEY: ["a", "b"],
        ct.VIA_CLEAR_VERB_CONTEXT_KEY: "clear",
        rc.CLEAR_FAMILY_RESOLVED_KEY: True,
    }
    assert th._clear_bound_ids(ctx) == {"a", "b"}
    # the handler reads the keys as strings; they are these constants
    assert (
        ct.CLEAR_BOUND_IDS_KEY,
        ct.VIA_CLEAR_VERB_CONTEXT_KEY,
        rc.CLEAR_FAMILY_RESOLVED_KEY,
    ) == (
        "clear_bound_ids",
        "via_clear_verb",
        "clear_family_resolved",
    )
