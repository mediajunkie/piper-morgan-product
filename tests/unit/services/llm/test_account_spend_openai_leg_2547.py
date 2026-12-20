"""Issue 2547: the account spend cap on the OpenAI leg, and the line the person reads.

LAYER: ``LLMClient._openai_complete`` with a stand-in for the OpenAI SDK client and a
stand-in for the stored row, then the words module read inside the same key binding.
No route, no provider call.
WHY: the cap's leg tests ran the Anthropic leg only. CXO (2026-12-19) takes a test that
runs the refusal on the OpenAI leg and quotes the line as evidence that the words do not
differ by provider; a served OpenAI turn at the limit is a bonus, not a gate.
DENOMINATOR: at the limit (nothing sent, first form); a count that can't be read
(nothing sent, its own first form); under the limit (one call sent, counted from the
provider's token counts, no line).
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from services.llm import account_spend_words as words
from services.llm import request_key as rk
from services.llm import spend_cap as sc
from services.llm.clients import LLMClient

MODEL = "gpt-4o"  # $2.50 in, $10.00 out per million tokens
ACCOUNT = "11111111-2222-3333-4444-555555555555"

CAP_LINE = (
    "I've stopped for now: this would take you past your spending limit for today. "
    "Nothing was sent. You can change the limit in Settings, under Spending limit."
)
UNREADABLE_LINE = (
    "I couldn't check your spending count just now, so I haven't made this request. "
    "Nothing was sent. Please try again in a little while."
)


class FakeStore:
    """Stands in for ``account_spend_store``: one account's row, in memory."""

    def __init__(self):
        self.counted = 0.0
        self.adds = []
        self.fail_read = False

    async def current_period_key(self, account_id):
        return "2026-12-19"

    async def read(self, account_id, period_key):
        if self.fail_read:
            raise RuntimeError("database is down")
        return sc.AccountCount(counted_usd=self.counted, cap_usd=sc.ACCOUNT_DEFAULT_CAP_USD)

    async def add(self, account_id, period_key, measured, estimated, **kw):
        self.adds.append((account_id, period_key, round(measured, 6), round(estimated, 6)))
        self.counted += measured + estimated
        return None


@pytest.fixture
def store(monkeypatch):
    fake = FakeStore()
    monkeypatch.setattr(sc, "_account_store", lambda: fake)
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    yield fake
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()


def _bound():
    return rk.request_api_key({"openai": "person-key"}, account_id=ACCOUNT)


def _config():
    return {
        "model": SimpleNamespace(value=MODEL),
        "temperature": 0.3,
        "max_tokens": 300,
        "fallback_model": None,
    }


def _sdk(reply=None):
    """A stand-in for ``openai.OpenAI``: the class to patch in, and its recorded sends."""
    calls = []
    client = MagicMock()

    def create(**kw):
        calls.append(kw)
        return reply

    client.chat.completions.create = create
    return MagicMock(return_value=client), calls


@pytest.mark.asyncio
async def test_at_the_limit_the_openai_leg_sends_nothing_and_the_line_is_the_first_form(store):
    store.counted = sc.ACCOUNT_DEFAULT_CAP_USD
    sdk, calls = _sdk()
    with _bound():
        with patch("services.llm.clients.OpenAI", sdk):
            with pytest.raises(sc.AccountSpendCapReached):
                await LLMClient.__new__(LLMClient)._openai_complete("p", _config())
        line = words.no_reply_line_for_turn()
    assert calls == [] and store.adds == []
    assert line == CAP_LINE


@pytest.mark.asyncio
async def test_an_unreadable_count_on_the_openai_leg_sends_nothing_and_says_so(store):
    store.fail_read = True
    sdk, calls = _sdk()
    with _bound():
        with patch("services.llm.clients.OpenAI", sdk):
            with pytest.raises(sc.AccountSpendUnreadable):
                await LLMClient.__new__(LLMClient)._openai_complete("p", _config())
        line = words.no_reply_line_for_turn()
    assert calls == [] and store.adds == []
    assert line == UNREADABLE_LINE


@pytest.mark.asyncio
async def test_under_the_limit_the_openai_leg_sends_once_and_counts_the_providers_tokens(store):
    reply = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))],
        usage=SimpleNamespace(prompt_tokens=1000, completion_tokens=200),
    )
    sdk, calls = _sdk(reply=reply)
    with _bound():
        with patch("services.llm.clients.OpenAI", sdk):
            out = await LLMClient.__new__(LLMClient)._openai_complete("p", _config())
        lines = words.spend_lines_for_turn()
        no_reply = words.no_reply_line_for_turn()
    assert out == "ok"
    assert len(calls) == 1 and calls[0]["model"] == MODEL
    # 1000 input tokens at $2.50 and 200 output tokens at $10.00 per million.
    assert store.adds == [(ACCOUNT, "2026-12-19", 0.0045, 0.0)]
    assert lines == [] and no_reply is None
