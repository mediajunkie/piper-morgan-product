"""Issue 2568: claude-sonnet-5-5 can be measured, priced and capped; nothing reaches it.

What this change adds, and what these tests hold:

- the model has a name, and NO tier, fallback, alias or task resolves to it;
- its request-shape row is the first measurement arm (Arch, mail 01M9VX1TD7): no
  ``temperature``, thinking ``between_tools`` with no other field, effort low;
- its price is $2 / $10 per million tokens on one rate card, and its cache read is
  billed at 0.05 of the input rate (CIO's read of the pricing page, mail 01M9VWWQZV);
- every other model's cache read stays at 0.10;
- the upper estimate for it overstates until its own figure is measured.

LAYER: the leg called directly with a stand-in SDK client, and the price functions. No
model call. DENOMINATOR: one new model; three older Anthropic rows and one two-card row
checked for no change.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from services.llm import spend_cap
from services.llm.clients import LLMClient
from services.llm.config import (
    MODEL_ALIASES,
    MODEL_CONFIGS,
    MODEL_REQUEST_SHAPES,
    PROVIDER_MODELS,
    TIER_FALLBACK_MODELS,
    LLMModel,
    LLMProvider,
    resolve_model,
)

SONNET_55 = "claude-sonnet-5-5"
MILLION = 1_000_000
_USAGE = SimpleNamespace(
    input_tokens=10, output_tokens=2, cache_creation_input_tokens=0, cache_read_input_tokens=0
)
TEXT = SimpleNamespace(type="text", text="hello")


def _leg(content):
    sent = {}
    client = MagicMock()
    reply = SimpleNamespace(content=content, usage=_USAGE)

    def create(**kw):
        sent.update(kw)
        return SimpleNamespace(parse=lambda: reply, retries_taken=0, status_code=200)

    client.messages.with_raw_response.create = create
    return LLMClient.__new__(LLMClient), client, sent


# --- nothing reaches the model ---------------------------------------------------------


def test_the_model_has_a_name():
    assert LLMModel.CLAUDE_SONNET_55.value == SONNET_55


def test_no_tier_and_no_fallback_names_sonnet_55():
    tiers = {m.value for row in PROVIDER_MODELS.values() for m in row.values()}
    fallbacks = {m.value for row in TIER_FALLBACK_MODELS.values() for m in row.values()}
    assert SONNET_55 not in tiers
    assert SONNET_55 not in fallbacks


def test_no_alias_names_sonnet_55():
    assert SONNET_55 not in MODEL_ALIASES
    assert SONNET_55 not in MODEL_ALIASES.values()


def test_no_task_resolves_to_sonnet_55_on_any_provider():
    names = list(MODEL_CONFIGS) + ["a-name-nobody-listed-2568"]
    for provider in LLMProvider:
        for name in names:
            assert resolve_model(provider, name).value != SONNET_55


def test_the_default_tier_on_anthropic_is_still_sonnet_46():
    assert PROVIDER_MODELS["anthropic"]["default"].value == "claude-sonnet-4-6"


# --- the request shape -----------------------------------------------------------------


def test_the_row_is_the_first_measurement_arm():
    assert MODEL_REQUEST_SHAPES[SONNET_55] == {
        "omit_temperature": True,
        "thinking": {"type": "between_tools"},
        "extra_body": {"output_config": {"effort": "low"}},
    }


def test_between_tools_carries_no_other_field():
    """The reference: display, budget_tokens or block_binding beside it is a 400."""
    assert set(MODEL_REQUEST_SHAPES[SONNET_55]["thinking"]) == {"type"}


def test_the_effort_is_one_between_tools_accepts():
    """The reference: between_tools is accepted only at effort high or below."""
    effort = MODEL_REQUEST_SHAPES[SONNET_55]["extra_body"]["output_config"]["effort"]
    assert effort in {"low", "medium", "high"}


@pytest.mark.asyncio
async def test_the_leg_sends_sonnet_55_its_row():
    llm, client, sent = _leg([TEXT])
    config = {"model": SimpleNamespace(value=SONNET_55), "max_tokens": 300, "temperature": 0.7}
    with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
        await llm._anthropic_complete("p", config)
    assert sent["model"] == SONNET_55
    assert "temperature" not in sent
    assert sent["thinking"] == {"type": "between_tools"}
    assert sent["extra_body"] == {"output_config": {"effort": "low"}}
    assert "tool_choice" not in sent
    assert sent["max_tokens"] == 300


@pytest.mark.asyncio
async def test_sonnet_46_still_sends_what_it_sent_before():
    llm, client, sent = _leg([TEXT])
    config = {
        "model": SimpleNamespace(value="claude-sonnet-4-6"),
        "max_tokens": 300,
        "temperature": 0.7,
    }
    with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
        await llm._anthropic_complete("p", config)
    assert sent["temperature"] == 0.7
    assert set(sent) == {"model", "max_tokens", "temperature", "messages"}


# --- the price -------------------------------------------------------------------------


def test_the_price_is_two_and_ten_at_any_prompt_length():
    assert spend_cap.price_for(SONNET_55) == (2.00, 10.00)
    assert spend_cap.price_for(SONNET_55, 9_000) == (2.00, 10.00)
    assert spend_cap.price_for(SONNET_55, 900_000) == (2.00, 10.00)
    assert SONNET_55 not in spend_cap._USD_PER_MTOK_BY_PROMPT_SIZE


def test_a_dated_snapshot_of_sonnet_55_is_refused_as_unpriced():
    with pytest.raises(spend_cap.SpendCapReached):
        spend_cap.price_for(SONNET_55 + "-20261101")


def test_a_million_fresh_input_tokens_cost_two_dollars():
    assert spend_cap.usage_usd(SONNET_55, {"input_tokens": MILLION}) == pytest.approx(2.00)


def test_a_million_output_tokens_cost_ten_dollars():
    assert spend_cap.usage_usd(SONNET_55, {"output_tokens": MILLION}) == pytest.approx(10.00)


def test_a_million_cache_read_tokens_cost_ten_cents():
    """The pricing page's row: "Claude Sonnet 5.5 | 0.05x | $0.10"."""
    usd = spend_cap.usage_usd(SONNET_55, {"cache_read_input_tokens": MILLION})
    assert usd == pytest.approx(0.10)
    assert spend_cap.cache_read_factor_for(SONNET_55) == 0.05


