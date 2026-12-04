"""Issue 2513 finding 2 (Arch's rule, CXO's bar, 2026-12-04): a completion binds firmly
only when the PERSON'S OWN MESSAGE contains the whole stored title.

Served on beta 1804c804d2 (Web): ``mark the room done`` completed "zz book the room"
at once on Anthropic. The router sees stored titles in its context and passed the whole
one, so 2506's rule (ask when the router's name is only part of a title) never fired.
It was the right todo. 2506 was the wrong-expansion case of the same move, and the same
typed words gave a confirm or none depending on what the router did with them.

The rule compares two strings code already holds. It only adds confirms: ordinals,
ranges and an answer to a confirm are untouched.
"""

from uuid import uuid4

import pytest

from services.intent_service.todo_handlers import (
    _norm_for_containment,
    resolve_router_targets,
)
from tests.unit.services.intent_service.test_partial_match_confirms_2506 import (
    TestOneLooselyBoundItemAsksFirst as _Fixtures,
)
from tests.unit.services.intent_service.test_partial_match_confirms_2506 import _intent, _todo

ROOM = "zz book the room"
FLORIST = "call the florist"


@pytest.fixture
def two():
    return [_todo(ROOM), _todo(FLORIST)]


class TestTheResolver:
    def test_a_title_the_message_does_not_contain_is_loose(self, two):
        loose: set = set()
        picked, unresolved = resolve_router_targets(
            [f"name:{ROOM}"], two, loose=loose, said="mark the room done"
        )
        assert [t.text for t in picked] == [ROOM] and not unresolved
        assert loose == {two[0].id}

    @pytest.mark.parametrize(
        "said",
        [
            f"mark {ROOM} done",
            f"Mark ZZ Book The Room done",
            f"please   mark  zz book   the room  as done when you can",
            f'could you tick off "{ROOM}" for me, I did it this morning',
        ],
    )
    def test_a_title_the_message_contains_is_firm(self, two, said):
        """The whole title, in any case and spacing, alone or inside a longer sentence."""
        loose: set = set()
        resolve_router_targets([f"name:{ROOM}"], two, loose=loose, said=said)
        assert loose == set()

    def test_the_words_in_another_order_are_not_the_title(self, two):
        """CXO's extra case, pinned as the rule reads today: "mark the florist call
        done" holds every word of "call the florist" but not the title. It asks."""
        loose: set = set()
        resolve_router_targets(
            [f"name:{FLORIST}"], two, loose=loose, said="mark the florist call done"
        )
        assert loose == {two[1].id}

    def test_positions_are_never_loose_whatever_the_message_says(self, two):
        loose: set = set()
        resolve_router_targets(
            ["1", "last"], two, ordinal_candidates=two, loose=loose, said="finish those"
        )
        assert loose == set()

    def test_a_caller_that_passes_no_message_gets_the_2506_rule_unchanged(self, two):
        loose: set = set()
        resolve_router_targets([f"name:{ROOM}"], two, loose=loose)
        assert loose == set()

    def test_curly_quotes_and_case_are_normalised_and_no_word_is_dropped(self):
        assert _norm_for_containment("  Don’t  FORGET “the  Plan” ") == 'don\'t forget "the plan"'


class TestTheCompletionTurn:
    """The fixtures are 2506's (a handler over two todos, a recording offer store),
    taken by name so that file's own tests are not collected a second time here."""

    handlers = _Fixtures.handlers
    offers = _Fixtures.offers
    session_ctx = _Fixtures.session_ctx

    @pytest.mark.asyncio
    async def test_the_served_sentence_now_asks_and_changes_nothing(
        self, handlers, offers, session_ctx, two
    ):
        msg, armed = await handlers.handle_complete_todo_targets(
            _intent("mark the room done", [f"name:{ROOM}"]), "s1", uuid4(), offers, "u"
        )
        assert armed is True
        assert msg == f'Mark "{ROOM}" as done? (yes/no)'
        handlers.todo_service.complete_todo.assert_not_awaited()
        offers.set_pending_offer.assert_called_once()

    @pytest.mark.asyncio
    async def test_the_same_ask_with_the_whole_title_completes_at_once(
        self, handlers, offers, session_ctx, two
    ):
        msg, armed = await handlers.handle_complete_todo_targets(
            _intent(f"mark {ROOM.upper()} done", [f"name:{ROOM}"]), "s1", uuid4(), offers, "u"
        )
        assert armed is False and "?" not in msg
        handlers.todo_service.complete_todo.assert_awaited_once()
        offers.set_pending_offer.assert_not_called()
