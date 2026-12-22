"""Issue 2773, step 2: on the classifier's road, a create takes its title from the
reading the router already gave for this message this turn.

Arch's ruling (mail 01MAFG70M1CM8J9RCCXGWFKJKK): no new router call. Where the live
consult or the armed-turn consult read the message and the create still went down the
classifier's road, the title and date come from that reading; a reading with no title
asks; the regex extractor is not reached. With no reading (no consult, a router error or
refusal, a message split into parts) nothing changes.

Layer: the real ``IntentService.process_intent``, live consult and handlers. Replaced:
the to-do service, the classifier's result (fixed to ``create_todo`` with no router
arguments), the router model (a fixed decision) and the floor's model client. The live
set names no operation, so the consult reads the message and dispatches nothing. Not a
served chat; no model is called.
"""

from uuid import uuid4

import pytest

from services.intent_service import inversion_router as ir
from services.intent_service import released_question as rq
from services.intent_service import todo_title_question as tq
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
    todos,
)
from tests.unit.services.intent_service.test_open_question_read_claim_2755 import (  # noqa: F401
    router,
)
from tests.unit.services.intent_service.test_released_whole_turn_2746 import (  # noqa: F401
    model,
)
from tests.unit.services.intent_service.test_todo_title_question_2773 import (  # noqa: F401
    ASK_PLAIN,
    ASK_WITH_DATE,
    _create_turn,
    _open,
    created,
)

NO_TITLE = "create a to-do for tomorrow"
WITH_TITLE = "create a to-do to call the dentist tomorrow"


async def _classifier_road(monkeypatch, service, router, message, reading):
    """One turn: the live consult reads ``message`` as ``reading`` and dispatches
    nothing; the fixed classifier then names ``create_todo`` with no router arguments."""
    router.measuring = True
    router.consult = reading
    _create_turn(monkeypatch, service, message, None)
    sid = f"sess-2773b-{uuid4()}"
    out = await service.process_intent(message=message, session_id=sid, user_id=_USER)
    assert router.from_consult == [message]  # one router call, the consult's own
    assert router.from_handler == []
    return sid, out


@pytest.mark.asyncio
async def test_the_title_and_date_come_from_the_reading(
    monkeypatch, service, todos, created, router, model
):
    from services.intent_service.temporal_utils import read_due_date

    sid, out = await _classifier_road(
        monkeypatch,
        service,
        router,
        WITH_TITLE,
        ("operation", "create_todo", {"text": "call the dentist", "due": "tomorrow"}),
    )

    assert [row["text"] for row in created] == ["call the dentist"]
    assert created[0]["due_date"].date() == read_due_date("tomorrow").date()
    assert "call the dentist" in out.message
    assert _open(service, sid) is None


@pytest.mark.asyncio
async def test_reversal_without_the_reading_the_regex_names_the_title(
    monkeypatch, service, todos, created, router, model
):
    monkeypatch.setattr(tq, "adopt_turn_reading", lambda handlers, intent, original: False)

    await _classifier_road(
        monkeypatch,
        service,
        router,
        WITH_TITLE,
        ("operation", "create_todo", {"text": "call the dentist", "due": "tomorrow"}),
    )

    assert len(created) == 1
    assert created[0]["text"] != "call the dentist"
    assert "due_date" not in created[0]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reading,ask",
    [
        (("none", None, {}), ASK_PLAIN),
        (("clarify", None, {}), ASK_PLAIN),
        (("operation", "create_todo", {}), ASK_PLAIN),
        (("operation", "create_todo", {"due": "tomorrow"}), ASK_WITH_DATE),
        (("operation", "create_todo", {"when": "tomorrow"}), ASK_WITH_DATE),
    ],
)
async def test_a_reading_with_no_title_asks_and_stores_nothing(
    monkeypatch, service, todos, created, router, model, reading, ask
):
    sid, out = await _classifier_road(monkeypatch, service, router, NO_TITLE, reading)

    assert out.message == ask
    assert created == []  # no "for tomorrow" row
    assert _open(service, sid)["pending_action"]["kind"] == tq.TODO_TITLE_QUESTION_KIND


@pytest.mark.asyncio
async def test_reversal_without_the_reading_for_tomorrow_is_stored(
    monkeypatch, service, todos, created, router, model
):
    monkeypatch.setattr(tq, "adopt_turn_reading", lambda handlers, intent, original: False)

    await _classifier_road(monkeypatch, service, router, NO_TITLE, ("none", None, {}))

    assert [row["text"] for row in created] == ["for tomorrow"]


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["error", "refused"])
async def test_a_failed_router_call_is_no_reading_and_changes_nothing(
    monkeypatch, service, todos, created, router, model, outcome
):
    """The degraded mode is unchanged in this issue: named on the issue as a remainder."""
    await _classifier_road(monkeypatch, service, router, NO_TITLE, (outcome, None, {}))

    assert [row["text"] for row in created] == ["for tomorrow"]


@pytest.mark.asyncio
async def test_a_title_word_the_person_did_not_say_is_not_stored(
    monkeypatch, service, todos, created, router, model
):
    """The reading's title passes the same guard as the router's road: every word must
    be the person's own. A title that fails it keeps the behaviour it had before."""
    await _classifier_road(
        monkeypatch,
        service,
        router,
        WITH_TITLE,
        ("operation", "create_todo", {"text": "phone the orthodontist"}),
    )

    assert len(created) == 1
    assert created[0]["text"] != "phone the orthodontist"


@pytest.mark.asyncio
async def test_the_armed_case_reuses_the_armed_consults_reading(
    monkeypatch, service, todos, created, router, model
):
    """The reminder's time question is open and the person asks for a to-do with no
    title. The armed-turn consult reads the message once and lets it go; the create
    then takes that reading, asks, and stores no ``for tomorrow`` row."""
    from tests.unit.services.intent_service.test_reminder_time_overlap_2770 import _arm

    armed = await _arm(monkeypatch, service)
    router.measuring = True
    router.handler = ("operation", "create_todo", {"due": "tomorrow"})
    _create_turn(monkeypatch, service, NO_TITLE, None)

    out = await service.process_intent(message=NO_TITLE, session_id=armed.sid, user_id=_USER)

    assert router.from_handler == [NO_TITLE]  # one router call for the message
    assert router.from_consult == []
    assert created == []
    assert out.message == f"I haven't saved that reminder.\n\n{ASK_WITH_DATE}"
    assert _open(service, armed.sid)["pending_action"]["kind"] == tq.TODO_TITLE_QUESTION_KIND


def test_a_reading_is_returned_only_for_its_own_words_and_for_one_turn():
    decision = ir.RoutingDecision(outcome="none", operation=None, confidence=0.9, args={})
    rq.take_released()
    assert rq.reading_of("add a to-do") is None

    rq.note_live_reading("add a to-do and email Sam", decision)
    assert rq.reading_of("add a to-do") is None  # one part of a longer message
    assert rq.reading_of("add  a to-do and email Sam") is decision  # spacing only

    rq.take_released()
    assert rq.reading_of("add a to-do and email Sam") is None

    rq.note_consult_reading(decision)
    rq.note_consult_words("add a to-do")
    assert rq.reading_of("add a to-do") is decision
    rq.note_consult_reading(decision)  # a reading noted with no words is not offered
    assert rq.reading_of("add a to-do") is None
    rq.take_released()
