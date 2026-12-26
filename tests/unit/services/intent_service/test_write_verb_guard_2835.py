"""Issues 2835 and 2841: a write verb with no noun never reaches the conversation model.

Served on beta b08a72ade0 (2026-12-25): ``clear buff the aurora`` was answered "cleared"
by the conversation model while the stored row was unchanged. The trace named the path:
the router answers "clarify", and the classifier's own action name then picks who
replies.

Arch (decisions.log, 2026-12-25 13:29): a guard only where no handler owns the turn,
the conversation-model entry and the generic unwired decline. First word in a closed
verb set, no domain noun, CXO's fixed line, no model, no write.

CXO (mails 01MAQH49K0HCQXTWZHA63JXVFS, 01MAQH5KZW48RND6WKYE7XHGZA,
01MAQHWRS13PBHW792K9P2S6EZ): the line; "I haven't changed anything" is true by
construction; the guard must not catch ``clear my to-dos`` or ``clear my to-do
<title>``; ``complete`` stays out; ``remove`` and a reminder example wait for a router
read.
"""

from unittest.mock import patch

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentService
from services.intent_service import conversational_floor as cf
from services.intent_service import inversion_live as il
from services.intent_service import write_verb_guard as wg
from services.shared_types import IntentCategory


class _Model:
    """Stands in for the model client and counts calls."""

    def __init__(self):
        self.calls = 0

    async def complete(self, **kwargs):
        self.calls += 1
        return "Done, I've cleared that for you."


def _clarify():
    return il.LiveRouteProvenance(routed_live=False, reason="router_clarify", confidence=0.4)


def _ctx(message):
    return cf.FloorContext(user_message=message, session_id="sess-2835", user_id=None)


@pytest.fixture(autouse=True)
def _clean():
    il.publish_live_route_provenance(None)
    yield
    il.publish_live_route_provenance(None)


# --- the words ----------------------------------------------------------------------


def test_the_line_is_cxos_and_names_only_the_verb():
    assert wg.WRITE_VERB_NO_NOUN_LINE == (
        'I haven\'t changed anything. Say what to {verb}, like "{verb} the dentist to-do".'
    )
    assert wg.WRITE_VERB_NO_NOUN_LINE.format(verb="clear") == (
        'I haven\'t changed anything. Say what to clear, like "clear the dentist to-do".'
    )


def test_the_verb_set_is_closed_and_holds_only_what_is_measured():
    # ``remove`` joins after its example is read on the router; ``complete`` was
    # routed in the served reads and stays out (CXO).
    assert wg.WRITE_VERBS == frozenset({"clear", "delete"})


# --- the decision function ----------------------------------------------------------


@pytest.mark.parametrize(
    "message,verb",
    [
        ("clear buff the aurora", "clear"),
        ("delete buff the aurora", "delete"),
        ("Delete quill the ferret.", "delete"),
        ("CLEAR  mend the glimmer!", "clear"),
        ("delete everything", "delete"),
    ],
)
def test_a_write_verb_and_a_title_with_no_noun_is_read(message, verb):
    assert wg.write_verb_without_noun(message) == verb


@pytest.mark.parametrize(
    "message",
    [
        # CXO's condition: a noun means the bulk shape or the pick, never this guard.
        "clear my to-dos",
        "clear my to-do mend the glimmer",
        "clear my todos",
        "delete the quill the ferret to-do",
        "delete the hydrate reminder",
        "clear the call mom reminder",
        "delete my project Harbor",
        "delete this conversation",
        "delete the notes document",
        "clear my list",
        "delete item 3",
        # the verb is not the first word
        "please clear buff the aurora",
        "can you delete buff the aurora",
        "buff the aurora",
        # verbs outside the closed set
        "remove buff the aurora",
        "complete mend the glimmer",
        "cancel buff the aurora",
        "cleared buff the aurora",
        # nothing after the verb
        "clear",
        "delete.",
        "",
        None,
    ],
)
def test_everything_else_is_not_the_guards(message):
    assert wg.write_verb_without_noun(message) is None


