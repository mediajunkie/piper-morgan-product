"""Issue 2748: a delete that names two targets is never confirmed in part.

Served on beta 2026-12-20 (Web's read): after "show my to-dos", "delete 1 and 99"
replied 'Delete one of your 4 "call mom" to-dos? (yes/no)'. The 99 was dropped without
a word, and a yes would have deleted one row of an ask the person made about two.

Cause (reproduced with no model call): the delete confirm gate
(``destructive_confirm.build_todo_delete_confirmation``) reads one number from the
message and arms a confirm for that line. It never looked at the router's targets, so
with two targets it still bound the first. The fix is at that gate: when the router
named more than one target it passes through, and the rail entry point's targets hook
resolves them all, as complete's does.

CXO's words (mail 01MAB4J49X742JB25CXJMGRFY1): an unresolved target is said, nothing is
armed, and the reply closes with the say-again paragraph. HOST's conditions (mail
01MAB4T2SSSCKK4DK5ZFD2VGS2): nothing armed when a target does not resolve; an armed
confirm binds one id chosen at arm time.

The harness (rows, service, the classified turn) is test_numbered_delete_always_asks_2675's.
"""

import pytest

from services.domain.models import Intent
from services.intent_service.destructive_confirm import (
    DESTRUCTIVE_CONFIRM_KIND,
    _names_several_bare_numbers,
    build_todo_delete_confirmation,
)
from services.shared_types import IntentCategory
from tests.unit.services.intent_service import test_numbered_delete_always_asks_2675 as h
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401 fixtures
    service,
    todos,
)

SAY_AGAIN = "Nothing has been changed. Say it again with the right name or number."
# CXO's line for the gate path (2026-12-20, mail 01MABAF9KG3EBX482JGJZ67A02), verbatim.
NOT_ARMED = (
    "I can delete one to-do at a time for now, so I haven't deleted anything. "
    'Say it with one number, like "delete 1".'
)
GROUP_CONFIRM = 'Delete one of your 4 "call mom" to-dos? (yes/no)'


def _seed(todos):
    """Web's shape: the first shown line is a group of four copies."""
    todos["todos"][:] = [h._todo("call mom") for _ in range(4)] + [
        h._todo("zz throwaway one"),
        h._todo("zz throwaway two"),
        h._todo("order the banner"),
    ]


def _show_grouped(session_id, state):
    """What "show my to-dos" records: one number per line, every copy's id on its line."""
    lines = {}
    for row in state["todos"]:
        lines.setdefault(row.text, []).append(row)
    firsts = [rows[0] for rows in lines.values()]
    h.TodoIntentHandlers._remember_numbered_list(
        session_id,
        h._USER,
        "todos",
        [t.id for t in firsts],
        [t.text for t in firsts],
        groups=[[t.id for t in rows] for rows in lines.values()],
    )


def _armed(service, session_id):
    offer = service.workflow_offer_service.peek_pending_offer(session_id, user_id=h._USER)
    return ((offer or {}).get("pending_action") or {}).get("kind") if offer else None


async def _turn(monkeypatch, service, todos, message, targets):
    _seed(todos)
    sid = h._session()
    _show_grouped(sid, todos)
    reply = await h._say(monkeypatch, service, sid, message, targets)
    return reply.message, _armed(service, sid)


# ── one target does not resolve: said, nothing armed, nothing deleted ──


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,targets",
    [
        ("delete 1 and 99", ["1", "99"]),  # the served turn: line 1 is the group of four
        ("delete 2 and 99", ["2", "99"]),  # line 2 is a single row
        ("delete 99 and 1", ["99", "1"]),  # the miss named first
    ],
)
async def test_a_delete_with_one_target_not_on_the_list_arms_nothing(
    monkeypatch, service, todos, message, targets
):
    reply, armed = await _turn(monkeypatch, service, todos, message, targets)
    lines = reply.splitlines()
    said = [line for line in lines if line]
    assert said[0] == "There's no number 99 in your to-dos. Here they are:"
    assert said[1:5] == [
        '1. "call mom" (×4)',
        '2. "zz throwaway one"',
        '3. "zz throwaway two"',
        '4. "order the banner"',
    ]
    assert lines[-1] == SAY_AGAIN and lines[-2] == ""  # issue 2739: its own paragraph
    assert armed is None
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_yes_after_that_reply_deletes_nothing(monkeypatch, service, todos):
    """Before the fix a yes here deleted one "call mom"."""
    _seed(todos)
    sid = h._session()
    _show_grouped(sid, todos)
    await h._say(monkeypatch, service, sid, "delete 1 and 99", ["1", "99"])
    await h._say(monkeypatch, service, sid, "yes", None, action="confirm")
    assert todos["deleted"] == []
    assert len(todos["todos"]) == 7


# ── two targets that both resolve: the set is asked about, never the first alone ──


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,targets,shown",
    [
        ("delete 1 and 2", ["1", "2"], ['1. "call mom" (×4)', '2. "zz throwaway one"']),
        ("delete 2 and 3", ["2", "3"], ['(2) "zz throwaway one"', '(3) "zz throwaway two"']),
    ],
)
async def test_two_targets_on_the_list_ask_over_both(
    monkeypatch, service, todos, message, targets, shown
):
    reply, armed = await _turn(monkeypatch, service, todos, message, targets)
    said = [line for line in reply.splitlines() if line]
    assert said[0] == "I can delete one to-do at a time for now. You asked about these:"
    assert said[1:3] == shown
    assert armed == "delete_todo_pick_question"
    assert todos["deleted"] == []


