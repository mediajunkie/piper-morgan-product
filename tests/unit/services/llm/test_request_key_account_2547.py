"""Issue 2547: the key binding carries the account the keys are spent for.

Arch (mail 01M95YAPBQ): the account rides inside the same binding value as the keys,
so a shadow task, which replaces the binding, drops the account by construction.
HOST (mail 01M95Y8GY2): pinned both ways, and an anonymous header key has no account.
"""

import asyncio

import pytest

from services.llm import request_key as rk


def test_unbound_context_has_no_account():
    assert rk.request_account_id() is None


def test_account_rides_with_the_keys_and_resets():
    with rk.request_api_key({"anthropic": "k-a", "openai": "k-o"}, account_id="acct-1"):
        assert rk.request_account_id() == "acct-1"
        assert rk.request_spend_key("anthropic") == "k-a"
        assert rk.get_request_api_key("openai") == "k-o"
        assert rk.provider_spend_entitled("openai") is True
    assert rk.request_account_id() is None
    assert rk.request_key_is_bound() is False


def test_anonymous_header_key_binds_no_account():
    """A header key with nobody signed in spends, and belongs to no account's count."""
    with rk.request_api_key("header-key"):
        assert rk.request_spend_key(rk.REQUEST_KEY_PROVIDER) == "header-key"
        assert rk.request_account_id() is None


def test_signed_in_header_key_is_counted_for_the_account():
    with rk.request_api_key("header-key", account_id="acct-2"):
        assert rk.request_account_id() == "acct-2"


def test_shadow_context_drops_the_account(monkeypatch):
    """A shadow call started inside a signed-in turn carries the shadow key and NO account."""
    monkeypatch.setenv(rk.SHADOW_LLM_KEY_ENV, "shadow-key")
    with rk.request_api_key({"anthropic": "person-key"}, account_id="acct-3"):
        ctx, why = rk.shadow_task_context()
        assert why == "shadow_key"
        assert ctx.run(rk.request_account_id) is None
        assert ctx.run(rk.request_spend_key, "anthropic") == "shadow-key"
        # and the other way: the person's turn still has its own key and account
        assert rk.request_account_id() == "acct-3"
        assert rk.request_spend_key("anthropic") == "person-key"


@pytest.mark.asyncio
async def test_shadow_task_run_in_its_context_sees_no_account(monkeypatch):
    monkeypatch.setenv(rk.SHADOW_LLM_KEY_ENV, "shadow-key")
    seen = {}

    async def shadow():
        seen["account"] = rk.request_account_id()
        seen["key"] = rk.request_spend_key("anthropic")

    with rk.request_api_key({"anthropic": "person-key"}, account_id="acct-4"):
        ctx, _ = rk.shadow_task_context()
        await asyncio.get_running_loop().create_task(shadow(), context=ctx)
        assert rk.request_account_id() == "acct-4"
    assert seen == {"account": None, "key": "shadow-key"}


def test_binding_repr_never_prints_a_key():
    with rk.request_api_key({"anthropic": "sk-secret-value"}, account_id="acct-5"):
        text = repr(rk._user_api_key.get())
    assert "sk-secret-value" not in text and "acct-5" not in text
