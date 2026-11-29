"""The floor logs which model answered (Arch, mail 01M8JMHDR6, 2026-11-28).

On 11-28 a rerun measured a prompt no tester is served, and nothing a seat could read
said which model had answered a served floor turn. ``respond`` now hands the client its
``served`` capture (#1620) and logs the provider and the model, and nothing else.

Layer: ``ConversationalFloor.respond`` with a stand-in client. Not a model call.
"""

import pytest

from services.intent_service import conversational_floor as floor_module
from services.intent_service.conversational_floor import ConversationalFloor, FloorContext

SECRET_PROMPT = "the person's own words 7f3a"
SECRET_REPLY = "the model's reply 91bc"


class _Client:
    def __init__(self):
        self.kwargs = None

    async def complete(self, **kwargs):
        self.kwargs = kwargs
        kwargs["served"]["provider"] = "anthropic"
        kwargs["served"]["model"] = "claude-sonnet-4-6"
        return SECRET_REPLY


@pytest.mark.asyncio
async def test_the_floor_logs_the_provider_and_model_and_no_content(monkeypatch):
    seen = []

    class _Log:
        def info(self, event, **kw):
            seen.append((event, kw))

        def __getattr__(self, name):
            return lambda *a, **k: None

    monkeypatch.setattr(floor_module, "logger", _Log())
    client = _Client()
    floor = ConversationalFloor(llm_client=client, system_prompt_base="BASE")
    ctx = FloorContext(
        user_message=SECRET_PROMPT,
        session_id="s-model-log",
        intent_category="GUIDANCE",
        intent_action="get_contextual_guidance",
    )
    await floor.respond(ctx)
    assert isinstance(client.kwargs["served"], dict)
    lines = [kw for event, kw in seen if event == "floor_reply_served_model"]
    assert lines == [
        {
            "provider": "anthropic",
            "model": "claude-sonnet-4-6",
            "intent_category": "GUIDANCE",
            "intent_action": "get_contextual_guidance",
            "session_id": "s-model-log",
        }
    ]
    assert SECRET_PROMPT not in repr(lines) and SECRET_REPLY not in repr(lines)