# ── unchanged: one target, and a turn the router gave no targets for ──


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", [["1"], None])
async def test_one_number_still_gets_the_gates_confirm(monkeypatch, service, todos, targets):
    reply, armed = await _turn(monkeypatch, service, todos, "delete to-do 1", targets)
    assert reply == GROUP_CONFIRM
    assert armed == DESTRUCTIVE_CONFIRM_KIND
    assert todos["deleted"] == []


# ── the gate itself ──


def _delete_intent(message, targets):
    context = {"original_message": message}
    if targets is not None:
        context["inversion_args"] = {"targets": targets}
    return Intent(
        category=IntentCategory.EXECUTION,
        action="delete_todo",
        original_message=message,
        confidence=0.95,
        context=context,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", [["1", "99"], ["1", "2"], "1, 99", ["name:call mom", "3"]])
async def test_the_gate_passes_through_when_the_router_named_several(service, todos, targets):
    """It returns before it reads the list or the message's number: nothing is bound here."""
    _seed(todos)
    sid = h._session()
    _show_grouped(sid, todos)
    gate = await build_todo_delete_confirmation(
        _delete_intent("delete 1 and 99", targets), service.todo_handlers, h._USER, sid
    )
    assert gate.passthrough is True
    assert gate.offer is None and gate.clarification is None and gate.error_message is None


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", [["1"], [], None, "1"])
async def test_the_gate_still_binds_one_row_for_one_target_or_none(service, todos, targets):
    _seed(todos)
    sid = h._session()
    _show_grouped(sid, todos)
    gate = await build_todo_delete_confirmation(
        _delete_intent("delete to-do 1", targets), service.todo_handlers, h._USER, sid
    )
    assert gate.passthrough is False
    assert gate.offer is not None and gate.offer.question == GROUP_CONFIRM


# ── second half: the router answered "clarify", so the turn carries no targets ──
# Arch (mail 01MAB7WRS21A7V9QAW4WC57YSD): the gate refuses to arm on two or more bare
# numbers joined by "and" or a comma. It replies; it never passes through, because the
# handler's own number reader would bind the first number again.


@pytest.mark.parametrize(
    "message",
    [
        "delete 1 and 99",
        "delete 1, 99",
        "delete to-do 1 and 99.",
        "delete #1, #2 and #3",
        "delete 1, and 99",
        "remove items 2,5",
        "DELETE 1 AND 2",
    ],
)
def test_two_bare_numbers_joined_by_and_or_a_comma_are_seen(message):
    assert _names_several_bare_numbers(message) is True


@pytest.mark.parametrize(
    "message",
    [
        "delete 3",
        "delete to-do 12",
        "delete the first and second",
        "delete 3 and add milk",
        "delete the 2 pm call and the 4 pm one",
        "delete call mom 2 and call dad 3",
        "delete 1 99",
        "delete 1 and the 99 one",
        'delete "buy 2, 3 or 4 apples"',
        "delete “pages 1 and 2”",
        "",
    ],
)
def test_nothing_wider_is_read(message):
    """One number, ordinal words, numbers inside a title, numbers with no joiner."""
    assert _names_several_bare_numbers(message) is False


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["delete 1 and 99", "delete 1 and 2", "delete 2, 99"])
@pytest.mark.parametrize("targets", [None, []], ids=["no-args", "empty-targets"])
async def test_the_gate_refuses_to_arm_on_two_numbers_with_no_router_targets(
    service, todos, message, targets
):
    _seed(todos)
    sid = h._session()
    _show_grouped(sid, todos)
    gate = await build_todo_delete_confirmation(
        _delete_intent(message, targets), service.todo_handlers, h._USER, sid
    )
    assert gate.clarification == NOT_ARMED
    assert gate.passthrough is False and gate.offer is None and gate.error_message is None


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["delete 1 and 99", "delete 1 and 2", "delete 99 and 1"])
async def test_the_turn_with_no_router_targets_arms_nothing_and_says_so(
    monkeypatch, service, todos, message
):
    """Before: ``Delete one of your 4 "call mom" to-dos? (yes/no)``, armed."""
    reply, armed = await _turn(monkeypatch, service, todos, message, None)
    assert reply == NOT_ARMED
    assert armed is None
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_yes_after_the_refusal_deletes_nothing(monkeypatch, service, todos):
    _seed(todos)
    sid = h._session()
    _show_grouped(sid, todos)
    first = await h._say(monkeypatch, service, sid, "delete 1 and 99", None)
    assert first.message == NOT_ARMED
    await h._say(monkeypatch, service, sid, "yes", None)
    assert todos["deleted"] == [] and len(todos["todos"]) == 7


@pytest.mark.asyncio
async def test_one_router_target_with_two_numbers_in_the_message_is_left_as_it_was(service, todos):
    """Arch's test is "no router targets". With one target named, the gate is unchanged."""
    _seed(todos)
    sid = h._session()
    _show_grouped(sid, todos)
    gate = await build_todo_delete_confirmation(
        _delete_intent("delete 1 and 99", ["1"]), service.todo_handlers, h._USER, sid
    )
    assert gate.clarification is None and gate.offer is not None


def test_the_review_row_is_in_the_router_corpus():
    from pathlib import Path

    import yaml

    corpus = yaml.safe_load(
        (
            Path(__file__).resolve().parents[4] / "tests/fixtures/routing_corpus_1283.yaml"
        ).read_text()
    )["corpus"]
    rows = [r for r in corpus if r["phrase"] == "delete 1 and 99"]
    assert len(rows) == 1 and rows[0]["expected"] == "REVIEW"
