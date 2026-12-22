"""Issue 2749: a setup route makes no outbound call while it holds a database session.

Since issue 2582's web-routes family these routes take their session from the global
pool, so a slow provider or a slow GitHub held a pooled connection for its length.

- ``/setup/validate-key``: the session is held for the #268 format and strength check
  only. The provider is asked after the session has closed. The order a person can see
  is unchanged: format first, then the provider.
- ``/setup/projects``: the repo's format check and the GitHub call run before the
  session opens.
- ``/setup/complete``: stores with ``validate=False`` (it has since #527), so it asks no
  provider. The source pin below keeps it that way.

Each behaviour pin reads how many session scopes are open at the moment of the outbound
call. The reversal runs the old shape through the same probe and reads 1.
"""

from __future__ import annotations

import ast
import inspect
import textwrap
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

import web.api.routes.setup as setup
from services.config.llm_config_service import (
    KEY_CHECK_UNAVAILABLE,
    KEY_CHECK_UNAVAILABLE_MESSAGE,
    LLMConfigService,
    ValidationResult,
    humanize_validation_result,
)
from services.infrastructure.github_repo_validator import RepoValidationResult
from services.security.api_key_validator import APIKeyValidator
from services.security.user_api_key_service import UserAPIKeyService
from tests.utils.made_up_credentials import joined
from web.api.routes.setup import (
    GITHUB_OWNER_REPO_LINE,
    KEY_ACCEPTED_MESSAGE,
    KEY_CHECK_COULD_NOT_RUN_MESSAGE,
    ApiKeyValidateRequest,
    SetupProjectRequest,
    create_setup_project,
    validate_api_key,
)

pytestmark = pytest.mark.unit

MADE_UP_KEY = joined("sk-ant-", "not-a-real-key-2749")


class _Scopes:
    """Stands in for ``AsyncSessionFactory.session_scope_no_autocommit`` and counts the
    scopes open right now."""

    def __init__(self) -> None:
        self.open = 0
        self.opened = 0
        self.session = AsyncMock()

    @asynccontextmanager
    async def scope(self):
        self.open += 1
        self.opened += 1
        try:
            yield self.session
        finally:
            self.open -= 1


class _KeyCheck:
    """Doubles for the two checks under ``UserAPIKeyService``: the #268 format check and
    the provider's own. Each records how many scopes were open when it ran."""

    def __init__(self, scopes: _Scopes, *, format_ok: bool = True, verdict=None) -> None:
        self.scopes = scopes
        self.format_ok = format_ok
        self.verdict = verdict or ValidationResult(provider="anthropic", is_valid=True)
        self.calls: list[tuple[str, int]] = []

    async def format_check(self, _self, provider, api_key):
        self.calls.append(("format", self.scopes.open))
        return SimpleNamespace(
            overall_valid=self.format_ok,
            format_valid=self.format_ok,
            strength_acceptable=True,
            leak_safe=True,
            security_level="made-up",
            format_result=SimpleNamespace(message="not the shape of a key"),
        )

    async def provider_check(self, _self, provider, api_key):
        self.calls.append(("provider", self.scopes.open))
        return self.verdict

    def patches(self):
        probe = self
        scopes = self.scopes

        async def _format(self_, provider, api_key):
            return await probe.format_check(self_, provider, api_key)

        async def _provider(self_, provider, api_key):
            return await probe.provider_check(self_, provider, api_key)

        return (
            patch.object(APIKeyValidator, "validate_api_key", _format),
            patch.object(LLMConfigService, "validate_api_key_detailed", _provider),
            patch.object(setup.AsyncSessionFactory, "session_scope_no_autocommit", scopes.scope),
            patch(
                "services.security.user_api_key_service.audit_logger.log_api_key_event",
                new=AsyncMock(),
            ),
        )


async def _validate(probe: _KeyCheck):
    p1, p2, p3, p4 = probe.patches()
    with p1, p2, p3, p4:
        return await validate_api_key(
            ApiKeyValidateRequest(provider="anthropic", api_key=MADE_UP_KEY)
        )


# --- /setup/validate-key -------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_provider_is_asked_after_the_session_has_closed():
    scopes = _Scopes()
    probe = _KeyCheck(scopes)

    response = await _validate(probe)

    assert response.valid is True and response.message == KEY_ACCEPTED_MESSAGE
    # the format check ran inside the one session; the provider was asked with none open
    assert probe.calls == [("format", 1), ("provider", 0)]
    assert scopes.opened == 1 and scopes.open == 0


@pytest.mark.asyncio
async def test_a_key_the_provider_refuses_reads_as_before():
    scopes = _Scopes()
    verdict = ValidationResult(
        provider="anthropic", is_valid=False, error_message="invalid x-api-key"
    )
    probe = _KeyCheck(scopes, verdict=verdict)

    response = await _validate(probe)

    assert response.valid is False
    assert response.message == humanize_validation_result(verdict)
    assert probe.calls == [("format", 1), ("provider", 0)]


