"""Issue 2854: a complete acts on a lone row only when it is firmly bound.

Arch's ruling (2026-12-26, mail 01MAT2H9PREXJ8PH61RMEDXW9B), PPM's product call (b)
and CXO's words: on both roads, one row completes at once only when it is bound by a
line number on a list the person was shown, or by the exact tier (the meaningful words
named equal the title's). Any other single match asks first with the one-item confirm.
A number with no list shown binds nothing.

The three probes of 2026-12-26 are pinned on the classifier's road (no router
arguments) and on the router's road (targets named).

Concept: docs/internal/architecture/current/intent-routing-stack.md
"""

import pytest

from services.intent_service import todo_handlers
from services.intent_service.reminder_copy import NO_LIST_OPENING
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _classified,
    _session,
    _show_the_list,
    service,
    todos,
)

ASK_DOMAIN = 'Mark "renew the domain" as done? (yes/no)'
ASK_VENUE = 'Mark "book the venue" as done? (yes/no)'

ROADS = ["classifier", "router"]


async def _say(service, session_id, message):
    return await service.process_intent(message=message, session_id=session_id, user_id=_USER)


def _turn(monkeypatch, service, message, road, target):
    """Fix the turn: the classifier names complete_todo; on the router road it also
    carries the router's target."""
    _classified(
        monkeypatch,
        service,
        message,
        router_targets=[target] if road == "router" else None,
        action="complete_todo",
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("road", ROADS)
@pytest.mark.parametrize(
    "message,target,ask,title",
    [
        ("mark the domain invoice as done", "name:domain invoice", ASK_DOMAIN, "renew the domain"),
        ("complete the venue deposit", "name:venue deposit", ASK_VENUE, "book the venue"),
        # Arch's own example: one word of the title is a subset, and still a guess.
        ("mark the domain as done", "name:domain", ASK_DOMAIN, "renew the domain"),
    ],
)
async def test_a_loose_match_asks_and_completes_nothing_before_the_yes(
    monkeypatch, service, todos, road, message, target, ask, title
):
    sid = _session()
    _turn(monkeypatch, service, message, road, target)
    out = await _say(service, sid, message)
    assert out.message == ask
    assert todos["completed"] == []
    out = await _say(service, sid, "yes")
    assert todos["completed"] == [title]
    assert out.message == f'Marked "{title}" as done.'


@pytest.mark.asyncio
@pytest.mark.parametrize("road", ROADS)
async def test_a_no_completes_nothing_and_says_so(monkeypatch, service, todos, road):
    sid = _session()
    message = "mark the domain invoice as done"
    _turn(monkeypatch, service, message, road, "name:domain invoice")
    assert (await _say(service, sid, message)).message == ASK_DOMAIN
    out = await _say(service, sid, "no")
    assert todos["completed"] == []
    assert out.message == 'Okay — I won\'t mark "renew the domain" done. Nothing has been changed.'


@pytest.mark.asyncio
@pytest.mark.parametrize("road", ROADS)
@pytest.mark.parametrize("message", ["complete to-do 2", "mark 2 as done"])
async def test_a_number_with_no_list_shown_completes_nothing(
    monkeypatch, service, todos, road, message
):
    """The number points at nothing the person saw. The reply shows the list,
    numbered, and nothing is completed."""
    sid = _session()
    _turn(monkeypatch, service, message, road, "2")
    out = await _say(service, sid, message)
    assert todos["completed"] == []
    assert out.message.startswith(NO_LIST_OPENING.format(plural="to-dos"))
    assert '1. "urgent task"' in out.message and '2. "renew the domain"' in out.message


@pytest.mark.asyncio
@pytest.mark.parametrize("road", ROADS)
@pytest.mark.parametrize(
    "message,target",
    [
        ("mark renew the domain as done", "name:renew the domain"),
        ("complete Renew the Domain!", "name:Renew the Domain!"),
    ],
)
async def test_an_exact_title_completes_at_once(monkeypatch, service, todos, road, message, target):
    sid = _session()
    _turn(monkeypatch, service, message, road, target)
    out = await _say(service, sid, message)
    assert todos["completed"] == ["renew the domain"]
    assert not out.message.endswith("(yes/no)")


@pytest.mark.asyncio
@pytest.mark.parametrize("road", ROADS)
@pytest.mark.parametrize(
    "message,target",
    [
        ("complete renew the domain please", "name:renew the domain please"),
        ("mark renew the domain done, thanks", "name:renew the domain, thanks"),
        ("complete renew the domain now", "name:renew the domain now"),
    ],
)
async def test_a_polite_exact_title_completes_at_once(
    monkeypatch, service, todos, road, message, target
):
    """Arch and CXO, 2026-12-26: a person who is polite does not get a question that
    the same message without the closing word skips."""
    sid = _session()
    _turn(monkeypatch, service, message, road, target)
    out = await _say(service, sid, message)
    assert todos["completed"] == ["renew the domain"]
    assert not out.message.endswith("(yes/no)")


@pytest.mark.asyncio
@pytest.mark.parametrize("road", ROADS)
async def test_a_shown_line_number_completes_at_once(monkeypatch, service, todos, road):
    sid = _session()
    _show_the_list(sid, todos)
    message = "complete to-do 2"
    _turn(monkeypatch, service, message, road, "2")
    out = await _say(service, sid, message)
    assert todos["completed"] == ["renew the domain"]
    assert not out.message.endswith("(yes/no)")


@pytest.mark.parametrize(
    "named,title,exact",
    [
        ("renew the domain", "renew the domain", True),
        ("Renew the Domain!", "renew the domain", True),
        ("domain", "renew the domain", False),
        ("domain invoice", "renew the domain", False),
        ("renew the domain today", "renew the domain", False),
        ("", "renew the domain", False),
        # The kind's own noun is not part of the name, unless the title has it.
        ("my hydrate reminder", "hydrate", True),
        ("hydrate reminder", "hydrate reminder", True),
        # A closing word is not part of the name, unless the title has it.
        ("hydrate please", "hydrate", True),
        ("hydrate, thanks", "hydrate", True),
        ("hydrate thank you", "hydrate", True),
        ("hydrate now", "hydrate", True),
        ("my hydrate reminder please", "hydrate", True),
        ("pay rent now", "pay rent now", True),
        ("pay rent", "pay rent now", False),
        ("pay rent please", "pay rent now", False),
        ("hydrate soon", "hydrate", False),
        ("the", "the", True),
        ("the", "a", False),
    ],
)
def test_the_exact_tier_is_word_set_equality(named, title, exact):
    assert todo_handlers.named_title_exactly(named, title) is exact
