"""Issue 2319: a reminder whose message holds a written date the reader cannot read
asks, and saves nothing.

Concept: a write never goes ahead on a value the message holds and the reader did not read.

Measured before the change (2026-12-27, whole turns through ``process_intent``):
``remind me to call mom on 12/30`` was saved for tomorrow at 9 AM under the title
``call mom on 12/30``. The time reader read nothing, and the reminder's fallback (issue
1490) filled in a time the person never gave.

Arch (mail 01MAWRW5CFYD9AKX6M1TYY3KJE): when nothing is read and the message holds a
date-shaped token, there is no fallback. The check is a guard: it can stop a write and
never makes one. CXO's words (mail 01MAWSWZHWN5BK1KC76NW77ESY); no question is armed.
Teaching the reader these forms is issue 2876.

Layer: the real ``IntentService.process_intent`` on both roads a reminder takes (the
classifier's, and the router's with the consent gate). Replaced: the classifier's or
the router's reading, the to-do store's create call, the clock and the person's zone.
No model is called.
"""

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import pytest

from services.domain.models import Intent
from services.intent_service import temporal_utils
from services.intent_service.reminder_copy import unread_date_statement
from services.intent_service.temporal_utils import UNREAD_DATE_PREFIX, unread_written_date
from services.shared_types import IntentCategory
from tests.unit.services.intent_service.test_floor_category_write_2219 import _USER as _GATE_USER
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _service,
    boundary,
)
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
)

PACIFIC = "America/Los_Angeles"
SUNDAY = datetime(2026, 12, 27, 10, 0, tzinfo=ZoneInfo(PACIFIC))
TOMORROW_9 = datetime(2026, 12, 28, 9, 0, tzinfo=ZoneInfo(PACIFIC))
FRIDAY_3 = datetime(2027, 1, 1, 15, 0, tzinfo=ZoneInfo(PACIFIC))
CXO_LINE = (
    "I haven't saved a reminder yet. I couldn't read \"{token}\" as a date. "
    "Tell me what to remind you of in one message, with the date as a day, "
    "for example: 'remind me to call mom on Friday at 3pm'."
)
THE_LINES_OWN_EXAMPLE = "remind me to call mom on Friday at 3pm"


@pytest.fixture
def stored(monkeypatch):
    """Every row a turn asked the store to create, with the clock and zone fixed."""
    import services.utils.user_timezone as tz_mod
    from services.todo.todo_management_service import TodoManagementService

    rows = []

    async def _create(self, user_id, text, priority="medium", **kwargs):
        rows.append({"text": text, **kwargs})
        return MagicMock(id="t-2319", text=text, priority=priority, completed=False)

    monkeypatch.setattr(TodoManagementService, "create_todo", _create)
    monkeypatch.setattr(temporal_utils, "_anchor_now", lambda tz=None: SUNDAY)
    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value=PACIFIC))
    return rows


async def _classifier_road(monkeypatch, service, message, sid):
    """The classifier names ``create_reminder`` and no router arguments arrive."""

    async def _classify_multiple(msg, context=None, user_id=None, session_id=None):
        intent = Intent(
            category=IntentCategory.EXECUTION,
            action="create_reminder",
            original_message=msg,
            confidence=0.95,
            context={"original_message": msg},
        )
        return SimpleNamespace(
            intents=[intent],
            is_multi_intent=False,
            has_greeting=False,
            has_substantive_intent=True,
            primary_intent=intent,
            secondary_intents=[],
        )

    monkeypatch.setattr(service.intent_classifier, "classify_multiple", _classify_multiple)
    return _checked(await service.process_intent(message=message, session_id=sid, user_id=_USER))


def _checked(out):
    """Arch's pin (mail 01MAWYFCVK6WF62PH4WH9N72WX): the marker rides inside the time
    label, so every whole turn in this file checks it never reaches a person."""
    assert UNREAD_DATE_PREFIX not in (out.message or ""), out.message
    return out


async def _router_say(svc, message, sid):
    return _checked(await svc.process_intent(message=message, session_id=sid, user_id=_GATE_USER))


@pytest.fixture
def router_road(boundary, monkeypatch):  # noqa: F811
    """The router names ``create_reminder`` with the text ``call mom`` and the
    operation is live, so the consent gate runs first (issue 2802's road)."""
    from services.intent_service import inversion_live
    from services.intent_service import inversion_router as ir
    from services.intent_service.inversion_router import RoutingDecision

    async def _route(message, session_state=None, **kwargs):
        return RoutingDecision(
            outcome="operation",
            operation="create_reminder",
            confidence=0.95,
            args={"text": "call mom"},
        )

    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "create_reminder")
    monkeypatch.setattr(ir, "route", _route)
    return _service(category="execution", action="create_reminder")


