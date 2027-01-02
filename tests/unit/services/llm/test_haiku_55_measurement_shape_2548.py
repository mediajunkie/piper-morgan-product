"""Issue 2548: claude-haiku-5-5 is Anthropic's light tier; the router does not reach it.

Arch's ruling (2026-12-06, mail 01M95Z1GEH) and HOST's conditions (01M95YZKW3):

- the request shape is DATA (``MODEL_REQUEST_SHAPES``), read by the Anthropic leg;
- since 2026-12-06 exactly the four light tasks resolve to ``claude-haiku-5-5`` on
  Anthropic; the router, every other task, every alias and every other provider do not;
- a reply that starts with a thinking block is read by block type;
- two rate cards: the settled amount takes the card the provider's counts select, the
  upper estimate always takes the dearer card, and a card that can't be chosen refuses.

LAYER: the leg called directly with a stand-in SDK client, and the price functions. No
model call. DENOMINATOR: one model with a shape row, one model with two rate cards.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from services.llm import spend_cap
from services.llm.clients import LLMClient, _apply_request_shape
from services.llm.config import (
    MODEL_ALIASES,
    MODEL_CONFIGS,
    MODEL_REQUEST_SHAPES,
    PROVIDER_MODELS,
    LLMModel,
    LLMProvider,
    resolve_model,
)

HAIKU_55 = "claude-haiku-5-5"
_USAGE = SimpleNamespace(
    input_tokens=10, output_tokens=2, cache_creation_input_tokens=0, cache_read_input_tokens=0
)
THINKING = SimpleNamespace(type="thinking", thinking="")
TEXT = SimpleNamespace(type="text", text='{"operation": "x"}')


def _leg(content):
    sent = {}
    client = MagicMock()
    reply = SimpleNamespace(content=content, usage=_USAGE)

    def create(**kw):
        sent.update(kw)
        return SimpleNamespace(parse=lambda: reply, retries_taken=0, status_code=200)

    client.messages.with_raw_response.create = create
    return LLMClient.__new__(LLMClient), client, sent


def _config(model, temperature=0.3, max_tokens=300):
    return {
        "model": SimpleNamespace(value=model),
        "max_tokens": max_tokens,
        "temperature": temperature,
    }


# --- exactly the four light tasks reach the model, and the router does not -------------
# REPLACED 2026-12-06 (Arch, mail 01M963XP5R): until the tier moved, two pins here said
# that NO tier, alias or task name resolved to claude-haiku-5-5. The light tier on
# Anthropic now names it, so the pins say exactly who reaches it.

# Issue 2934 (2026-12-31): ``project_namer`` joins. Unlike the four, it has no
# measurement behind it yet; its evidence is issue 2934's measured run against CXO's bar,
# which must pass before the change that calls it lands.
# Issue 2810 (2026-12-30): ``todo_detail_read`` joins. Unlike the four, it has no
# measurement behind it yet and is NOT SERVED (the create path does not make the call
# while ``todo_detail_read.SERVED`` is False). Its evidence is issue 2810's measured run
# against CXO's bar, which must pass before that switch is turned on.
LIGHT_TASKS = {
    "document_map",
    "document_mode",
    "milestone_resolution",
    "project_namer",
    "todo_detail_read",
    "todo_selection",
}


def test_only_anthropics_light_tier_names_haiku_55_and_no_alias_does():
    assert LLMModel.CLAUDE_HAIKU_55.value == HAIKU_55
    named = {
        (provider, tier)
        for provider, tiers in PROVIDER_MODELS.items()
        for tier, model in tiers.items()
        if model.value == HAIKU_55
    }
    assert named == {("anthropic", "light")}
    assert HAIKU_55 not in MODEL_ALIASES.values()
    assert HAIKU_55 not in MODEL_ALIASES


def test_exactly_the_four_light_tasks_resolve_to_haiku_55_on_anthropic():
    names = list(MODEL_CONFIGS) + ["a-name-nobody-listed-2548"]
    reach = {n for n in names if resolve_model(LLMProvider.ANTHROPIC, n).value == HAIKU_55}
    assert reach == LIGHT_TASKS


def test_the_router_does_not_reach_haiku_55():
    assert resolve_model(LLMProvider.ANTHROPIC, "inversion_routing").value == "claude-haiku-4-5"
    assert MODEL_CONFIGS["inversion_routing"]["model_tier"] == "routing"


def test_no_task_reaches_haiku_55_on_another_provider():
    names = list(MODEL_CONFIGS) + ["a-name-nobody-listed-2548"]
    for provider in LLMProvider:
        if provider is LLMProvider.ANTHROPIC:
            continue
        for name in names:
            assert resolve_model(provider, name).value != HAIKU_55


# --- the request shape is data, and the leg reads it -----------------------------------


@pytest.mark.asyncio
async def test_the_leg_sends_haiku_55_its_row_no_temperature_and_thinking_off():
    llm, client, sent = _leg([TEXT])
    with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
        await llm._anthropic_complete("p", _config(HAIKU_55))
    assert sent["model"] == HAIKU_55
    assert "temperature" not in sent
    assert sent["thinking"] == {"type": "disabled"}
    assert "extra_body" not in sent
    assert sent["max_tokens"] == 300


@pytest.mark.asyncio
async def test_a_model_with_no_row_sends_exactly_what_it_sent_before():
    llm, client, sent = _leg([TEXT])
    with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
        await llm._anthropic_complete("p", _config("claude-haiku-4-5"))
    assert sent["temperature"] == 0.3
    assert "thinking" not in sent and "extra_body" not in sent
    assert set(sent) == {"model", "max_tokens", "temperature", "messages"}


@pytest.mark.asyncio
async def test_the_second_arm_is_a_row_too_effort_through_extra_body(monkeypatch):
    """The harness's second arm: thinking on at low effort, with room for thinking."""
    monkeypatch.setitem(
        MODEL_REQUEST_SHAPES,
        HAIKU_55,
        {
            "omit_temperature": True,
            "extra_body": {"output_config": {"effort": "low"}},
            "min_max_tokens": 2048,
        },
    )
    llm, client, sent = _leg([THINKING, TEXT])
    with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
        reply = await llm._anthropic_complete("p", _config(HAIKU_55))
    assert reply == TEXT.text
    assert "temperature" not in sent and "thinking" not in sent
    assert sent["extra_body"] == {"output_config": {"effort": "low"}}
    assert sent["max_tokens"] == 2048


