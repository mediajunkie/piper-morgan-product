"""
Settings Integrations API Routes

Provides OAuth connection management for the Settings page.
Allows users to connect/disconnect OAuth-based integrations
(Slack, Calendar) after initial setup is complete.

Issue #529: ALPHA-SETUP-CALENDAR (Settings integration)
Issue #570: Slack Channel Selection Settings
"""

import asyncio
import json
import os
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import structlog
from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from pydantic import BaseModel
from starlette.responses import RedirectResponse

from services.auth.auth_middleware import (
    get_current_user,
    get_current_user_or_none,
    require_admin,
)
from services.auth.jwt_service import JWTClaims

# #1327 gap 3: the Settings repo-config dropdown reads repos over the per-user OAuth connector
# (mirroring the #1322 chat-read cutover). Imported at module level so the connector-first rail
# in get_github_repositories is patchable in tests.
from services.auth.oauth_callback_guard import (
    OAuthCallbackSessionMismatch,
    host_switch_url,
    refusal_redirect_url,
)
from services.connectors.config_service import (
    DEFAULT_REPO_KEY,
    DEFAULT_REPO_SOURCE_KEY,
    SOURCE_AUTO,
    SOURCE_USER,
)
from services.integrations.integration_status_service import refuse_unless_offered
from services.mcp.consumer.connector import DegradationReason
from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter
from web.api.exceptions import UserFacingHTTPException  # noqa: E402 (#2154; moved, issue 2428)

logger = structlog.get_logger(__name__)

# Issue 2432 (CXO, comment 7144095698): 4xx lines kept or reworded, marked.
ENTER_CLIENT_ID_LINE = "Enter the client ID."
ENTER_CLIENT_SECRET_LINE = "Enter the client secret."
SLACK_REPLIES_OFF_LINE = "Slack replies are turned off in this release, so your token wasn't saved."
SLACK_APP_TOKEN_SHAPE_LINE = (
    "That doesn't look like an app-level token. They start with 'xapp-'. "
    "Check you copied the right one from Basic Information → App-Level Tokens."
)
NOTION_KEY_DIDNT_WORK_LINE = "That Notion API key didn't work. Check it and try again."
GITHUB_TOKEN_DIDNT_WORK_LINE = "That GitHub token didn't work. Check it and try again."


def _base_url() -> str:
    """#1324: deployed servers set PIPER_BASE_URL; OAuth redirect fallbacks derive
    from it so a missing per-provider redirect env var yields a CORRECT deployed
    URL instead of silently handing Slack/Google a localhost redirect (which
    Slack rejects outright on prod)."""
    return os.getenv("PIPER_BASE_URL", "http://localhost:8001").rstrip("/")


router = APIRouter(prefix="/api/v1/settings/integrations", tags=["settings-integrations"])


# ============================================================================
# Pydantic Models for Slack Preferences (Issue #570)
# ============================================================================


class SlackChannel(BaseModel):
    """Slack channel representation."""

    id: str
    name: str
    is_private: bool = False


class SlackChannelsResponse(BaseModel):
    """Response containing list of Slack channels."""

    channels: List[SlackChannel]


class SlackPreferencesRequest(BaseModel):
    """Request body for saving Slack preferences."""

    notification_channel: Optional[str] = None
    monitored_channels: List[str] = []
    default_response_channel: Optional[str] = None


class SlackPreferencesResponse(BaseModel):
    """Response containing Slack preferences."""

    notification_channel: Optional[str] = None
    monitored_channels: List[str] = []
    default_response_channel: Optional[str] = None


# ============================================================================
# Pydantic Models for Slack App Credentials (Issue #576)
# ============================================================================


class SlackAppCredentialsRequest(BaseModel):
    """Request body for saving Slack app credentials."""

    client_id: str
    client_secret: str


class SlackAppCredentialsStatusResponse(BaseModel):
    """Response for credential status check (never exposes actual values).

    ``can_configure`` (CXO 10-24 16:11, PM's 2026-10-01 ruling, as for Calendar): the
    app-credential card is deployment plumbing, shown to an admin only."""

    configured: bool
    has_client_id: bool
    has_client_secret: bool
    can_configure: bool = False


class SlackAppTokenRequest(BaseModel):
    """Request body for saving the Slack app-level token (#1201 inbound)."""

    app_token: str


class SlackInboundStatusResponse(BaseModel):
    """Inbound (Socket Mode) status for the settings surface (#1201).

    state: 'listening' (connected), 'connecting' (token set, not yet connected /
    connect failed), or 'not_enabled' (no app token stored).
    """

    connected: bool
    state: str


# ============================================================================
# Pydantic Models for Calendar App Credentials (Issue #577)
# ============================================================================


class CalendarAppCredentialsRequest(BaseModel):
    """Request body for saving Google Calendar app credentials."""

    client_id: str
    client_secret: str


class CalendarAppCredentialsStatusResponse(BaseModel):
    """Response for credential status check (never exposes actual values).

    ``can_configure`` (2026-10-01, PM's ruling on the test card): the OAuth
    APP is a property of the deployment, not of any user. A user who is not
    an admin must never be shown the app-credential form at all — only
    "Connect your calendar". The page hides the admin card unless this is
    true, instead of letting every tester hit a Save that refuses.
    """

    configured: bool
    has_client_id: bool
    has_client_secret: bool
    can_configure: bool = False


# ============================================================================
# Pydantic Models for Calendar Sync Preferences (Issue #571)
# ============================================================================


class CalendarInfo(BaseModel):
    """Google Calendar representation."""

    id: str
    name: str
    description: str = ""
    primary: bool = False
    selected: bool = False


# #2105 (CXO's words, 2026-10-20): a calendar with no credential is NOT a lapsed sign-in.
# The calendars endpoint used to answer 401 for "not connected" and "token refresh failed",
# and the shared 401 interceptor raised the #2067 "You've been signed out" modal on a valid
# session. Both are 409 now, with the line the page shows; 401 stays for the session.
CALENDAR_NOT_CONNECTED_LINE = (
    "Google Calendar isn't connected yet. Connect it first, then refresh the list."
)
CALENDAR_NEEDS_RECONNECT_LINE = (
    "Google Calendar needs reconnecting. Reconnect it, then refresh the list."
)


class CalendarListResponse(BaseModel):
    """Response containing list of Google calendars."""

    calendars: List[CalendarInfo]


class CalendarPreferencesRequest(BaseModel):
    """Request body for saving calendar preferences."""

    selected_calendars: List[str]
    primary_calendar: str


class CalendarPreferencesResponse(BaseModel):
    """Response containing calendar preferences."""

    selected_calendars: List[str] = []
    primary_calendar: Optional[str] = None


# ============================================================================
# Pydantic Models for Notion Workspace Preferences (Issue #572)
# ============================================================================


class NotionDatabaseInfo(BaseModel):
    """Notion database representation."""

    id: str
    name: str
    description: str = ""
    selected: bool = False


class NotionDatabaseListResponse(BaseModel):
    """Response containing list of Notion databases."""

    databases: List[NotionDatabaseInfo]


class NotionPreferencesRequest(BaseModel):
    """Request body for saving Notion preferences."""

    selected_databases: List[str]
    default_database: str


class NotionPreferencesResponse(BaseModel):
    """Response containing Notion preferences."""

    selected_databases: List[str] = []
    default_database: Optional[str] = None


# ============================================================================
# Pydantic Models for GitHub Repository Preferences (Issue #573)
# ============================================================================


class GitHubRepositoryInfo(BaseModel):
    """GitHub repository representation."""

    id: int
    name: str
    full_name: str
    description: str = ""
    selected: bool = False


class GitHubRepositoryListResponse(BaseModel):
    """Response containing list of GitHub repositories."""

    repositories: List[GitHubRepositoryInfo]
    # #2342: a named state in place of an empty list. ``app_not_installed``: the person
    # has authorized the GitHub App but installed it on no repository. ``message`` is
    # CXO's card line; ``install_url`` is where to install it (None when no slug is set).
    # #2375: ``install_url`` also rides a NON-EMPTY App list, for "Add another repository".
    state: Optional[str] = None
    message: Optional[str] = None
    install_url: Optional[str] = None
    # #2342 (CXO 2026-11-12 07:30): a quiet line under a NON-EMPTY list in App mode,
    # saying the list is where the App is installed. Never set beside ``state``.
    note: Optional[str] = None


class GitHubPreferencesRequest(BaseModel):
    """Request body for saving GitHub preferences."""

    selected_repositories: List[str]  # full_name format
    default_repository: str
    # Issue 2493 (Arch 2026-12-01; 2205's "a default the user set or confirmed"): true
    # only when the person changed the default select during this visit. It makes the
    # sent default the person's own even when its value did not change, which is how a
    # repository Piper picked becomes their default for changes on this page.
    default_confirmed: bool = False


class GitHubPreferencesResponse(BaseModel):
    """Response containing GitHub preferences."""

    selected_repositories: List[str] = []
    default_repository: Optional[str] = None
    # Issue 2493 (Arch 2026-12-01): who designated the default, as stored: "user",
    # "auto" or None (unset, or a legacy default with no source). Only a "user"
    # default takes a change without asking (2205), so the page needs it to say the
    # truth about what a write will do.
    default_repository_source: Optional[str] = None


def _stored_default_source(prefs: dict) -> Optional[str]:
    """The stored source when it is one of the two known values, else None. No
    derivation: a default with no source stays without one."""
    source = prefs.get(DEFAULT_REPO_SOURCE_KEY)
    return source if source in (SOURCE_USER, SOURCE_AUTO) and prefs.get(DEFAULT_REPO_KEY) else None


# #1400: slack/calendar/notion prefs live in the DB connector_configs store —
# the same ADR-070 D4 rail github below already uses. The data/*.json flat
# files were hosted data loss: Fly's filesystem is ephemeral (every deploy
# wiped every user's prefs), invisible to pg_dump, and outside the owner-scoped
# DB posture. _LEGACY_PREF_FILES feeds a one-time read-migrate-on-access shim
# for pre-migration droplet files; on Fly the files never exist so it no-ops.
_LEGACY_PREF_FILES = {
    "slack": "data/slack_preferences.json",  # Issue #570
    "calendar": "data/calendar_preferences.json",  # Issue #571
    "notion": "data/notion_preferences.json",  # Issue #572
}


def _read_legacy_pref_file(owner_sub: str, connector: str) -> dict:
    """This user's entry from a pre-#1400 flat file, or {} (missing/unreadable)."""
    path = _LEGACY_PREF_FILES.get(connector)
    try:
        if path and os.path.exists(path):
            with open(path, "r") as f:
                return json.load(f).get(owner_sub, {}) or {}
    except Exception as e:
        logger.warning("legacy_pref_file_read_failed", connector=connector, error=str(e))
    return {}


# #2151 (route group 1): the calendar card when its check couldn't run. The house
# check-failed line, adapted for a page without a Test button. Wording pending CXO.
CALENDAR_STATUS_CHECK_FAILED_LINE = (
    "Couldn't check your Google Calendar connection just now. Reload to try again."
)


# #2151 (route group 1): the GitHub card when its check couldn't run. Wording pending CXO.
GITHUB_STATUS_CHECK_FAILED_LINE = (
    "Couldn't check your GitHub connection just now. Reload to try again."
)

# ADR-081 D1: the repo list when the user's stored token couldn't be read (a failed read,
# never "not connected"). Words pending CXO; same shape as the card line above.
GITHUB_TOKEN_READ_FAILED_MESSAGE = (
    "I couldn't read your GitHub connection just now, so I can't list your repositories. "
    "Reload to try again."
)


# #2172 (Arch 10-25, ADR-080): Disconnect says "disconnected" only when every saved copy
# is verifiably gone. Otherwise this line, through the page's error toast. Words: CXO
# 10-25 16:00 ("may", twice: a failed read-back doesn't show the copy is there).
DISCONNECT_INCOMPLETE_LINE = (
    "I couldn't fully disconnect {service}: a saved copy of your access may still be "
    "stored, so Piper may still be able to use it. Try Disconnect again; if it keeps "
    "failing, tell us."
)


def _disconnected_message(service: str, result) -> str:
    """The success message (#2172): "{service} disconnected", plus CXO's revoke line
    when the provider-side revoke failed (the place from the one map, CXO 11-18)."""
    from services.connectors.disconnect_words import revoke_failed_line

    message = f"{service} disconnected"
    if result.provider_revoke_failed:
        message += ". " + revoke_failed_line(service)
    return message


def _disconnected(service: str, result) -> dict:
    """A cleared disconnect's reply: the message, the stable outcome code, and the line
    Disconnect All shows for this card when it has something to say (CXO 11-18 D). The
    page takes a cleared card's toast and its "stays valid" words from the card payload,
    whose leg the resolver named (Arch 01M7S2YPDA), never from here."""
    from services.connectors.disconnect_words import all_revoke_failed_line

    outcome = _disconnect_outcome(result)
    return {
        "success": True,
        "message": _disconnected_message(service, result),
        "outcome": outcome,
        "all_line": all_revoke_failed_line(service) if outcome == "revoke_failed" else None,
    }


