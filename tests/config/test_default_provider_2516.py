"""Issue 2516 (Arch, 2026-12-04): with no recorded choice, the default provider is Anthropic.

The code's own default used to be OpenAI, so an account with both keys and no recorded
choice was served by OpenAI, the opposite of what the invitation says. The env var still
wins when set, and an account's recorded choice wins over both.
"""

import os
from unittest.mock import MagicMock, patch

from services.config.llm_config_service import (
    DEFAULT_FALLBACK_CHAIN,
    DEFAULT_PROVIDER_FALLBACK,
    LLMConfigService,
)
from services.llm.provider_selection import DEFAULT_SLOT
from services.llm.request_key import request_api_key

BOTH_KEYS = {"OPENAI_API_KEY": "test-key-openai", "ANTHROPIC_API_KEY": "test-key-anthropic"}


def _keychain(choices=None):
    """A store holding only recorded provider choices, keyed by account (None = server)."""
    choices = choices or {}
    kc = MagicMock()

    def get(name, username=None):
        if name == DEFAULT_SLOT:
            return choices.get(username)
        return None

    kc.get_api_key.side_effect = get
    return kc


def _default(env, *, user_id=None, choices=None):
    with patch.dict(os.environ, env, clear=True):
        service = LLMConfigService(keychain_service=_keychain(choices))
        bound = {"openai": "test-key-openai", "anthropic": "test-key-anthropic"}
        with request_api_key(bound):
            return service, service.get_default_provider(user_id)


def test_the_codes_own_defaults():
    assert DEFAULT_PROVIDER_FALLBACK == "anthropic"
    assert DEFAULT_FALLBACK_CHAIN == "anthropic,openai,gemini,perplexity"


def test_no_recorded_choice_with_both_keys_gives_anthropic():
    service, provider = _default(BOTH_KEYS)
    assert provider == "anthropic"
    assert service._default_provider == "anthropic"
    assert service._fallback_chain == ["anthropic", "openai", "gemini", "perplexity"]


def test_an_accounts_recorded_openai_choice_still_gives_openai():
    _service, provider = _default(BOTH_KEYS, user_id="account-a", choices={"account-a": "openai"})
    assert provider == "openai"


def test_the_env_var_when_set_wins_over_the_code_default():
    _service, provider = _default({**BOTH_KEYS, "PIPER_DEFAULT_PROVIDER": "openai"})
    assert provider == "openai"


def test_a_recorded_choice_wins_over_the_env_var():
    _service, provider = _default(
        {**BOTH_KEYS, "PIPER_DEFAULT_PROVIDER": "openai"},
        user_id="account-a",
        choices={"account-a": "anthropic"},
    )
    assert provider == "anthropic"
