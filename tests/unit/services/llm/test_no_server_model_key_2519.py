"""Issue 2519: Piper Morgan has no model key of its own (xian's rule, 10-29), in code.

Before this change ``LLMConfigService.get_api_key`` fell from the request's own key to
the server's keychain slot and then to the ``{PROVIDER}_API_KEY`` environment variable.
No turn could spend those since #1812, but startup validation and two ``main.py keys``
commands read them, and a host with such a variable set made a validation call with it
at every start. This file pins what the change removes and what it must not touch.

LAYER: the config service, the domain service's initializer, provider selection, Notion's
availability check and the ``keys`` command, each called directly. Source-level pins where
the claim is "this file does not read X". No server is started and no provider is called.
DENOMINATOR: the four provider env names; the keychain slot; startup; the two removed
commands; the global default-provider slot; Notion with no principal; the self-host
hand-off readers (Arch's and HOST's pins: they must be UNCHANGED).
"""

import inspect
import os
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest

from services.config.llm_config_service import LLMConfigService
from services.infrastructure.keychain_service import KeychainService
from services.llm.request_key import request_api_key

ROOT = Path(__file__).resolve().parents[4]
ENV_NAMES = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "PERPLEXITY_API_KEY")
ENV_KEYS = {name: f"env-{name.lower()}" for name in ENV_NAMES}


def _service(slot_key=None):
    keychain = Mock(spec=KeychainService)
    keychain.get_api_key.return_value = slot_key
    return LLMConfigService(keychain_service=keychain), keychain


class TestGetApiKeyHasOneSource:
    def test_env_keys_and_the_slot_are_never_returned(self):
        with patch.dict(os.environ, ENV_KEYS):
            service, _ = _service(slot_key="slot-key")
            for provider in ("openai", "anthropic", "gemini", "perplexity"):
                assert service.get_api_key(provider) is None

    def test_the_request_bound_key_is_returned_for_its_own_provider_only(self):
        with patch.dict(os.environ, ENV_KEYS):
            service, _ = _service(slot_key="slot-key")
            with request_api_key({"openai": "the-accounts-own-key"}):
                assert service.get_api_key("openai") == "the-accounts-own-key"
                assert service.get_api_key("anthropic") is None

    def test_no_provider_is_configured_with_nothing_bound(self):
        with patch.dict(os.environ, ENV_KEYS):
            service, _ = _service(slot_key="slot-key")
            assert service.get_configured_providers() == []

    def test_the_two_switches_are_gone(self):
        assert list(inspect.signature(LLMConfigService.get_api_key).parameters) == [
            "self",
            "provider",
        ]
        assert list(inspect.signature(LLMConfigService.get_configured_providers).parameters) == [
            "self",
            "user_id",
        ]

    def test_a_provider_config_never_starts_with_a_key(self):
        with patch.dict(os.environ, ENV_KEYS):
            service, _ = _service()
            assert [c.api_key for c in service._providers.values()] == [None] * 4

    def test_the_service_source_reads_no_model_key_from_the_environment(self):
        """The four names stay as ``env_var`` labels; no ``os.getenv``/``os.environ``
        call names one, and none is built from a provider name."""
        src = (ROOT / "services" / "config" / "llm_config_service.py").read_text()
        get_api_key = inspect.getsource(LLMConfigService.get_api_key)
        assert "os.getenv" not in get_api_key and "os.environ" not in get_api_key
        assert "_keychain_service" not in get_api_key
        for name in ENV_NAMES:
            assert f'os.getenv("{name}")' not in src
            assert f'os.environ["{name}"]' not in src
            assert f'os.environ.get("{name}")' not in src


class TestStartupValidatesNothing:
    def test_validate_all_providers_is_deleted(self):
        assert not hasattr(LLMConfigService, "validate_all_providers")

    @pytest.mark.asyncio
    async def test_initialize_makes_no_outbound_call_with_env_keys_set(self):
        from services.domain.llm_domain_service import LLMDomainService

        with patch.dict(os.environ, ENV_KEYS):
            service, keychain = _service(slot_key="slot-key")
            domain = LLMDomainService(config_service=service)
            with (
                patch("httpx.AsyncClient") as client,
                patch.object(LLMDomainService, "_initialize_client", return_value=None),
            ):
                await domain.initialize()
            client.assert_not_called()
            keychain.get_api_key.assert_not_called()

    def test_the_initializer_names_no_validation(self):
        from services.domain.llm_domain_service import LLMDomainService

        src = inspect.getsource(LLMDomainService.initialize)
        assert "validate_all_providers" not in src and "validate_provider" not in src


class TestKeysCommand:
    def _main_src(self):
        return (ROOT / "main.py").read_text()

    def test_list_and_validate_say_one_line_and_read_nothing(self):
        src = self._main_src()
        assert 'elif action in ("list", "validate"):' in src
        assert "include_server_keys" not in src
        assert "validate_all_providers" not in src
        assert "llm_config.validate_provider(" not in src

    def test_the_removed_line_points_at_settings(self):
        src = self._main_src()
        start = src.index("KEYS_COMMAND_REMOVED_LINE = (")
        line = src[start : src.index(")", start)]
        assert "`keys {action}` was removed." in line
        assert "Settings → LLM API Keys" in line

    def test_keys_add_still_writes_the_install_wide_slot(self):
        """Arch and HOST (12-05): ``keys add`` stays exactly as it is, with no refusal.
        It is the staging step the first-account copy reads."""
        src = self._main_src()
        assert 'if action == "add":' in src
        assert "keychain.store_api_key(provider, secret)" in src


