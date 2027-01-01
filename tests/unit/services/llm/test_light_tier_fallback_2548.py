"""Issue 2548: a key refused the light tier's model gets the model it used before.

PPM's bar (mail 01M96581P8): a cost saving must not break a feature that works for
someone today. Arch's mechanism (mail 01M9659Z0Z): the fallback is DATA
(``TIER_FALLBACK_MODELS``), used by the Anthropic leg only on the provider's not-found or
permission-denied error for the model, once, reserved and settled like any call, logged
with both model names. Never on a timeout, an overload, a 5xx, a rejected key, a rate
limit or the spend cap. The router has no fallback.

LAYER: the Anthropic leg called directly with a stand-in SDK client that raises the SDK's
own error classes. No model call.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import anthropic
import httpx
import pytest
import structlog

from services.llm import spend_cap
from services.llm.clients import LLMClient, _model_unavailable_to_this_key
from services.llm.config import (
    MODEL_CONFIGS,
    PROVIDER_MODELS,
    TIER_FALLBACK_MODELS,
    LLMModel,
    LLMProvider,
    fallback_model_for,
)

HAIKU_55, HAIKU_45 = "claude-haiku-5-5", "claude-haiku-4-5"
TEXT = SimpleNamespace(type="text", text='{"selector": "next"}')
_USAGE = SimpleNamespace(
    input_tokens=10, output_tokens=2, cache_creation_input_tokens=0, cache_read_input_tokens=0
)


def _status_error(cls, status):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls("refused", response=httpx.Response(status, request=request), body=None)


NOT_FOUND = _status_error(anthropic.NotFoundError, 404)
DENIED = _status_error(anthropic.PermissionDeniedError, 403)
OVERLOADED = _status_error(anthropic.InternalServerError, 529)
SERVER_ERROR = _status_error(anthropic.InternalServerError, 500)
BAD_KEY = _status_error(anthropic.AuthenticationError, 401)
RATE_LIMITED = _status_error(anthropic.RateLimitError, 429)
BAD_REQUEST = _status_error(anthropic.BadRequestError, 400)
TIMEOUT = anthropic.APITimeoutError(
    request=httpx.Request("POST", "https://api.anthropic.com/v1/messages")
)


def _leg(refuse_models, error):
    """A stand-in client that raises ``error`` for the models named, else replies."""
    sent = []
    client = MagicMock()
    reply = SimpleNamespace(content=[TEXT], usage=_USAGE)

    def create(**kw):
        sent.append(dict(kw))
        if kw["model"] in refuse_models:
            raise error
        return SimpleNamespace(parse=lambda: reply, retries_taken=0, status_code=200)

    client.messages.with_raw_response.create = create
    return LLMClient.__new__(LLMClient), client, sent


def _config(task="todo_selection", provider=LLMProvider.ANTHROPIC):
    return {
        **MODEL_CONFIGS[task],
        "provider": provider,
        "model": PROVIDER_MODELS[provider.value][MODEL_CONFIGS[task]["model_tier"]],
        "fallback_model": fallback_model_for(provider, task),
        "account_id": "acct-2548",
    }


async def _call(llm, client, config):
    with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
        return await llm._anthropic_complete("p", config)


# --- the data ----------------------------------------------------------------------------


def test_only_anthropics_light_tier_names_a_fallback_and_it_is_haiku_45():
    assert TIER_FALLBACK_MODELS == {"anthropic": {"light": LLMModel.CLAUDE_HAIKU}}
    assert LLMModel.CLAUDE_HAIKU.value == HAIKU_45


def test_the_four_light_tasks_have_the_fallback_and_nothing_else_does():
    have = {
        name
        for name in list(MODEL_CONFIGS) + ["a-name-nobody-listed-2548"]
        if fallback_model_for(LLMProvider.ANTHROPIC, name) is not None
    }
    # Issue 2934: ``project_namer`` is on the light tier, so it has the fallback too.
    # Issue 2810: ``todo_detail_read`` is on the light tier, so it has the fallback too.
    # It is built and tested only; nothing calls it while its ``SERVED`` switch is False.
    assert have == {
        "document_map",
        "document_mode",
        "milestone_resolution",
        "project_namer",
        "todo_detail_read",
        "todo_selection",
    }
    for provider in (LLMProvider.OPENAI, LLMProvider.GEMINI):
        for name in MODEL_CONFIGS:
            assert fallback_model_for(provider, name) is None


def test_the_router_never_falls_back():
    assert fallback_model_for(LLMProvider.ANTHROPIC, "inversion_routing") is None


# --- the refusal that falls back ---------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [NOT_FOUND, DENIED], ids=["not-found", "permission-denied"])
async def test_a_model_this_key_cannot_use_gets_one_call_on_the_fallback_and_an_answer(error):
    llm, client, sent = _leg({HAIKU_55}, error)
    config = _config()
    with structlog.testing.capture_logs() as logs:
        reply = await _call(llm, client, config)
    assert reply == TEXT.text
    assert [s["model"] for s in sent] == [HAIKU_55, HAIKU_45]
    # The second call is the old model's own request: its temperature, no thinking key.
    assert "temperature" not in sent[0] and sent[0]["thinking"] == {"type": "disabled"}
    assert sent[1]["temperature"] == MODEL_CONFIGS["todo_selection"]["temperature"]
    assert "thinking" not in sent[1]
    # The caller reads config["model"] to record who served: the model that answered.
    assert config["model"] == LLMModel.CLAUDE_HAIKU and config["fallback_model"] is None
    events = [e for e in logs if e["event"] == "llm_light_tier_model_fallback"]
    assert len(events) == 1
    assert events[0]["account_id"] == "acct-2548"
    assert events[0]["refused_model"] == HAIKU_55 and events[0]["fallback_model"] == HAIKU_45
    assert events[0]["log_level"] == "warning"
    assert "p" not in [v for k, v in events[0].items() if k not in ("event", "log_level")]


@pytest.mark.asyncio
async def test_both_calls_are_counted_under_a_cap():
    llm, client, sent = _leg({HAIKU_55}, NOT_FOUND)
    with spend_cap.spend_cap(1.00) as cap:
        await _call(llm, client, _config())
    assert cap.calls == 2
    # The refused call keeps its upper estimate (it may have been billed); the fallback
    # is settled from the provider's counts at claude-haiku-4-5's price.
    assert cap.unmeasured_calls == 1
    assert cap.measured_usd == pytest.approx((10 * 1.00 + 2 * 5.00) / 1e6)


@pytest.mark.asyncio
async def test_a_fallback_that_is_also_refused_raises_and_does_not_loop():
    llm, client, sent = _leg({HAIKU_55, HAIKU_45}, NOT_FOUND)
    with pytest.raises(anthropic.NotFoundError):
        await _call(llm, client, _config())
    assert [s["model"] for s in sent] == [HAIKU_55, HAIKU_45]


# --- everything that must NOT fall back --------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [OVERLOADED, SERVER_ERROR, BAD_KEY, RATE_LIMITED, BAD_REQUEST, TIMEOUT],
    ids=["overloaded", "5xx", "rejected-key", "rate-limit", "bad-request", "timeout"],
)
async def test_no_other_failure_falls_back(error):
    assert _model_unavailable_to_this_key(error) is False
    llm, client, sent = _leg({HAIKU_55}, error)
    with pytest.raises(type(error)):
        await _call(llm, client, _config())
    assert [s["model"] for s in sent] == [HAIKU_55]


@pytest.mark.asyncio
async def test_the_spend_cap_refusal_does_not_fall_back():
    llm, client, sent = _leg(set(), NOT_FOUND)
    with spend_cap.spend_cap(0.0000001):
        with pytest.raises(spend_cap.SpendCapReached):
            await _call(llm, client, _config())
    assert sent == []


@pytest.mark.asyncio
async def test_the_router_refused_its_model_raises_with_no_second_call():
    llm, client, sent = _leg({HAIKU_45}, NOT_FOUND)
    with pytest.raises(anthropic.NotFoundError):
        await _call(llm, client, _config("inversion_routing"))
    assert [s["model"] for s in sent] == [HAIKU_45]


@pytest.mark.asyncio
async def test_a_default_tier_task_refused_its_model_raises_with_no_second_call():
    llm, client, sent = _leg({"claude-sonnet-4-6"}, NOT_FOUND)
    with pytest.raises(anthropic.NotFoundError):
        await _call(llm, client, _config("conversation"))
    assert len(sent) == 1


def test_the_error_match_is_by_type_not_text():
    looks_like = RuntimeError("not_found_error: model: claude-haiku-5-5")
    assert _model_unavailable_to_this_key(looks_like) is False
    assert _model_unavailable_to_this_key(NOT_FOUND) is True
    assert _model_unavailable_to_this_key(DENIED) is True
