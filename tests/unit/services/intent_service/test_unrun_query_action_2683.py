"""Issue 2683: a QUERY turn whose action is in no vocabulary still reaches the floor,
with one directive saying its own lookup did not run.

Arch's ruling B (2026-12-16, mail 01M9ZSQKYZHHQ8C9HRMAJ3430Q): the gather of issue 1570
is unchanged, the floor still answers, and the floor is told that any to-dos in context
are the account's whole pending list, never one project's. Only the QUERY floor site.

Layer: ``IntentService._handle_query_intent`` and ``_handle_analysis_intent`` called
directly, the assembler's gather and the floor's model stubbed, asserting on the
``FloorContext`` handed to the floor and on the context text the floor renders from it.
What a model then writes is not tested here; that is the measured read at the floor.
"""

from __future__ import annotations

import inspect
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentService
from services.intent_service import conversational_floor as cf
from services.intent_service import floored_action_audit as audit
from services.intent_service import unrun_query_action as unrun
from services.intent_service.context_assembler import ContextAssembler
from services.intent_service.conversation_context import clear_context
from services.shared_types import IntentCategory

NOTE = "services.intent_service.floored_action_audit.note_floored_action"
PENDING_TODOS = [
    {"text": "book the venue", "deadline_proximity": "due_today"},
    {"text": "renew the domain", "deadline_proximity": "none"},
]
ASK = "show me the todos in the Launch project"
INVENTED = "list_todos_in_project"
KNOWN_NO_HANDLER = "get_time_info"


def _svc():
    svc = IntentService.__new__(IntentService)
    svc.logger = MagicMock()
    return svc


def _intent(category, action, message, user_id):
    intent = Intent(category=category, action=action, confidence=0.8, original_message=message)
    intent.context = {"user_id": user_id}
    return intent


@pytest.fixture
def captured_floor(monkeypatch):
    captured = []

    async def fake_respond(self, ctx):
        captured.append(ctx)
        return cf.FloorResponse(message="(stubbed floor answer)")

    monkeypatch.setattr(cf.ConversationalFloor, "respond", fake_respond)
    return captured


@pytest.fixture
def gathered(monkeypatch):
    calls = []

    async def fake_gather(self, intent_category, user_id=None, session_id=None, intent_action=None):
        calls.append(intent_action)
        return {"pending_todos": list(PENDING_TODOS), "pending_todo_count": 2}

    monkeypatch.setattr(ContextAssembler, "gather_context", fake_gather)
    monkeypatch.setattr(ContextAssembler, "get_last_provenance", lambda self: {})
    return calls


@pytest.fixture
def noted():
    with patch(NOTE, new=AsyncMock(return_value=None)) as note:
        yield note


def test_the_two_lines_are_cxos_words():
    assert unrun.SCOPED_ASK_LINE == (
        "I didn't look up that project's to-dos. "
        "These are all your pending to-dos, across every project:"
    )
    assert unrun.NO_LIST_LINE == (
        "I didn't look that up, so I can't tell you what's there. "
        "Try asking another way, or tell me which project or list you mean."
    )
    assert unrun.SCOPED_ASK_LINE in unrun.DIRECTIVE
    assert unrun.NO_LIST_LINE in unrun.DIRECTIVE


def test_the_scoped_case_forbids_a_closing_suggestion():
    """Arch 01MA004BAX: the first candidate met every counted row on Anthropic's neutral
    base, and 6 of 6 of its replies then told the person to ask again and said that ask
    would be looked up (dev/2026/12/16/2683-floor/anthropic-neutral.md). The clause that
    stopped it sits in case (1), after the scoped line and before case (2). A later edit
    must not drop it unnoticed."""
    case_1, _, rest = unrun.DIRECTIVE.partition("(2)")
    assert rest, "the directive has no case (2) marker"
    case_1 = case_1[case_1.index("(1)") :]
    assert unrun.SCOPED_ASK_LINE in case_1
    clause = (
        "after it do not suggest another way to ask and do not say that a different "
        "wording or request would find that project's to-dos"
    )
    assert clause in case_1
    assert case_1.index(unrun.SCOPED_ASK_LINE) < case_1.index(clause)
    assert clause not in rest


def test_the_two_names_are_what_the_tests_say_they_are():
    assert audit.outside_vocabulary(INVENTED) is True
    assert audit.outside_vocabulary(KNOWN_NO_HANDLER) is False


def test_the_chat_module_carries_the_markers_own_key():
    """The chat module copies the marker by its literal key (no import there, the
    module is at its line ceiling). The literal and the constant must be one string."""
    source = inspect.getsource(IntentService._handle_unknown_intent)
    assert f'.get("{unrun.MARKER}")' in source
    assert f'"{unrun.MARKER}": True' in source


@pytest.mark.asyncio
class TestTheQuerySite:
    async def test_an_invented_action_reaches_the_floor_with_the_gather_and_the_marker(
        self, captured_floor, gathered, noted
    ):
        sid, uid = str(uuid4()), str(uuid4())
        intent = _intent(IntentCategory.QUERY, INVENTED, ASK, uid)
        result = await _svc()._handle_query_intent(intent, None, sid, uid)
        assert result.success
        ctx = captured_floor[-1]
        assert ctx.domain_context[unrun.MARKER] is True
        assert ctx.domain_context["pending_todos"] == PENDING_TODOS
        assert gathered == [INVENTED]
        noted.assert_awaited_once_with(audit.SITE_QUERY_ACTION, INVENTED, ASK)
        clear_context(sid, uid)

    async def test_a_known_name_with_no_handler_gets_no_marker(
        self, captured_floor, gathered, noted
    ):
        sid, uid = str(uuid4()), str(uuid4())
        intent = _intent(IntentCategory.QUERY, KNOWN_NO_HANDLER, "what time is it?", uid)
        await _svc()._handle_query_intent(intent, None, sid, uid)
        ctx = captured_floor[-1]
        assert unrun.MARKER not in ctx.domain_context
        assert ctx.domain_context["pending_todos"] == PENDING_TODOS
        clear_context(sid, uid)

    async def test_the_unknown_intent_door_alone_sets_no_marker(
        self, captured_floor, gathered, noted
    ):
        """Only the QUERY site marks. A direct floor entry with an invented name (the
        offer-acceptance fallback, the other fall-throughs) is unchanged."""
        sid, uid = str(uuid4()), str(uuid4())
        intent = _intent(IntentCategory.ANALYSIS, "analyze_something_unrailed", "analyze it", uid)
        await _svc()._handle_unknown_intent(intent, None, sid, user_id=uid)
        assert unrun.MARKER not in captured_floor[-1].domain_context
        clear_context(sid, uid)


class TestWhatTheFloorIsTold:
    def _render(self, domain_context):
        return cf.ConversationalFloor()._format_domain_context(domain_context)

    def test_the_directive_comes_before_the_list(self):
        text = self._render(
            {unrun.MARKER: True, "pending_todos": list(PENDING_TODOS), "pending_todo_count": 2}
        )
        assert unrun.DIRECTIVE in text
        assert "PENDING TODOS (2)" in text
        assert text.index(unrun.DIRECTIVE) < text.index("PENDING TODOS (2)")
        assert "book the venue" in text

    def test_no_marker_no_directive(self):
        text = self._render({"pending_todos": list(PENDING_TODOS), "pending_todo_count": 2})
        assert "LOOKUP NOT RUN THIS TURN" not in text
        assert "PENDING TODOS (2)" in text

    def test_the_marker_alone_still_renders_the_directive(self):
        assert unrun.DIRECTIVE in self._render({unrun.MARKER: True})
