"""Issue 2746 part 1: a question released by a second unresolved answer says so.

Served on beta 2026-12-20 (Web's reads): after two answers a pending question could not
bind, the question was dropped silently and the fresh turn's reply read as if it were
still open.

Arch (mail 01MAB3Y0PWM4JQH5KZDFK2J6R0, 01MAB5C8W2WWF34AA3EZZ4C7WS), CXO (mail
01MAB4J49X742JB25CXJMGRFY1, 01MAB59GH8YZG3SXK11G1F8BT0), HOST (mail
01MAB4T2SSSCKK4DK5ZFD2VGS2):

- one line, CXO's words, its own paragraph in front of the fresh turn's reply;
- only for this kind of release: not a command that claims the turn, not a decline;
- said only when the turn is positively known not to have written and nothing is armed.
  A false "Nothing has been changed" is the one wrong outcome, so everything unknown is
  silence;
- the mark is the fact only (no kind, title or id) and lives for one turn.
"""

import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.intent_service import conversation_context as cc
from services.intent_service import released_question as rq
from services.intent_service.conversation_context import LastOffer, get_or_create_context
from services.intent_service.floor_write_ask import FLOOR_WRITE_MARK_KEY
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.shared_types import EffectClass
from tests.unit.services.intent_service import test_todo_list_ordinals_2219 as h
from tests.unit.services.intent_service.test_todo_list_ordinals_2219 import (  # noqa: F401 fixtures
    _fresh_context,
    _no_router,
    handlers,
    intent_service,
    rows,
    service,
    store,
)

LINE = "I've let that question go. Nothing has been changed."
SID = "sess-2746"
USER = "5b0c2a1e-2746-4c1d-9a55-0f0e2746aaaa"
REPLY = "You have 2 open to-dos. Here they are:\n1. a\n2. b"

READ_OP = {"category": "query", "action": "list_todos_query"}
FLOOR = {"category": "conversation", "action": "chat", "floor_hit": True}

REPO_ROOT = Path(__file__).resolve().parents[4]


@pytest.fixture(autouse=True)
def _clean():
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    from services.intent_service.floor_write_ask import take_marked_this_turn

    cc._conversation_contexts.clear()
    rq.take_released()
    take_marked_this_turn()
    yield
    cc._conversation_contexts.clear()
    rq.take_released()
    take_marked_this_turn()


class _Offers:
    """The pending-offer store's read side, with the real signature."""

    def __init__(self, offer=None, raises=False):
        self.offer, self.raises = offer, raises

    def peek_pending_offer(self, session_id, user_id=None):
        if self.raises:
            raise RuntimeError("store unavailable")
        return self.offer


def _svc(offer=None, raises=False):
    return SimpleNamespace(workflow_offer_service=_Offers(offer, raises))


def _apply(intent_data, *, released=True, svc=None, session=SID, message=REPLY):
    if released:
        rq.note_released()
    result = SimpleNamespace(message=message, intent_data=intent_data)
    rq.apply_release_line(svc or _svc(), result, session, USER)
    return result.message


# ── the words ──


def test_the_line_is_cxos_words():
    assert rq.RELEASE_LINE == LINE


def test_the_ops_these_pins_use_are_what_the_registry_says():
    rail = get_action_workflows()
    assert rail["list_todos_query"].effect is EffectClass.READ
    for write in ("complete_todo", "delete_todo", "set_clear_preference_done"):
        assert rail[write].effect is not EffectClass.READ
    assert "chat" not in rail and "remember_preference" not in rail


# ── said: a release, a known read, nothing armed ──


@pytest.mark.parametrize("intent_data", [READ_OP, FLOOR], ids=["registered read", "the floor"])
def test_the_line_goes_in_front_as_its_own_paragraph(intent_data):
    assert _apply(intent_data) == f"{LINE}\n\n{REPLY}"


def test_no_release_no_line():
    assert _apply(READ_OP, released=False) == REPLY
    assert _apply(FLOOR, released=False) == REPLY


def test_the_mark_lives_for_one_turn():
    assert _apply(READ_OP).startswith(LINE)
    assert _apply(READ_OP, released=False) == REPLY  # the next turn: nothing left to read


def test_a_turn_that_may_not_say_it_still_clears_the_mark():
    assert _apply({"category": "execution", "action": "complete_todo"}) == REPLY
    assert _apply(READ_OP, released=False) == REPLY


# ── not said: the turn wrote, or may have ──


@pytest.mark.parametrize(
    "intent_data",
    [
        {"category": "execution", "action": "complete_todo"},
        {"category": "execution", "action": "list_todos_query"},  # execution, whatever the op
        {"category": "conversation", "action": "complete_todo"},  # a registered write
        {"category": "query", "action": "delete_todo"},
        {"category": "conversation", "action": "complete_todo", "floor_hit": True},
        {"category": "query", "action": "something_the_rail_does_not_know"},
        {"category": "query"},
        {},
        None,
    ],
    ids=[
        "execution write",
        "execution category",
        "registered write",
        "registered delete",
        "registered write named on a floor turn",
        "unregistered, off the floor",
        "no action",
        "empty",
        "no intent data",
    ],
)
def test_no_line_unless_the_turn_is_known_to_be_a_read(intent_data):
    assert _apply(intent_data) == REPLY