def _disconnect_outcome(result) -> str:
    """Arch 2026-11-18: a stable code beside the sentence (``cleared``, ``revoke_failed``,
    ``incomplete``), so Disconnect All counts and groups on it, never on the words."""
    return "revoke_failed" if result.provider_revoke_failed else "cleared"


def _disconnect_incomplete(service: str):
    """The route's answer when ``DisconnectResult.cleared`` is False (#2172): a 503 whose
    ``detail`` the page shows, never ``success: true``."""
    from fastapi.responses import JSONResponse

    from services.connectors.disconnect_words import all_incomplete_line

    line = DISCONNECT_INCOMPLETE_LINE.format(service=service)
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "success": False,
            "detail": line,
            "message": line,
            "outcome": "incomplete",
            "all_line": all_incomplete_line(service),
        },
    )


def _github_check_failed() -> dict:
    return {
        "configured": None,
        "valid": None,
        "check_failed": True,
        "username": None,
        "error": GITHUB_STATUS_CHECK_FAILED_LINE,
    }


# #2151 (route group 1): the Slack card's two failure states. Wording pending CXO.
SLACK_STATUS_CHECK_FAILED_LINE = (
    "Couldn't check your Slack connection just now. Reload to try again."
)
SLACK_STATUS_REFUSED_LINE = "Slack no longer accepts this connection. Reconnect it to restore it."
# Slack's own refusals of a token (auth.test ``ok: false``).
_SLACK_TOKEN_REFUSED_ERRORS = frozenset(
    {"invalid_auth", "token_revoked", "token_expired", "account_inactive", "not_authed"}
)


def _slack_check_failed() -> dict:
    return {
        "configured": None,
        "valid": None,
        "check_failed": True,
        "workspace": None,
        "bot_id": None,
        "error": SLACK_STATUS_CHECK_FAILED_LINE,
    }


class PreferencesReadFailed(Exception):
    """#2154 (#2151, Arch 10-24 09:09): the preferences read did not happen. Never {}:
    a page that shows defaults for a failed read lets Save write them over the user's
    stored values ("uncertainty never writes", ADR-080)."""


# CXO 10-24 09:32: one sentence for the 503 body and the page state that replaces the form.
PREFS_LOAD_FAILED_TEMPLATE = (
    "I couldn't load {thing} just now, so Saving is turned off to keep your saved "
    "settings as they are. Reload to try again; if it keeps failing, tell us."
)
# Issue 2428 (Arch 2026-11-24): each sentence written whole, one constant per thing, so the
# detail of every user-facing 5xx is a literal or an UPPER_CASE name and the guard needs no
# exception. A test pins each to the template above with its thing, so no word differs.
SLACK_PREFS_LOAD_FAILED_MESSAGE = (
    "I couldn't load your Slack preferences just now, so Saving is turned off to keep your "
    "saved settings as they are. Reload to try again; if it keeps failing, tell us."
)
CALENDAR_CHOICES_LOAD_FAILED_MESSAGE = (
    "I couldn't load your saved calendar choices just now, so Saving is turned off to keep your "
    "saved settings as they are. Reload to try again; if it keeps failing, tell us."
)
CALENDAR_PREFS_LOAD_FAILED_MESSAGE = (
    "I couldn't load your Google Calendar preferences just now, so Saving is turned off to keep your "
    "saved settings as they are. Reload to try again; if it keeps failing, tell us."
)
NOTION_DATABASE_CHOICES_LOAD_FAILED_MESSAGE = (
    "I couldn't load your saved database choices just now, so Saving is turned off to keep your "
    "saved settings as they are. Reload to try again; if it keeps failing, tell us."
)
NOTION_PREFS_LOAD_FAILED_MESSAGE = (
    "I couldn't load your Notion preferences just now, so Saving is turned off to keep your "
    "saved settings as they are. Reload to try again; if it keeps failing, tell us."
)
GITHUB_REPOSITORY_CHOICES_LOAD_FAILED_MESSAGE = (
    "I couldn't load your saved repository choices just now, so Saving is turned off to keep your "
    "saved settings as they are. Reload to try again; if it keeps failing, tell us."
)
GITHUB_PREFS_LOAD_FAILED_MESSAGE = (
    "I couldn't load your GitHub preferences just now, so Saving is turned off to keep your "
    "saved settings as they are. Reload to try again; if it keeps failing, tell us."
)


_PREFS_UNAVAILABLE_STATUS = status.HTTP_503_SERVICE_UNAVAILABLE


async def _load_prefs_or_503(
    owner_sub: str, connector: str, unavailable: UserFacingHTTPException
) -> dict:
    """``_load_prefs_db`` for a GET route: a failed read raises ``unavailable``, the 503 the
    caller built with CXO's line for that page (#2154). The caller builds it so the line is
    a named constant at the raise's own call site (issue 2428's guard); the handler keeps
    a user-facing 5xx and masks every other."""
    try:
        return await _load_prefs_db(owner_sub, connector)
    except PreferencesReadFailed:
        raise unavailable


async def _load_prefs_db(owner_sub: str, connector: str) -> dict:
    """The user's prefs for a connector from the DB store; {} only on a verified miss.
    #2154: a DB error RAISES ``PreferencesReadFailed`` (it returned {}, which the page
    rendered as defaults and Save wrote back). First access migrates any legacy
    flat-file entry into the DB."""
    try:
        from services.connectors.config_service import ConnectorConfigService
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            svc = ConnectorConfigService(session)
            prefs = await svc.get_config(owner_sub, connector)
            if prefs:
                return prefs
            legacy = _read_legacy_pref_file(owner_sub, connector)
            if legacy:
                await svc.set_config(owner_sub, connector, legacy)
                await session.commit()
                logger.info("legacy_pref_file_migrated", connector=connector, user_id=owner_sub)
            return legacy
    except Exception as e:
        logger.warning("prefs_db_load_failed", connector=connector, error=str(e))
        raise PreferencesReadFailed(connector) from e


async def _save_prefs_db(owner_sub: str, connector: str, prefs: dict) -> None:
    """MERGE the given keys into the user's connector config in the DB store.
    RAISES on failure — the DB is the only store, so a silent write error would
    be exactly the data loss #1400 exists to kill. A session on the global engine
    (issue 2582 step 3) + explicit commit."""
    from services.connectors.config_service import ConnectorConfigService
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope_no_autocommit() as session:
        svc = ConnectorConfigService(session)
        merged = await svc.get_config(owner_sub, connector)
        merged.update(prefs)
        await svc.set_config(owner_sub, connector, merged)
        await session.commit()


# WS-1 (#1226 / #1199): GitHub connector prefs live in the DB-backed connector_configs store
# (ADR-070 D4). The flat-file store (data/github_preferences.json) + the in-memory
# UserPreferenceManager were RETIRED 2026-06-21 — there is now ONE canonical store. These two
# helpers are the single read/write path for the github config blob
# ({selected_repositories, default_repository, github_username}).
async def _load_github_prefs_db(owner_sub: str) -> dict:
    """The user's github connector config from the DB store; {} only on a verified miss.
    #2154: a DB error RAISES ``PreferencesReadFailed`` (see ``_load_prefs_db``)."""
    try:
        from services.connectors.config_service import ConnectorConfigService
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            return await ConnectorConfigService(session).get_config(owner_sub, "github")
    except Exception as e:
        logger.warning("github_prefs_db_load_failed", error=str(e))
        raise PreferencesReadFailed("github") from e


async def _save_github_prefs_db(owner_sub: str, prefs: dict) -> None:
    """MERGE the given keys into the user's github connector config in the DB store (preserves
    untouched keys like github_username). RAISES on failure — the DB is the only store now, so a
    write error must surface (silent failure would be data loss). A session on the global
    engine (issue 2582 step 3) + explicit commit (the scope does not auto-commit)."""
    from services.connectors.config_service import ConnectorConfigService
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope_no_autocommit() as session:
        svc = ConnectorConfigService(session)
        merged = await svc.get_config(owner_sub, "github")
        merged.update(prefs)
        await svc.set_config(owner_sub, "github", merged)
        await session.commit()


# ============================================================================
# Slack OAuth for Settings
# ============================================================================


@router.get("/slack/connect")
async def connect_slack(
    current_user: JWTClaims = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]  # FastAPI injects it; None on a direct call (#2281 b)
):
    """
    Start Slack OAuth flow from Settings page.

    Issue #734: SEC-MULTITENANCY - Requires authentication, embeds user_id in state.

    #1499: this is the SINGLE implementation of Slack OAuth initiation on this router.
    `/slack/authorize` (the settings page's legacy "Add to Slack" path) delegates here
    and only re-shapes the response — see its docstring for why the pair was collapsed.
    The #1324 redirect-URI fallback chain below must stay the only copy.

    Returns authorization URL for OAuth. After completion,
    redirects back to /settings/integrations with status.
    """
    refuse_unless_offered("slack")  # #2237
    try:
        from services.integrations.slack.oauth_handler import SlackOAuthHandler

        handler = SlackOAuthHandler()

        # Use settings-specific redirect URI
        redirect_uri = os.getenv(
            "SLACK_SETTINGS_REDIRECT_URI",
            os.getenv(
                "SLACK_REDIRECT_URI",
                f"{_base_url()}/api/v1/settings/integrations/slack/callback",  # #1324
            ),
        )

        # Issue #734: Pass user_id for multi-tenant state
        # Issue #1109: generate_authorization_url is async (Redis-backed state)
        switch = host_switch_url(request, redirect_uri, "/settings/integrations/slack")
        if switch:
            return {"switch_host_url": switch}  # #2281 (b)
        auth_url, state = await handler.generate_authorization_url(
            user_id=current_user.sub, redirect_uri=redirect_uri if redirect_uri else None
        )

        logger.info(
            "slack_settings_oauth_started", user_id=current_user.sub, state=state[:8] + "..."
        )

        return {
            "auth_url": auth_url,
            "state": state,
        }

    except Exception as e:
        logger.error("slack_settings_oauth_start_failed", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start Slack OAuth: {str(e)}",
        )


@router.get("/slack/callback")
async def handle_slack_callback(
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    browser_session: Optional[JWTClaims] = Depends(get_current_user_or_none),  # #2283
):
    """
    Handle Slack OAuth callback for Settings page.

    Issue #734: SEC-MULTITENANCY - user_id extracted from state and used
    for per-user token storage in SlackOAuthHandler.

    Redirects back to /settings/integrations with status.
    """
    refuse_unless_offered("slack")  # #2237
    # Handle OAuth error
    if error:
        logger.warning("slack_settings_oauth_denied", error=error)
        return RedirectResponse(url=f"/settings/integrations?slack_error={error}", status_code=302)

    # Handle missing parameters
    if not code or not state:
        logger.warning(
            "slack_settings_oauth_missing_params", has_code=bool(code), has_state=bool(state)
        )
        return RedirectResponse(
            url="/settings/integrations?slack_error=missing_params", status_code=302
        )

    try:
        from services.integrations.slack.oauth_handler import SlackOAuthHandler

        handler = SlackOAuthHandler()
        result = await handler.handle_oauth_callback(
            code, state, session_user_id=getattr(browser_session, "sub", None)
        )

        # Issue #734: user_id is already extracted and used for storage in handler
        user_id = result.get("user_id")

        workspace_name = result.get("workspace", {}).get("workspace_name", "Workspace")
        workspace_name_encoded = quote(workspace_name)

        logger.info("slack_settings_oauth_success", user_id=user_id, workspace=workspace_name)

        return RedirectResponse(
            url=f"/settings/integrations?slack_success=true&slack_workspace={workspace_name_encoded}",
            status_code=302,
        )

    except OAuthCallbackSessionMismatch as e:
        # #2283: nothing stored; the state is consumed. An HTML page, never JSON.
        logger.warning("slack_settings_oauth_session_mismatch", signed_in=e.signed_in)
        return RedirectResponse(url=refusal_redirect_url("slack", e), status_code=302)
    except ValueError as e:
        logger.warning("slack_settings_oauth_validation_error", error=str(e))
        return RedirectResponse(
            url="/settings/integrations?slack_error=callback_failed", status_code=302
        )
    except Exception as e:
        logger.error("slack_settings_oauth_callback_error", error=str(e), exc_info=True)
        return RedirectResponse(
            url="/settings/integrations?slack_error=callback_failed", status_code=302
        )


@router.post("/slack/disconnect")
async def disconnect_slack(current_user: JWTClaims = Depends(get_current_user)):
    """
    Disconnect Slack integration.

    Removes the user-scoped stored tokens (keychain, #849), revokes OAuth access on
    Slack's side, and clears the Slack env vars. #1334 P1 consolidated the duplicate
    route; #1334-P2 delegates the clearing to the uniform `disconnect_connector` helper.
    """
    try:
        from services.connectors.disconnect import disconnect_connector

        result = await disconnect_connector(current_user.sub, "slack")
        if not result.cleared:
            return _disconnect_incomplete("Slack")
        logger.info("slack_disconnected")

        return _disconnected("Slack", result)

    except Exception as e:
        logger.error("slack_disconnect_failed", error=str(e), exc_info=True)
        # Arch 2026-11-18: the error goes to the log above, never into a response (it
        # can carry a URL, a query or a token fragment). A raise may have stopped
        # anywhere, so the one true sentence is the incomplete line.
        return _disconnect_incomplete("Slack")