def _nothing_armed(svc, sid, user):
    return svc.workflow_offer_service.peek_pending_offer(sid, user_id=user) is None


# --- the classifier's road ------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message, token",
    [
        ("remind me to call mom on 12/30", "12/30"),
        ("remind me to call mom on 2026-12-30", "2026-12-30"),
        ("remind me to call mom on Dec 30", "Dec 30"),
    ],
)
async def test_an_unread_written_date_asks_and_saves_nothing(
    monkeypatch, service, stored, message, token
):
    """Fails before the change: one row stored for tomorrow at 9 AM."""
    sid = f"s-2319-{token}"
    out = await _classifier_road(monkeypatch, service, message, sid)

    assert out.message == CXO_LINE.format(token=token)
    assert stored == []
    assert _nothing_armed(service, sid, _USER)


@pytest.mark.asyncio
async def test_a_reminder_with_no_date_at_all_keeps_the_fallback(monkeypatch, service, stored):
    """Issue 1490, unchanged: a reminder with no time still fires."""
    out = await _classifier_road(monkeypatch, service, "remind me to call mom", "s-2319-plain")

    assert [row["text"] for row in stored] == ["call mom"]
    assert stored[0]["reminder_date"] == TOMORROW_9
    assert out.message.startswith("Reminder saved: **call mom** (scheduled for tomorrow morning).")


@pytest.mark.asyncio
async def test_the_lines_own_example_schedules(monkeypatch, service, stored):
    """PPM's pin: the form the line advises is one the reader reads."""
    assert THE_LINES_OWN_EXAMPLE in CXO_LINE
    out = await _classifier_road(monkeypatch, service, THE_LINES_OWN_EXAMPLE, "s-2319-example")

    assert [row["text"] for row in stored] == ["call mom"]
    assert stored[0]["reminder_date"] == FRIDAY_3
    assert "couldn't read" not in out.message


@pytest.mark.asyncio
async def test_a_month_word_alone_is_not_a_date(monkeypatch, service, stored):
    """Arch's pin: "the may report" must not trip the guard."""
    out = await _classifier_road(
        monkeypatch, service, "remind me to send the may report", "s-2319-may"
    )

    assert [row["text"] for row in stored] == ["send the may report"]
    assert stored[0]["reminder_date"] == TOMORROW_9
    assert "couldn't read" not in out.message


@pytest.mark.asyncio
async def test_a_month_word_before_a_number_asks_even_when_it_is_a_verb(
    monkeypatch, service, stored
):
    """Arch's pin, as it falls: "march 3 items" reads as a month and a day, so it asks.
    A false ask stops a write and loses nothing; the person says it another way."""
    out = await _classifier_road(
        monkeypatch, service, "remind me to march 3 items to the shed", "s-2319-march"
    )

    assert out.message == CXO_LINE.format(token="march 3")
    assert stored == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message, token",
    [
        ("remind me to call mom on 12/30 at 3pm", "12/30"),
        ("remind me to call mom at 3pm on Dec 30", "Dec 30"),
        # As it falls (Arch): this saved at 3pm before. The price of never saving
        # the wrong day; it stops a write and the person says it another way.
        ("remind me at 3pm to buy 1/2 lb butter", "1/2"),
    ],
)
async def test_a_written_date_beside_a_time_the_reader_reads_still_asks(
    monkeypatch, service, stored, message, token
):
    """Fails before the change: saved for today at 3pm, the date left in or out of
    the title. The time looks right, so the dropped date is easy to miss."""
    sid = f"s-2319-both-{token}"
    out = await _classifier_road(monkeypatch, service, message, sid)

    assert out.message == CXO_LINE.format(token=token)
    assert stored == []
    assert _nothing_armed(service, sid, _USER)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message", ["remind me on 12/30 at 3pm to call mom", "remind me at 3pm on Dec 30 to call mom"]
)
async def test_the_date_first_word_order_saves_nothing_over_two_turns(
    monkeypatch, service, stored, message
):
    """Arch's two phrasings, as they fall on the classifier's road. The text reader
    finds no task in this word order, so turn one asks for the task; the task
    answered, nothing is saved. Both hold with and without this change (the pin
    passes with the guard moved back behind the reader), so this is a boundary, not
    a fix: the date-beside-a-time fault shows in the word order pinned above."""
    sid = f"s-2319-order-{len(message)}"
    first = await _classifier_road(monkeypatch, service, message, sid)
    assert first.message.startswith("I didn't catch what you'd like to be reminded about.")
    assert stored == []

    second = _checked(
        await service.process_intent(message="call mom", session_id=sid, user_id=_USER)
    )
    assert stored == []
    assert "Reminder saved" not in second.message