@pytest.mark.parametrize(
    "intent_data",
    [
        {"category": "learning", "action": "set_clear_preference_done"},
        {"category": "conversation", "action": "change_remembered_preference"},
        {"category": "learning", "action": "remember_preference"},
    ],
    ids=["a registered preference set", "a registered preference change", "an unregistered store"],
)
def test_remember_that_i_prefer_mornings_after_a_release_gets_no_line(intent_data):
    """Arch's named case: a preference store can sit outside the execution category.
    However the turn is filed, a store is never called a read."""
    assert _apply(intent_data) == REPLY


# ── not said: something is armed, or that cannot be read ──


def test_no_line_when_a_question_is_armed_at_the_end_of_the_turn():
    armed = _svc(offer={"pending_action": {"kind": "delete_todo_pick_question"}})
    assert _apply(READ_OP, svc=armed) == REPLY
    assert _apply(FLOOR, svc=armed) == REPLY


def test_no_line_when_the_last_offer_rail_is_armed():
    get_or_create_context(SID, user_id=USER).last_offer = LastOffer(
        offer_type="list_todos", continuation_hint="show the list"
    )
    assert _apply(FLOOR) == REPLY


def test_no_line_on_a_turn_carrying_the_floor_category_write_mark():
    context = get_or_create_context(SID, user_id=USER)
    context.add_turn(message="complete the second one")
    context.turns[-1].intent = SimpleNamespace(context={FLOOR_WRITE_MARK_KEY: True})
    assert _apply(FLOOR) == REPLY


def test_no_line_on_a_turn_marked_as_a_floor_category_write_this_turn():
    """Arch's condition (mail 01MAB7WRS21A7V9QAW4WC57YSD): the mark is read from THIS
    turn. The in-flight turn's record holds no intent off the floor path, so a mark set
    on the classified intent alone must still silence the line."""
    from services.intent_service.floor_write_ask import mark_floor_category_write

    intent = SimpleNamespace(context={})
    mark_floor_category_write(intent)
    assert intent.context[FLOOR_WRITE_MARK_KEY] is True
    assert get_or_create_context(SID, user_id=USER).turns == []  # nothing on the record
    assert _apply(FLOOR) == REPLY
    assert _apply(READ_OP) == f"{LINE}\n\n{REPLY}"  # the next turn is its own


def test_no_line_when_the_result_says_the_turn_was_a_floor_category_write():
    """The rail stamps a marked turn's result (``floor_category_write``); that alone
    silences the line, whatever category and action the result reports."""
    assert _apply({**FLOOR, FLOOR_WRITE_MARK_KEY: True}) == REPLY
    assert _apply({**READ_OP, FLOOR_WRITE_MARK_KEY: True}) == REPLY


def test_the_write_mark_is_cleared_by_a_turn_that_released_nothing():
    from services.intent_service.floor_write_ask import (
        mark_floor_category_write,
        take_marked_this_turn,
    )

    mark_floor_category_write(SimpleNamespace(context={}))
    assert _apply(FLOOR, released=False) == REPLY
    assert take_marked_this_turn() is False
    assert _apply(FLOOR) == f"{LINE}\n\n{REPLY}"


def test_the_chat_turn_marks_through_the_one_function_that_records_it():
    """The main path marks with ``mark_floor_category_write`` and nothing else, so the
    turn's own record is always set with the mark."""
    src = (REPO_ROOT / "services/intent/intent_service.py").read_text()
    assert src.count("mark_floor_category_write(intent)") == 1
    assert "FLOOR_WRITE_MARK_KEY" not in src


def test_no_line_when_what_is_armed_cannot_be_read():
    assert _apply(READ_OP, svc=SimpleNamespace()) == REPLY  # no offer store
    assert _apply(READ_OP, session=None) == REPLY
    assert _apply(READ_OP, session="") == REPLY


def test_a_failing_read_says_nothing_and_never_raises():
    assert _apply(READ_OP, svc=_svc(raises=True)) == REPLY
    assert _apply(READ_OP, released=False) == REPLY  # and the mark is gone


# ── the release sites: a second unresolved answer notes it, nothing else does ──

_Q = '"review prs" is on your list 3 times. Complete one, or all 3?'


async def _ask(handlers, store):
    await h._show(handlers)
    out = await h._complete(handlers, store, 3)
    assert out[0] == _Q


@pytest.mark.asyncio
async def test_the_one_or_all_question_notes_its_release_on_the_second_miss_only(
    handlers, store, service, intent_service
):
    await _ask(handlers, store)
    first = await h._answer("the newest one", intent_service, store)
    assert first["message"] == _Q
    assert rq.take_released() is False  # a re-ask is not a release
    assert await h._answer("the newest one", intent_service, store) is None
    assert rq.take_released() is True
    assert service.completed_ids == []