# ============================================================================
# Slack Channel Preferences (Issue #570)
# ============================================================================


# CXO 2026-12-12 (issue 2636's follow-up): a person never sees Slack's own error text
# or an exception on the Slack settings page. Both failure paths below answer this one
# sentence; what actually happened goes to the log line beside each.
SLACK_CHANNELS_LOAD_FAILED = (
    "Piper couldn't load your Slack channels. Nothing was changed. "
    "Reload to try again, and if it keeps happening, reconnect Slack."
)


@router.get("/slack/channels", response_model=SlackChannelsResponse)
async def get_slack_channels(current_user: JWTClaims = Depends(get_current_user)):
    """
    Fetch available Slack channels for the user.

    Returns list of channels the Slack bot has access to.
    Issue #570: Slack Channel Selection Settings
    """
    try:
        from services.integrations.slack.config_service import SlackConfigService
        from services.integrations.slack.slack_client import SlackClient

        # #1110: SlackClient requires a config_service AND a user_id (ADR-058
        # multi-tenancy). This route has the authenticated user in scope.
        client = SlackClient(config_service=SlackConfigService(), user_id=current_user.sub)
        response = await client.list_channels()

        if not response.success:
            logger.warning(
                "slack_channels_fetch_failed",
                error=response.error.message if response.error else "Unknown error",
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=SLACK_CHANNELS_LOAD_FAILED,
            )

        # Parse channels from Slack API response
        channels_data = response.data.get("channels", [])
        channels = [
            SlackChannel(
                id=ch.get("id", ""),
                name=ch.get("name", ""),
                is_private=ch.get("is_private", False),
            )
            for ch in channels_data
            if ch.get("id") and ch.get("name")
        ]

        logger.info("slack_channels_fetched", count=len(channels))

        return SlackChannelsResponse(channels=channels)

    except HTTPException:
        raise
    except Exception as e:
        logger.error("slack_channels_fetch_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=SLACK_CHANNELS_LOAD_FAILED,
        )


