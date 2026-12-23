"""Issue 2795: the delete confirm said ``You've set 'clear' to mean delete`` on two
roads where nothing was set.

Seen served on beta on 2026-12-23 (Web's read of issue 2790): after the first
``delete it`` answer to the verb question, the confirm read ``You've set 'clear' to
mean delete — delete this reminder? (yes/no)``. Since issue 2790 the meaning is stored
only on that confirm's ``yes``, so the sentence claimed a setting that was not in
effect, and it did not name the reminder. The this-time-only road (a remembered
mark-done, answered ``something different … delete them``) asked the same sentence,
and on that road the meaning is never stored at all.

CXO's words (01MAHZ1Q8MPRR917SVGJDHXNST): ``Delete the reminder "<title>"? (yes/no)``,
``to-do`` for to-dos, no sentence about the setting. The stored-default road, where
the person did set it, keeps its sentence.

Layer: whole turns through the real ``IntentService.process_intent`` with the 2790
file's replacements (to-do service, preference store, first classification). No model
is called. Not a served chat.
"""

import pytest

from services.intent_service import reminder_clear as rc
from tests.unit.services.intent_service.test_first_answer_confirm_2790 import (
    GOT_IT_DELETE,
    KEY,
    _nothing_written,
    _rows,
    _say,
)
from tests.unit.services.intent_service.test_reminder_clear_verb_1605 import (  # noqa: F401
    _seed_verb_default,
    _stub_classification,
    live_service,
    pref_store,
    todo_boundary,
)

THIS_BATCH = "(Your usual 'clear' stays mark-done — this is just for this batch.)"


def _always_ask(pref_store):
    _seed_verb_default(pref_store, "complete")
    pref_store["inference_verification_meta"] = {
        "mode": "always_ask",
        "set_at": "2026-08-14T07:22:00+00:00",
    }


# ── the first answer: nothing is set until the yes ──


@pytest.mark.asyncio
async def test_first_delete_answer_names_the_reminder_and_claims_no_setting(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(["stack the pewter plates"])
    sid = "2795-first"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    await _say(live_service, sid, "clear my reminders")

    asked = await _say(live_service, sid, "delete it")

    assert asked.message == 'Delete the reminder "stack the pewter plates"? (yes/no)'
    assert _nothing_written(todo_boundary) and "verified_inferences" not in pref_store

    todo_boundary["allow_delete"] = True
    done = await _say(live_service, sid, "yes")
    assert done.message == f'{GOT_IT_DELETE}\n\nDeleted the reminder "stack the pewter plates".'
    assert pref_store["verified_inferences"][KEY]["value"] == "delete"


@pytest.mark.asyncio
async def test_first_delete_answer_says_to_do_for_a_to_do(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(["sort the copper bolts"], reminders=False)
    sid = "2795-first-todo"
    _stub_classification(monkeypatch, live_service, "clear my todos", "complete_todo")
    await _say(live_service, sid, "clear my todos")

    asked = await _say(live_service, sid, "delete it")

    assert asked.message == 'Delete the to-do "sort the copper bolts"? (yes/no)'
    assert _nothing_written(todo_boundary) and "verified_inferences" not in pref_store


@pytest.mark.asyncio
async def test_first_delete_answer_then_no_still_stores_nothing(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(["stack the pewter plates"])
    sid = "2795-first-no"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    await _say(live_service, sid, "clear my reminders")
    await _say(live_service, sid, "delete it")

    await _say(live_service, sid, "no")

    assert _nothing_written(todo_boundary) and "verified_inferences" not in pref_store


# ── this time only: the remembered meaning is mark done, and it stays so ──


@pytest.mark.asyncio
async def test_this_time_only_delete_names_the_reminder_and_claims_no_setting(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(["stack the pewter plates"])
    _always_ask(pref_store)
    sid = "2795-this-time"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    await _say(live_service, sid, "clear my reminders")

    asked = await _say(live_service, sid, "something different this time — delete them")

    assert asked.message == (
        f'Delete the reminder "stack the pewter plates"? (yes/no)\n{THIS_BATCH}'
    )
    assert "You've set" not in asked.message
    assert _nothing_written(todo_boundary)
    assert pref_store["verified_inferences"][KEY]["value"] == "complete"

    await _say(live_service, sid, "no")
    assert _nothing_written(todo_boundary)
    assert pref_store["verified_inferences"][KEY]["value"] == "complete"


# ── the road where the person did set it keeps its sentence ──


@pytest.mark.asyncio
async def test_a_remembered_delete_still_says_youve_set(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(["stack the pewter plates"])
    _seed_verb_default(pref_store, "delete")
    sid = "2795-stored"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")

    asked = await _say(live_service, sid, "clear my reminders")

    assert asked.message.startswith("You've set 'clear' to mean delete — delete ")
    assert asked.message.endswith("? (yes/no)")
    assert _nothing_written(todo_boundary)


# ── the builder ──


def test_more_than_one_row_would_take_the_plain_confirm():
    """The delete cap keeps both roads to one row today. If that ever changes, the
    confirm is the plain explicit one, with no sentence about a setting."""
    assert rc._unset_delete_question("reminder", ["a", "b"]) == (
        "Delete these 2 reminders? (yes/no)"
    )
    assert rc._unset_delete_question("todo", ["a", "b"]) == "Delete these 2 to-dos? (yes/no)"