@pytest.mark.asyncio
async def test_a_decline_of_the_one_or_all_question_notes_nothing(
    handlers, store, service, intent_service
):
    await _ask(handlers, store)
    await h._answer("never mind", intent_service, store)
    assert rq.take_released() is False


@pytest.mark.asyncio
async def test_an_answer_that_binds_notes_nothing(handlers, store, service, intent_service):
    await _ask(handlers, store)
    await h._answer("one", intent_service, store)
    assert len(service.completed_ids) == 1
    assert rq.take_released() is False


_RELEASE_LOG = re.compile(r'logger\.info\(\s*"(\w*_release(?:d)?_after_reask)"')
# The delete kind choice says its own decline line on a second miss and returns it, so
# the message is not routed fresh and there is no silent release to announce.
_SAYS_ITS_OWN_LINE = {"delete_kind_choice_release_after_reask"}


def test_every_second_miss_release_in_the_code_notes_it():
    """Each handler logs ``*_release_after_reask`` at the moment it gives a question up
    after two unresolved answers. The mark is set at that same place, so a new release
    site cannot be added without it."""
    found = {}
    for path in sorted((REPO_ROOT / "services").rglob("*.py")):
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines):
            m = _RELEASE_LOG.search(line)
            if not m:
                continue
            following = next(x.strip() for x in lines[i + 1 :] if x.strip())
            found.setdefault(m.group(1), []).append(following.startswith("note_released()"))
    assert set(found) == {
        "clear_todos_verb_question_released_after_reask",
        "complete_todo_pick_multi_release_after_reask",
        "delete_todo_pick_collision_release_after_reask",
        "delete_todo_pick_release_after_reask",
        "grouped_confirm_ordinal_release_after_reask",
        "reminder_clear_pick_target_release_after_reask",
        "todo_group_line_release_after_reask",
        "delete_kind_choice_release_after_reask",
    }
    for event, noted in found.items():
        assert all(noted) is (event not in _SAYS_ITS_OWN_LINE), event
    assert len(found["todo_group_line_release_after_reask"]) == 2


def test_the_mark_carries_the_fact_only():
    """HOST's line: no kind, no title, no id. The note takes no argument at all."""
    import inspect

    assert list(inspect.signature(rq.note_released).parameters) == []
    assert list(inspect.signature(rq.note_ends_in_code).parameters) == []
    assert rq.take_released() is False


# ── the turn itself: the reply the person sees is the reply that is stored ──


class TestTheTurn:
    async def _turn(self, intent_data, *, release, offer=None, message=REPLY):
        import services.configuration.personalization_service as ps
        from services.intent.intent_service import IntentService

        svc = IntentService.__new__(IntentService)
        svc.conversation_manager = None
        svc.logger = MagicMock()
        svc.workflow_offer_service = _Offers(offer)

        async def internal(**_kwargs):
            if release:  # what a handler does on its second miss, inside the turn
                rq.note_released()
            return SimpleNamespace(
                success=True,
                message=message,
                intent_data=intent_data,
                requires_clarification=False,
                error=None,
                error_type=None,
            )

        svc._process_intent_internal = internal
        svc._observe_action_verb = MagicMock()
        svc._record_session_activity = AsyncMock()
        svc._save_conversation_turn = AsyncMock()
        fake_ps = SimpleNamespace(maybe_consume_first_response_notice=AsyncMock(return_value=None))
        with (
            patch(
                "services.intent_service.todo_handlers.TodoIntentHandlers.get_due_reminder_rows",
                AsyncMock(return_value=[]),
            ),
            patch.object(ps, "personalization_service", fake_ps),
        ):
            result = await svc.process_intent("the newest one", session_id=SID, user_id=USER)
        saved = svc._save_conversation_turn.call_args.kwargs["assistant_response"]
        return result.message, saved

    @pytest.mark.asyncio
    @pytest.mark.parametrize("intent_data", [READ_OP, FLOOR], ids=["registered read", "floor"])
    async def test_a_release_then_a_read_says_the_line_and_stores_it(self, intent_data):
        shown, saved = await self._turn(intent_data, release=True)
        assert shown == f"{LINE}\n\n{REPLY}"
        assert saved == shown

    @pytest.mark.asyncio
    async def test_a_turn_with_no_release_is_unchanged(self):
        shown, saved = await self._turn(FLOOR, release=False)
        assert shown == REPLY and saved == REPLY

    @pytest.mark.asyncio
    async def test_a_release_then_a_write_says_nothing(self):
        shown, saved = await self._turn(
            {"category": "execution", "action": "complete_todo"}, release=True
        )
        assert shown == REPLY and saved == REPLY

    @pytest.mark.asyncio
    async def test_a_release_then_a_fresh_question_says_nothing(self):
        shown, _saved = await self._turn(
            READ_OP, release=True, offer={"pending_action": {"kind": "destructive_confirm"}}
        )
        assert shown == REPLY

    @pytest.mark.asyncio
    async def test_the_mark_does_not_reach_the_next_turn(self):
        await self._turn({"category": "execution", "action": "complete_todo"}, release=True)
        shown, _saved = await self._turn(FLOOR, release=False)
        assert shown == REPLY