@pytest.mark.asyncio
async def test_the_router_road_asks_about_a_date_beside_a_time(router_road, stored):
    sid = "s-2319-gate-both"
    out = await _router_say(router_road, "remind me to call mom on 12/30 at 3pm", sid)

    assert out.message == CXO_LINE.format(token="12/30")
    assert stored == []
    assert _nothing_armed(router_road, sid, _GATE_USER)


# --- the router's road, through the consent gate ---------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    ["remind me to call mom on 12/30", "maybe remind me to call mom on 12/30"],
    ids=["plain", "hedged, so the consent gate holds it"],
)
async def test_the_router_road_asks_about_the_date(router_road, stored, message):
    """Fails before the change. The plain ask was saved for tomorrow morning. The
    hedged one, held by the gate, was asked ``What time should I remind you about
    "call mom on 12/30"?``: a time answered there is saved under a title that names
    another day."""
    sid = f"s-2319-gate-{len(message)}"
    out = await _router_say(router_road, message, sid)

    assert out.message == CXO_LINE.format(token="12/30")
    assert stored == []
    assert _nothing_armed(router_road, sid, _GATE_USER)


@pytest.mark.asyncio
async def test_the_lines_own_example_schedules_on_the_router_road_too(router_road, stored):
    out = await _router_say(router_road, THE_LINES_OWN_EXAMPLE, "s-2319-gate-example")

    assert [row["text"] for row in stored] == ["call mom"]
    assert stored[0]["reminder_date"] == FRIDAY_3
    assert out.message.startswith("Reminder saved: **call mom** (scheduled for Friday at 3pm).")


# --- the guard itself -----------------------------------------------------------------


def test_the_line_is_cxos_words():
    assert unread_date_statement("12/30") == CXO_LINE.format(token="12/30")


@pytest.mark.parametrize(
    "message, token",
    [
        ("call mom on 12/30", "12/30"),
        ("call mom on 12/30/2026.", "12/30/2026"),
        ("call mom on 2026-12-30", "2026-12-30"),
        ("call mom on 12-30-26", "12-30-26"),
        ("call mom on December 30th", "December 30th"),
        ("pay rent may 5", "may 5"),
        # As they fall, accepted by CXO (mail 01MAX3FH7VV7QAHKQQ12EPRMZ5): false asks
        # that stop a fallback write. 24/7 is a token since day-first dates ask.
        ("buy 1/2 lb butter", "1/2"),
        ("check the 24/7 line", "24/7"),
        # Day first, and year first with slashes: both saved tomorrow 9 AM before.
        ("call mom on 30/12", "30/12"),
        ("call mom on 2026/12/30", "2026/12/30"),
    ],
)
def test_what_counts_as_a_written_date(message, token):
    assert unread_written_date(message) == token


@pytest.mark.parametrize(
    "message",
    [
        "call mom",
        "call mom on Friday at 3pm",
        "send the may report",
        "call 555-1234",
        # CXO's condition (mail 01MAWYDMSVS54E3FF0ZFQV0539): a range of hours is not a
        # date. It keeps the fallback it had.
        "stretch in 2-3 hours",
        "call mom on 0/5",
        "call mom on 12/32",
        "call mom on 12-30",
        "call mom on 13/30",
        "call mom on the 30th",
        "call mom 30 Dec",
        "read chapter 12/30/26/1",
        "",
    ],
)
def test_what_does_not(message):
    assert unread_written_date(message) is None


def test_the_guard_only_ever_stops_a_write():
    """A message with no written date is returned as read. One with a written date
    gets no time at all, whatever else the reader would have read in it."""
    read = temporal_utils.parse_reminder_time("call mom tomorrow at 3pm", PACIFIC)
    assert read[0] is not None and read[1] == "tomorrow at 3pm"
    unread = temporal_utils.parse_reminder_time("call mom on 12/30", PACIFIC)
    assert unread == (None, "unread-date:12/30")
    assert temporal_utils.parse_reminder_time("call mom on 12/30 at 3pm", PACIFIC) == unread
    assert temporal_utils.label_as_written(unread[1]) == "12/30"
    assert temporal_utils.label_as_written("at 25:99") == "at 25:99"