@pytest.mark.asyncio
async def test_a_check_that_could_not_run_reads_as_before():
    scopes = _Scopes()
    verdict = ValidationResult(
        provider="anthropic",
        is_valid=False,
        error_message=KEY_CHECK_UNAVAILABLE_MESSAGE,
        error_code=KEY_CHECK_UNAVAILABLE,
    )
    probe = _KeyCheck(scopes, verdict=verdict)

    response = await _validate(probe)

    assert response.valid is False
    assert response.message == KEY_CHECK_COULD_NOT_RUN_MESSAGE
    assert probe.calls == [("format", 1), ("provider", 0)]


@pytest.mark.asyncio
async def test_a_key_the_format_check_refuses_never_reaches_the_provider():
    """The order is unchanged: a key of the wrong shape is refused before any outbound
    call, and the person reads the format reason."""
    scopes = _Scopes()
    probe = _KeyCheck(scopes, format_ok=False)

    response = await _validate(probe)

    assert response.valid is False
    assert response.message.startswith("API key validation failed: Key format invalid")
    assert probe.calls == [("format", 1)]


@pytest.mark.asyncio
async def test_the_old_shape_asks_the_provider_inside_the_session():
    """Reversal: the call the route made before, through the same probe, reads 1."""
    scopes = _Scopes()
    probe = _KeyCheck(scopes)
    p1, p2, p3, p4 = probe.patches()
    with p1, p2, p3, p4:
        async with scopes.scope() as session:
            await UserAPIKeyService().store_user_key(
                user_id="validation-only",
                provider="anthropic",
                api_key=MADE_UP_KEY,
                session=session,
                validate=True,
                store=False,
            )

    assert probe.calls == [("format", 1), ("provider", 1)]


@pytest.mark.asyncio
async def test_check_key_with_provider_raises_as_the_validation_only_store_did():
    refused = ValidationResult(provider="openai", is_valid=False, error_message="no")
    with patch.object(
        LLMConfigService, "validate_api_key_detailed", AsyncMock(return_value=refused)
    ):
        with pytest.raises(ValueError) as caught:
            await UserAPIKeyService().check_key_with_provider("openai", MADE_UP_KEY)
    assert str(caught.value) == humanize_validation_result(refused)


# --- /setup/projects -----------------------------------------------------------------


def _project_doubles(project_id: str):
    project_repo = MagicMock()
    project_repo.create = AsyncMock(return_value=SimpleNamespace(id=project_id))
    repo_repo = MagicMock()
    repo_repo.create_repository = AsyncMock(return_value=SimpleNamespace(id=str(uuid4())))
    repo_repo.link_to_project = AsyncMock()
    configs = MagicMock()
    configs.get_default_repo_source = AsyncMock(return_value=None)
    configs.set_default_repo = AsyncMock()
    return project_repo, repo_repo, configs


@pytest.mark.asyncio
async def test_github_is_asked_before_the_project_session_opens():
    scopes = _Scopes()
    user_id, project_id = str(uuid4()), str(uuid4())
    project_repo, repo_repo, configs = _project_doubles(project_id)
    asked: list[int] = []

    async def _github(full_name, account):
        asked.append(scopes.open)
        return RepoValidationResult(validated=True, exists=True, accessible=True)

    with (
        patch.object(setup.AsyncSessionFactory, "session_scope_no_autocommit", scopes.scope),
        patch(
            "services.infrastructure.github_repo_validator.validate_github_repo_for_account",
            _github,
        ),
        patch("services.database.repositories.ProjectRepository", return_value=project_repo),
        patch("services.database.repositories.RepositoryRepository", return_value=repo_repo),
        patch("services.connectors.config_service.ConnectorConfigService", return_value=configs),
        patch.object(setup, "_wizard_repo_line", AsyncMock(return_value="")),
    ):
        result = await create_setup_project(
            SetupProjectRequest(
                user_id=user_id, project_name="Backend", github_repo="owner/backend-api"
            ),
            SimpleNamespace(sub=user_id),
        )

    assert asked == [0]  # no session open when GitHub was asked
    assert scopes.opened == 1 and scopes.open == 0
    # and what is stored is what was stored before
    assert result.success is True and result.project_id == project_id
    project_repo.create.assert_awaited_once()
    stored = repo_repo.create_repository.await_args[0][0]
    assert stored.full_name == "owner/backend-api" and stored.owner_id == user_id
    repo_repo.link_to_project.assert_awaited_once()
    configs.set_default_repo.assert_awaited_once_with(user_id, "owner/backend-api", source="user")
    scopes.session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_a_repo_of_the_wrong_shape_opens_no_session_and_asks_nobody():
    scopes = _Scopes()
    user_id = str(uuid4())
    github = AsyncMock()

    with (
        patch.object(setup.AsyncSessionFactory, "session_scope_no_autocommit", scopes.scope),
        patch(
            "services.infrastructure.github_repo_validator.validate_github_repo_for_account",
            github,
        ),
    ):
        with pytest.raises(HTTPException) as refused:
            await create_setup_project(
                SetupProjectRequest(user_id=user_id, project_name="Backend", github_repo="nope"),
                SimpleNamespace(sub=user_id),
            )

    assert refused.value.status_code == 400
    assert refused.value.detail == GITHUB_OWNER_REPO_LINE
    assert scopes.opened == 0
    github.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_project_with_no_repo_asks_nobody():
    scopes = _Scopes()
    user_id, project_id = str(uuid4()), str(uuid4())
    project_repo, _repo_repo, _configs = _project_doubles(project_id)
    github = AsyncMock()

    with (
        patch.object(setup.AsyncSessionFactory, "session_scope_no_autocommit", scopes.scope),
        patch(
            "services.infrastructure.github_repo_validator.validate_github_repo_for_account",
            github,
        ),
        patch("services.database.repositories.ProjectRepository", return_value=project_repo),
    ):
        result = await create_setup_project(
            SetupProjectRequest(user_id=user_id, project_name="Solo"),
            SimpleNamespace(sub=user_id),
        )

    assert result.success is True and result.repo_line == ""
    github.assert_not_awaited()
    scopes.session.commit.assert_awaited_once()


