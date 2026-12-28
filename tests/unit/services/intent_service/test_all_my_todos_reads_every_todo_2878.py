"""Issue 2878: "all my to-dos" means every open to-do, on complete, delete and clear.

Concept: a pool widens only on the noun the person said in the message that acts.

Measured before the change (2026-12-27, whole turns through ``process_intent``): with
three open to-dos, one of them a reminder that is due, ``complete all my to-dos``
asked ``Mark "call mom" as done? (yes/no)``, ``delete all my to-dos`` asked ``Delete
the to-do "call mom"? (yes/no)`` and ``clear all my to-dos`` asked about that one row
too. The person said to-dos and was asked about one reminder.

Arch (mail 01MAWV8SDSARHQRSTNXRD29F51): one rule, in ``_name_pools``, shared by the
three verbs, so a clear ask's re-entry resolves the set it bound (issue 2785). The
noun is the one said in the acting message, never the kind of a list shown earlier.
CXO (mail 01MAWVPGN19AAD7BBP1YRD0AF5): bare ``all`` and "all my reminders" keep the
due reminders (2026-10-06), and each verb's existing confirm shows the whole set.

Layer: the real ``IntentService.process_intent``. Replaced: the to-do service (a list
in memory), the classifier's result with the router's targets ``["all"]``, and the
stored clear preference. No model is called.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest

from services.intent_service.clear_todos import bound_set_changed_line
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _say,
    _session,
    _show_the_list,
    _todo,
    service,
    todos,
)

CANOE, MOM, FENCE = "wax the canoe", "call mom", "mend the fence"
THREE = f'"{CANOE}", "{MOM}" and "{FENCE}"'
ONE_REMINDER_COMPLETE = f'Mark "{MOM}" as done? (yes/no)'
ONE_REMINDER_DELETE = f'Delete the to-do "{MOM}"? (yes/no)'


@pytest.fixture(autouse=True)
def account(monkeypatch, todos):
    """Three open to-dos; the middle one is a reminder that is due."""
    due = _todo(MOM)
    due.reminder_date = datetime.now(timezone.utc) - timedelta(minutes=30)
    todos["todos"][:] = [_todo(CANOE), due, _todo(FENCE)]
    monkeypatch.setenv("PIPER_INVERSION_LIVE_CATEGORIES", "complete_todo,delete_todo")
    _clear_means(monkeypatch, None)


def _clear_means(monkeypatch, value):
    monkeypatch.setattr(
        "services.intent_service.verified_inference.get_verified_inference",
        AsyncMock(return_value=None if value is None else {"value": value}),
    )


async def _all(monkeypatch, service, sid, message, action):
    out = await _say(monkeypatch, service, sid, message, router_targets=["all"], action=action)
    return out.message


async def _yes(service, sid):
    return (await service.process_intent(message="yes", session_id=sid, user_id=_USER)).message


# --- the to-do noun, said in the acting message ---------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["complete all my to-dos", "mark all my todos as done"])
async def test_complete_asks_about_every_open_to_do_and_yes_completes_them(
    monkeypatch, service, todos, message
):
    """Fails before the change: the question named the due reminder alone."""
    sid = _session()
    reply = await _all(monkeypatch, service, sid, message, "complete_todo")

    assert reply == f"Complete 3 to-dos: {THREE}? (yes/no)"
    assert todos["completed"] == []  # a binding by ``all`` is never firm (issue 2506)

    await _yes(service, sid)
    assert todos["completed"] == [CANOE, MOM, FENCE]


@pytest.mark.asyncio
async def test_delete_lists_every_open_to_do_under_the_one_at_a_time_line(
    monkeypatch, service, todos
):
    """Fails before the change: ``Delete the to-do "call mom"? (yes/no)``. The cap
    (issue 2019) stands: nothing is deleted, and no yes can delete three."""
    reply = await _all(monkeypatch, service, _session(), "delete all my to-dos", "delete_todo")

    assert reply == (
        "I can delete one to-do at a time for now. You asked about these:\n"
        f'1. "{CANOE}"\n2. "{MOM}"\n3. "{FENCE}"\n\n'
        "Which one should I delete first? Say the number or the name, "
        "or 'never mind' to leave them alone."
    )
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_clear_asks_its_verb_question_over_every_open_to_do(monkeypatch, service, todos):
    """Fails before the change: ``You want to clear the to-do "call mom".``"""
    reply = await _all(monkeypatch, service, _session(), "clear all my to-dos", "clear_todos")

    assert reply.startswith(f"You want to clear 3 to-dos: {THREE}. Before I touch these")
    assert todos["completed"] == [] and todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_clear_bound_over_every_to_do_re_enters_and_is_not_refused(
    monkeypatch, service, todos
):
    """Arch's pin. The clear ask binds three rows and re-enters as complete with the
    same ``all``; the shared rule gives the re-entry the same three, so issue 2785's
    check passes. Had only the clear flow widened, the re-entry would have resolved
    the one due reminder and been refused."""
    _clear_means(monkeypatch, "complete")
    sid = _session()
    reply = await _all(monkeypatch, service, sid, "clear all my to-dos", "clear_todos")

    assert reply == f"Complete 3 to-dos: {THREE}? (yes/no)"
    assert bound_set_changed_line("active todos") not in reply
    assert todos["completed"] == []

    done = await _yes(service, sid)
    assert todos["completed"] == [CANOE, MOM, FENCE]
    assert bound_set_changed_line("active todos") not in done


# --- no to-do noun in the acting message: the due reminders, unchanged -----------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message, action, question",
    [
        ("complete all", "complete_todo", ONE_REMINDER_COMPLETE),
        ("complete all my reminders", "complete_todo", ONE_REMINDER_COMPLETE),
        # "reminder" wins a mixed mention (issue 1569), so this is the due reminders.
        ("complete all my to-dos and reminders", "complete_todo", ONE_REMINDER_COMPLETE),
        ("delete all", "delete_todo", ONE_REMINDER_DELETE),
    ],
)
async def test_bare_all_and_all_my_reminders_keep_the_due_reminders(
    monkeypatch, service, todos, message, action, question
):
    """CXO 2026-10-06. Passes before and after: the boundary of the change."""
    reply = await _all(monkeypatch, service, _session(), message, action)

    assert reply == question
    assert todos["completed"] == [] and todos["deleted"] == []


@pytest.mark.asyncio
async def test_clear_all_keeps_the_due_reminders(monkeypatch, service, todos):
    reply = await _all(monkeypatch, service, _session(), "clear all", "clear_todos")

    assert reply.startswith(f'You want to clear the to-do "{MOM}". Before I touch these')
    assert todos["completed"] == [] and todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_to_do_list_shown_earlier_does_not_widen_a_later_bare_all(
    monkeypatch, service, todos
):
    """Arch's condition, and the pin HOST reads for: the noun comes from the message
    that acts. ``show my to-dos`` earlier in the chat must not turn a later
    ``complete all`` from the due reminders into every to-do."""
    sid = _session()
    _show_the_list(sid, todos)

    reply = await _all(monkeypatch, service, sid, "complete all", "complete_todo")

    assert reply == ONE_REMINDER_COMPLETE
    assert todos["completed"] == []


# --- twelve rows: a yes binds only what the confirm shows -----------------------------

TWELVE = [f"errand {n}" for n in range(1, 12)] + [MOM]


def _twelve(todos):
    due = _todo(MOM)
    due.reminder_date = datetime.now(timezone.utc) - timedelta(minutes=30)
    todos["todos"][:] = [_todo(t) for t in TWELVE[:-1]] + [due]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message, action, clear_means",
    [
        ("complete all my to-dos", "complete_todo", None),
        ("clear all my to-dos", "clear_todos", "complete"),
    ],
)
async def test_a_confirm_over_twelve_names_every_row_its_yes_completes(
    monkeypatch, service, todos, message, action, clear_means
):
    """Arch, CXO and HOST (mails 01MAX02TJAH8HB2NG061SS1F1R, 01MAX00S1BXV0VB6HNNH9V3K2X,
    01MAX059V77T0FT3247ZW1VK66): a confirm that shows fewer rows than its yes touches
    is a write on rows the person was not shown. Today the confirm lists every row
    (bullets above five) with the count. This fails if a cap is ever put on that list
    without the binding following it."""
    _twelve(todos)
    _clear_means(monkeypatch, clear_means)
    sid = _session()

    asked = await _all(monkeypatch, service, sid, message, action)

    assert asked.startswith("Complete 12 to-dos?")
    assert all(f"- {title}" in asked for title in TWELVE)
    assert "more" not in asked
    assert todos["completed"] == []

    await _yes(service, sid)
    assert sorted(todos["completed"]) == sorted(TWELVE)


@pytest.mark.asyncio
async def test_the_clear_question_over_twelve_names_every_row(monkeypatch, service, todos):
    _twelve(todos)
    asked = await _all(monkeypatch, service, _session(), "clear all my to-dos", "clear_todos")

    # Issue 2880 (CXO): above five the titles are bullets. Still every row, no cut.
    assert asked.startswith("You want to clear 12 to-dos:\n\n- errand 1\n")
    assert all(f"- {title}" in asked for title in TWELVE)
    assert "more" not in asked
    assert todos["completed"] == [] and todos["deleted"] == []


@pytest.mark.asyncio
async def test_delete_over_twelve_shows_ten_says_two_more_and_binds_nothing(
    monkeypatch, service, todos
):
    """The one cut list. It is a pick question under the one-at-a-time cap: it says
    how many it leaves out, and no yes follows it, so nothing unseen can be bound."""
    _twelve(todos)
    sid = _session()
    asked = await _all(monkeypatch, service, sid, "delete all my to-dos", "delete_todo")

    assert asked.startswith("I can delete one to-do at a time for now. You asked about these:")
    assert '10. "errand 10"' in asked and '"errand 11"' not in asked
    assert "…and 2 more." in asked
    assert "Which one should I delete first?" in asked

    await _yes(service, sid)
    assert todos["deleted"] == [] and todos["completed"] == []