def test_a_million_cache_write_tokens_cost_two_fifty():
    usd = spend_cap.usage_usd(SONNET_55, {"cache_creation_input_tokens": MILLION})
    assert usd == pytest.approx(2.50)


@pytest.mark.parametrize(
    "model, usd_per_million_read",
    [
        ("claude-opus-4-8", 0.50),
        ("claude-sonnet-4-6", 0.30),
        ("claude-haiku-4-5", 0.10),
        ("claude-haiku-5-5", 0.01),
    ],
)
def test_every_other_models_cache_read_is_still_a_tenth(model, usd_per_million_read):
    assert spend_cap.cache_read_factor_for(model) == 0.10
    usd = spend_cap.usage_usd(model, {"cache_read_input_tokens": 50_000})
    assert usd == pytest.approx(usd_per_million_read * 50_000 / MILLION)


def test_only_sonnet_55_has_its_own_cache_read_factor():
    assert spend_cap._CACHE_READ_FACTOR_BY_MODEL == {SONNET_55: 0.05}


# --- the upper estimate ----------------------------------------------------------------


def test_the_interim_figure_is_below_every_measured_one():
    figure = spend_cap.chars_per_token_for(SONNET_55)
    others = [v for k, v in spend_cap._CEILING_CHARS_PER_TOKEN_BY_MODEL.items() if k != SONNET_55]
    assert figure == 2.0
    assert figure < min(others + [spend_cap._CEILING_CHARS_PER_TOKEN])


def test_the_upper_estimate_prices_input_as_a_cache_write_and_output_in_full():
    # 2,000,000 characters at 2.0 per token is 1,000,000 tokens: $2 x 1.25 in, $10 out.
    assert spend_cap.upper_usd(SONNET_55, 2_000_000, MILLION) == pytest.approx(12.50)


def test_the_upper_estimate_is_never_below_the_settled_amount_on_the_same_tokens():
    tokens_in, tokens_out = 40_000, 2_000
    upper = spend_cap.upper_usd(SONNET_55, tokens_in * 2, tokens_out)
    for usage in (
        {"input_tokens": tokens_in, "output_tokens": tokens_out},
        {"cache_creation_input_tokens": tokens_in, "output_tokens": tokens_out},
        {"cache_read_input_tokens": tokens_in, "output_tokens": tokens_out},
    ):
        assert spend_cap.usage_usd(SONNET_55, usage) <= upper


def test_a_capped_run_reserves_and_settles_sonnet_55():
    with spend_cap.spend_cap(1.00) as cap:
        reservation = spend_cap.reserve_call(SONNET_55, 3_000, 500)
        spend_cap.settle_call(reservation, {"input_tokens": 1_200, "output_tokens": 300})
        assert cap.counted_usd == pytest.approx((1_200 * 2.00 + 300 * 10.00) / MILLION)
        assert cap.reserved_usd == pytest.approx(0.0)