class TestDefaultProviderHasNoGlobalStep:
    def test_the_global_slot_is_never_read(self):
        from services.llm.provider_selection import DEFAULT_SLOT, resolve_default_provider

        keychain = Mock()
        keychain.get_api_key.return_value = "openai"
        choice = resolve_default_provider(
            None, ["anthropic", "openai"], env_default="anthropic", keychain=keychain
        )
        assert choice == "anthropic"
        keychain.get_api_key.assert_not_called()
        # With a principal, only the principal's own slot is read.
        keychain.get_api_key.return_value = None
        resolve_default_provider(
            "user-1", ["anthropic", "openai"], env_default="anthropic", keychain=keychain
        )
        calls = keychain.get_api_key.call_args_list
        assert len(calls) == 1
        assert calls[0].args == (DEFAULT_SLOT,) and calls[0].kwargs == {"username": "user-1"}

    def test_the_chain_is_own_choice_then_default_name_then_first_available(self):
        from services.llm.provider_selection import resolve_default_provider

        keychain = Mock()
        keychain.get_api_key.return_value = "openai"
        assert (
            resolve_default_provider("u", ["anthropic", "openai"], "anthropic", keychain)
            == "openai"
        )
        keychain.get_api_key.return_value = None
        assert (
            resolve_default_provider("u", ["anthropic", "openai"], "anthropic", keychain)
            == "anthropic"
        )
        assert (
            resolve_default_provider("u", ["openai", "gemini"], "anthropic", keychain) == "openai"
        )
        assert resolve_default_provider("u", [], "anthropic", keychain) is None


class TestNotionWithNoPrincipal:
    @pytest.mark.asyncio
    async def test_ais_available_with_no_user_is_false_and_reads_nothing(self):
        from services.integrations.notion.notion_integration_router import NotionIntegrationRouter

        router = NotionIntegrationRouter.__new__(NotionIntegrationRouter)
        router.config_service = Mock()
        router.config_service.ais_configured = AsyncMock(return_value=True)
        router.is_configured = Mock(return_value=True)
        assert await router.ais_available(None) is False
        assert await router.ais_available("") is False
        router.is_configured.assert_not_called()
        router.config_service.ais_configured.assert_not_called()

    @pytest.mark.asyncio
    async def test_ais_available_with_a_user_reads_that_users_key(self):
        from services.integrations.notion.notion_integration_router import NotionIntegrationRouter

        router = NotionIntegrationRouter.__new__(NotionIntegrationRouter)
        router.config_service = Mock()
        router.config_service.ais_configured = AsyncMock(return_value=True)
        assert await router.ais_available("user-1") is True
        router.config_service.ais_configured.assert_awaited_once_with("user-1")


class TestTheSelfHostHandOffIsUntouched:
    """Arch's and HOST's pins (12-05). The install-wide slot stays a live hand-off:
    ``keys add`` / ``local_key_setup.py`` write it, and three readers copy it into the
    first account's own row. Each goes through ``KeychainService`` directly, never
    through ``LLMConfigService.get_api_key``. A sweep that "removes every server read"
    must not reach them."""

    def test_keychain_service_still_reads_the_install_wide_slot(self):
        params = inspect.signature(KeychainService.get_api_key).parameters
        assert "username" in params and params["username"].default is None
        assert hasattr(KeychainService, "aget_api_key")
        assert hasattr(KeychainService, "store_api_key")

    def test_the_wizard_reads_the_slot_local_key_setup_wrote(self):
        """One fake store: what ``local_key_setup``'s store call writes (username None)
        is what the wizard's ``_check_global_keychain_key`` finds."""
        import sys

        sys.path.insert(0, str(ROOT / "scripts"))
        import setup_wizard

        store = {}

        class FakeKeychain:
            def store_api_key(self, provider, key, username=None):
                store[(provider, username)] = key

            def get_api_key(self, provider, username=None):
                return store.get((provider, username))

        FakeKeychain().store_api_key("anthropic", "typed-at-the-terminal")
        with patch("services.infrastructure.keychain_service.KeychainService", FakeKeychain):
            assert setup_wizard._check_global_keychain_key("anthropic") == "typed-at-the-terminal"
            assert setup_wizard._check_global_keychain_key("openai") is None

    def test_the_wizard_reader_goes_to_keychain_service_directly(self):
        src = (ROOT / "scripts" / "setup_wizard.py").read_text()
        start = src.index("def _check_global_keychain_key(")
        body = src[start : src.index("\ndef ", start + 1)]
        assert "KeychainService()" in body and "username=None" in body
        assert "LLMConfigService" not in body

    def test_the_two_setup_route_readers_go_to_keychain_service_directly(self):
        src = (ROOT / "web" / "api" / "routes" / "setup.py").read_text()
        start = src.index("async def _copy_saved_key_for_first_account(")
        copy = src[start : src.index("\nasync def ", start + 1)]
        assert "KeychainService().aget_api_key(provider)" in copy
        assert "store_user_key(" in copy
        start = src.index("async def check_keychain(")
        check = src[start : start + 4000]
        assert "KeychainService()" in check
        assert "LLMConfigService" not in copy and "llm_config" not in copy

    def test_local_key_setup_stores_through_keychain_service(self):
        src = (ROOT / "scripts" / "local_key_setup.py").read_text()
        assert "store_api_key(" in src
        assert "The server checks the key against the provider when it starts" not in src