@router.get("/slack/preferences", response_model=SlackPreferencesResponse)
async def get_slack_preferences(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get saved Slack preferences for the current user.

    Returns notification channel, monitored channels, and default response channel.
    Issue #570: Slack Channel Selection Settings
    """
    try:
        user_prefs = await _load_prefs_or_503(
            str(current_user.sub),
            "slack",
            UserFacingHTTPException(
                status_code=_PREFS_UNAVAILABLE_STATUS, detail=SLACK_PREFS_LOAD_FAILED_MESSAGE
            ),
        )

        logger.info("slack_preferences_loaded", user_id=str(current_user.sub))

        return SlackPreferencesResponse(
            notification_channel=user_prefs.get("notification_channel"),
            monitored_channels=user_prefs.get("monitored_channels", []),
            default_response_channel=user_prefs.get("default_response_channel"),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("slack_preferences_load_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load Slack preferences: {str(e)}",
        )


@router.post("/slack/preferences", response_model=SlackPreferencesResponse)
async def save_slack_preferences(
    preferences: SlackPreferencesRequest,
    current_user: JWTClaims = Depends(get_current_user),
):
    """
    Save Slack preferences for the current user.

    Stores notification channel, monitored channels, and default response channel.
    Issue #570: Slack Channel Selection Settings
    """
    try:
        # Store preferences for this user (DB store, #1400)
        user_prefs = {
            "notification_channel": preferences.notification_channel,
            "monitored_channels": preferences.monitored_channels,
            "default_response_channel": preferences.default_response_channel,
        }

        await _save_prefs_db(str(current_user.sub), "slack", user_prefs)

        logger.info(
            "slack_preferences_saved",
            user_id=str(current_user.sub),
            notification_channel=preferences.notification_channel,
            monitored_count=len(preferences.monitored_channels),
        )

        return SlackPreferencesResponse(
            notification_channel=preferences.notification_channel,
            monitored_channels=preferences.monitored_channels,
            default_response_channel=preferences.default_response_channel,
        )

    except Exception as e:
        logger.error("slack_preferences_save_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save Slack preferences: {str(e)}",
        )


# ============================================================================
# Slack App Credentials Management (Issue #576)
# ============================================================================


@router.post("/slack/app-credentials")
async def save_slack_app_credentials(
    credentials: SlackAppCredentialsRequest,
    # #1485: GLOBAL write — IntegrationConfigService is "server-wide configuration,
    # NOT per-user" (its own docstring). Admin only; see require_admin.
    current_user: JWTClaims = Depends(require_admin),
):
    """
    Save Slack app credentials to secure keychain storage.

    Stores client_id and client_secret for OAuth flow.
    Issue #576: OAuth App Credential Configuration in UI
    Issue #734: Uses IntegrationConfigService for app credentials

    Security: Credentials are stored in OS keychain, never logged or exposed.
    """
    from services.integrations.integration_config_service import IntegrationConfigService

    try:
        # Validate both fields are non-empty
        if not credentials.client_id.strip():
            raise UserFacingHTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=ENTER_CLIENT_ID_LINE
            )
        if not credentials.client_secret.strip():
            raise UserFacingHTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=ENTER_CLIENT_SECRET_LINE
            )

        # Store via IntegrationConfigService (Issue #734)
        config_service = IntegrationConfigService()
        config_service.store_slack_credentials(
            credentials.client_id.strip(), credentials.client_secret.strip()
        )

        logger.info(
            "slack_app_credentials_saved",
            user_id=str(current_user.sub),
        )

        return {"success": True, "message": "Slack app credentials saved securely"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("slack_app_credentials_save_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save Slack app credentials: {str(e)}",
        )


@router.post("/slack/app-token")
async def save_slack_app_token(
    body: SlackAppTokenRequest,
    request: Request,
    # #1485: GLOBAL credential write (unscoped keychain slack_app_token) + runtime
    # runner restart — admin only, not merely authenticated. require_admin checks
    # users.is_admin (#357) live in the DB, fail-closed.
    current_user: JWTClaims = Depends(require_admin),
) -> SlackInboundStatusResponse:
    """Save the Slack app-level token (xapp-) + start inbound Socket Mode (#1201).

    Enables inbound replies (DM the bot / @mention → Piper responds). The app-level
    token is a single per-app credential (global keychain `slack_app_token`), independent
    of the per-user OAuth bot/user tokens — additive, doesn't touch the OAuth flow. On
    save we (re)start the Socket Mode runner at runtime (no app restart) and return the
    resulting inbound state so the UI can flip the badge.

    Security: stored via KeychainService (the `_api_key`-suffix contract), never logged.
    """
    from services.infrastructure.keychain_service import KeychainService

    # #1484 + CXO refusal contract: gate BEFORE the keychain write so
    # "wasn't saved" is TRUE (the #1482 string-6 lesson). A refusal must be
    # shaped like a failure, never a 200 wearing a yellow badge.
    from services.integrations.slack.socket_mode_runner import (
        restart_socket_runner,
        slack_inbound_enabled,
    )

    if not slack_inbound_enabled():
        raise UserFacingHTTPException(status_code=409, detail=SLACK_REPLIES_OFF_LINE)
    token = (body.app_token or "").strip()
    # Slack app-level tokens are `xapp-…`; reject anything else with a clear message.
    if not token.startswith("xapp-"):
        raise UserFacingHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=SLACK_APP_TOKEN_SHAPE_LINE
        )

    try:
        # Global (per-app) key — the Socket Mode runner reads `slack_app_token` unscoped.
        KeychainService().store_api_key("slack_app_token", token)
        logger.info("slack_app_token_saved", user_id=str(current_user.sub))

        # Start-on-save: (re)build + connect the runner at runtime.
        runner = await restart_socket_runner(request.app)
        connected = bool(runner and runner.is_connected)
        state = "listening" if connected else "connecting"
        return SlackInboundStatusResponse(connected=connected, state=state)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("slack_app_token_save_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save Slack app token: {str(e)}",
        )


@router.get("/slack/inbound/status", response_model=SlackInboundStatusResponse)
async def get_slack_inbound_status(
    request: Request,
    current_user: JWTClaims = Depends(get_current_user),
) -> SlackInboundStatusResponse:
    """Inbound (Socket Mode) status for the Settings→Slack surface (#1201).

    Composes the 3-state view from app-token presence + the runner's live connection:
    - no app token → 'not_enabled' (gray)
    - token present + runner connected → 'listening' (green)
    - token present + runner absent/not-connected → 'connecting' (yellow)
    """
    from services.infrastructure.keychain_service import KeychainService

    # #1484/CXO: when the deployment gate is closed, report the ONE state that
    # asks the user to do nothing — there is nothing they can do, and saying so
    # is the entire content. Checked before token presence: a stored token must
    # not upgrade the state to 'connecting' (the retry-forever lie).
    from services.integrations.slack.socket_mode_runner import slack_inbound_enabled

    if not slack_inbound_enabled():
        return SlackInboundStatusResponse(connected=False, state="disabled")

    has_token = bool(
        os.getenv("SLACK_APP_TOKEN") or KeychainService().get_api_key("slack_app_token")
    )
    if not has_token:
        return SlackInboundStatusResponse(connected=False, state="not_enabled")

    runner = getattr(request.app.state, "slack_socket_runner", None)
    connected = bool(runner and getattr(runner, "is_connected", False))
    return SlackInboundStatusResponse(
        connected=connected, state="listening" if connected else "connecting"
    )


@router.get("/slack/app-credentials/status", response_model=SlackAppCredentialsStatusResponse)
async def get_slack_app_credentials_status(
    current_user: JWTClaims = Depends(get_current_user),
):
    """
    Check if Slack app credentials are configured.

    Returns boolean status only - NEVER returns actual credential values.
    Issue #576: OAuth App Credential Configuration in UI
    """
    from services.integrations.slack.config_service import SlackConfigService

    try:
        config_service = SlackConfigService()
        # #1120: get_config requires user_id (refactor-miss recovery)
        config = config_service.get_config(user_id=current_user.sub)

        has_client_id = bool(config.client_id)
        has_client_secret = bool(config.client_secret)
        configured = has_client_id and has_client_secret

        # Deployment plumbing is admin-only (#357, as the Calendar route does).
        from services.auth.auth_middleware import _user_is_admin

        try:
            can_configure = await _user_is_admin(current_user.user_id)
        except Exception:  # silent-ok: status only — on a DB hiccup the card simply stays hidden; the write path has its own fail-closed gate
            can_configure = False

        return SlackAppCredentialsStatusResponse(
            configured=configured,
            has_client_id=has_client_id,
            has_client_secret=has_client_secret,
            can_configure=can_configure,
        )

    except Exception as e:
        logger.error("slack_app_credentials_status_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check Slack app credentials status: {str(e)}",
        )


# ============================================================================
# Slack account linking (#1466 — mint-in-Piper half of the handshake)
# ============================================================================


class SlackLinkCodeResponse(BaseModel):
    code: str
    expires_at: str  # ISO-8601
    ttl_minutes: int


class SlackLinkEntry(BaseModel):
    slack_user_id: str
    slack_team_id: str
    linked_at: Optional[str] = None
    # CXO §3b settings-side status line, pre-formatted server-side so the
    # copy lives in link_copy constants, never in the template.
    display: str


class SlackLinkStatusResponse(BaseModel):
    links: List[SlackLinkEntry]


class SlackUnlinkRequest(BaseModel):
    slack_user_id: str
    slack_team_id: str


class SlackUnlinkResponse(BaseModel):
    unlinked: bool
    message: str


@router.post("/slack/link/code", response_model=SlackLinkCodeResponse)
async def mint_slack_link_code(current_user: JWTClaims = Depends(get_current_user)):
    """Mint a short-lived single-use 6-digit link code bound to the
    AUTHENTICATED user (#1466: the authenticated side initiates; Slack never
    holds a Piper credential). Redeemed in Slack via ``/link <code>``."""
    from services.auth.slack_link_service import CODE_TTL_MINUTES, mint_link_code
    from services.database.session_factory import AsyncSessionFactory

    try:
        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            code, expires_at = await mint_link_code(session, current_user.user_id)
            await session.commit()  # the scope does not auto-commit
        return SlackLinkCodeResponse(
            code=code, expires_at=expires_at.isoformat(), ttl_minutes=CODE_TTL_MINUTES
        )
    except Exception as e:
        logger.error("slack_link_code_mint_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to mint a link code",
        )


@router.get("/slack/link/status", response_model=SlackLinkStatusResponse)
async def get_slack_link_status(current_user: JWTClaims = Depends(get_current_user)):
    """The acting user's linked Slack identities (owner-scoped, ADR-079)."""
    from services.auth.slack_link_service import list_links_for_owner
    from services.database.session_factory import AsyncSessionFactory
    from services.integrations.slack import link_copy

    try:
        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            links = await list_links_for_owner(session, current_user.user_id)
        return SlackLinkStatusResponse(
            links=[
                SlackLinkEntry(
                    slack_user_id=link.slack_user_id,
                    slack_team_id=link.slack_team_id,
                    linked_at=link.linked_at.isoformat() if link.linked_at else None,
                    display=link_copy.LINKED_CONFIRMATION_SETTINGS.format(
                        slack_handle=f"@{link.slack_user_id}",
                        workspace=link.slack_team_id,
                    ),
                )
                for link in links
            ]
        )
    except Exception as e:
        logger.error("slack_link_status_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load Slack link status",
        )


@router.post("/slack/link/unlink", response_model=SlackUnlinkResponse)
async def unlink_slack_account(
    req: SlackUnlinkRequest, current_user: JWTClaims = Depends(get_current_user)
):
    """Unlink one of the acting user's Slack identities (owner-scoped — the
    Arch-condition-2 unlink-first path; a user can never unlink someone
    else's identity)."""
    from services.auth.slack_link_service import unlink_slack_identity
    from services.database.session_factory import AsyncSessionFactory
    from services.integrations.slack import link_copy

    try:
        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            unlinked = await unlink_slack_identity(
                session, current_user.user_id, req.slack_user_id, req.slack_team_id
            )
            await session.commit()
        message = (
            link_copy.UNLINK_CONFIRMATION.format(workspace=req.slack_team_id)
            if unlinked
            else "No matching linked Slack account found for your user."
        )
        return SlackUnlinkResponse(unlinked=unlinked, message=message)
    except Exception as e:
        logger.error("slack_unlink_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to unlink Slack account",
        )


# ============================================================================
# Google Calendar App Credentials Management (Issue #577)
# ============================================================================


@router.post("/calendar/app-credentials")
async def save_calendar_app_credentials(
    credentials: CalendarAppCredentialsRequest,
    # #1485: GLOBAL write — IntegrationConfigService is "server-wide configuration,
    # NOT per-user" (its own docstring). Admin only; see require_admin.
    current_user: JWTClaims = Depends(require_admin),
):
    """
    Save Google Calendar app credentials to secure keychain storage.

    Stores client_id and client_secret for OAuth flow.
    Issue #577: Google Calendar OAuth Credential Configuration in UI
    Issue #734: Uses IntegrationConfigService for app credentials

    Security: Credentials are stored in OS keychain, never logged or exposed.
    """
    from services.integrations.integration_config_service import IntegrationConfigService

    try:
        # Validate both fields are non-empty
        if not credentials.client_id.strip():
            raise UserFacingHTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=ENTER_CLIENT_ID_LINE
            )
        if not credentials.client_secret.strip():
            raise UserFacingHTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=ENTER_CLIENT_SECRET_LINE
            )

        # Store via IntegrationConfigService (Issue #734)
        config_service = IntegrationConfigService()
        config_service.store_google_credentials(
            credentials.client_id.strip(), credentials.client_secret.strip()
        )

        logger.info(
            "calendar_app_credentials_saved",
            user_id=str(current_user.sub),
        )

        return {"success": True, "message": "Google Calendar app credentials saved securely"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("calendar_app_credentials_save_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save Calendar app credentials: {str(e)}",
        )


@router.get("/calendar/app-credentials/status", response_model=CalendarAppCredentialsStatusResponse)
async def get_calendar_app_credentials_status(
    current_user: JWTClaims = Depends(get_current_user),
):
    """
    Check if Google Calendar app credentials are configured.

    Returns boolean status only - NEVER returns actual credential values.
    Issue #577: Google Calendar OAuth Credential Configuration in UI
    Issue #734: Uses IntegrationConfigService for app credentials
    """
    from services.integrations.integration_config_service import IntegrationConfigService

    try:
        config_service = IntegrationConfigService()

        # Check via IntegrationConfigService (Issue #734)
        client_id = config_service.get_google_client_id() or ""
        client_secret = config_service.get_google_client_secret() or ""

        # Also check environment variables as fallback
        if not client_id:
            client_id = os.getenv("GOOGLE_CLIENT_ID", "")
        if not client_secret:
            client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")

        has_client_id = bool(client_id)
        has_client_secret = bool(client_secret)
        configured = has_client_id and has_client_secret

        # Deployment plumbing is admin-only (#357); the page uses this to
        # decide whether to render the app-credential card at all.
        from services.auth.auth_middleware import _user_is_admin

        try:
            can_configure = await _user_is_admin(current_user.user_id)
        except Exception:  # silent-ok: status only — on a DB hiccup the card simply stays hidden; the write path has its own fail-closed gate
            can_configure = False

        return CalendarAppCredentialsStatusResponse(
            configured=configured,
            has_client_id=has_client_id,
            has_client_secret=has_client_secret,
            can_configure=can_configure,
        )

    except Exception as e:
        logger.error("calendar_app_credentials_status_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check Calendar app credentials status: {str(e)}",
        )


# ============================================================================
# Google Calendar OAuth for Settings (Issue #537)
# ============================================================================


@router.get("/calendar")
async def get_calendar_settings(
    current_user: JWTClaims = Depends(get_current_user),
):
    """
    Get Google Calendar integration status.

    Returns whether Calendar is configured and validates connection if token present.
    Issue #537: ALPHA-SETUP-MANAGE - Integration Management Post-Setup
    Issue #839: Use user-scoped keychain key

    #2151 (route group 1): the card answers from the same check as the Test button
    (``_test_calendar``): the keychain read with provenance, the refresh's reason
    ("revoked" only on invalid_grant), and the real-read probe (a refresh works with any
    scope). A check that couldn't run is ``check_failed``, never "expired or revoked";
    ``valid`` is true only when a calendar read worked.
    """
    from web.api.routes.integrations import _test_calendar

    try:
        result = await _test_calendar(user_id=str(current_user.sub))
    except Exception as e:
        logger.error("calendar_settings_check_failed", error=str(e), exc_info=True)
        result = {"success": False, "error_type": "check_failed"}

    if result.get("success"):
        return {"configured": True, "valid": True, "email": None, "error": None}
    error_type = result.get("error_type")
    if error_type == "not_configured":
        return {"configured": False, "valid": False, "email": None, "error": None}
    if error_type in ("check_failed", "connection_failed", None):
        return {
            "configured": None,
            "valid": None,
            "check_failed": True,
            "email": None,
            "error": CALENDAR_STATUS_CHECK_FAILED_LINE,
        }
    return {"configured": True, "valid": False, "email": None, "error": result.get("error")}


@router.get("/calendar/connect")
async def connect_calendar(
    current_user: JWTClaims = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]  # FastAPI injects it; None on a direct call (#2281 b)
):
    """
    Start Google Calendar OAuth flow from Settings page.

    Issue #734: SEC-MULTITENANCY - Requires authentication, embeds user_id in state.

    Returns authorization URL for OAuth. After completion,
    redirects back to /settings/integrations with status.
    """
    try:
        from services.integrations.calendar.oauth_handler import GoogleCalendarOAuthHandler

        handler = GoogleCalendarOAuthHandler()

        # Verify credentials are configured
        if not handler.client_id or not handler.client_secret:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Google Calendar OAuth not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.",
            )

        # Override redirect URI for settings flow
        original_redirect = handler.redirect_uri
        handler.redirect_uri = os.getenv(
            "GOOGLE_SETTINGS_REDIRECT_URI",
            f"{_base_url()}/api/v1/settings/integrations/calendar/callback",  # #1324
        )

        # Issue #734: Pass user_id for multi-tenant state
        switch = host_switch_url(request, handler.redirect_uri, "/settings/integrations/calendar")
        if switch:
            handler.redirect_uri = original_redirect
            return {"switch_host_url": switch}  # #2281 (b)
        # #2345: async (Redis-backed state); Redis down refuses here, before any URL.
        from services.auth.oauth_state_store import OAuthStateStoreUnavailable
        from web.api.routes.setup import CALENDAR_CONNECT_COULD_NOT_START_MESSAGE

        try:
            auth_url, state = await handler.generate_authorization_url(user_id=current_user.sub)
        except OAuthStateStoreUnavailable:
            logger.warning(
                "calendar_settings_oauth_start_state_store_unavailable", user_id=current_user.sub
            )
            raise UserFacingHTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=CALENDAR_CONNECT_COULD_NOT_START_MESSAGE,
            )

        # Restore original
        handler.redirect_uri = original_redirect

        logger.info("calendar_settings_oauth_started", user_id=current_user.sub)

        return {
            "auth_url": auth_url,
            "state": state,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("calendar_settings_oauth_start_failed", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start Calendar OAuth: {str(e)}",
        )


@router.get("/calendar/callback")
async def handle_calendar_callback(
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    browser_session: Optional[JWTClaims] = Depends(get_current_user_or_none),  # #2283
):
    """
    Handle Google Calendar OAuth callback for Settings page.

    Issue #734: SEC-MULTITENANCY - Extracts user_id from state for per-user storage.

    Redirects back to /settings/integrations with status.
    """
    # Handle OAuth error
    if error:
        logger.warning("calendar_settings_oauth_denied", error=error)
        return RedirectResponse(
            url=f"/settings/integrations?calendar_error={error}", status_code=302
        )

    # Handle missing parameters
    if not code or not state:
        logger.warning(
            "calendar_settings_oauth_missing_params", has_code=bool(code), has_state=bool(state)
        )
        return RedirectResponse(
            url="/settings/integrations?calendar_error=missing_params", status_code=302
        )

    try:
        from services.infrastructure.keychain_service import KeychainService
        from services.integrations.calendar.oauth_handler import GoogleCalendarOAuthHandler

        handler = GoogleCalendarOAuthHandler()

        # Override redirect URI to match what was used in authorization
        handler.redirect_uri = os.getenv(
            "GOOGLE_SETTINGS_REDIRECT_URI",
            f"{_base_url()}/api/v1/settings/integrations/calendar/callback",  # #1324
        )

        result = await handler.handle_oauth_callback(
            code, state, session_user_id=getattr(browser_session, "sub", None)
        )

        # Issue #734: Extract user_id from callback result
        user_id = result.get("user_id")

        tokens = result["tokens"]
        # #2148: the consent page's calendar box starts unticked; a grant without
        # calendar access is NOT a connection. Store nothing, say so (CXO's words).
        from services.integrations.calendar.oauth_handler import resolve_calendar_grant

        grant = await resolve_calendar_grant(tokens)
        granted = {"granted": True, "not_granted": False}.get(grant)  # None: unconfirmed
        if granted is False:
            logger.warning("calendar_settings_oauth_scope_missing", user_id=result.get("user_id"))
            # Arch 10-23: revoke the scope-less grant (best-effort, logged, never blocks
            # the redirect), so the user's Google account keeps nothing Piper can't revoke.
            if getattr(tokens, "refresh_token", None):
                try:
                    await handler.revoke_token(tokens.refresh_token)
                except Exception as revoke_error:  # silent-ok: best-effort revoke; logged, the honest redirect still follows (#2148)
                    logger.warning("calendar_scope_missing_revoke_failed", error=str(revoke_error))
            return RedirectResponse(
                url="/settings/integrations?calendar_error=scope_missing", status_code=302
            )

        # Store refresh token securely with user-scoped key
        if tokens.refresh_token:
            keychain = KeychainService()
            # Issue #734: Use user-scoped key for per-user storage
            key_name = f"google_calendar_{user_id}" if user_id else "google_calendar"
            keychain.store_api_key(key_name, tokens.refresh_token)
            logger.info("calendar_refresh_token_stored_settings", user_id=user_id)

        user_email = result["user"].get("email", "Calendar")
        email_encoded = quote(user_email)

        logger.info("calendar_settings_oauth_success", user_id=user_id, email=user_email)

        if granted is None:
            # #2148: the granted scopes couldn't be read; never a success toast.
            return RedirectResponse(
                url="/settings/integrations?calendar_unconfirmed=true", status_code=302
            )
        return RedirectResponse(
            url=f"/settings/integrations?calendar_success=true&calendar_email={email_encoded}",
            status_code=302,
        )

    except OAuthCallbackSessionMismatch as e:
        # #2283: nothing stored; the state is consumed. An HTML page, never JSON.
        logger.warning("calendar_settings_oauth_session_mismatch", signed_in=e.signed_in)
        return RedirectResponse(url=refusal_redirect_url("calendar", e), status_code=302)
    except ValueError as e:
        logger.warning("calendar_settings_oauth_validation_error", error=str(e))
        return RedirectResponse(
            url="/settings/integrations?calendar_error=callback_failed", status_code=302
        )
    except Exception as e:
        logger.error("calendar_settings_oauth_callback_error", error=str(e), exc_info=True)
        return RedirectResponse(
            url="/settings/integrations?calendar_error=callback_failed", status_code=302
        )


# ── GitHub connector OAuth (#1317 inc.2 / ADR-070 option C) ──
# Mirrors the calendar flow: connect → GitHub OAuth App authorize → callback stores the
# user's grant (encrypted #358 store) + marks the #1229 binding BOUND. The grant is
# forwarded (Authorization header) to our self-hosted github-mcp-server at resolve-time.
@router.get("/github/connect")
async def connect_github(
    current_user: JWTClaims = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]  # FastAPI injects it; None on a direct call (#2281 b)
):
    """Start the GitHub OAuth flow from Settings. Returns the authorization URL + state.

    Issue 2261 (ADR-081 D3, amended 2026-11-27): the connect runs only in GitHub App mode.
    With App mode off it refuses with CXO's line before any state is stored; the same
    predicate decides whether the Settings page offers the Connect step at all."""
    try:
        from services.mcp.consumer.github_oauth_handler import (
            GITHUB_CONNECT_NOT_SET_UP_LINE,
            GitHubOAuthHandler,
        )

        handler = GitHubOAuthHandler()
        if not handler.app_mode:
            # 503, as for setup's "client not configured" refusals (#2345): this install
            # can't offer the service; marked so the handler keeps CXO's words.
            logger.info("github_settings_connect_not_set_up", user_id=current_user.sub)
            raise UserFacingHTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=GITHUB_CONNECT_NOT_SET_UP_LINE,
            )
        switch = host_switch_url(request, handler.redirect_uri, "/settings/integrations/github")
        if switch:
            # #2281 (b): GitHub returns to the callback's host; start there, signed in there.
            return {"switch_host_url": switch}
        # #2345: async (Redis-backed state); Redis down refuses here, before any URL.
        from services.auth.oauth_state_store import OAuthStateStoreUnavailable
        from web.api.routes.setup import GITHUB_CONNECT_COULD_NOT_START_MESSAGE

        try:
            auth_url, state = await handler.generate_authorization_url(user_id=current_user.sub)
        except OAuthStateStoreUnavailable:
            logger.warning(
                "github_settings_oauth_start_state_store_unavailable", user_id=current_user.sub
            )
            raise UserFacingHTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=GITHUB_CONNECT_COULD_NOT_START_MESSAGE,
            )
        logger.info("github_settings_oauth_started", user_id=current_user.sub)
        return {"auth_url": auth_url, "state": state}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("github_settings_oauth_start_failed", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start GitHub OAuth: {str(e)}",
        )