@pytest.mark.asyncio
async def test_a_reply_that_starts_with_a_thinking_block_returns_the_text():
    llm, client, _ = _leg([THINKING, TEXT])
    with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
        assert await llm._anthropic_complete("p", _config(HAIKU_55)) == TEXT.text


def test_the_row_is_copied_never_shared():
    params = _apply_request_shape({"model": HAIKU_55, "max_tokens": 10, "temperature": 0})
    params["thinking"]["type"] = "changed"
    assert MODEL_REQUEST_SHAPES[HAIKU_55]["thinking"] == {"type": "disabled"}


# --- two rate cards --------------------------------------------------------------------


def test_the_card_at_or_below_100k_prompt_tokens():
    assert spend_cap.price_for(HAIKU_55, 100_000) == (0.10, 0.50)
    usd = spend_cap.usage_usd(HAIKU_55, {"input_tokens": 1_000_000 // 10, "output_tokens": 1000})
    assert usd == pytest.approx(100_000 * 0.10 / 1e6 + 1000 * 0.50 / 1e6)


def test_the_card_above_100k_prompt_tokens():
    assert spend_cap.price_for(HAIKU_55, 100_001) == (0.50, 2.50)
    usd = spend_cap.usage_usd(HAIKU_55, {"input_tokens": 200_000, "output_tokens": 1000})
    assert usd == pytest.approx(200_000 * 0.50 / 1e6 + 1000 * 2.50 / 1e6)


def test_cached_tokens_count_toward_the_prompt_length():
    """60k fresh and 60k read from cache is a 120k prompt: the dearer card."""
    usage = {"input_tokens": 60_000, "cache_read_input_tokens": 60_000, "output_tokens": 0}
    assert spend_cap.usage_usd(HAIKU_55, usage) == pytest.approx(
        60_000 * 0.50 / 1e6 + 60_000 * 0.50 * 0.10 / 1e6
    )


def test_the_upper_estimate_always_takes_the_dearer_card():
    """300 characters at this model's 2.78 characters per token is 108 tokens."""
    small = spend_cap.upper_usd(HAIKU_55, 300, 100)
    assert small == pytest.approx((108 * 0.50 * 1.25 + 100 * 2.50) / 1e6)
    settled = spend_cap.usage_usd(HAIKU_55, {"input_tokens": 100, "output_tokens": 100})
    assert small > settled


# --- characters per token for the upper estimate (Arch 01M962KS5M, HOST 01M9638QHT) ----


def test_haiku_55_is_estimated_on_its_measured_characters_per_token():
    assert spend_cap.chars_per_token_for(HAIKU_55) == 2.78
    # The measurement this figure comes from: 113,322 characters over 40,710 tokens.
    assert round(113_322 / 40_710, 2) == 2.78


def test_a_model_with_no_figure_keeps_three_characters_per_token():
    for model in ("claude-haiku-4-5", "claude-sonnet-4-6", "gpt-4o", "gpt-4o-mini"):
        assert spend_cap.chars_per_token_for(model) == 3
    assert spend_cap.upper_usd("claude-haiku-4-5", 300, 100) == pytest.approx(
        (100 * 1.00 * 1.25 + 100 * 5.00) / 1e6
    )


def test_the_estimate_covers_the_measured_router_prompt():
    """The router corpus measured 2.81 characters per token on this model, so an
    estimate at 2.78 counts more tokens than were billed."""
    chars, billed_tokens = 7_799_442, 2_773_808
    import math

    assert math.ceil(chars / spend_cap.chars_per_token_for(HAIKU_55)) >= billed_tokens
    assert math.ceil(chars / 3) < billed_tokens  # what the default would have reserved


def test_a_card_that_cannot_be_chosen_refuses():
    with pytest.raises(spend_cap.SpendCapReached, match="priced by prompt length"):
        spend_cap.price_for(HAIKU_55)


def test_a_capped_run_reserves_and_settles_haiku_55():
    with spend_cap.spend_cap(1.00) as cap:
        r = spend_cap.reserve_call(HAIKU_55, 3000, 300)
        spend_cap.settle_call(r, {"input_tokens": 900, "output_tokens": 50})
    assert cap.counted_usd == pytest.approx((900 * 0.10 + 50 * 0.50) / 1e6)


def test_flat_priced_models_are_unchanged():
    assert spend_cap.price_for("claude-haiku-4-5") == (1.00, 5.00)
    assert spend_cap.price_for("claude-haiku-4-5", 500_000) == (1.00, 5.00)
    assert spend_cap.price_for("claude-haiku-4-5-20251001") == (1.00, 5.00)
    assert spend_cap.upper_usd("gpt-4o-mini", 300, 100) == pytest.approx(
        (100 * 0.15 * 1.25 + 100 * 0.60) / 1e6
    )
    with pytest.raises(spend_cap.SpendCapReached, match="no price recorded"):
        spend_cap.price_for("claude-haiku-5-5-20260101")


# --- the shape runs before the reservation (Arch, mail 01M95ZMJJF; HOST agrees) --------


@pytest.mark.asyncio
async def test_the_reservation_sees_the_shaped_request(monkeypatch):
    """A raised ``max_tokens`` must be in what the cap reserves. If the shape were applied
    after ``reserve_call``, the cap would under-reserve with every other test green."""
    monkeypatch.setitem(
        MODEL_REQUEST_SHAPES,
        HAIKU_55,
        {"omit_temperature": True, "min_max_tokens": 2048},
    )
    reserved = {}
    real = spend_cap.areserve_call  # issue 2547: the legs' hook is the async pair

    async def recording(model, input_chars, max_tokens, **kw):
        reserved.update(model=model, max_tokens=max_tokens)
        return await real(model, input_chars, max_tokens, **kw)  # 2651: the leg's provider

    monkeypatch.setattr("services.llm.clients.areserve_call", recording)
    llm, client, sent = _leg([TEXT])
    with spend_cap.spend_cap(1.00) as cap:
        with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
            await llm._anthropic_complete("p", _config(HAIKU_55, max_tokens=300))
    assert reserved == {"model": HAIKU_55, "max_tokens": 2048}
    assert sent["max_tokens"] == 2048
    assert cap.calls == 1


def test_only_the_anthropic_leg_reads_the_shape():
    """HOST's note (01M95ZN8CE): the second leg with its own reserve is OpenAI's. It is not
    shaped, and no OpenAI model has a row. A row for a non-Anthropic model would be read
    by nothing, so the table is pinned to Anthropic ids."""
    assert all(name.startswith("claude-") for name in MODEL_REQUEST_SHAPES)
