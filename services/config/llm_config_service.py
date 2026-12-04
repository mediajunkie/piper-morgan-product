"""
LLM Configuration Service - Secure key management and validation

Responsibilities:
- Load API keys from environment variables
- Validate keys with real API calls
- Provide clear error messages
- Provider selection and exclusion logic (Phase 2)

Architecture:
- Single source of truth for LLM configuration
- Environment variable storage (Phase 1)
- Intelligent provider selection with fallbacks (Phase 2)
- OS keychain support (Phase 3)
"""

import asyncio
import os
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

import structlog

from services.infrastructure.keychain_service import KeychainService

try:
    import httpx
except ImportError:
    httpx = None
    # Will raise clear error if validation attempted

logger = structlog.get_logger()


# #2125 (Arch's ruling, 2026-10-22): a timeout, a network fault or a bug of ours is not a
# verdict on the key. Those results carry this code, the key is left unjudged, and the one
# fixed line below reaches the person; the cause goes to the server log.
# Issue 2516: the code's own defaults when the env vars are unset. Pinned in
# tests/config/test_default_provider_2516.py.
DEFAULT_PROVIDER_FALLBACK = "anthropic"
DEFAULT_FALLBACK_CHAIN = "anthropic,openai,gemini,perplexity"

KEY_CHECK_UNAVAILABLE = "KEY_CHECK_UNAVAILABLE"
# CXO's words (2026-10-22 09:31): the page says the key was not judged.
KEY_CHECK_UNAVAILABLE_MESSAGE = (
    "The key check couldn't run just now. Your key wasn't rejected. Try again in a moment; "
    "if it keeps failing, tell us."
)


class KeyCheckUnavailable(RuntimeError):
    """The key could not be checked (not a ValueError: routes must not read it as
    "invalid"). Raised by UserAPIKeyService when the validator reports
    KEY_CHECK_UNAVAILABLE or itself fails."""


def _key_check_unavailable(provider: str, exc: Optional[BaseException]) -> "ValidationResult":
    logger.warning(
        "key_check_unavailable",
        provider=provider,
        error_type=type(exc).__name__ if exc is not None else "timeout",
    )
    return ValidationResult(
        provider=provider,
        is_valid=False,
        error_message=KEY_CHECK_UNAVAILABLE_MESSAGE,
        error_code=KEY_CHECK_UNAVAILABLE,
    )


@dataclass
class ValidationResult:
    """Result of provider key validation"""

    provider: str
    is_valid: bool
    error_message: Optional[str] = None
    error_code: Optional[str] = None


def _safe_response_body(response: Any, limit: int = 500) -> str:
    """Best-effort provider response body text, for the ValidationResult's
    error_message. Provider error bodies (both OpenAI's and Anthropic's JSON
    error envelopes) carry the specific cause — e.g. `"type": "insufficient_quota"`
    or `"type": "authentication_error"` — that status code + reason_phrase alone
    discard. Truncated and never raises: a body we can't read must not break
    validation itself (#1718).
    """
    try:
        text = response.text
    except Exception:  # silent-ok: best-effort diagnostic text only (#1718) —
        # a body we can't read must degrade to "no extra detail", never break
        # key validation itself; the caller already has status_code+error_code.
        return ""
    if not text:
        return ""
    return text[:limit]


def humanize_validation_result(result: "ValidationResult") -> str:
    """Route a key-validation failure's specific cause through the SAME
    user-facing translator the runtime chat path already uses
    (services.ui_messages.user_friendly_errors), so a save-time failure (key
    rejected vs. no credits/billing) gets the identical honest sentence a
    runtime chat failure already gets (#1718).

    Only substitutes when the translator actually recognizes the cause as an
    `llm_key` failure (invalid credential / out of quota) — real provider
    error bodies already contain the substrings those patterns key on
    (`insufficient_quota`, `authentication_error`, `invalid_api_key`, ...).
    For anything else (network error, missing dependency, an unrecognized
    provider response) this returns the raw `error_message` unchanged rather
    than downgrading to a vaguer generic sentence.
    """
    if result.is_valid:
        return ""
    if result.error_code == KEY_CHECK_UNAVAILABLE:
        return KEY_CHECK_UNAVAILABLE_MESSAGE
    from services.ui_messages.user_friendly_errors import make_error_user_friendly

    probe_text = f"{result.error_code or ''}: {result.error_message or ''}"
    friendly = make_error_user_friendly(Exception(probe_text))
    if friendly.get("category") == "llm_key":
        return friendly["message"]
    return result.error_message or "API key validation failed"