@router.get("/github/callback")
async def handle_github_callback(
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    browser_session: Optional[JWTClaims] = Depends(get_current_user_or_none),  # #2283
):
    """Handle the GitHub OAuth callback: verify state → exchange code → store the grant +
    mark the binding BOUND (#1317 inc.2). Redirects back to /settings/integrations.

    Issue 2261: with App mode off (a tab left open from before a configuration change)
    nothing is read or exchanged; the person is sent to Settings, GitHub, which in that
    state shows CXO's card line and the personal-token form."""
    from services.mcp.consumer.github_app_grant import app_mode

    if not app_mode():
        logger.warning("github_settings_oauth_callback_not_set_up")
        return RedirectResponse(url="/settings/integrations/github", status_code=302)
    if error:
        logger.warning("github_settings_oauth_denied", error=error)
        return RedirectResponse(url=f"/settings/integrations?github_error={error}", status_code=302)
    if not code or not state:
        logger.warning(
            "github_settings_oauth_missing_params", has_code=bool(code), has_state=bool(state)
        )
        return RedirectResponse(
            url="/settings/integrations?github_error=missing_params", status_code=302
        )
    try:
        from services.database.session_factory import AsyncSessionFactory
        from services.mcp.consumer.github_oauth_handler import (
            GITHUB_LOGIN_HELD_ERROR_CODE,
            GitHubLoginHeldByAnotherAccount,
            GitHubOAuthHandler,
            persist_github_connection,
        )

        handler = GitHubOAuthHandler()
        result = await handler.handle_oauth_callback(
            code, state, session_user_id=getattr(browser_session, "sub", None)
        )
        user_id = result.get("user_id")
        access_token = result["tokens"].access_token
        # #2342: a GitHub App connect stores the whole grant record (both tokens, both
        # expiries, the App marker). A reply without the expiring pair fails the connect
        # here, before anything is stored.
        app_grant = result["tokens"].as_app_grant() if handler.app_mode is True else None

        try:
            async with AsyncSessionFactory.session_scope() as session:
                await persist_github_connection(
                    session,
                    user_id,
                    access_token,
                    app_grant=app_grant,
                    github_user_id=result.get("github_user_id"),
                )
                await session.commit()
        except GitHubLoginHeldByAnotherAccount:
            # Issue 2457 (Arch 2026-12-03; HOST's custody conditions; CXO's words on
            # the page). This GitHub account is already connected to another Piper
            # account. Nothing was stored for this one. GitHub has already issued a
            # token on the shared authorization, so revoke THAT token only (never the
            # grant, which would end the other account's). Exactly one GitHub call.
            # The access token and the refresh token are dropped here, unused: neither
            # is stored, logged or put in the redirect. Whether the revoke worked is
            # logged as a yes or no and never shown; the person reads the same line.
            token_revoked = await handler.revoke_token(access_token)
            logger.warning(
                "github_settings_oauth_refused_login_held",
                user_id=user_id,
                token_revoked=token_revoked,
            )
            return RedirectResponse(
                url=f"/settings/integrations?github_error={GITHUB_LOGIN_HELD_ERROR_CODE}",
                status_code=302,
            )

        # #2187: a NEW grant must not inherit the previous grant's Test result (the
        # card showed the old red check after Reconnect until Test was pressed).
        try:
            from services.integrations.principal_test_results import get_test_result_store

            get_test_result_store().forget(str(user_id) if user_id else None, "github")
        except Exception:  # silent-ok: logged; the grant itself is stored
            logger.warning("github_test_record_forget_failed", user_id=user_id, exc_info=True)

        # #1314 "default default": auto-set a first-run user's default_repo so they
        # aren't stuck at zero. Best-effort — a failure here must never break the
        # OAuth connection itself, which already succeeded above.
        try:
            from services.integrations.github.repo_resolver import (
                apply_default_default_if_unset,
            )
            from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

            repos_result = await GitHubMCPSpatialAdapter().search_user_repositories(user_id)
            if repos_result.repositories:
                await apply_default_default_if_unset(user_id, repos_result.repositories)
        except Exception:
            logger.warning("default_default_repo_apply_failed", user_id=user_id, exc_info=True)

        # #2279: the success line names the account only when the handler read its
        # login from the grant it just stored; otherwise the parameter is empty and the
        # page says "GitHub is connected." with no login (never a placeholder handle).
        login = quote(result.get("login") or "")
        logger.info("github_settings_oauth_success", user_id=user_id, login=result.get("login"))
        return RedirectResponse(
            url=f"/settings/integrations?github_success=true&github_login={login}",
            status_code=302,
        )
    except OAuthCallbackSessionMismatch as e:
        # #2283: nothing stored; the state is consumed. An HTML page, never JSON.
        logger.warning("github_settings_oauth_session_mismatch", signed_in=e.signed_in)
        return RedirectResponse(url=refusal_redirect_url("github", e), status_code=302)
    except ValueError as e:
        logger.warning("github_settings_oauth_validation_error", error=str(e))
        return RedirectResponse(
            url="/settings/integrations?github_error=callback_failed", status_code=302
        )
    except Exception as e:
        logger.error("github_settings_oauth_callback_error", error=str(e), exc_info=True)
        return RedirectResponse(
            url="/settings/integrations?github_error=callback_failed", status_code=302
        )


@router.get("/github/oauth-status")
async def github_oauth_status(current_user: JWTClaims = Depends(get_current_user)):
    """Per-user GitHub OAuth-connector binding status (#1317 / ADR-070 C; #2029).

    Distinct from the legacy native-PAT status (`GET /github`, system-scoped) — this
    reflects the user's `connector_binding`, so the Settings page can show the OAuth
    connection's real state. No token is read into or returned by the response (D3).

    #2029: ``connected`` is True only for a BOUND binding; a binding GitHub has rejected
    (a read or the Test got its 401, which marks the row STALE) reports ``stale: True``
    and ``connected: False``, so the page offers Reconnect instead of "Connected".
    ``serving`` names the leg that answers GitHub reads: ``"oauth"`` when BOUND;
    ``"pat"`` when the binding is stale and the user's own personal token answered one
    probe (``search_user_repositories``, limit 1, the #2012 Test's call) just now; else
    ``None``. The probe runs only in the stale case, so a healthy page load makes no
    GitHub call.

    #2376 (Arch 2026-11-15): ``app_connected`` and ``pat_on_file`` tell the page
    whether to offer the personal-token form. On an App connection it is not offered,
    and a token already on file is shown as stored with Remove only. ``pat_on_file``
    is None when the store couldn't be read (never "none on file" on a failed read).
    """
    from services.connectors.binding_repository import ConnectorBindingRepository
    from services.database.session_factory import AsyncSessionFactory
    from services.mcp.consumer.connector import ConnectorStatusState

    async with AsyncSessionFactory.session_scope() as session:
        binding = await ConnectorBindingRepository(session).get(current_user.sub, "github")
    status_value = binding.status if binding else None
    connected = status_value == ConnectorStatusState.BOUND.value
    stale = status_value == ConnectorStatusState.STALE.value
    serving: Optional[str] = "oauth" if connected else None
    if stale:
        serving = await _github_pat_serving(current_user.sub)
    return {
        "connected": connected,
        "stale": stale,
        "serving": serving,
        "status": status_value,
        "app_connected": _github_app_connected(status_value),
        "pat_on_file": await _github_pat_on_file(current_user.sub),
    }


def _github_app_connected(binding_status: Optional[str]) -> bool:
    """#2376: connected through the GitHub App. In App mode a BOUND binding serves only
    on an App grant (a classic grant never serves and is marked stale, ADR-081 D3), so
    the binding's status and the mode answer this without reading the grant."""
    from services.mcp.consumer.connector import ConnectorStatusState
    from services.mcp.consumer.github_app_grant import app_mode

    return binding_status == ConnectorStatusState.BOUND.value and app_mode()


async def _github_pat_on_file(user_id: str) -> Optional[bool]:
    """#2376: whether the account has its own personal token stored, read where the
    resolver reads it. None when the store couldn't be read. The token never leaves
    this function."""
    try:
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        return bool(await GitHubMCPSpatialAdapter.account_pat(str(user_id)))
    except Exception:
        logger.warning("github_pat_on_file_check_failed", exc_info=True)
        return None


async def _github_pat_serving(user_id: str) -> Optional[str]:
    """#2029: ``"pat"`` when the resolver picks the user's own personal token AND one real
    read on it succeeds; else ``None``. CXO's "Connected via your personal token" card is
    shown only on that evidence, never on a token merely being on file."""
    try:
        from services.mcp.consumer.connector import DegradationResponse
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        adapter = GitHubMCPSpatialAdapter()
        credential = await adapter.resolve_credential(user_id)
        if isinstance(credential, DegradationResponse) or getattr(credential, "leg", None) != (
            "pat"
        ):
            return None
        result = await adapter.search_user_repositories(user_id, limit=1)
        return "pat" if result.degradation is None else None
    except Exception:
        logger.warning("github_pat_serving_probe_failed", user_id=user_id, exc_info=True)
        return None


@router.post("/calendar/disconnect")
async def disconnect_calendar(
    current_user: JWTClaims = Depends(get_current_user),
):
    """
    Disconnect Google Calendar integration.

    Clears the stored refresh token and revokes the grant at Google (the #542 fix,
    in `disconnect_connector`). A failed revoke is reported, not hidden.
    Issue #839: Use user-scoped keychain key
    #1334-P2: clearing delegated to the uniform `disconnect_connector` helper.
    """
    try:
        from services.connectors.disconnect import disconnect_connector

        result = await disconnect_connector(current_user.sub, "calendar")
        if not result.cleared:
            return _disconnect_incomplete("Google Calendar")
        logger.info("calendar_disconnected", user_id=current_user.sub)

        return _disconnected("Google Calendar", result)

    except Exception as e:
        logger.error("calendar_disconnect_failed", error=str(e), exc_info=True)
        # Arch 2026-11-18: the error goes to the log above, never into a response (it
        # can carry a URL, a query or a token fragment). A raise may have stopped
        # anywhere, so the one true sentence is the incomplete line.
        return _disconnect_incomplete("Google Calendar")


# ============================================================================
# Calendar Sync Preferences (Issue #571)
# ============================================================================


