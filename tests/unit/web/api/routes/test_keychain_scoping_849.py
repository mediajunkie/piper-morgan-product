"""
Unit tests for Issue #849: SEC-KEYCHAIN user-scoped keychain key fixes.

Verifies that all route-level keychain operations use the correct key names
and user-scoped username parameter for multi-tenancy isolation.

Categories covered:
- B: GitHub store/retrieve/delete
- C: Connection test endpoints (Slack, GitHub, Notion)
- D: Disconnect endpoints (Slack, Notion)
- E: Slack OAuth handler store consistency
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _async_keychain(get_value=None):
    """KeychainService double for the async disconnect path (#2172): deletes succeed and
    the provenance read-back answers VERIFIED_ABSENT unless a test says otherwise."""
    from services.infrastructure.keychain_service import SecretProvenance, SecretRead

    kc = MagicMock()
    kc.adelete_api_key = AsyncMock(return_value=True)
    kc.aget_api_key = AsyncMock(return_value=get_value)
    kc.aread_secret = AsyncMock(return_value=SecretRead(SecretProvenance.VERIFIED_ABSENT))
    return kc


def _github_stores_ok():
    """Binding/grant/at-rest stores clear cleanly (no DB in a unit test)."""
    from contextlib import ExitStack

    scope = MagicMock()
    scope.__aenter__ = AsyncMock(return_value=AsyncMock())
    scope.__aexit__ = AsyncMock(return_value=False)
    factory = MagicMock()
    factory.session_scope.return_value = scope
    repo = MagicMock()
    repo.set_status = AsyncMock()
    grant = MagicMock()
    grant.delete = AsyncMock(return_value=True)
    stack = ExitStack()
    stack.enter_context(patch("services.database.session_factory.AsyncSessionFactory", factory))
    stack.enter_context(
        patch(
            "services.connectors.binding_repository.ConnectorBindingRepository", return_value=repo
        )
    )
    stack.enter_context(
        patch("services.mcp.consumer.connector_grant_store.ConnectorGrantStore", return_value=grant)
    )
    stack.enter_context(
        patch("services.connectors.github_pat_store.delete_user_pat_at_rest", AsyncMock())
    )
    return stack


def _github_credential_gone():
    """The GitHub read-back (#2172) finds no credential: CONNECT_REQUIRED, no leg."""
    from types import SimpleNamespace

    from services.mcp.consumer.connector import DegradationReason

    return patch(
        "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter.resolve_credential",
        AsyncMock(return_value=SimpleNamespace(reason=DegradationReason.CONNECT_REQUIRED)),
    )


def _notion_store_ok():
    """The #358 user-key store clears cleanly (no DB in a unit test)."""
    scope = MagicMock()
    scope.__aenter__ = AsyncMock(return_value=AsyncMock())
    scope.__aexit__ = AsyncMock(return_value=False)
    factory = MagicMock()
    factory.session_scope_fresh.return_value = scope
    factory.session_scope_no_autocommit = factory.session_scope_fresh
    svc = MagicMock()
    svc.delete_user_key = AsyncMock(return_value=True)
    from contextlib import ExitStack

    stack = ExitStack()
    stack.enter_context(patch("services.database.session_factory.AsyncSessionFactory", factory))
    stack.enter_context(
        patch("services.security.user_api_key_service.UserAPIKeyService", return_value=svc)
    )
    return stack


class TestGitHubTokenLifecycle849:
    """Issue #849 Category B: GitHub token store/retrieve/delete must be user-scoped."""

    @pytest.mark.asyncio
    async def test_store_with_username_retrieve_with_same_username_succeeds(self):
        """Store with username -> retrieve with same username -> succeeds."""
        from services.infrastructure.keychain_service import KeychainService

        keychain = KeychainService()
        storage = {}

        def mock_store(provider, value, username=None):
            key = f"{username}_{provider}_api_key" if username else f"{provider}_api_key"
            storage[key] = value

        def mock_get(provider, username=None):
            key = f"{username}_{provider}_api_key" if username else f"{provider}_api_key"
            return storage.get(key)

        with (
            patch.object(keychain, "store_api_key", side_effect=mock_store),
            patch.object(keychain, "get_api_key", side_effect=mock_get),
        ):
            keychain.store_api_key("github_token", "ghp_test_token", username="user-abc")
            token = keychain.get_api_key("github_token", username="user-abc")
            assert token == "ghp_test_token"

    @pytest.mark.asyncio
    async def test_retrieve_with_different_username_returns_none(self):
        """Store with username A -> retrieve with username B -> returns None."""
        from services.infrastructure.keychain_service import KeychainService

        keychain = KeychainService()
        storage = {}

        def mock_store(provider, value, username=None):
            key = f"{username}_{provider}_api_key" if username else f"{provider}_api_key"
            storage[key] = value

        def mock_get(provider, username=None):
            key = f"{username}_{provider}_api_key" if username else f"{provider}_api_key"
            return storage.get(key)

        with (
            patch.object(keychain, "store_api_key", side_effect=mock_store),
            patch.object(keychain, "get_api_key", side_effect=mock_get),
        ):
            keychain.store_api_key("github_token", "ghp_test_token", username="user-abc")
            token = keychain.get_api_key("github_token", username="user-xyz")
            assert token is None

    @pytest.mark.asyncio
    async def test_save_github_token_uses_user_scoped_key(self):
        """save_github_token route handler must pass username=current_user.sub."""
        from web.api.routes.settings_integrations import save_github_token

        mock_keychain = MagicMock()
        mock_config = MagicMock()
        mock_config.clear_cache = MagicMock()
        mock_user = MagicMock()
        mock_user.sub = "user-123"

        with (
            patch.dict("os.environ", {}, clear=True),
            patch(
                "services.integrations.github.config_service.GitHubConfigService",
                return_value=mock_config,
            ),
            patch(
                "services.integrations.github.token_validator.verify_github_token",
                new=AsyncMock(return_value={"authenticated": True, "username": "testuser"}),
            ),
            patch(
                "services.infrastructure.keychain_service.KeychainService",
                return_value=mock_keychain,
            ),
            # #1982: the dual write's at-rest copy; pinned here as the route's
            # second collaborator, its own behaviour is tested with the helper.
            patch(
                "services.connectors.github_pat_store.store_user_pat_at_rest",
                new=AsyncMock(),
            ) as at_rest,
        ):
            await save_github_token("ghp_test", current_user=mock_user)
            mock_keychain.store_api_key.assert_called_once_with(
                "github_token", "ghp_test", username="user-123"
            )
            at_rest.assert_awaited_once_with("user-123", "ghp_test")

    @pytest.mark.asyncio
    async def test_disconnect_github_uses_user_scoped_key(self):
        """disconnect_github route handler must pass username=current_user.sub."""
        from web.api.routes.settings_integrations import disconnect_github

        mock_keychain = _async_keychain()
        mock_config = MagicMock()
        mock_config.clear_cache = MagicMock()
        mock_user = MagicMock()
        mock_user.sub = "user-123"

        with (
            _github_credential_gone(),
            _github_stores_ok(),
            patch.dict("os.environ", {"GITHUB_TOKEN": "ghp_test"}, clear=True),
            patch(
                "services.infrastructure.keychain_service.KeychainService",
                return_value=mock_keychain,
            ),
            patch(
                "services.integrations.github.config_service.GitHubConfigService",
                return_value=mock_config,
            ),
        ):
            result = await disconnect_github(current_user=mock_user)
            assert result["success"] is True
            mock_keychain.adelete_api_key.assert_any_await("github_token", "user-123")


class TestSlackOAuthStoreConsistency849:
    """Issue #849 Category E: Slack OAuth handler must use username param, not f-string."""

    @pytest.mark.asyncio
    async def test_oauth_store_uses_username_param_for_bot_token(self):
        """OAuth handler must store bot token with username= param, not f-string in key."""
        from services.integrations.slack.oauth_handler import SlackOAuthHandler

        mock_config_service = MagicMock()
        handler = SlackOAuthHandler(mock_config_service)

        mock_keychain = MagicMock()

        workspace_data = {
            "workspace_id": "W123",
            "workspace_name": "Test",
            "workspace_domain": "test",
            "territory": {"id": "T1"},
            "installation_time": "2026-01-01",
        }
        token_data = {
            "access_token": "xoxb-bot-token",
            "authed_user": {"access_token": "xoxp-user-token"},
            "bot_user_id": "B123",
            "app_id": "A123",
            "scope": "chat:write",
        }

        with patch(
            "services.infrastructure.keychain_service.KeychainService",
            return_value=mock_keychain,
        ):
            await handler._store_workspace_tokens(workspace_data, token_data, user_id="user-456")

        bot_call = mock_keychain.store_api_key.call_args_list[0]
        assert bot_call[0][0] == "slack_bot"
        assert bot_call[0][1] == "xoxb-bot-token"
        assert bot_call[1].get("username") == "user-456"

    @pytest.mark.asyncio
    async def test_oauth_store_uses_username_param_for_user_token(self):
        """OAuth handler must store user token with username= param, not f-string in key."""
        from services.integrations.slack.oauth_handler import SlackOAuthHandler

        mock_config_service = MagicMock()
        handler = SlackOAuthHandler(mock_config_service)

        mock_keychain = MagicMock()

        workspace_data = {
            "workspace_id": "W123",
            "workspace_name": "Test",
            "workspace_domain": "test",
            "territory": {"id": "T1"},
            "installation_time": "2026-01-01",
        }
        token_data = {
            "access_token": "xoxb-bot-token",
            "authed_user": {"access_token": "xoxp-user-token"},
            "bot_user_id": "B123",
            "app_id": "A123",
            "scope": "chat:write",
        }

        with patch(
            "services.infrastructure.keychain_service.KeychainService",
            return_value=mock_keychain,
        ):
            await handler._store_workspace_tokens(workspace_data, token_data, user_id="user-456")

        user_call = mock_keychain.store_api_key.call_args_list[1]
        assert user_call[0][0] == "slack_user"
        assert user_call[0][1] == "xoxp-user-token"
        assert user_call[1].get("username") == "user-456"


class TestConnectionTestKeyCorrectness849:
    """Issue #849 Category C: Connection test helpers must use correct key names + user_id."""

    @pytest.mark.asyncio
    async def test_slack_connection_test_without_a_user_reads_nothing(self):
        """#849 under #2284's shape: with no user there is no keychain read at all (the
        global ``slack_bot`` fallback is gone, as GitHub's went in #2012)."""
        from web.api.routes.integrations import _test_slack

        mock_keychain = MagicMock()
        mock_keychain.get_api_key.return_value = None

        with patch(
            "services.infrastructure.keychain_service.KeychainService",
            return_value=mock_keychain,
        ):
            result = await _test_slack()
        mock_keychain.get_api_key.assert_not_called()
        assert result["error_type"] == "not_configured"

    @pytest.mark.asyncio
    async def test_slack_connection_test_reads_the_users_config(self):
        """#2284: the Test button reads the user's token through the gated
        ``SlackConfigService.get_config(user_id=...)``, never the slot directly."""
        from services.integrations.slack.config_service import SlackConfig, SlackConfigService
        from web.api.routes.integrations import _test_slack

        with patch.object(
            SlackConfigService, "get_config", return_value=SlackConfig(bot_token="")
        ) as get_config:
            result = await _test_slack(user_id="user-789")
        get_config.assert_called_once_with(user_id="user-789")
        assert result["error_type"] == "not_configured"

    @pytest.mark.asyncio
    async def test_github_connection_test_never_falls_back_to_a_global_key(self):
        """#849 contract under #2012's shape: with no user there is no global keychain read
        (the latent fallback is gone); the result is not_configured and nothing resolves."""
        from web.api.routes.integrations import _test_github

        mock_keychain = MagicMock()
        mock_keychain.get_api_key.return_value = None
        resolve = AsyncMock()
        with (
            patch(
                "services.infrastructure.keychain_service.KeychainService",
                return_value=mock_keychain,
            ),
            patch(
                "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter.resolve_credential",
                new=resolve,
            ),
        ):
            result = await _test_github()
        assert result["error_type"] == "not_configured"
        mock_keychain.get_api_key.assert_not_called()
        resolve.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_github_connection_test_passes_user_id(self):
        """#849 contract under #2012's shape: the user's id reaches the ONE resolver, which
        owns the user-scoped keychain read (its own tests pin username=user_id there)."""
        from services.mcp.consumer.github_adapter import GitHubReposResult
        from web.api.routes.integrations import _test_github

        resolve = AsyncMock(return_value=MagicMock(reason=None, leg="pat"))
        with (
            patch(
                "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter.resolve_credential",
                new=resolve,
            ),
            patch(
                "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter.search_user_repositories",
                new=AsyncMock(return_value=GitHubReposResult(repositories=[])),
            ),
        ):
            await _test_github(user_id="user-789")
        resolve.assert_awaited_once_with("user-789")

    @pytest.mark.asyncio
    async def test_notion_settings_uses_user_scoped_key(self):
        """get_notion_settings must retrieve notion key with username=current_user.sub."""
        from web.api.routes.settings_integrations import get_notion_settings

        mock_keychain = MagicMock()
        mock_keychain.get_api_key.return_value = None
        mock_user = MagicMock()
        mock_user.sub = "user-notion-1"

        with patch(
            "services.infrastructure.keychain_service.KeychainService",
            return_value=mock_keychain,
        ):
            result = await get_notion_settings(current_user=mock_user)
            mock_keychain.get_api_key.assert_called_once_with("notion", username="user-notion-1")


class TestDisconnectKeyCorrectness849:
    """Issue #849 Category D: Disconnect endpoints must use correct key names + user_id."""

    @pytest.mark.asyncio
    async def test_slack_disconnect_source_uses_correct_keys(self):
        """Slack disconnect must delete slack_bot and slack_user with username, not
        slack_bot_token. #1334-P2: the clearing moved to the uniform disconnect helper
        (`services.connectors.disconnect`), so inspect that source (user_id form)."""
        import inspect

        from services.connectors import disconnect

        source = inspect.getsource(disconnect)

        # Verify user-scoped key deletion (code may be split across lines by black)
        assert 'for provider in ("slack_bot", "slack_user")' in source
        assert "_keychain_copy_gone(keychain, provider, user_id)" in source
        assert "adelete_api_key(provider, username)" in source
        assert 'delete_api_key("slack_bot_token")' not in source

    @pytest.mark.asyncio
    async def test_notion_disconnect_uses_user_scoped_key(self):
        """Notion disconnect must use notion with username=current_user.sub."""
        from web.api.routes.settings_integrations import disconnect_notion

        mock_keychain = _async_keychain()
        mock_user = MagicMock()
        mock_user.sub = "user-notion-1"

        with (
            patch(
                "services.infrastructure.keychain_service.KeychainService",
                return_value=mock_keychain,
            ),
            _notion_store_ok(),
        ):
            result = await disconnect_notion(current_user=mock_user)
            assert result["success"] is True
            mock_keychain.adelete_api_key.assert_awaited_once_with("notion", "user-notion-1")
