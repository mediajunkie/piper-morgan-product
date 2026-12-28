"""Issue 2881: an "in …" amount of time the reader does not read asks, and saves nothing.

Concept: a time word Piper could not read never becomes a save for another time.

Served on beta: ``remind me to call mom in 2-3 hours`` saved a reminder for 9 AM the
next day. The time reader reads one amount ("in 2 hours"); every other "in <amount>
<unit>" form fell to the reminder's default, tomorrow at 9 AM. CXO and Arch ruled the
shape issue 2319 set for written dates: say the line, save nothing, arm nothing, and
ask it first, so "in 1-2 days at 3pm" does not save today at 3pm.

Layer: the real ``IntentService.process_intent`` on both roads, with 2319's harness.
Replaced: the classifier's or the router's reading, the to-do store's create call, the
clock and the person's zone. No model is called.
"""

from datetime import timedelta

import pytest

from services.intent_service import temporal_utils
from services.intent_service.reminder_copy import unread_date_statement
from services.intent_service.temporal_utils import (
    UNREAD_TIME_KIND,
    unread_time_amount,
    unread_when,
)
from tests.unit.services.intent_service.test_unread_reminder_date_asks_2319 import (  # noqa: F401
    _GATE_USER,
    _USER,
    PACIFIC,
    SUNDAY,
    TOMORROW_9,
    _classifier_road,
    _nothing_armed,
    _router_say,
    boundary,
    router_road,
    service,
    stored,
)

CXO_LINE = (
    "I haven't saved a reminder yet. I couldn't read \"{token}\" as a time. "
    "Tell me what to remind you of in one message, with one time, "
    "for example: 'remind me to call mom in 2 hours'."
)
THE_LINES_OWN_EXAMPLE = "remind me to call mom in 2 hours"

UNREAD = [
    ("remind me to call mom in 2-3 hours", "in 2-3 hours"),
    ("remind me to call mom in 2 to 3 hours", "in 2 to 3 hours"),
    ("remind me to call mom in 2 or 3 hours", "in 2 or 3 hours"),
    ("remind me to call mom in a couple of hours", "in a couple of hours"),
    ("remind me to call mom in 1-2 days", "in 1-2 days"),
]


# --- the classifier's road ------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("message, token", UNREAD, ids=[token for _, token in UNREAD])
async def test_an_unread_amount_asks_and_saves_nothing(
    monkeypatch, service, stored, message, token
):
    """Fails before the change: one row stored for tomorrow at 9 AM."""
    sid = f"s-2881-{token}"
    out = await _classifier_road(monkeypatch, service, message, sid)

    assert out.message == CXO_LINE.format(token=token)
    assert stored == []
    assert _nothing_armed(service, sid, _USER)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message, after, label",
    [
        ("remind me to call mom in 2 hours", timedelta(hours=2), "in 2 hours"),
        ("remind me to call mom in two hours", timedelta(hours=2), "in 2 hours"),
        ("remind me to call mom in 30 minutes", timedelta(minutes=30), "in 30 minutes"),
    ],
)
async def test_one_amount_still_saves_as_before(
    monkeypatch, service, stored, message, after, label
):
    """The first is the line's own example: the form it advises is one that saves."""
    out = await _classifier_road(monkeypatch, service, message, f"s-2881-{label}")

    assert [row["text"] for row in stored] == ["call mom"]
    assert stored[0]["reminder_date"] == SUNDAY + after
    assert out.message.startswith(f"Reminder saved: **call mom** (scheduled for {label}).")


@pytest.mark.asyncio
async def test_in_the_morning_is_not_an_amount(monkeypatch, service, stored):
    out = await _classifier_road(
        monkeypatch, service, "remind me to call mom in the morning", "s-2881-morning"
    )

    assert "couldn't read" not in out.message
    assert len(stored) == 1


@pytest.mark.asyncio
async def test_no_time_at_all_keeps_the_fallback(monkeypatch, service, stored):
    """Issue 1490, unchanged: a reminder with no time still fires."""
    await _classifier_road(monkeypatch, service, "remind me to call mom", "s-2881-plain")

    assert [row["text"] for row in stored] == ["call mom"]
    assert stored[0]["reminder_date"] == TOMORROW_9