def test_the_guard_needs_the_router_to_have_answered_clarify():
    assert wg.write_verb_guard_line("clear buff the aurora") is None  # no record
    for reason in ("router_none", "router_refused", "router_error", "sub_threshold"):
        il.publish_live_route_provenance(
            il.LiveRouteProvenance(routed_live=False, reason=reason, confidence=0.95)
        )
        assert wg.write_verb_guard_line("clear buff the aurora") is None, reason
    il.publish_live_route_provenance(
        il.LiveRouteProvenance(routed_live=True, reason="router_clarify", confidence=0.95)
    )
    assert wg.write_verb_guard_line("clear buff the aurora") is None  # a routed turn
    il.publish_live_route_provenance(_clarify())
    assert wg.write_verb_guard_line("clear buff the aurora") == (
        'I haven\'t changed anything. Say what to clear, like "clear the dentist to-do".'
    )
    assert il.peek_live_route_provenance() is not None  # a peek, never a take


# --- the conversation-model entry ---------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("verb", ["clear", "delete"])
async def test_the_floor_answers_in_code_and_never_calls_the_model(verb):
    model = _Model()
    floor = cf.ConversationalFloor(llm_client=model, system_prompt_base="base")
    il.publish_live_route_provenance(_clarify())
    out = await floor.respond(_ctx(f"{verb} buff the aurora"))
    assert out.message == (
        f'I haven\'t changed anything. Say what to {verb}, like "{verb} the dentist to-do".'
    )
    assert model.calls == 0  # "I haven't changed anything" is true by construction
    assert out.floor_hit is True
    assert "cleared" not in out.message and "deleted" not in out.message.lower()


def test_the_guard_runs_before_anything_the_floor_reads_or_sends():
    import inspect

    src = inspect.getsource(cf.ConversationalFloor.respond)
    assert src.index("write_verb_guard_line(") < src.index("with_shown_list_view(")
    assert src.index("write_verb_guard_line(") < src.index("_get_system_prompt(")


# --- the generic unwired decline ----------------------------------------------------


@pytest.fixture
def intent_service():
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            return IntentService()


def _unwired(message, action="purge_aurora"):
    return Intent(
        category=IntentCategory.EXECUTION,
        action=action,
        context={"original_message": message},
    )


@pytest.mark.asyncio
async def test_the_generic_decline_gives_way_to_the_line(intent_service):
    il.publish_live_route_provenance(_clarify())
    result = await intent_service._handle_execution_intent(
        _unwired("delete buff the aurora"), workflow=None, session_id="s-2835", user_id="u-1"
    )
    assert result.message == (
        'I haven\'t changed anything. Say what to delete, like "delete the dentist to-do".'
    )
    assert result.success is True
    assert result.workflow_id is None  # no handler ran


@pytest.mark.asyncio
async def test_the_generic_decline_stands_when_the_router_did_not_clarify(intent_service):
    result = await intent_service._handle_execution_intent(
        _unwired("delete buff the aurora"), workflow=None, session_id="s-2835", user_id="u-1"
    )
    assert "I haven't changed anything" not in result.message
    assert "didn't recognize" in result.message.lower()


@pytest.mark.asyncio
async def test_the_generic_decline_stands_when_a_noun_is_named(intent_service):
    il.publish_live_route_provenance(_clarify())
    result = await intent_service._handle_execution_intent(
        _unwired("delete my project Harbor"), workflow=None, session_id="s-2835", user_id="u-1"
    )
    assert "I haven't changed anything" not in result.message


@pytest.mark.asyncio
async def test_a_curated_decline_still_wins(intent_service):
    from services.intent_service.unwired_writes import UNWIRED_WRITE_DECLINES

    action = sorted(UNWIRED_WRITE_DECLINES)[0]
    il.publish_live_route_provenance(_clarify())
    result = await intent_service._handle_execution_intent(
        _unwired("delete buff the aurora", action=action),
        workflow=None,
        session_id="s-2835",
        user_id="u-1",
    )
    assert "I haven't changed anything" not in result.message
