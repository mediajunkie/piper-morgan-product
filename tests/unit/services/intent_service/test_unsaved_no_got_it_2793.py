"""Issue 2793: "I'll remember that" is said only when the meaning was stored.

CXO (mail 01MAHTP11PA19HQ9GSH2ZJ2GTB): when a mark-done answer's preference cannot
be saved, the reply is the summary and then the heads-up, with no "Got it" line.
One pin per road, each a whole turn through ``process_intent``: the one-row direct
write, and the confirmed yes over several rows. A control pins the stored case.
"""

import pytest

from services.intent_service import collaboration_gate as cg
from tests.unit.services.intent_service.test_first_answer_confirm_2790 import (
    GOT_IT,
    NOT_SAVED,
    TITLES,
    _rows,
    _say,
)
from tests.unit.services.intent_service.test_reminder_clear_verb_1605 import (  # noqa: F401
    _stub_classification,
    live_service,
    pref_store,
    todo_boundary,
)

pytestmark = pytest.mark.asyncio


async def _fails(user_id, key, value):
    return False


async def _to_the_verb_question(monkeypatch, service, sid):
    _stub_classification(monkeypatch, service, "clear my reminders", "complete_todo")
    await _say(service, sid, "clear my reminders")


async def test_one_row_unsaved_reply_is_the_summary_then_the_heads_up(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(["errand 1"])
    todo_boundary["allow_complete"] = True
    sid = "2793-one-row-unsaved"
    await _to_the_verb_question(monkeypatch, live_service, sid)
    monkeypatch.setattr(cg, "_save_preference", _fails)

    out = await _say(live_service, sid, "mark it done")

    assert "Got it" not in out.message and "remember" not in out.message
    assert out.message.endswith(NOT_SAVED)
    assert not out.message.startswith(NOT_SAVED.strip())
    assert len(todo_boundary["completed"]) == 1


async def test_one_row_saved_reply_still_says_got_it(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(["errand 1"])
    todo_boundary["allow_complete"] = True
    sid = "2793-one-row-saved"
    await _to_the_verb_question(monkeypatch, live_service, sid)

    out = await _say(live_service, sid, "mark it done")

    assert out.message.startswith(f"{GOT_IT}\n\n")
    assert "Heads up" not in out.message
    assert len(todo_boundary["completed"]) == 1


async def test_confirmed_yes_unsaved_reply_is_the_summary_then_the_heads_up(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(TITLES)
    sid = "2793-yes-unsaved"
    await _to_the_verb_question(monkeypatch, live_service, sid)
    asked = await _say(live_service, sid, "mark them done")
    assert asked.message.endswith("(yes/no)")
    monkeypatch.setattr(cg, "_save_preference", _fails)
    todo_boundary["allow_complete"] = True

    out = await _say(live_service, sid, "yes")

    assert out.message.startswith("Marked 8 reminders done:")
    assert "Got it" not in out.message and "remember" not in out.message
    assert out.message.endswith(NOT_SAVED)
    assert len(todo_boundary["completed"]) == 8