# --- the source pin, all three routes ------------------------------------------------

# Calls that leave the process: a provider, GitHub, Notion.
OUTBOUND = {
    "check_key_with_provider",
    "validate_api_key_detailed",
    "validate_github_repo_for_account",
    "validate_github_repo",
    "_github_token_status",
    "validate_notion_key_and_get_workspace",
}
ROUTES = ["validate_api_key", "complete_setup", "create_setup_project"]


def _name(call: ast.Call) -> str:
    func = call.func
    return func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")


def outbound_inside_a_session(source: str) -> list[str]:
    """Every outbound call written inside an ``async with ...session_scope...`` block,
    and every ``store_user_key`` there that does not say ``validate=False`` (its default
    asks the provider)."""
    found: list[str] = []
    tree = ast.parse(textwrap.dedent(source))
    for block in ast.walk(tree):
        if not isinstance(block, ast.AsyncWith):
            continue
        opens_session = any(
            isinstance(item.context_expr, ast.Call) and "session_scope" in _name(item.context_expr)
            for item in block.items
        )
        if not opens_session:
            continue
        for node in ast.walk(block):
            if not isinstance(node, ast.Call):
                continue
            name = _name(node)
            if name in OUTBOUND:
                found.append(name)
            if name == "store_user_key":
                says_no = any(
                    kw.arg == "validate"
                    and isinstance(kw.value, ast.Constant)
                    and kw.value.value is False
                    for kw in node.keywords
                )
                if not says_no:
                    found.append("store_user_key without validate=False")
    return found


@pytest.mark.parametrize("route", ROUTES)
def test_no_outbound_call_is_written_inside_a_session_block(route):
    source = inspect.getsource(getattr(setup, route))
    assert "session_scope" in source  # the route still opens one; the pin is not vacuous
    assert outbound_inside_a_session(source) == []


def test_the_helper_complete_setup_calls_inside_its_session_asks_no_provider():
    """``_copy_saved_key_for_first_account`` runs inside ``/setup/complete``'s session
    and stores a key; it must keep ``validate=False``."""
    source = inspect.getsource(setup._copy_saved_key_for_first_account)
    stores = [
        node
        for node in ast.walk(ast.parse(textwrap.dedent(source)))
        if isinstance(node, ast.Call) and _name(node) == "store_user_key"
    ]
    assert len(stores) == 1
    assert any(
        kw.arg == "validate" and isinstance(kw.value, ast.Constant) and kw.value.value is False
        for kw in stores[0].keywords
    )
    assert not (
        OUTBOUND
        & {
            _name(n)
            for n in ast.walk(ast.parse(textwrap.dedent(source)))
            if isinstance(n, ast.Call)
        }
    )


def test_the_source_pin_catches_the_old_shapes():
    """Reversal: the two blocks as they were written before this issue."""
    old_key_check = """
    async def route():
        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            await service.store_user_key(
                user_id="validation-only", provider=p, api_key=k, session=session,
                validate=True, store=False,
            )
    """
    old_project = """
    async def route():
        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            created = await project_repo.create(name=n)
            validation = await validate_github_repo_for_account(repo_name, user_id)
    """
    assert outbound_inside_a_session(old_key_check) == ["store_user_key without validate=False"]
    assert outbound_inside_a_session(old_project) == ["validate_github_repo_for_account"]
