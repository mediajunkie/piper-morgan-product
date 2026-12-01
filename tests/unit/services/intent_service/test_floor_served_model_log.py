"""Which model answered a floor reply (Arch, mails 01M8JMHDR6 of 2026-11-28 and
01M8SGX7V7 of 2026-12-01; issue 2476).

On 11-28 a rerun measured a prompt no tester is served, and nothing a seat could read
said which model had answered a served floor turn. ``respond`` hands the client its
``served`` capture (#1620). On 12-01 the line that logged it turned out never to reach
the host: it was an info line under a WARNING root. So:

1. the turn's ``intent_data`` carries ``served_model`` (provider and model only) on
   every floor reply the client answered, for every account, and is absent otherwise;
2. the log line goes through the evidence logger (#2350), with no text, no user id and
   no session id.

Layer: ``ConversationalFloor.respond`` with a stand-in client, and the source text of
the four call sites that build a floor reply's ``intent_data``. Not a model call, not a
served turn.
"""

import inspect
import re

import pytest

from services.infrastructure.logging import evidence as evidence_module
from services.intent_service import conversational_floor as floor_module
from services.intent_service.conversational_floor import (
    ConversationalFloor,
    FloorContext,
    FloorResponse,
)

SECRET_PROMPT = "the person's own words 7f3a"
SECRET_REPLY = "the model's reply 91bc"


class _Client:
    def __init__(self, fill=True, extra=None):
        self.kwargs = None
        self.fill = fill
        self.extra = extra or {}

    async def complete(self, **kwargs):
        self.kwargs = kwargs
        if self.fill:
            kwargs["served"]["provider"] = "anthropic"
            kwargs["served"]["model"] = "claude-sonnet-4-6"
        kwargs["served"].update(self.extra)
        return SECRET_REPLY


def _ctx():
    return FloorContext(
        user_message=SECRET_PROMPT,
        session_id="s-model-log",
        user_id="u-model-log",
        intent_category="GUIDANCE",
        intent_action="get_contextual_guidance",
    )


@pytest.fixture
def evidence_lines(monkeypatch):
    seen = []
    monkeypatch.setattr(evidence_module, "evidence", lambda event, **kw: seen.append((event, kw)))
    return seen


@pytest.mark.asyncio
async def test_the_line_goes_to_the_evidence_logger_with_names_only(evidence_lines, monkeypatch):
    plain = []

    class _Log:
        def info(self, event, **kw):
            plain.append(event)

        def __getattr__(self, name):
            return lambda *a, **k: None

    monkeypatch.setattr(floor_module, "logger", _Log())
    client = _Client()
    await ConversationalFloor(llm_client=client, system_prompt_base="BASE").respond(_ctx())
    assert isinstance(client.kwargs["served"], dict)
    lines = [kw for event, kw in evidence_lines if event == "floor_reply_served_model"]
    assert lines == [
        {
            "provider": "anthropic",
            "model": "claude-sonnet-4-6",
            "intent_category": "GUIDANCE",
            "intent_action": "get_contextual_guidance",
        }
    ]
    # No text, no user id, no session id; and it is no longer a plain info line,
    # which the host's WARNING root would drop.
    assert SECRET_PROMPT not in repr(lines) and SECRET_REPLY not in repr(lines)
    assert "u-model-log" not in repr(lines) and "s-model-log" not in repr(lines)
    assert "floor_reply_served_model" not in plain
    assert "floor_reply_served_model" in evidence_module.EVIDENCE_EVENTS


@pytest.mark.asyncio
async def test_the_response_carries_provider_and_model_and_no_other_key(evidence_lines):
    client = _Client(extra={"request_id": "req-1", "usage": {"input_tokens": 5}})
    response = await ConversationalFloor(llm_client=client, system_prompt_base="BASE").respond(
        _ctx()
    )
    assert response.served_model == {"provider": "anthropic", "model": "claude-sonnet-4-6"}
    assert response.served_model_data() == {
        "served_model": {"provider": "anthropic", "model": "claude-sonnet-4-6"}
    }


@pytest.mark.asyncio
async def test_it_is_absent_when_the_client_did_not_say(evidence_lines):
    """Absent, never null-filled: a reader must not take a null for a model name."""
    response = await ConversationalFloor(
        llm_client=_Client(fill=False), system_prompt_base="BASE"
    ).respond(_ctx())
    assert response.served_model is None
    assert response.served_model_data() == {}


@pytest.mark.parametrize(
    "served",
    [
        None,
        {},
        {"provider": "anthropic"},
        {"model": "claude-sonnet-4-6"},
        {"provider": "", "model": "x"},
        {"provider": None, "model": None},
    ],
)
def test_a_half_filled_capture_is_absent_too(served):
    assert floor_module._served_model(served or {}) is None
    assert FloorResponse(message="m", served_model=None).served_model_data() == {}


def test_every_place_a_floor_reply_becomes_intent_data_adds_the_key():
    """The floor's ``respond`` is called at four sites in the intent service (the
    ethics decline, and the three floor handlers). Each one spreads
    ``served_model_data()`` into the turn's ``intent_data``; a fifth caller that
    forgets it fails here."""
    from services.intent import intent_service

    src = inspect.getsource(intent_service)
    callers = len(re.findall(r"= await floor\.respond\(floor_ctx\)", src))
    spreads = len(re.findall(r"\*\*(?:floor_)?response\.served_model_data\(\)", src))
    assert callers == 4, "a floor caller was added or removed; update this pin with it"
    assert spreads == callers


@pytest.mark.asyncio
async def test_the_guidance_floor_turn_puts_it_in_intent_data(monkeypatch, evidence_lines):
    """One of the four sites, end to end below ``process_intent``: the handler Web's
    milestone turns reach (GUIDANCE, the floor)."""
    from types import SimpleNamespace
    from unittest.mock import patch

    from services.domain.models import Intent
    from services.intent.intent_service import IntentService
    from services.shared_types import IntentCategory

    async def _respond(self, ctx):
        return FloorResponse(
            message="a reply",
            served_model={"provider": "anthropic", "model": "claude-haiku-4-5"},
        )

    monkeypatch.setattr(ConversationalFloor, "respond", _respond)
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            service = IntentService()
    handlers = [
        name
        for name, fn in inspect.getmembers(IntentService, inspect.isfunction)
        if '"category": "GUIDANCE"' in inspect.getsource(fn)
        and "served_model_data" in inspect.getsource(fn)
    ]
    assert len(handlers) == 1, handlers
    intent = Intent(
        category=IntentCategory.GUIDANCE,
        action="get_contextual_guidance",
        original_message="can you set up a milestone?",
        confidence=0.85,
        context={"original_message": "can you set up a milestone?"},
    )
    handler = getattr(service, handlers[0])
    params = inspect.signature(handler).parameters
    kwargs = {}
    for name in params:
        if name == "intent":
            kwargs[name] = intent
        elif name == "session_id":
            kwargs[name] = "s-model-data"
        elif name == "user_id":
            kwargs[name] = None
        elif params[name].default is inspect.Parameter.empty:
            kwargs[name] = SimpleNamespace() if name != "workflow_id" else "wf"
    result = await handler(**kwargs)
    assert result.intent_data["served_model"] == {
        "provider": "anthropic",
        "model": "claude-haiku-4-5",
    }
    assert result.intent_data["floor_hit"] is True