@pytest.mark.asyncio
async def test_an_unread_amount_beside_a_time_the_reader_reads_still_asks(
    monkeypatch, service, stored
):
    """Arch: asked first. Fails before the change: saved for today at 3pm, with the
    days dropped."""
    sid = "s-2881-both"
    out = await _classifier_road(
        monkeypatch, service, "remind me to call mom in 1-2 days at 3pm", sid
    )

    assert out.message == CXO_LINE.format(token="in 1-2 days")
    assert stored == []
    assert _nothing_armed(service, sid, _USER)


# --- the router's road, through the consent gate ---------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    ["remind me to call mom in 2-3 hours", "maybe remind me to call mom in 2-3 hours"],
    ids=["plain", "hedged, so the consent gate holds it"],
)
async def test_the_router_road_asks_about_the_amount(router_road, stored, message):
    sid = f"s-2881-gate-{len(message)}"
    out = await _router_say(router_road, message, sid)

    assert out.message == CXO_LINE.format(token="in 2-3 hours")
    assert stored == []
    assert _nothing_armed(router_road, sid, _GATE_USER)


@pytest.mark.asyncio
async def test_the_lines_own_example_saves_on_the_router_road_too(router_road, stored):
    out = await _router_say(router_road, THE_LINES_OWN_EXAMPLE, "s-2881-gate-example")

    assert [row["text"] for row in stored] == ["call mom"]
    assert stored[0]["reminder_date"] == SUNDAY + timedelta(hours=2)
    assert out.message.startswith("Reminder saved: **call mom** (scheduled for in 2 hours).")


# --- the line and the helper ----------------------------------------------------------


def test_the_line_is_cxos_words_and_asks_no_question():
    line = unread_date_statement(f"{UNREAD_TIME_KIND}in 2-3 hours")

    assert line == CXO_LINE.format(token="in 2-3 hours")
    assert "?" not in line
    assert THE_LINES_OWN_EXAMPLE in line


def test_a_written_date_still_gets_its_own_line():
    assert 'I couldn\'t read "12/30" as a date.' in unread_date_statement("12/30")


@pytest.mark.parametrize(
    "message, phrase",
    UNREAD
    + [
        ("call mom in 2–3 hours", "in 2–3 hours"),
        ("call mom in 2-3 hrs.", "in 2-3 hrs"),
        ("call mom in a few minutes", "in a few minutes"),
        ("call mom in half an hour", "in half an hour"),
        ("call mom in 1.5 hours", "in 1.5 hours"),
        # As it falls: the reader reads no weeks today, so a plain week amount asks.
        ("call mom in 3 weeks", "in 3 weeks"),
        ("In 2-3 hours, call mom", "In 2-3 hours"),
    ],
)
def test_what_counts_as_an_unread_amount(message, phrase):
    assert unread_time_amount(message) == phrase


@pytest.mark.parametrize(
    "message",
    [
        "call mom in 2 hours",
        "call mom in two hours",
        "call mom in an hour",
        "call mom in 30 minutes",
        "call mom in 5 days",
        "call mom in the morning",
        "call mom tomorrow at 3pm",
        "call mom",
        "check in with mom",
        # As they fall (Arch): an amount that does not follow "in" directly is not found.
        "put the cake in for 2 hours",
        "check in with 2 hours of notes",
        "",
    ],
)
def test_what_does_not(message):
    assert unread_time_amount(message) is None


def test_the_helper_defers_to_the_reader(monkeypatch):
    """Arch: when the reader learns a form, the helper lets it through with no edit."""
    assert unread_time_amount("call mom in 2-3 hours") == "in 2-3 hours"
    monkeypatch.setattr(
        temporal_utils, "read_time_expression", lambda text, tz=None: (SUNDAY, "learned")
    )

    assert unread_time_amount("call mom in 2-3 hours") is None


def test_a_written_date_is_looked_for_first():
    assert unread_when("call mom on 12/30 in 2-3 hours") == "12/30"
    assert unread_when("call mom in 2-3 hours") == f"{UNREAD_TIME_KIND}in 2-3 hours"
    assert unread_when("call mom in 2 hours") is None


def test_the_marker_carries_the_kind_and_is_taken_off_for_a_person():
    unread = temporal_utils.parse_reminder_time("call mom in 2-3 hours", PACIFIC)

    assert unread == (None, "unread-date:time:in 2-3 hours")
    assert temporal_utils.parse_reminder_time("call mom in 2-3 hours at 3pm", PACIFIC) == unread
    assert temporal_utils.label_as_written(unread[1]) == "in 2-3 hours"
    assert temporal_utils.label_as_written("unread-date:12/30") == "12/30"