@router.get("/calendar/calendars", response_model=CalendarListResponse)
async def get_calendar_list(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get list of available Google calendars for the user.

    Returns calendar IDs, names, and current selection status.
    Requires a connected Google Calendar account.
    Issue #571: Calendar sync preferences
    """
    import aiohttp

    from services.infrastructure.keychain_service import KeychainService
    from services.integrations.calendar.oauth_handler import GoogleCalendarOAuthHandler

    try:
        keychain = KeychainService()
        # Issue #839: Use user-scoped key
        key_name = f"google_calendar_{current_user.sub}"
        refresh_token = await keychain.aget_api_key(key_name)  # #2101: off the loop

        if not refresh_token:
            # #2105: not a session problem; never a 401 (the modal's trigger).
            raise UserFacingHTTPException(
                status_code=status.HTTP_409_CONFLICT, detail=CALENDAR_NOT_CONNECTED_LINE
            )

        # Get fresh access token
        handler = GoogleCalendarOAuthHandler()
        tokens = await handler.refresh_access_token(refresh_token)

        if not tokens:
            raise UserFacingHTTPException(
                status_code=status.HTTP_409_CONFLICT, detail=CALENDAR_NEEDS_RECONNECT_LINE
            )

        # Fetch calendar list from Google API
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://www.googleapis.com/calendar/v3/users/me/calendarList",
                headers={"Authorization": f"Bearer {tokens.access_token}"},
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(
                        "calendar_list_fetch_failed",
                        status=response.status,
                        error=error_text,
                    )
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail=f"Failed to fetch calendars from Google: {response.status}",
                    )

                data = await response.json()

        # Load user's saved preferences (DB store, #1400)
        user_prefs = await _load_prefs_or_503(
            str(current_user.sub),
            "calendar",
            UserFacingHTTPException(
                status_code=_PREFS_UNAVAILABLE_STATUS, detail=CALENDAR_CHOICES_LOAD_FAILED_MESSAGE
            ),
        )
        selected_calendars = user_prefs.get("selected_calendars", [])

        # Build calendar list with selection status
        calendars = []
        for cal in data.get("items", []):
            cal_id = cal.get("id", "")
            calendars.append(
                CalendarInfo(
                    id=cal_id,
                    name=cal.get("summary", "Unnamed Calendar"),
                    description=cal.get("description", ""),
                    primary=cal.get("primary", False),
                    selected=(
                        cal_id in selected_calendars
                        if selected_calendars
                        else cal.get("primary", False)
                    ),
                )
            )

        logger.info("calendar_list_fetched", count=len(calendars), user_id=str(current_user.sub))

        return CalendarListResponse(calendars=calendars)

    except HTTPException:
        raise
    except Exception as e:
        logger.error("calendar_list_fetch_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch calendar list: {str(e)}",
        )


@router.get("/calendar/preferences", response_model=CalendarPreferencesResponse)
async def get_calendar_preferences(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get saved calendar sync preferences for the current user.

    Returns selected calendars and primary calendar designation.
    Issue #571: Calendar sync preferences
    """
    try:
        user_prefs = await _load_prefs_or_503(
            str(current_user.sub),
            "calendar",
            UserFacingHTTPException(
                status_code=_PREFS_UNAVAILABLE_STATUS, detail=CALENDAR_PREFS_LOAD_FAILED_MESSAGE
            ),
        )

        logger.info("calendar_preferences_loaded", user_id=str(current_user.sub))

        return CalendarPreferencesResponse(
            selected_calendars=user_prefs.get("selected_calendars", []),
            primary_calendar=user_prefs.get("primary_calendar"),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("calendar_preferences_load_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load calendar preferences: {str(e)}",
        )


@router.post("/calendar/preferences", response_model=CalendarPreferencesResponse)
async def save_calendar_preferences(
    preferences: CalendarPreferencesRequest,
    current_user: JWTClaims = Depends(get_current_user),
):
    """
    Save calendar sync preferences for the current user.

    Stores selected calendars and primary calendar designation.
    Issue #571: Calendar sync preferences
    """
    try:
        # Store preferences for this user (DB store, #1400)
        user_prefs = {
            "selected_calendars": preferences.selected_calendars,
            "primary_calendar": preferences.primary_calendar,
        }

        await _save_prefs_db(str(current_user.sub), "calendar", user_prefs)

        logger.info(
            "calendar_preferences_saved",
            user_id=str(current_user.sub),
            selected_count=len(preferences.selected_calendars),
            primary_calendar=preferences.primary_calendar,
        )

        return CalendarPreferencesResponse(
            selected_calendars=preferences.selected_calendars,
            primary_calendar=preferences.primary_calendar,
        )

    except Exception as e:
        logger.error("calendar_preferences_save_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save calendar preferences: {str(e)}",
        )


# ============================================================================
# Notion API Key Management (Issue #540)
# ============================================================================


@router.get("/notion")
async def get_notion_settings(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get Notion integration status.

    Returns whether Notion is configured and any workspace info.
    Issue #540: ALPHA-SETUP-NOTION stuck state recovery
    """
    from services.infrastructure.keychain_service import KeychainService

    try:
        keychain = KeychainService()
        api_key = keychain.get_api_key(
            "notion", username=current_user.sub
        )  # Issue #849: User-scoped key for multi-tenancy isolation

        if api_key:
            # Validate the key and get workspace info
            from services.security.user_api_key_service import UserAPIKeyService
            from web.api.routes.setup import validate_notion_key_and_get_workspace

            is_valid, workspace_name, error_msg = await validate_notion_key_and_get_workspace(
                api_key
            )

            return {
                "configured": True,
                "valid": is_valid,
                "workspace": workspace_name if is_valid else None,
                "error": error_msg if not is_valid else None,
            }
        else:
            return {
                "configured": False,
                "valid": False,
                "workspace": None,
                "error": None,
            }

    except Exception as e:
        logger.error("notion_settings_check_failed", error=str(e), exc_info=True)
        return {
            "configured": False,
            "valid": False,
            "workspace": None,
            "error": str(e),
        }


@router.post("/notion/save")
async def save_notion_key(
    api_key: str = Form(...),
    current_user: JWTClaims = Depends(get_current_user),
):
    """
    Save or update Notion API key.

    Validates the key first, then stores in keychain.
    Note 2026-05-25: `api_key` is form-urlencoded body parameter (matches
    `templates/settings_notion.html::saveNotionKey()` Content-Type
    `application/x-www-form-urlencoded`). Without the `Form(...)` annotation
    FastAPI treats `api_key: str` as a query parameter → 422 on every save.
    Issue #540: ALPHA-SETUP-NOTION stuck state recovery
    """
    refuse_unless_offered("notion")  # #2237
    from services.database.session_factory import AsyncSessionFactory
    from services.security.user_api_key_service import UserAPIKeyService
    from web.api.routes.setup import (
        NOTION_CHECK_FAILED_MESSAGE,
        validate_notion_key_and_get_workspace,
    )

    # Validate the key first
    is_valid, workspace_name, error_msg = await validate_notion_key_and_get_workspace(api_key)

    if not is_valid:
        if error_msg == NOTION_CHECK_FAILED_MESSAGE:
            # #2151: Notion didn't answer; the key wasn't refused, so not a 400.
            # The constant itself, never the variable (Arch 2026-11-24, issue 2428's guard).
            raise UserFacingHTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=NOTION_CHECK_FAILED_MESSAGE
            )
        # Issue 2432 (CXO): the check's own reason goes to the log, never the reply.
        logger.info("notion_key_refused", reason=error_msg)
        raise UserFacingHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=NOTION_KEY_DIDNT_WORK_LINE
        )

    # Store in keychain using UserAPIKeyService
    try:
        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            service = UserAPIKeyService()

            # Use authenticated user from JWT context
            await service.store_user_key(
                session=session,
                user_id=str(current_user.user_id),
                provider="notion",
                api_key=api_key,
                validate=False,  # Already validated above
            )

        logger.info("notion_key_saved", workspace=workspace_name)

        return {
            "success": True,
            "workspace": workspace_name,
            "message": f"Connected to {workspace_name}",
        }

    except Exception as e:
        logger.error("notion_key_save_failed", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save Notion key: {str(e)}",
        )


@router.post("/notion/disconnect")
async def disconnect_notion(current_user: JWTClaims = Depends(get_current_user)):
    """
    Disconnect Notion integration.

    Removes API key from keychain AND the user-scoped #358 store where save_notion_key
    actually writes (#1337 — clearing only keychain left the real token behind).
    Issue #540: ALPHA-SETUP-NOTION stuck state recovery
    #1334-P2: clearing delegated to the uniform `disconnect_connector` helper.
    """
    try:
        from services.connectors.disconnect import disconnect_connector

        result = await disconnect_connector(current_user.sub, "notion")
        if not result.cleared:
            return _disconnect_incomplete("Notion")
        logger.info("notion_disconnected")

        return _disconnected("Notion", result)

    except Exception as e:
        logger.error("notion_disconnect_failed", error=str(e), exc_info=True)
        # Arch 2026-11-18: the error goes to the log above, never into a response (it
        # can carry a URL, a query or a token fragment). A raise may have stopped
        # anywhere, so the one true sentence is the incomplete line.
        return _disconnect_incomplete("Notion")


# ============================================================================
# Notion Workspace Preferences (Issue #572)
# ============================================================================


@router.get("/notion/databases", response_model=NotionDatabaseListResponse)
async def get_notion_databases(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get list of available Notion databases for the user.

    Returns database IDs, names, and current selection status.
    Requires a connected Notion account.
    Issue #572: Notion workspace preferences
    """
    import aiohttp

    from services.integrations.notion.config_service import NotionConfigService

    try:
        config_service = NotionConfigService()
        # #1120: get_config requires user_id (refactor-miss recovery)
        config = await config_service.aget_config(user_id=current_user.sub)  # #2238
        api_key = config.api_key

        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Notion not connected. Please add your API key first.",
            )

        # Fetch databases from Notion API
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.notion.com/v1/search",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Notion-Version": "2022-06-28",
                    "Content-Type": "application/json",
                },
                json={"filter": {"property": "object", "value": "database"}},
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(
                        "notion_database_list_failed",
                        status=response.status,
                        error=error_text,
                    )
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail=f"Failed to fetch databases from Notion: {response.status}",
                    )

                data = await response.json()

        # Load user's saved preferences (DB store, #1400)
        user_prefs = await _load_prefs_or_503(
            str(current_user.sub),
            "notion",
            UserFacingHTTPException(
                status_code=_PREFS_UNAVAILABLE_STATUS,
                detail=NOTION_DATABASE_CHOICES_LOAD_FAILED_MESSAGE,
            ),
        )
        selected_databases = user_prefs.get("selected_databases", [])

        # Build database list with selection status
        databases = []
        for db in data.get("results", []):
            db_id = db.get("id", "")
            # Get title from title property
            title_prop = db.get("title", [])
            name = (
                title_prop[0].get("plain_text", "Unnamed Database")
                if title_prop
                else "Unnamed Database"
            )
            # Get description if available
            description = db.get("description", [])
            desc_text = description[0].get("plain_text", "") if description else ""

            databases.append(
                NotionDatabaseInfo(
                    id=db_id,
                    name=name,
                    description=desc_text,
                    selected=db_id in selected_databases if selected_databases else False,
                )
            )

        logger.info("notion_databases_fetched", count=len(databases), user_id=str(current_user.sub))

        return NotionDatabaseListResponse(databases=databases)

    except HTTPException:
        raise
    except Exception as e:
        logger.error("notion_database_list_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch database list: {str(e)}",
        )


@router.get("/notion/preferences", response_model=NotionPreferencesResponse)
async def get_notion_preferences(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get saved Notion preferences for the current user.

    Returns selected databases and default database designation.
    Issue #572: Notion workspace preferences
    """
    try:
        user_prefs = await _load_prefs_or_503(
            str(current_user.sub),
            "notion",
            UserFacingHTTPException(
                status_code=_PREFS_UNAVAILABLE_STATUS, detail=NOTION_PREFS_LOAD_FAILED_MESSAGE
            ),
        )

        logger.info("notion_preferences_loaded", user_id=str(current_user.sub))

        return NotionPreferencesResponse(
            selected_databases=user_prefs.get("selected_databases", []),
            default_database=user_prefs.get("default_database"),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("notion_preferences_load_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load Notion preferences: {str(e)}",
        )


@router.post("/notion/preferences", response_model=NotionPreferencesResponse)
async def save_notion_preferences(
    preferences: NotionPreferencesRequest,
    current_user: JWTClaims = Depends(get_current_user),
):
    """
    Save Notion preferences for the current user.

    Stores selected databases and default database designation.
    Issue #572: Notion workspace preferences
    """
    try:
        # Store preferences for this user (DB store, #1400)
        user_prefs = {
            "selected_databases": preferences.selected_databases,
            "default_database": preferences.default_database,
        }

        await _save_prefs_db(str(current_user.sub), "notion", user_prefs)

        logger.info(
            "notion_preferences_saved",
            user_id=str(current_user.sub),
            selected_count=len(preferences.selected_databases),
            default_database=preferences.default_database,
        )

        return NotionPreferencesResponse(
            selected_databases=preferences.selected_databases,
            default_database=preferences.default_database,
        )

    except Exception as e:
        logger.error("notion_preferences_save_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save Notion preferences: {str(e)}",
        )


# ============================================================================
# GitHub Token Management (Issue #541)
# ============================================================================


@router.get("/github")
async def get_github_settings(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get GitHub integration status FOR THE CALLER.

    Returns whether GitHub is configured and validates token if present.
    Issue #541: ALPHA-SETUP-GITHUB stuck state recovery

    #1604: this endpoint decided visibility of the default-repo card while
    checking user_id="system" (the env token) — the WRONG PRINCIPAL. An
    OAuth-connected user with no system env token read as "Not Connected",
    which hid the one control (default repo) their account state needed —
    PM hit exactly this live. Binding-first via IntegrationStatusService
    (the #1534 authority), then token-validity via the CALLER's resolution
    chain. Principal-dropped class (#1532/#1501 family).
    """
    try:
        from services.integrations.github.config_service import GitHubConfigService
        from services.integrations.integration_status_service import (
            IntegrationStatusService,
            needs_reconnecting,
        )

        uid = str(current_user.sub)
        status_info = await IntegrationStatusService().get_status(uid, "github")
        if status_info.get("check_failed"):
            # #2151 (route group 1): the status lookup couldn't run; never "Not Connected".
            return _github_check_failed()
        if status_info.get("configured"):
            # Connected per the binding-first authority. Validity: resolve a
            # token AS THE CALLER where one exists; a BOUND OAuth binding with no
            # PAT still counts as valid-connected (the binding IS the auth). A
            # STALE binding with no PAT does not (#2072 follow-up).
            # #1966: the account's own PAT, read where the resolver reads it (both legs).
            from services.integrations.github.read_failed import GitHubReadFailed
            from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

            try:
                token = await GitHubMCPSpatialAdapter.account_pat(uid)
            except GitHubReadFailed:
                # #2151: the token couldn't be read; never "valid" or "invalid" on a guess.
                return _github_check_failed()
            if token:
                from services.integrations.github.token_validator import (
                    verify_github_token,
                )

                test_result = await verify_github_token(token)
                is_valid = test_result.get("authenticated", False)
                return {
                    "configured": True,
                    "valid": is_valid,
                    "username": test_result.get("username") if is_valid else None,
                    "error": test_result.get("error") if not is_valid else None,
                }
            if needs_reconnecting(status_info):
                # #2072 follow-up (Arch's ruling): a binding GitHub has rejected, and no
                # personal token to fall back on. The connection exists and does not
                # work: valid False with #2029's reason, never valid-connected.
                from web.api.routes.integrations import GITHUB_CARD_RECONNECT_DETAIL

                return {
                    "configured": True,
                    "valid": False,
                    "username": None,
                    "error": GITHUB_CARD_RECONNECT_DETAIL,
                }
            return {
                "configured": True,
                "valid": True,
                "username": None,
                "error": None,
            }

        from services.infrastructure.deployment import is_hosted_deployment

        if is_hosted_deployment():
            # #2151 (route group 1, the #2127 shape): on a hosted deploy the "system" env
            # token is the host's account, never this caller's; its username must not
            # appear on their card.
            return {"configured": False, "valid": False, "username": None, "error": None}

        config_service = GitHubConfigService()
        # Legacy fallback (a local install only): a system env token (pre-OAuth
        # deployments) still reads as configured rather than breaking those setups.
        token = config_service.get_authentication_token(user_id="system")

        if token:
            # Validate via GitHub's GET /user API (#1192 slice c — see save endpoint:
            # router.test_connection() is an unimplemented migration orphan).
            from services.integrations.github.token_validator import verify_github_token

            test_result = await verify_github_token(token)
            is_valid = test_result.get("authenticated", False)

            return {
                "configured": True,
                "valid": is_valid,
                "username": test_result.get("username") if is_valid else None,
                "error": test_result.get("error") if not is_valid else None,
            }
        else:
            return {
                "configured": False,
                "valid": False,
                "username": None,
                "error": None,
            }

    except Exception as e:
        logger.error("github_settings_check_failed", error=str(e), exc_info=True)
        return _github_check_failed()


@router.post("/github/save")
async def save_github_token(
    token: str = Form(...),
    current_user: JWTClaims = Depends(get_current_user),
):
    # Note 2026-05-25: same Form(...) shape as save_notion_key — see comment there.
    """
    Save or update GitHub personal access token.

    Validates the token first, then stores in keychain and environment.
    Issue #541: ALPHA-SETUP-GITHUB stuck state recovery
    """
    from services.connectors.binding_repository import ConnectorBindingRepository
    from services.database.session_factory import AsyncSessionFactory
    from services.infrastructure.keychain_service import KeychainService
    from services.integrations.github.config_service import GitHubConfigService
    from services.integrations.github.token_validator import (
        looks_like_personal_token,
        verify_github_token,
    )

    # #2376: a value that isn't token-shaped is refused HERE, before any call to
    # GitHub. The page makes the same check; a direct call used to skip it, and the
    # value went to GitHub's API before being refused.
    if not looks_like_personal_token(token):
        raise UserFacingHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=GITHUB_TOKEN_SHAPE_REFUSAL,
        )
    token = token.strip()
    # #2376 (Arch 2026-11-15): an App-connected account is not offered a personal
    # token. One stored there would serve every read, with its own wider reach,
    # whenever the App connection yields no token, while the card still names the App
    # connection. Enforced here, not only by the page hiding the form.
    async with AsyncSessionFactory.session_scope() as session:
        binding = await ConnectorBindingRepository(session).get(current_user.sub, "github")
    if _github_app_connected(binding.status if binding else None):
        raise UserFacingHTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=GITHUB_TOKEN_APP_CONNECTED_REFUSAL,
        )

    # Validate the submitted PAT directly via GitHub's GET /user API.
    # #1192 slice (c): the old `router.test_connection()` path was a migration
    # orphan (#198) — neither the MCP adapter nor the spatial fallback implements
    # test_connection, so it raised AttributeError and 500'd *every* PAT, valid or
    # not (the #541 "stuck state"). verify_github_token checks the exact token
    # submitted, no env juggling, no router/adapter dependency.
    test_result = await verify_github_token(token)
    if not test_result.get("authenticated"):
        # Issue 2432 (CXO): the check's own reason goes to the log, never the reply.
        logger.info("github_token_refused", reason=test_result.get("error"))
        raise UserFacingHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=GITHUB_TOKEN_DIDNT_WORK_LINE
        )

    try:
        # Valid → persist (user-scoped keychain, #849) + clear the config cache
        # so the next lookup picks it up. #1507: the old `os.environ["GITHUB_TOKEN"]
        # = token` line here was a PROCESS-WIDE write — any user's save became the
        # ambient token for every env-reading GitHub path (cross-tenant bleed), and
        # it silently refilled the env fallback #1461(a) deliberately gates off for
        # real users. Per-user resolution goes through the keychain; the env is not
        # a cache.
        keychain = KeychainService()
        keychain.store_api_key("github_token", token, username=current_user.sub)
        # #1982: dual write. The keychain copy above serves alpha's sync readers;
        # the at-rest row (user_api_keys, provider "github", GitHub-only HKDF
        # context) is the one the MCP app's scoped subkey can decrypt. Not
        # validated again: verify_github_token already checked this exact token.
        from services.connectors.github_pat_store import store_user_pat_at_rest

        try:
            await store_user_pat_at_rest(current_user.sub, token)
        except Exception:
            # Arch #1982 condition 2: a truthful 500. The keychain copy already
            # landed; remove it so a failed save leaves nothing Settings would
            # report as connected, and the user's retry starts clean.
            try:
                keychain.delete_api_key("github_token", username=current_user.sub)
            except Exception:
                logger.warning("github_token_keychain_rollback_failed", exc_info=True)
            raise
        GitHubConfigService().clear_cache()

        username = test_result.get("username") or "GitHub User"
        logger.info("github_token_saved", username=username)
        return {
            "success": True,
            "username": username,
            "message": f"Connected as {username}",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("github_token_save_failed", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save GitHub token: {str(e)}",
        )


# #2376. "Personal token removed." is CXO's (2026-11-15). The two refusals and the
# incomplete line are Lead's drafts, not yet ruled.
GITHUB_TOKEN_SHAPE_REFUSAL = (
    'That doesn\'t look like a GitHub personal access token. They start with "ghp_" or '
    '"github_pat_".'
)
GITHUB_TOKEN_APP_CONNECTED_REFUSAL = (
    "This account is connected through the Piper GitHub app, so it doesn't take a "
    "personal token."
)
GITHUB_TOKEN_REMOVED_LINE = "Personal token removed."
GITHUB_TOKEN_REMOVE_INCOMPLETE_LINE = (
    "I couldn't confirm the personal token is gone. Try again; if it keeps failing, tell us."
)


@router.post("/github/token/remove")
async def remove_github_token(current_user: JWTClaims = Depends(get_current_user)):
    """#2376 (Arch 2026-11-15): remove the account's own GitHub personal token and
    nothing else. The App or OAuth connection stays as it is. Success only when the
    resolver's own read finds no token afterwards."""
    from services.connectors.disconnect import remove_github_personal_token

    try:
        remaining = await remove_github_personal_token(str(current_user.sub))
    except Exception:
        logger.error("github_token_remove_failed", exc_info=True)
        remaining = ["remove_raised"]
    if remaining:
        logger.warning("github_token_remove_incomplete", remaining=remaining)
        return {"success": False, "message": GITHUB_TOKEN_REMOVE_INCOMPLETE_LINE}
    logger.info("github_personal_token_removed")
    return {"success": True, "message": GITHUB_TOKEN_REMOVED_LINE}


@router.post("/github/disconnect")
async def disconnect_github(current_user: JWTClaims = Depends(get_current_user)):
    """
    Disconnect GitHub integration.

    Removes token from keychain and environment.
    Issue #541: ALPHA-SETUP-GITHUB stuck state recovery
    #1334-P2: clearing (keychain PAT + env + config-cache + OAuth binding + #358 grant,
    #1330) is delegated to the uniform `disconnect_connector` helper.
    """
    from services.connectors.disconnect import disconnect_connector

    try:
        result = await disconnect_connector(current_user.sub, "github")
        if not result.cleared:
            return _disconnect_incomplete("GitHub")
        logger.info("github_disconnected")

        return _disconnected("GitHub", result)

    except Exception as e:
        logger.error("github_disconnect_failed", error=str(e), exc_info=True)
        # Arch 2026-11-18: the error goes to the log above, never into a response (it
        # can carry a URL, a query or a token fragment). A raise may have stopped
        # anywhere, so the one true sentence is the incomplete line.
        return _disconnect_incomplete("GitHub")


# ============================================================================
# GitHub Repository Preferences (Issue #573)
# ============================================================================


@router.get("/github/install-state")
async def github_install_state(current_user: JWTClaims = Depends(get_current_user)):
    """#2375 (Arch 2026-11-15, option c): the GitHub App's install state for the
    caller, as one word, so the Integrations card can name its way to the repository
    page ("Install the GitHub app" / "Manage repositories"). The Integrations list
    itself makes no GitHub call; the card asks this afterwards. ``unknown`` on any
    failure, and the card then keeps its neutral label (CXO). No repository names and
    no counts are returned."""
    from services.mcp.consumer.github_adapter import INSTALL_STATE_UNKNOWN

    try:
        state = await GitHubMCPSpatialAdapter().app_install_state(str(current_user.sub))
    except Exception:
        logger.warning("github_install_state_failed", exc_info=True)
        state = INSTALL_STATE_UNKNOWN
    return {"state": state}


@router.get("/github/repositories", response_model=GitHubRepositoryListResponse)
async def get_github_repositories(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get list of accessible GitHub repositories for the user.

    Returns repository IDs, names, and current selection status.

    #1327 gap 3 cutover: prefer the per-user OAuth connector (binding + grant →
    ``search_repositories`` user:@me), mirroring the #1322 chat-read cutover. Fall back to the
    native path (the ACCOUNT'S OWN PAT, never a shared one; ADR-081 D1) ONLY when the user is not OAuth-connected (``CONNECT_REQUIRED``) — the
    layer-then-migrate transition (D6 retires the PAT path). If they ARE connected but the
    connector is degraded (server unreachable / re-auth), surface an honest error rather than
    masking the real connection state with a silent PAT fallback or a silent empty (#1231).

    Issue #573: GitHub repository preferences
    """
    try:
        # --- Connector-first (#1327 gap 3): the user's own repos over the OAuth connector.
        # #2342 (ADR-081 D3; Arch 2026-11-12 08:02): on a GitHub App grant the adapter
        # answers this from the installation read, so the list is the repositories the
        # App is INSTALLED on, here and on every other surface. ---
        from services.mcp.consumer.github_app_install import (
            DETAIL_APP_INSTALL_LINK_MISSING,
            DETAIL_APP_NOT_INSTALLED,
        )

        connector_result = await GitHubMCPSpatialAdapter().search_user_repositories(
            current_user.sub, limit=100
        )
        install_detail = getattr(connector_result.degradation, "detail", None)
        if install_detail in (DETAIL_APP_NOT_INSTALLED, DETAIL_APP_INSTALL_LINK_MISSING):
            # Authorized, but the App is installed on no repository: a named state with
            # CXO's words, never an empty list. With no install link to give
            # (CXO 07:30), the card says the problem is on our side.
            from services.mcp.consumer.github_adapter import (
                GITHUB_APP_INSTALL_LINK_MISSING_CARD_LINE,
                GITHUB_APP_NOT_INSTALLED_CARD_LINE,
            )
            from services.mcp.consumer.github_app_grant import app_install_url

            install_url = app_install_url() if install_detail == DETAIL_APP_NOT_INSTALLED else None
            logger.info(
                "github_app_installed_nowhere",
                user_id=str(current_user.sub),
                has_install_link=bool(install_url),
            )
            return GitHubRepositoryListResponse(
                repositories=[],
                state=DETAIL_APP_NOT_INSTALLED,  # the card's JS reads this value
                message=(
                    GITHUB_APP_NOT_INSTALLED_CARD_LINE
                    if install_url
                    else GITHUB_APP_INSTALL_LINK_MISSING_CARD_LINE
                ),
                install_url=install_url,
            )
        if (
            connector_result.repositories is not None
            and getattr(connector_result, "from_installation", False) is True
        ):
            repo_dicts = connector_result.repositories
            source = "app_installation"
        elif connector_result.repositories is not None:
            repo_dicts = connector_result.repositories  # normalized {id,name,full_name,description}
            source = "connector"
        elif (
            connector_result.degradation
            and connector_result.degradation.reason is DegradationReason.CONNECT_REQUIRED
        ):
            # Not OAuth-connected → transitional native-PAT fallback (#1042 path).
            repo_dicts = await _list_repos_native_pat(current_user.sub)
            source = "native_pat"
        else:
            # Connected but degraded (unreachable / stale) → honest error, never a silent PAT
            # fallback or silent empty (#1231).
            logger.warning(
                "github_repositories_degraded",
                user_id=str(current_user.sub),
                reason=connector_result.degradation.reason.value,
            )
            from services.mcp.consumer.github_adapter import (
                github_degrade_fixed_line,
                github_degrade_reply,
            )

            # Issue 2430 (Arch, mail 01M8786G87): a reason with a fixed line for this page
            # is raised user-facing, so the page can show it; the picker is on the
            # guard's closed list and returns only constants or None. Every other
            # reason stays the masked 502, as before.
            if github_degrade_fixed_line(connector_result.degradation) is not None:
                raise UserFacingHTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=github_degrade_fixed_line(connector_result.degradation),
                )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=github_degrade_reply(connector_result.degradation),
            )

        # Load user's saved preferences (WS-1: DB store) + merge selection status.
        try:
            user_prefs = await _load_github_prefs_db(str(current_user.sub))
        except PreferencesReadFailed:
            raise UserFacingHTTPException(
                status_code=_PREFS_UNAVAILABLE_STATUS,
                detail=GITHUB_REPOSITORY_CHOICES_LOAD_FAILED_MESSAGE,
            )
        selected_repos = user_prefs.get("selected_repositories", [])

        repositories = []
        for repo in repo_dicts:
            full_name = repo.get("full_name", "")
            repositories.append(
                GitHubRepositoryInfo(
                    id=repo.get("id", 0),
                    name=repo.get("name", ""),
                    full_name=full_name,
                    description=repo.get("description") or "",
                    selected=full_name in selected_repos if selected_repos else False,
                )
            )

        logger.info(
            "github_repositories_fetched",
            count=len(repositories),
            user_id=str(current_user.sub),
            source=source,
        )

        note = None
        install_url = None
        if source == "app_installation" and repositories:
            from services.mcp.consumer.github_adapter import (
                GITHUB_APP_INSTALLED_LIST_NOTE,
                GITHUB_APP_INSTALLED_LIST_NOTE_WITH_BUTTON,
            )
            from services.mcp.consumer.github_app_grant import app_install_url

            # #2375 (CXO, Arch 2026-11-15): with something installed, the page still
            # offers the way to GitHub's install page. A fixed public URL built from
            # the App slug; None (never "") when no slug is set, and then the note says
            # only what the list is (CXO 11-15: no add-another sentence without a way).
            install_url = app_install_url()
            note = (
                GITHUB_APP_INSTALLED_LIST_NOTE_WITH_BUTTON
                if install_url
                else GITHUB_APP_INSTALLED_LIST_NOTE
            )
        return GitHubRepositoryListResponse(
            repositories=repositories, note=note, install_url=install_url
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("github_repository_list_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch repository list: {str(e)}",
        )


async def _list_repos_native_pat(user_sub: str) -> list:
    """Transitional native-PAT repo list (the #1042 fallback when not OAuth-connected).

    Returns raw GitHub-API repo dicts (``id/name/full_name/description`` among the fields). Raises
    HTTP 401 when the account has no PAT (``account_pat``, both legs, #1966), and HTTP
    502 when the GitHub API call fails — the same surfaces the handler used pre-cutover. Retired by
    ADR-070 D6 once the OAuth connector is the sole path."""
    import aiohttp

    from services.integrations.github.read_failed import GitHubReadFailed
    from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

    # ADR-081 D1 (Arch 10-24): a user's repo list reads only that user's own token, never the
    # deployment's env token (local installs too, per #1461). #1966 (Arch 10-25): read where
    # the resolver reads it, both legs, so a PAT saved only at rest lists repos. A leg that
    # failed with no token is a failed read, not "not connected".
    try:
        token = await GitHubMCPSpatialAdapter.account_pat(user_sub)
    except GitHubReadFailed:
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=GITHUB_TOKEN_READ_FAILED_MESSAGE,
        )
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="GitHub not connected. Please add your token first.",
        )

    async with aiohttp.ClientSession() as session:
        async with session.get(
            "https://api.github.com/user/repos",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github.v3+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            params={"per_page": 100, "sort": "updated"},
        ) as response:
            if response.status != 200:
                error_text = await response.text()
                logger.error(
                    "github_repository_list_failed",
                    status=response.status,
                    error=error_text,
                )
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Failed to fetch repositories from GitHub: {response.status}",
                )
            return await response.json()


@router.get("/github/preferences", response_model=GitHubPreferencesResponse)
async def get_github_preferences(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get saved GitHub preferences for the current user.

    Returns selected repositories and default repository designation.
    Issue #573: GitHub repository preferences
    """
    try:
        try:
            user_prefs = await _load_github_prefs_db(str(current_user.sub))
        except PreferencesReadFailed:
            raise UserFacingHTTPException(
                status_code=_PREFS_UNAVAILABLE_STATUS, detail=GITHUB_PREFS_LOAD_FAILED_MESSAGE
            )

        logger.info("github_preferences_loaded", user_id=str(current_user.sub))

        return GitHubPreferencesResponse(
            selected_repositories=user_prefs.get("selected_repositories", []),
            default_repository=user_prefs.get("default_repository"),
            default_repository_source=_stored_default_source(user_prefs),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("github_preferences_load_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load GitHub preferences: {str(e)}",
        )


def _saved_default_source(
    stored: dict, incoming: Optional[str], confirmed: bool = False
) -> Optional[str]:
    """#2205 (Arch 14:39; CXO 15:25): who designated the default a Settings save stores.
    A new or changed value is the user's choice (``user``). An UNCHANGED value keeps its
    stored source: saving the page to change something else does not confirm a repo Piper
    guessed (``auto``), and a legacy default with no source stays without one (not user
    for writes). No default saved, no source.

    Issue 2493 (Arch 2026-12-01): ``confirmed`` is the page saying the person picked
    this default in the select during the visit. Then it is theirs (``user``) whether
    or not the value changed."""
    if not incoming:
        return None
    if confirmed:
        return SOURCE_USER
    if incoming == stored.get(DEFAULT_REPO_KEY):
        return stored.get(DEFAULT_REPO_SOURCE_KEY)
    return SOURCE_USER


@router.post("/github/preferences", response_model=GitHubPreferencesResponse)
async def save_github_preferences(
    preferences: GitHubPreferencesRequest,
    current_user: JWTClaims = Depends(get_current_user),
):
    """
    Save GitHub preferences for the current user.

    Stores selected repositories and default repository designation.
    Issue #573: GitHub repository preferences
    """
    # #2205: the stored default and its source decide what this save designates
    # (an unchanged auto pick stays auto). A failed read is the #2154 503, never a guess.
    try:
        stored_github_prefs = await _load_github_prefs_db(str(current_user.sub))
    except PreferencesReadFailed:
        raise UserFacingHTTPException(
            status_code=_PREFS_UNAVAILABLE_STATUS, detail=GITHUB_PREFS_LOAD_FAILED_MESSAGE
        )
    try:
        # Store preferences for this user (WS-1: DB store is the single home)
        user_prefs: Dict[str, Any] = {
            "selected_repositories": preferences.selected_repositories,
            "default_repository": preferences.default_repository,
            DEFAULT_REPO_SOURCE_KEY: _saved_default_source(
                stored_github_prefs,
                preferences.default_repository,
                confirmed=preferences.default_confirmed,
            ),
        }
        await _save_github_prefs_db(str(current_user.sub), user_prefs)

        logger.info(
            "github_preferences_saved",
            user_id=str(current_user.sub),
            selected_count=len(preferences.selected_repositories),
            default_repository=preferences.default_repository,
        )

        return GitHubPreferencesResponse(
            selected_repositories=preferences.selected_repositories,
            default_repository=preferences.default_repository,
            default_repository_source=_stored_default_source(user_prefs),
        )

    except Exception as e:
        logger.error("github_preferences_save_error", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save GitHub preferences: {str(e)}",
        )


# ============================================================================
# Slack OAuth Management (Issue #528)
# ============================================================================


@router.get("/slack")
async def get_slack_settings(current_user: JWTClaims = Depends(get_current_user)):
    """
    Get Slack integration status FOR THE CALLER.

    Returns whether Slack is configured and validates connection if token present.
    Issue #528: ALPHA-SETUP-SLACK - Add Slack OAuth to setup wizard

    #2151 (route group 1): it read only the HOST's env (SLACK_BOT_TOKEN, validated as
    SLACK_CONNECTOR_USER_ID) with no caller, so a user who connected by OAuth read "not
    configured" and the host's bot was "the" workspace for everyone. Now: the caller's
    status (binding-first status service), then ``auth.test`` AS the caller. Slack's
    refusal of the token says reconnect; a check that couldn't run says so.
    """
    from services.integrations.integration_status_service import IntegrationStatusService

    uid = str(current_user.sub)
    try:
        status_info = await IntegrationStatusService().get_status(uid, "slack")
    except Exception as e:
        logger.error("slack_settings_check_failed", error=str(e), exc_info=True)
        return _slack_check_failed()
    if status_info.get("check_failed"):
        return _slack_check_failed()
    if not status_info.get("configured"):
        return {
            "configured": False,
            "valid": False,
            "workspace": None,
            "bot_id": None,
            "error": None,
        }

    try:
        from services.integrations.slack.config_service import SlackConfigService
        from services.integrations.slack.slack_integration_router import SlackIntegrationRouter

        router_instance = SlackIntegrationRouter(config_service=SlackConfigService())
        test_response = await router_instance.test_auth(user_id=uid)
    except Exception as e:
        logger.warning("slack_settings_auth_test_failed", error=str(e))
        return _slack_check_failed()

    data = getattr(test_response, "data", None) or {}
    if getattr(test_response, "success", False) and data.get("ok", True) is not False:
        return {
            "configured": True,
            "valid": True,
            "workspace": data.get("team"),
            "bot_id": data.get("bot_id"),
            "error": None,
        }
    if data.get("error") in _SLACK_TOKEN_REFUSED_ERRORS:
        return {
            "configured": True,
            "valid": False,
            "workspace": None,
            "bot_id": None,
            "error": SLACK_STATUS_REFUSED_LINE,
        }
    return _slack_check_failed()


@router.get("/slack/authorize")
async def get_slack_oauth_url(
    current_user: JWTClaims = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]  # FastAPI injects it; None on a direct call (#2281 b)
):
    """
    Get Slack OAuth authorization URL — a RESPONSE-SHAPE ADAPTER over `/slack/connect`.

    Issue #528: ALPHA-SETUP-SLACK
    Issue #734: SEC-MULTITENANCY - Requires authentication, embeds user_id in state.

    ⚠️ #1499: DO NOT reimplement the OAuth start here. ⚠️

    This route and `/slack/connect` (above) are the SAME flow reached by two different
    buttons — `templates/settings_slack.html`'s "Add to Slack" hits this path, while
    `templates/integrations.html`'s generic `${integrationName}/connect` hits that one.
    They were two independent implementations, and they drifted: this one never received
    #1324's redirect-URI fallback chain, so with no `SLACK_REDIRECT_URI` set it handed
    Slack an EMPTY redirect_uri. PM hit that live on 2026-08-07, and the same-day patch
    fixed it by COPYING the chain across — leaving two copies to keep in agreement.

    The 2026-08-07 route audit (#1499 Class 1.1) recommended collapsing the pair "so the
    next fix can't land one route away again". That is what this is: `connect_slack` is
    the single implementation (the #1324 fallback chain lives there and only there), and
    this route exists solely to keep the legacy path routable and to translate the
    payload into the field names `settings_slack.html` already reads.

    Both response shapes are preserved deliberately — renaming either page's fields is a
    separate, user-visible change with no reason to ride along here.
    """
    refuse_unless_offered("slack")  # #2237
    result = await connect_slack(current_user=current_user, request=request)
    if result.get("switch_host_url"):
        return {"success": True, "switch_host_url": result["switch_host_url"]}  # #2281 (b)

    return {
        "success": True,
        "authorization_url": result["auth_url"],
        "state": result["state"],
    }


# NOTE: the second `/slack/disconnect` definition (Issue #528) was removed here in
# #1334 — it was a shadowed duplicate (FastAPI used the first-registered route above).
# Its Slack-side OAuth-revoke behavior was merged into the canonical def above; this
# def also leaked the user-scoped keychain creds (it cleared only env), so it was the
# worse of the two to keep live.
