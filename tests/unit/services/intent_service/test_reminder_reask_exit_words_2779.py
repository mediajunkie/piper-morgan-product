"""Issue 2779: the reminder's re-asks teach ``never mind``, as the other questions do.

The reminder's two re-asks (no time given, no task given) ended ``or say 'no' to drop
it``. Every other open question about a to-do or a reminder teaches ``never mind``, so
a person had two words to learn for one exit. Both tails now end ``or say 'never mind'
to drop it.``, the ending the reminder-clear questions already use. ``no`` still
declines.

Layer: the real ``IntentService.process_intent`` and the real handlers. Replaced: the
to-do service (a list in memory, creates recorded), the classifier's result, the router
model and the floor's model client. Not a served chat; no model is called.
"""

import inspect
from types import SimpleNamespace
from uuid import uuid4

import pytest

from services.intent_service import todo_handlers as th
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _say,
    service,
    todos,
)
from tests.unit.services.intent_service.test_open_question_read_claim_2755 import (  # noqa: F401
    _ask,
    router,
)
from tests.unit.services.intent_service.test_released_whole_turn_2746 import (  # noqa: F401
    ARMING_SET,
    ENV,
    model,
)
from tests.unit.services.intent_service.test_reminder_time_overlap_2770 import (  # noqa: F401
    saves,
)

# Exact text. A drifted word is a bug.
TIME_TAIL = (
    "Tell me when (for example: 'at 3pm tomorrow' or 'in 2 hours'), "
    "or say 'never mind' to drop it."
)
TASK_TAIL = (
    "Tell me what the reminder should say (for example: 'review the beta notes'), "
    "or say 'never mind' to drop it."
)
# The two decline lines as they are today; this change does not touch them.
DECLINED = "Okay — I haven't set that reminder. Nothing was saved."
TASK_DECLINED = "Okay — I haven't set a reminder. Nothing was saved."
EXITS = ["never mind", "no"]


def test_both_tails_read_exactly_this():
    assert th._TIME_REASK_TAIL == TIME_TAIL
    assert th._TASK_REASK_TAIL == TASK_TAIL


def test_no_reminder_re_ask_teaches_no_as_the_exit():
    """Source pin: the old ending is gone from the module that holds both re-asks."""
    assert "say 'no' to drop it" not in inspect.getsource(th)


def _open(armed):
    return armed.svc.workflow_offer_service.peek_pending_offer(armed.sid, user_id=armed.user)


async def _on_the_time_re_ask(monkeypatch, service, router):
    """``remind me to … at 25:99`` asks when; an answer with no time is re-asked."""
    monkeypatch.setenv(ENV, ARMING_SET)
    sid = f"sess-2779-{uuid4()}"
    asked = await _say(
        monkeypatch,
        service,
        sid,
        "remind me to review the beta notes at 25:99",
        action="create_reminder",
    )
    assert "When should I remind you?" in asked.message, asked.message
    armed = SimpleNamespace(svc=service, sid=sid, user=_USER)
    again = await _ask(armed, monkeypatch, router, message="purple")
    assert again.message.endswith(TIME_TAIL), again.message
    assert _open(armed)["question"] == TIME_TAIL
    return armed


async def _on_the_task_re_ask(monkeypatch, service, router):
    """``remind me`` asks what; a bare ``yes`` is no task and is re-asked."""
    monkeypatch.setenv(ENV, ARMING_SET)
    sid = f"sess-2779-{uuid4()}"
    asked = await _say(monkeypatch, service, sid, "remind me", action="create_reminder")
    assert asked.message.startswith("I didn't catch what you'd like to be reminded about.")
    armed = SimpleNamespace(svc=service, sid=sid, user=_USER)
    again = await _ask(armed, monkeypatch, router, message="yes")
    assert again.message.endswith(TASK_TAIL), again.message
    assert _open(armed)["question"] == TASK_TAIL
    return armed


@pytest.mark.asyncio
@pytest.mark.parametrize("word", EXITS)
async def test_the_time_re_ask_is_left_with_either_word(
    monkeypatch, service, todos, router, model, saves, word
):
    armed = await _on_the_time_re_ask(monkeypatch, service, router)

    out = await _ask(armed, monkeypatch, router, message=word)

    assert out.message == DECLINED, out.message
    assert saves == [], saves
    assert _open(armed) is None
    assert model.calls == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("word", EXITS)
async def test_the_task_re_ask_is_left_with_either_word(
    monkeypatch, service, todos, router, model, saves, word
):
    armed = await _on_the_task_re_ask(monkeypatch, service, router)

    out = await _ask(armed, monkeypatch, router, message=word)

    assert out.message == TASK_DECLINED, out.message
    assert saves == [], saves
    assert _open(armed) is None
    assert model.calls == 0