@dataclass
class ProviderConfig:
    """Configuration for a single LLM provider"""

    name: str
    env_var: str
    api_key: Optional[str]
    validation_endpoint: str
    required: bool = False


class LLMProvider(Enum):
    """Supported LLM providers"""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    PERPLEXITY = "perplexity"


class Environment(Enum):
    """Deployment environment"""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class LLMConfigService:
    """
    Central service for LLM configuration management

    Usage:
        service = LLMConfigService()
        await service.validate_all_providers()

        # Get provider API key
        openai_key = service.get_api_key("openai")
    """

    def __init__(self, keychain_service: Optional[KeychainService] = None):
        """
        Initialize service and load configuration from environment

        Args:
            keychain_service: Optional KeychainService for testing (uses default if None)
        """
        self._keychain_service = keychain_service or KeychainService()
        self._load_provider_configs()
        self._load_selection_config()

    def _load_provider_configs(self) -> None:
        """Load provider configurations from environment variables"""
        # Define provider configurations
        self._providers: Dict[str, ProviderConfig] = {
            "openai": ProviderConfig(
                name="openai",
                env_var="OPENAI_API_KEY",
                api_key=os.getenv("OPENAI_API_KEY"),
                validation_endpoint="https://api.openai.com/v1/models",
                required=False,  # #940: No single provider is required
            ),
            "anthropic": ProviderConfig(
                name="anthropic",
                env_var="ANTHROPIC_API_KEY",
                api_key=os.getenv("ANTHROPIC_API_KEY"),
                validation_endpoint="https://api.anthropic.com/v1/messages",
                required=False,
            ),
            "gemini": ProviderConfig(
                name="gemini",
                env_var="GEMINI_API_KEY",
                api_key=os.getenv("GEMINI_API_KEY"),
                validation_endpoint="https://generativelanguage.googleapis.com/v1/models",
                required=False,
            ),
            "perplexity": ProviderConfig(
                name="perplexity",
                env_var="PERPLEXITY_API_KEY",
                api_key=os.getenv("PERPLEXITY_API_KEY"),
                validation_endpoint="https://api.perplexity.ai/chat/completions",
                required=False,
            ),
        }

    def _load_selection_config(self) -> None:
        """Load provider selection configuration from environment"""

        # Current environment
        env_value = os.getenv("PIPER_ENVIRONMENT", "development")
        try:
            self._environment = Environment(env_value)
        except ValueError:
            logger.warning(f"Invalid PIPER_ENVIRONMENT: {env_value}, defaulting to development")
            self._environment = Environment.DEVELOPMENT

        # Excluded providers (comma-separated list)
        excluded = os.getenv("PIPER_EXCLUDED_PROVIDERS", "")
        self._excluded_providers = [p.strip() for p in excluded.split(",") if p.strip()]

        # Default provider
        # Issue 2516 (Arch, 2026-12-04): with no recorded choice the default is Anthropic,
        # the provider the invitation names and the one the router is measured on. The
        # env var, when set, still wins; an account's own recorded choice wins over both.
        self._default_provider = os.getenv("PIPER_DEFAULT_PROVIDER", DEFAULT_PROVIDER_FALLBACK)

        # Fallback chain (comma-separated, in priority order)
        fallback = os.getenv("PIPER_FALLBACK_PROVIDERS", DEFAULT_FALLBACK_CHAIN)
        self._fallback_chain = [p.strip() for p in fallback.split(",") if p.strip()]

        logger.debug(
            f"Selection config loaded: env={self._environment.value}, "
            f"excluded={self._excluded_providers}, default={self._default_provider}"
        )

    def get_configured_providers(
        self, user_id: Optional[str] = None, *, include_server_keys: bool = False
    ) -> List[str]:
        """Return providers with API keys configured AND authorized for the caller.

        #2127 (Arch's ruling, 2026-10-22): a provider is AVAILABLE to a call only
        if THIS REQUEST bound a key for it (``get_api_key`` step 0), intersected
        with consent. The server's own keychain slot and env var (steps 1 and 2)
        are not availability: since #1812 ``request_spend_key`` has no server arm,
        so counting them only ever selected a provider guaranteed to refuse.
        Served on alpha: an env ``ANTHROPIC_API_KEY`` made anthropic "configured"
        for an OpenAI-only account, selection picked it, and the turn refused with
        "add a key" to a user who had one. ``include_server_keys=True`` is for the
        operator surfaces that describe the SERVER's own keys (the ``main.py``
        CLI listing, ``validate_all_providers`` at startup); nothing that selects
        a provider for a turn may pass it.

        #946: setup stores an 'authorized_llm_providers' consent list. Only
        providers on that list are returned — stale keys from previous installs
        are filtered out.

        #1415: the consent list resolves PER USER (the acting principal's list
        first, then the server/global list, else legacy all-configured).

        #1816/#1815 Gap 2: a consent-read FAILURE raises ``ConsentUnreadableError``
        and is deliberately NOT caught here. Census F1's fail-closed branch was
        unreachable (the keychain's credential swallow meant a real store failure
        arrived as an empty list, i.e. fail-OPEN), and its chosen degradation —
        narrow to the server default — assumed a server key PM has ruled is not a
        concept (#1812). Propagating the refusal is the closed state now. Anything
        that catches it here and substitutes a list re-opens the boundary.

        Raises:
            ConsentUnreadableError: the caller's consent list could not be read.
        """
        from services.llm.provider_selection import resolve_authorized_providers

        # Check which providers have keys available
        if include_server_keys:
            all_configured = [
                name for name in self._providers.keys() if self.get_api_key(name) is not None
            ]
        else:
            from services.llm.request_key import get_request_api_key

            all_configured = [name for name in self._providers.keys() if get_request_api_key(name)]

        filtered = resolve_authorized_providers(
            user_id,
            all_configured,
            keychain=self._keychain_service,
        )
        if filtered != all_configured:
            logger.debug(
                "provider_consent_filter",
                all_configured=all_configured,
                filtered=filtered,
                user_scoped=bool(user_id),
            )
        return filtered

    def get_available_providers(self, user_id: Optional[str] = None) -> List[str]:
        """
        Return list of providers that are:
        1. Configured (have valid API keys)
        2. Authorized for the acting principal (#946/#1415 consent filter)
        3. Not excluded
        4. Available in current environment
        """
        configured = self.get_configured_providers(user_id)

        # Filter out excluded providers
        available = [
            provider for provider in configured if provider not in self._excluded_providers
        ]

        return available

    def get_api_key(self, provider: str, *, include_request_key: bool = True) -> Optional[str]:
        """
        Get the API key to use for ``provider`` on THIS call.

        Resolution order:
          0. (#1814) the key the CURRENT REQUEST already resolved for its acting
             principal — the BYOC ContextVar in ``services/llm/request_key.py``,
             populated by ``resolve_request_api_key`` (header > the user's OWN stored
             key, else refuse — #1812 step 5 deleted the operator rung). #1819:
             provider-keyed — the
             mapping is asked for THIS provider (the header's key binds under
             ``REQUEST_KEY_PROVIDER``; stored keys bind under their own row's
             provider).
          1. the server's own keychain slot (secure storage)
          2. the server's own environment variable (migration fallback)

        #1814 — WHY STEP 0 EXISTS. Provider SELECTION became principal-aware in
        #946/#1415 (``get_configured_providers(user_id)``, ``get_default_provider(
        user_id)``); credential RESOLUTION did not. That asymmetry was invisible while
        ``/setup/complete`` also wrote the caller's key into the global slot as a side
        effect. #1810 correctly removed that write — and with the global slot now empty,
        this method returned ``None`` for every provider, so
        ``get_configured_providers`` returned ``[]``, ``get_default_provider`` raised,
        and ``LLMClient._complete_raw`` reported "No LLM providers configured. Add an
        API key in Settings." to a user whose key WAS stored and WAS already resolved
        for that very request. The availability gate refused on behalf of a consumer
        (``_anthropic_complete`` → ``anthropic_client_for_request``) that would have
        succeeded.

        This adds NO new credential source and NO server-owned key: step 0 reads the
        same ContextVar the Anthropic call itself reads, so the gate and the consumer
        can no longer disagree. A caller with no key of their own binds nothing here and
        is still refused honestly upstream at the route (#1807 / #1320).

        Args:
            provider: Provider name (openai, anthropic, gemini, perplexity)
            include_request_key: keyword-only. ``False`` skips step 0, i.e. "the
                SERVER's own key, ignoring whatever this request bound". Required by
                ``LLMClient._init_clients``, which builds long-lived singleton clients
                and can run inside a request — baking a request-scoped user key into one
                would serve it to the NEXT caller.

        Returns:
            API key if found, None otherwise
        """
        if provider not in self._providers:
            logger.debug(f"Unknown provider: {provider}")
            return None

        # Priority 0: this request's own resolved key (#1814).
        # #1819: the binding is provider-keyed now (the user's stored openai key binds
        # alongside their anthropic one), so ask the mapping for THIS provider — a key
        # bound for one provider is never reported for another (#1815's constraint).
        if include_request_key:
            from services.llm.request_key import get_request_api_key

            request_key = get_request_api_key(provider)
            if request_key:
                # Never logged — credential handling (see request_key.py).
                return request_key

        # Priority 1: Try keychain (secure storage)
        key = self._keychain_service.get_api_key(provider)
        if key:
            # Note: keychain_service already logs the retrieval
            return key

        # Priority 2: Try environment (migration fallback)
        env_var = f"{provider.upper()}_API_KEY"
        key = os.getenv(env_var)
        if key:
            logger.warning(
                f"{provider} key retrieved from environment variable",
                env_var=env_var,
                recommendation="Migrate to keychain for security",
            )
            return key

        # Not found in either location
        logger.debug(f"No API key found for {provider}")
        return None

    def get_migration_status(self) -> Dict[str, Any]:
        """
        Get migration status for all providers

        Shows which keys are in keychain vs environment to help
        with migration planning.

        Returns:
            Dict with migration status for each provider
        """
        providers = ["openai", "anthropic", "gemini", "perplexity"]
        status = self._keychain_service.check_migration_status(providers)

        summary = {
            "total_providers": len(providers),
            "in_keychain": sum(1 for s in status.values() if s.exists_in_keychain),
            "in_env": sum(1 for s in status.values() if s.exists_in_env),
            "missing": sum(
                1 for s in status.values() if not s.exists_in_keychain and not s.exists_in_env
            ),
            "needs_migration": sum(
                1 for s in status.values() if s.exists_in_env and not s.exists_in_keychain
            ),
            "providers": status,
        }

        return summary

    def migrate_key_to_keychain(self, provider: str) -> bool:
        """
        Migrate API key from environment to keychain

        Reads key from environment variable and stores it securely
        in keychain. Does not delete from environment (manual step).

        Args:
            provider: Provider name to migrate

        Returns:
            True if migration successful, False otherwise
        """
        # Get key from environment
        env_var = f"{provider.upper()}_API_KEY"
        key = os.getenv(env_var)

        if not key:
            logger.warning(f"No {provider} key in environment to migrate")
            return False

        # Store in keychain
        try:
            self._keychain_service.store_api_key(provider, key)
            logger.info(
                f"Migrated {provider} key to keychain",
                provider=provider,
                recommendation=f"Remove {env_var} from .env file",
            )
            return True
        except Exception as e:
            logger.error(f"Failed to migrate {provider} key: {e}")
            return False

    def get_default_provider(self, user_id: Optional[str] = None) -> str:
        """
        Get the default provider to use for the acting principal.

        Priority (#1415 — resolved statelessly per call, never cached):
        1. The ACTING USER's setup choice (username-scoped keychain slot)
        2. The server/global setup choice (legacy single-user slot)
        3. PIPER_DEFAULT_PROVIDER env var
        4. First available provider

        Every step is validated against the caller's consent-filtered available
        set, so one user's choice can never pin another user's provider, and a
        stored choice pointing at an unavailable provider falls through instead
        of locking the user out.

        Raises:
            ValueError: If no providers available
        """
        from services.llm.provider_selection import resolve_default_provider

        available = self.get_available_providers(user_id)

        choice = resolve_default_provider(
            user_id,
            available,
            env_default=self._default_provider,
            keychain=self._keychain_service,
        )
        if choice is None:
            raise ValueError("No LLM providers available. Check configuration.")
        if choice != self._default_provider and self._default_provider not in available:
            logger.warning(
                f"Default provider {self._default_provider} not available, using {choice}"
            )
        return choice

    def get_provider_with_fallback(self, preferred: Optional[str] = None) -> str:
        """
        Get provider with fallback logic

        Args:
            preferred: Preferred provider (optional)

        Returns:
            Provider name to use

        Logic:
        1. If preferred specified and available, use it
        2. Otherwise use default provider
        3. If default not available, use first in fallback chain
        """
        available = self.get_available_providers()

        if not available:
            raise ValueError("No LLM providers available")

        # Try preferred provider first
        if preferred and preferred in available:
            return preferred

        # Try default provider
        if self._default_provider in available:
            return self._default_provider

        # Try fallback chain in order
        for provider in self._fallback_chain:
            if provider in available:
                logger.info(f"Using fallback provider: {provider}")
                return provider

        # Last resort: first available
        logger.warning(f"All fallbacks exhausted, using {available[0]}")
        return available[0]

    def is_provider_excluded(self, provider: str) -> bool:
        """Check if provider is excluded"""
        return provider in self._excluded_providers

    def get_environment(self) -> Environment:
        """Get current environment"""
        return self._environment

    async def validate_provider(self, provider: str) -> ValidationResult:
        """
        Validate provider API key with real API call

        Makes lightweight API call to verify key works.
        """
        if provider not in self._providers:
            return ValidationResult(
                provider=provider,
                is_valid=False,
                error_message=f"Unknown provider: {provider}",
            )

        config = self._providers[provider]

        # Get API key using keychain-first fallback
        api_key = self.get_api_key(provider)
        if api_key is None:
            return ValidationResult(
                provider=provider,
                is_valid=False,
                error_message=f"{config.env_var} not set in environment",
            )

        # Update config with actual key for validation
        config.api_key = api_key

        # Validate with provider-specific logic
        if provider == "openai":
            return await self._validate_openai(config)
        elif provider == "anthropic":
            return await self._validate_anthropic(config)
        elif provider == "gemini":
            return await self._validate_gemini(config)
        elif provider == "perplexity":
            return await self._validate_perplexity(config)

        return ValidationResult(
            provider=provider,
            is_valid=False,
            error_message=f"No validation implemented for {provider}",
        )

    async def validate_api_key_detailed(self, provider: str, api_key: str) -> ValidationResult:
        """
        Validate a specific API key for a provider and return the FULL
        ValidationResult (is_valid + error_code + the provider's own
        error_message), instead of collapsing it to a bare bool.

        This method validates any given API key, not just the configured one.
        Used for user-provided API key validation in multi-user scenarios.

        Callers that need to tell the user WHY validation failed (a rejected
        credential vs. no credits/billing, #1718) use this and pass the
        result through `humanize_validation_result()`. `validate_api_key()`
        below stays a thin bool wrapper for the many existing callers that
        only need pass/fail.

        Args:
            provider: Provider name (openai, anthropic, gemini, perplexity)
            api_key: API key to validate

        Returns:
            ValidationResult with is_valid, error_code, error_message

        Issue #228 CORE-USERS-API - User key validation
        Issue #1718 - preserve the specific cause instead of discarding it
        """
        if provider not in self._providers:
            return ValidationResult(
                provider=provider,
                is_valid=False,
                error_message=f"Unknown provider: {provider}",
                error_code="UNKNOWN_PROVIDER",
            )

        # Create temporary config with the provided key
        config = self._providers[provider]
        temp_config = ProviderConfig(
            name=config.name,
            env_var=config.env_var,
            api_key=api_key,  # Use provided key
            validation_endpoint=config.validation_endpoint,
            required=False,
        )

        # Validate with provider-specific logic
        try:
            if provider == "openai":
                return await self._validate_openai(temp_config)
            elif provider == "anthropic":
                return await self._validate_anthropic(temp_config)
            elif provider == "gemini":
                return await self._validate_gemini(temp_config)
            elif provider == "perplexity":
                return await self._validate_perplexity(temp_config)
            else:
                return ValidationResult(
                    provider=provider,
                    is_valid=False,
                    error_message=f"No validation implemented for {provider}",
                    error_code="UNSUPPORTED_PROVIDER",
                )
        except Exception as e:
            return _key_check_unavailable(provider, e)

    async def validate_api_key(self, provider: str, api_key: str) -> bool:
        """
        Validate a specific API key for a provider.

        This method validates any given API key, not just the configured one.
        Used for user-provided API key validation in multi-user scenarios.

        Thin bool wrapper around `validate_api_key_detailed()` — use that
        method instead when the caller needs to tell the user WHY validation
        failed (#1718).

        Args:
            provider: Provider name (openai, anthropic, gemini, perplexity)
            api_key: API key to validate

        Returns:
            True if valid, False otherwise

        Issue #228 CORE-USERS-API - User key validation
        """
        result = await self.validate_api_key_detailed(provider, api_key)
        return result.is_valid

    async def _validate_openai(self, config: ProviderConfig) -> ValidationResult:
        """Validate OpenAI API key"""
        if httpx is None:
            return ValidationResult(
                provider=config.name,
                is_valid=False,
                error_message="httpx library not installed",
                error_code="MISSING_DEPENDENCY",
            )

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    config.validation_endpoint,
                    headers={"Authorization": f"Bearer {config.api_key}"},
                )

                if response.status_code == 200:
                    return ValidationResult(provider=config.name, is_valid=True)
                elif response.status_code in [401, 403]:
                    # #1718: a rejected credential — separate from "everything
                    # else" so a 429 insufficient_quota (no credits) doesn't
                    # get mislabeled AUTH_ERROR / "invalid key". Body included:
                    # OpenAI's real error envelope carries `"code":
                    # "invalid_api_key"`, the exact substring the runtime
                    # translator already keys on.
                    return ValidationResult(
                        provider=config.name,
                        is_valid=False,
                        error_message=(
                            f"Invalid API key: {response.status_code} {response.reason_phrase} "
                            f"{_safe_response_body(response)}"
                        ),
                        error_code="AUTH_ERROR",
                    )
                else:
                    # A valid credential the provider still rejected for another
                    # reason (quota/billing exhausted, permission, rate limit).
                    # Body included: OpenAI's insufficient_quota envelope
                    # carries `"type": "insufficient_quota"` verbatim.
                    return ValidationResult(
                        provider=config.name,
                        is_valid=False,
                        error_message=(
                            f"Validation failed: {response.status_code} {response.reason_phrase} "
                            f"{_safe_response_body(response)}"
                        ),
                        error_code="VALIDATION_ERROR",
                    )

        except httpx.TimeoutException:
            return _key_check_unavailable(config.name, None)
        except Exception as e:
            return _key_check_unavailable(config.name, e)

    async def _validate_anthropic(self, config: ProviderConfig) -> ValidationResult:
        """Validate Anthropic API key"""
        if httpx is None:
            return ValidationResult(
                provider=config.name,
                is_valid=False,
                error_message="httpx library not installed",
                error_code="MISSING_DEPENDENCY",
            )

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Minimal request to check auth
                response = await client.post(
                    config.validation_endpoint,
                    headers={
                        "x-api-key": config.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": "claude-haiku-4-5-20251001",
                        "max_tokens": 1,
                        "messages": [{"role": "user", "content": "Hi"}],
                    },
                )

                if response.status_code in [200, 201]:
                    return ValidationResult(provider=config.name, is_valid=True)
                elif response.status_code in [401, 403]:
                    # #1718: body included — Anthropic's real error envelope
                    # carries `"type": "authentication_error"` / "invalid
                    # x-api-key" verbatim, the substrings the runtime
                    # translator already keys on.
                    return ValidationResult(
                        provider=config.name,
                        is_valid=False,
                        error_message=(
                            f"Invalid API key: {response.status_code} Unauthorized "
                            f"{_safe_response_body(response)}"
                        ),
                        error_code="AUTH_ERROR",
                    )
                else:
                    # A valid credential the provider still rejected (e.g. a
                    # 400/429 on an empty-credit account). Body included so
                    # the no-credits case is diagnosable, not just "failed".
                    return ValidationResult(
                        provider=config.name,
                        is_valid=False,
                        error_message=(
                            f"Validation failed: {response.status_code} {response.reason_phrase} "
                            f"{_safe_response_body(response)}"
                        ),
                        error_code="VALIDATION_ERROR",
                    )

        except httpx.TimeoutException:
            return _key_check_unavailable(config.name, None)
        except Exception as e:
            return _key_check_unavailable(config.name, e)

    async def _validate_gemini(self, config: ProviderConfig) -> ValidationResult:
        """Validate Gemini API key"""
        if httpx is None:
            return ValidationResult(
                provider=config.name,
                is_valid=False,
                error_message="httpx library not installed",
                error_code="MISSING_DEPENDENCY",
            )

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{config.validation_endpoint}?key={config.api_key}",
                )

                if response.status_code == 200:
                    return ValidationResult(provider=config.name, is_valid=True)
                elif response.status_code in [401, 403]:
                    # #1870 (#1718 fix pattern applied): a rejected credential.
                    # Live-verified 2026-09-24 against generativelanguage.googleapis.com/
                    # v1/models: an UNKEYED request (no `key=` param) returns 403
                    # PERMISSION_DENIED ("Method doesn't allow unregistered callers...").
                    # 401 is included for symmetry with the other providers even
                    # though it wasn't observed live.
                    return ValidationResult(
                        provider=config.name,
                        is_valid=False,
                        error_message=(
                            f"Invalid API key: {response.status_code} "
                            f"{_safe_response_body(response)}"
                        ),
                        error_code="AUTH_ERROR",
                    )
                else:
                    # A malformed/revoked key OR a valid-but-rejected one falls here.
                    # Live-verified 2026-09-24: Gemini's actual invalid-key response
                    # is HTTP 400 with status "INVALID_ARGUMENT" / reason
                    # "API_KEY_INVALID" and message "API key not valid. Please pass
                    # a valid API key." — NOT 401/403, unlike OpenAI/Anthropic. Per
                    # the #1718 pattern (401/403 only -> AUTH_ERROR), this correctly
                    # buckets VALIDATION_ERROR; the real cause still reaches the
                    # caller via the body text below (humanize_validation_result
                    # does its own text-pattern match, independent of error_code).
                    # No real quota/billing 4xx envelope for Gemini's classic
                    # v1/models endpoint was found or live-reproducible (the
                    # documented 429 quota_exceeded shape is for a different API
                    # surface, the newer "Interactions API" — not invented here).
                    return ValidationResult(
                        provider=config.name,
                        is_valid=False,
                        error_message=(
                            f"Validation failed: {response.status_code} "
                            f"{_safe_response_body(response)}"
                        ),
                        error_code="VALIDATION_ERROR",
                    )

        except httpx.TimeoutException:
            return _key_check_unavailable(config.name, None)
        except Exception as e:
            return _key_check_unavailable(config.name, e)

    async def _validate_perplexity(self, config: ProviderConfig) -> ValidationResult:
        """Validate Perplexity API key"""
        if httpx is None:
            return ValidationResult(
                provider=config.name,
                is_valid=False,
                error_message="httpx library not installed",
                error_code="MISSING_DEPENDENCY",
            )

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Minimal request to check auth
                # Note: Correct model name is just "sonar" (not llama-3.1-sonar-small-128k-online)
                response = await client.post(
                    config.validation_endpoint,
                    headers={
                        "Authorization": f"Bearer {config.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "sonar",  # Fixed: Use correct Perplexity model name
                        "messages": [{"role": "user", "content": "test"}],
                        "max_tokens": 1,
                    },
                )

                if response.status_code in [200, 201]:
                    return ValidationResult(provider=config.name, is_valid=True)
                elif response.status_code in [401, 403]:
                    # #1870 (#1718 fix pattern applied). Live-verified 2026-09-24
                    # against api.perplexity.ai/chat/completions: a malformed key
                    # returns 401 with body `{"error":{"message":"Invalid API key
                    # provided...","type":"invalid_api_key","code":401}}` — the
                    # `invalid_api_key` substring already matches the runtime
                    # translator's pattern. Body included below.
                    #
                    # ⚠️ Caveat (per Perplexity community reports, not independently
                    # reproducible without a depleted-credit account): Perplexity is
                    # reported to also return 401 for an account that is OUT OF
                    # CREDITS, not just a malformed/revoked key — unlike OpenAI/
                    # Anthropic, which separate that case onto a different status
                    # (429/400). If that's accurate, this AUTH_ERROR bucketing (and
                    # the "invalid_api_key"-shaped body some no-credits responses may
                    # carry) could still show "your key is invalid" wording for a
                    # no-credits account. Not fixed here — no live no-credits
                    # envelope to confirm the actual body shape against; flagging
                    # for CXO/PM per the issue's "report the disagreement, don't
                    # invent" guidance.
                    return ValidationResult(
                        provider=config.name,
                        is_valid=False,
                        error_message=(
                            f"Invalid API key: {response.status_code} Unauthorized "
                            f"{_safe_response_body(response)}"
                        ),
                        error_code="AUTH_ERROR",
                    )
                else:
                    return ValidationResult(
                        provider=config.name,
                        is_valid=False,
                        error_message=(
                            f"Validation failed: {response.status_code} "
                            f"{_safe_response_body(response)}"
                        ),
                        error_code="VALIDATION_ERROR",
                    )

        except httpx.TimeoutException:
            return _key_check_unavailable(config.name, None)
        except Exception as e:
            return _key_check_unavailable(config.name, e)

    async def validate_all_providers(self) -> Dict[str, ValidationResult]:
        """
        Validate all configured providers

        Returns dict of provider -> ValidationResult
        Logs results and raises if required provider fails
        """
        configured = self.get_configured_providers(include_server_keys=True)

        if not configured:
            logger.warning("No LLM providers configured")
            return {}

        # Validate all providers concurrently
        tasks = [self.validate_provider(provider) for provider in configured]
        results = await asyncio.gather(*tasks)

        # Create results dict
        validation_results = {result.provider: result for result in results}

        # Log results
        for provider, result in validation_results.items():
            if result.is_valid:
                logger.info(f"✅ {provider}: Valid")
            else:
                logger.warning(f"❌ {provider}: {result.error_message}")

        # Check required providers
        for provider, config in self._providers.items():
            if config.required and provider in validation_results:
                result = validation_results[provider]
                if not result.is_valid:
                    raise ValueError(
                        f"Required provider {provider} validation failed: "
                        f"{result.error_message}"
                    )

        return validation_results
