"""
Piper Morgan Web Interface
Simple FastAPI app for interacting with the main Piper Morgan Platform API
"""

import os
import sys
from datetime import datetime
from pathlib import Path

import structlog
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# Add project root to path for imports (same as CLI)
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Standup API moved to backend - only config loader needed for legacy compatibility
from services.configuration.piper_config_loader import piper_config_loader

# Configuration service import - eliminates hardcoded values
from services.configuration.port_configuration_service import get_port_configuration

# Startup phase management (Phase 2 of Issue #385 - INFR-MAINT-REFACTOR)
from web.startup import lifespan

# Import error response utilities (Pattern 034: Error Handling Standards)
from web.utils.error_responses import internal_error, not_found_error, validation_error

# Personality components are now initialized during startup (Phase 4 - WebComponentsInitializationPhase)


# Server Configuration - now accessed via app.state during startup (Phase 4 - WebComponentsInitializationPhase)

# Initialize logger
logger = structlog.get_logger()


# Create FastAPI app with lifespan
app = FastAPI(
    title="Piper Morgan UI",
    description="Web Interface for the Piper Morgan Platform",
    lifespan=lifespan,
)

# ADR-076: usage-cap enforcement (rate limit + concurrency cap), Redis-backed.
# Starlette's add_middleware() inserts at position 0 of the internal stack, so
# LATER add_middleware() calls become MORE OUTER (execute first on a request).
# This middleware reads request.state.user_id, which AuthMiddleware sets — so
# it must be registered BEFORE AuthMiddleware's own add_middleware() call
# below, not after, or it would run before Auth and never see the resolved
# principal (verified empirically, not assumed — see usage_cap_middleware.py).
#
# Issue 2595 (2026-12-11, the outside review, Arch's triage): FAIL-CLOSED, like AuthMiddleware
# below. It was a try/except that logged and carried on, so a server could boot with no usage
# cap at all. The cap is what stops one account exhausting the shared budget and capacity, so
# "the server does not start" is the right answer to a registration failure, not "the server
# starts uncapped". No try/except here on purpose.
from web.middleware.usage_cap_middleware import UsageCapMiddleware  # noqa: E402

app.add_middleware(UsageCapMiddleware)
logger.info("✅ UsageCapMiddleware registered (ADR-076 - usage-cap enforcement)")

# Issue #393: Register AuthMiddleware to enable cookie-based authentication
# Must be registered before other middleware so it sets request.state.user_id early
#
# R5/#1845-security (2026-10-04): this used to be a try/except-and-continue
# like the other middlewares around it, logging an error and moving on. That
# is fine for optional middleware, but AuthMiddleware IS the app's perimeter
# (A-S5: no proxy/Caddy in front of Fly) — swallowing its registration
# failure would boot the server with every route unauthenticated, silently.
# That failure mode got MORE likely, not less, once jwt_service.py stopped
# falling back to a hardcoded dev secret (previous section): a dev/staging
# host with no JWT_SECRET_KEY set now raises RuntimeError here instead of
# quietly signing tokens with a public, forgeable string. The correct
# response to that is "the server does not start," not "the server starts
# with no auth" — so this one re-raises instead of swallowing.
try:
    from services.auth.auth_middleware import AuthMiddleware
    from services.auth.container import AuthContainer

    # Issue #723: Use AuthContainer to get JWTService with blacklist support
    # Plain JWTService() has no blacklist, so revoked tokens aren't rejected
    jwt_service = AuthContainer.get_jwt_service()

    # #936: UserService removed (dead code; never populated in production).
    # AuthMiddleware now takes only jwt_service; user identity is set on
    # request.state.user_id from JWT claims directly.
    app.add_middleware(AuthMiddleware, jwt_service=jwt_service)
    logger.info("✅ AuthMiddleware registered (Issue #393 - cookie-based authentication)")
except Exception as e:
    logger.error(f"🛑 Failed to register AuthMiddleware — refusing to start unauthenticated: {e}")
    raise

# Issue #283: Enhanced error handling with user-friendly messages
# Mount BEFORE other middleware so it catches exceptions from all handlers
try:
    from web.middleware.enhanced_error_middleware import EnhancedErrorMiddleware

    app.add_middleware(EnhancedErrorMiddleware)
    logger.info("✅ EnhancedErrorMiddleware registered (Issue #283 - CORE-ALPHA-ERROR-MESSAGES)")
except Exception as e:
    logger.error(f"⚠️ Failed to mount EnhancedErrorMiddleware: {e}")

# Issue #283: Custom HTTPException handler for friendly error messages
# This catches FastAPI's built-in HTTPException errors (401, 404, etc) which bypass middleware
try:
    from fastapi import HTTPException, Request
    from fastapi.responses import JSONResponse, Response

    from services.api.errors import status_line_for
    from services.api.refusal_pages import (
        ADMIN_PAGE_NEEDS_ADMIN_LINE,
        WayOut,
        refusal_page,
        wants_a_page,
    )
    from services.auth.auth_middleware import ADMIN_ACCOUNT_NEEDED_FOR_CONFIG_LINE
    from services.ui_messages.user_friendly_errors import UserFriendlyErrorService

    error_service = UserFriendlyErrorService()

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> Response:
        """
        Convert FastAPI HTTPException to user-friendly messages.

        This handler intercepts FastAPI's built-in error responses (401, 404, etc)
        that bypass normal middleware exception handling, and converts them using
        UserFriendlyErrorService for consistent user-friendly messaging.
        """
        # Issue 2433 (Arch, mails 01M87ZCEAF and 01M880KDHY; CXO, mail 01M87ZZX8Q): a
        # non-admin who opens an admin-only PAGE gets a page, with words that fit opening
        # a page and a link back to Settings (a reload would only be refused again). A
        # caller that asked for JSON falls through and keeps the gate's own line.
        if (
            exc.status_code == 403
            and getattr(exc, "user_facing", False)
            and str(exc.detail or "") == ADMIN_ACCOUNT_NEEDED_FOR_CONFIG_LINE
            and wants_a_page(request)
        ):
            logger.warning(
                "admin_page_refused_non_admin", path=request.url.path, method=request.method
            )
            return refusal_page(ADMIN_PAGE_NEEDS_ADMIN_LINE, 403, None, way_out=WayOut.SETTINGS)

        # Get friendly message based on status code and exception detail
        friendly_message = None

        if exc.status_code == 401:
            # Authentication errors. #2267 (CXO 11-06): the login route's wrong-
            # credentials line is kept; every other 401 is an expired session.
            from web.api.routes.auth import BAD_CREDENTIALS_DETAIL

            if str(exc.detail or "") == BAD_CREDENTIALS_DETAIL:
                friendly_message = BAD_CREDENTIALS_DETAIL
            else:
                friendly_message = "Let's try logging in again. Your session may have expired."
        elif exc.status_code == 404:
            # Not found errors
            friendly_message = "I couldn't find that. It may have been moved or deleted."
        elif 400 <= exc.status_code < 500 and getattr(exc, "user_facing", False):
            # Issue 2432 (Arch, decisions.log 2026-11-24 11:50): a 4xx raised as
            # UserFacingHTTPException carries CXO-vetted words, and keeps them. The guard in
            # tests/unit/web/test_setup_lines_reach_the_page_2428.py holds every such detail
            # to a literal, an UPPER_CASE constant or a listed picker.
            friendly_message = str(exc.detail)
        elif 400 <= exc.status_code < 500:
            # Issue 2432: every other 4xx answers its status's fixed line (CXO's words); the
            # raiser's own detail is logged below and never sent. This replaces the old
            # 403 pass-through (#1875's setup line is now marked) and the 422 wrapper.
            friendly_message = status_line_for(exc.status_code)
        elif exc.status_code >= 500 and getattr(exc, "user_facing", False):
            # #2154: a 5xx whose detail is vetted product copy (CXO's words, no exception
            # text) keeps it; every other 5xx stays masked.
            friendly_message = str(exc.detail)
        elif exc.status_code >= 500:
            # Server errors
            friendly_message = (
                "Something went wrong on my end. I've logged the details for debugging."
            )
        else:
            # Fallback to original detail
            friendly_message = str(exc.detail)

        # CRITICAL: Log technical details server-side for debugging
        logger.error(
            "http_exception",
            status_code=exc.status_code,
            detail=str(exc.detail),
            path=request.url.path,
            method=request.method,
        )

        # Return friendly message to user. Build the response first so we
        # can apply cookie-clearing (Issue #1078) if the raiser asked for it.
        # Both keys, deliberately: FastAPI's native error shape is {"detail"},
        # and fetch-side consumers read err.detail — this handler's {"message"}
        # rewrite silently starved them all into their canned fallback copy
        # (found live 2026-08-13: the Slack app-token 400's precise explanation
        # rendered as generic "Couldn't connect" — one label, two objects).
        response = JSONResponse(
            status_code=exc.status_code,
            content={"message": friendly_message, "detail": friendly_message},
        )

        # Issue 2646: the rebuild above drops the raiser's headers. ``Retry-After`` is the
        # one that is passed on (the sign-in limit's 429 and 503 say when to try again);
        # every other header a raiser sets is still dropped, as before.
        retry_after = (getattr(exc, "headers", None) or {}).get("Retry-After")
        if retry_after is not None:
            response.headers["Retry-After"] = str(retry_after)

        # #1078: HTTPExceptionWithCookieClear signals that auth cookies must
        # be cleared as part of this 4xx — apply to the rebuilt response so
        # the Set-Cookie headers actually reach the client. The rebuild in
        # this handler drops Set-Cookie headers from the dependency-injected
        # Response, so the raiser communicates intent via the exception.
        try:
            from web.api.exceptions import HTTPExceptionWithCookieClear

            if isinstance(exc, HTTPExceptionWithCookieClear) and exc.clear_cookies:
                for cookie_name in exc.clear_cookies:
                    response.delete_cookie(cookie_name)
        except ImportError:
            # Custom exception module not available — fall through with the
            # default JSONResponse (preserves pre-#1078 behavior).
            pass

        return response

    logger.info(
        "✅ HTTPException handler registered (Issue #283 - catches 401, 404, 403, 422 errors)"
    )
except Exception as e:
    logger.error(f"⚠️ Failed to register HTTPException handler: {e}")

# Issue 2432 (Arch, decisions.log 2026-11-24 11:50): FastAPI's own request validation.
# Its default reply is the pydantic error list, which carries field paths, pydantic's
# wording and the value the person sent. The reply is now CXO's one fixed sentence in both
# keys; the log gets the field names and error types, never a value or a message.
try:
    from fastapi.exceptions import RequestValidationError

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return validation_reply(request, exc)

except Exception as e:
    logger.error(f"⚠️ Failed to register the request-validation handler: {e}")


def validation_reply(request: Request, exc) -> JSONResponse:
    """The 422 for a ``RequestValidationError``: one fixed line, and a log line naming
    only where each error is (field names) and what kind it is (pydantic's type code)."""
    from services.api.errors import UNREADABLE_REQUEST_LINE

    fields = []
    error_types = []
    for error in exc.errors():
        fields.append(".".join(str(part) for part in error.get("loc", ())))
        error_types.append(str(error.get("type", "")))
    logger.warning(
        "request_validation_failed",
        fields=fields,
        error_types=error_types,
        path=request.url.path,
        method=request.method,
    )
    return JSONResponse(
        status_code=422,
        content={"message": UNREADABLE_REQUEST_LINE, "detail": UNREADABLE_REQUEST_LINE},
    )


# #2039: content-negotiated 404. An unmatched route raises Starlette's HTTPException
# (not FastAPI's subclass, so the handler above never sees it). Browser requests
# outside /api/ that accept text/html get the app-shell page; everything else keeps
# the framework's default JSON {"detail": "Not Found"}. Issue 2431: that test is
# services.api.refusal_pages.wants_a_page, the one copy.
try:
    from fastapi.exception_handlers import http_exception_handler as _default_http_handler
    from starlette.exceptions import HTTPException as _StarletteHTTPException

    from services.api.refusal_pages import wants_a_page

    @app.exception_handler(_StarletteHTTPException)
    async def _not_found_negotiated(request: Request, exc: _StarletteHTTPException):
        if exc.status_code == 404 and wants_a_page(request):
            from web.api.routes.ui import render_human_not_found

            try:
                return await render_human_not_found(request)
            except Exception as render_error:  # never turn a 404 into a 500
                logger.error(f"human 404 render failed, falling back to JSON: {render_error}")
        return await _default_http_handler(request, exc)

except Exception as e:
    logger.error(f"⚠️ Failed to register negotiated 404 handler: {e}")

# Issue #283: APIError exception handler for dependency-level errors
# Dependencies execute BEFORE middleware, so exceptions raised in Depends() need
# this handler to be caught and converted to friendly messages
try:
    from services.api.errors import APIError

    @app.exception_handler(APIError)
    async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
        """
        Handle APIError exceptions with user-friendly messages.

        This catches APIError raised anywhere in the application,
        including from FastAPI dependencies like get_current_user.

        Since dependencies execute before middleware, this exception
        handler is the appropriate layer to convert APIError to
        friendly messages for users.
        """
        # Get friendly message based on error code and status code
        friendly_message = None

        if exc.status_code == 401:
            # Authentication errors
            friendly_message = "Let's try logging in again. Your session may have expired."
        elif exc.status_code == 403:
            # Permission errors
            friendly_message = (
                "You don't have permission to access that. Please contact your administrator."
            )
        elif exc.status_code == 404:
            # Not found errors
            friendly_message = "I couldn't find that. It may have been moved or deleted."
        elif exc.status_code == 422:
            # Validation errors
            friendly_message = (
                "I couldn't process that request. Please check your input and try again."
            )
        elif exc.status_code >= 500:
            # Server errors
            friendly_message = (
                "Something went wrong on my end. I've logged the details for debugging."
            )
        else:
            # Fallback
            friendly_message = "An error occurred. Please try again."

        # CRITICAL: Log technical details for debugging
        logger.error(
            "api_error",
            error_code=exc.error_code,
            status_code=exc.status_code,
            details=exc.details,
            path=request.url.path,
            method=request.method,
        )

        # Return friendly message to user
        return JSONResponse(status_code=exc.status_code, content={"message": friendly_message})

    logger.info(
        "✅ APIError exception handler registered (Issue #283 - catches dependency-level errors)"
    )
except Exception as e:
    logger.error(f"⚠️ Failed to register APIError handler: {e}")

# GREAT-4B: Intent Enforcement Middleware
from web.middleware.intent_enforcement import IntentEnforcementMiddleware

app.add_middleware(IntentEnforcementMiddleware)
logger.info("✅ IntentEnforcementMiddleware registered (GREAT-4B)")

# #2282 (xian 2026-11-05, Arch 10:52): alpha.pipermorgan.ai redirects to the canonical host
# once PIPER_BASE_URL names another one. Registered LAST, so it is the outermost layer and
# answers before auth. A no-op until the configuration moves.
from web.middleware.canonical_host import CanonicalHostMiddleware

app.add_middleware(CanonicalHostMiddleware)
logger.info("✅ CanonicalHostMiddleware registered (#2282)")

# #2379 (Arch 2026-11-15): one GitHub App installation read per request, dropped when the
# response is sent. Holds nothing across requests.
from web.middleware.installation_read_scope import InstallationReadScopeMiddleware

app.add_middleware(InstallationReadScopeMiddleware)
logger.info("✅ InstallationReadScopeMiddleware registered (#2379)")

# Phase 1: Mount remaining API routers using factory pattern (Issue #385 - INFR-MAINT-REFACTOR)
# Previously: ~90 lines of duplicate try/catch boilerplate
# Now: Consolidated calls to RouterInitializer factory for consistency
from web.router_initializer import RouterInitializer

RouterInitializer.mount_router(app, "web.api.routes.auth", "router", "Auth API")
RouterInitializer.mount_router(
    app, "web.api.routes.setup", "router", "Setup Wizard API"
)  # Issue #390
RouterInitializer.mount_router(app, "web.api.routes.files", "router", "Files API")
RouterInitializer.mount_router(app, "web.api.routes.artifacts", "router", "Artifacts API")
RouterInitializer.mount_router(app, "web.api.routes.documents", "router", "Documents API")
# #1427 (PM-ratified 2026-07-18): services/api/todo_management.py — the mocked
# end-to-end todos REST surface (fabricated responses, nothing persisted) — had
# its mount removed here rather than shipped as a lie, and the module itself was
# DISPOSED 2026-08-30 (census disposal Batch 3; its request-model import in the
# chat path had long been unused). It was NOT web.api.routes.todos: that module
# IS mounted below ("Todos SEC-RBAC API") and is live. Chat todos
# (todo_handlers) + the Lists API right below are the real, kept surfaces.
RouterInitializer.mount_router(app, "web.api.routes.lists", "router", "Lists API")
RouterInitializer.mount_router(
    app, "web.api.routes.insights", "router", "Insights API"
)  # Issue #1031 MUX-INSIGHT-PASSIVE
# Places API (#684/#1192/#1195) removed 2026-10-06 under #1522 (Arch GO, CXO
# concurred): its "What I'm seeing" panel was retired by #1236 and Places reach
# users through the Radar (PlaceEntitySource → PlaceService), which stays.
RouterInitializer.mount_router(app, "web.api.routes.todos", "router", "Todos SEC-RBAC API")
RouterInitializer.mount_router(app, "web.api.routes.projects", "router", "Projects API")
RouterInitializer.mount_router(
    app,
    "web.api.routes.repositories",
    "router",
    "Repositories API",  # Issue #866
)
RouterInitializer.mount_router(app, "web.api.routes.feedback", "router", "Feedback API")
RouterInitializer.mount_router(
    app, "web.api.routes.feedback", "admin_router", "Feedback admin read (#2096)"
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.admin_consequential",
    "router",
    "Consequential actions admin read (#1680)",
)
RouterInitializer.mount_router(
    app, "web.api.routes.knowledge_graph", "router", "Knowledge Graph API"
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.integrations",
    "router",
    "Integrations API",  # Issue #530
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.settings_integrations",
    "router",
    "Settings Integrations API",  # Issue #529
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.mcp_connections",
    "router",
    "Settings MCP Connections API",  # Issue #1918
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.grants",
    "router",
    "Settings Grants API",  # Issue 2135, ADR-086
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.spending_limit",
    "router",
    "Settings Spending Limit API",  # Issue 2547
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.admin_invites",
    "router",
    "Admin Invites API",  # Issue #2081
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.admin_people",
    "router",
    "Admin People API",  # Issue 2573
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.admin_ops",
    "router",
    "Admin operations reads and narrow account flags",  # Issue #2327
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.admin_test_preferences",
    "router",
    "Admin test-account preference reset",  # Issue #2325
)

# Phase 3: Mount extracted route modules (Issue #385 - INFR-MAINT-REFACTOR)
# Previously: Inline routes scattered throughout web/app.py
# Now: Organized into logical router modules for maintainability
RouterInitializer.mount_router(app, "web.api.routes.personality", "router", "Personality Routes")
RouterInitializer.mount_router(app, "web.api.routes.intent", "router", "Intent Routes")
RouterInitializer.mount_router(app, "web.api.routes.admin", "router", "Admin Routes")
RouterInitializer.mount_router(app, "web.api.routes.ui", "router", "UI Routes")
RouterInitializer.mount_router(app, "web.api.routes.debug", "router", "Debug Routes")
RouterInitializer.mount_router(
    app,
    "web.api.routes.conversations",
    "router",
    "Conversations API",  # Issue #563
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.user_history",
    "router",
    "User History API",  # Issue #1021
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.radar",
    "router",
    "Radar API",  # Issue #1236 / #1090 (Layer-2 entities surface)
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.work_items",
    "router",
    "Work Items API",  # Issue #710
)
RouterInitializer.mount_router(
    app,
    "web.api.routes.preferences",
    "router",
    "Preferences API",  # Issue #248 rewired
)

# Issue #1148: Dev-only trust-stage GUI — lets UAT reach trust-gated surfaces.
# Every route 404s in production (PIPER_ENVIRONMENT gate); see web/routers/dev_trust.py.
RouterInitializer.mount_router(
    app,
    "web.routers.dev_trust",
    "router",
    "Dev Trust-Stage UI (Issue #1148, dev-only)",
)

# Issue #1143: Dev-only composting trigger — force a cycle for #1033/#1035 UAT.
# Every route 404s in production (PIPER_ENVIRONMENT gate); see web/routers/dev_composting.py.
RouterInitializer.mount_router(
    app,
    "web.routers.dev_composting",
    "router",
    "Dev Composting Trigger (Issue #1143, dev-only)",
)

# Issue #1018 + #1075: User Transparency API endpoints (PM-087 surface)
RouterInitializer.mount_router(
    app,
    "services.api.transparency",
    "transparency_router",
    "Transparency API (Issue #1018 audit-log surface)",
)

# Issue 2588 (Arch's ruling, 2026-12-09): these four were mounted from the lifespan
# (APIRouterMountingPhase), so the route table changed when the app started, which is
# how the re-mount defect of issue 2585 hid. Every router is now mounted here, at
# import; only plugin routers, which exist after plugin start-up, mount later.
RouterInitializer.mount_router(app, "web.api.routes.standup", "router", "Standup API")
RouterInitializer.mount_router(app, "web.api.routes.learning", "router", "Learning API")
RouterInitializer.mount_router(app, "web.api.routes.health", "router", "Health API")
RouterInitializer.mount_router(app, "web.api.routes.api_keys", "router", "API Keys API")

# #1462 unit 4: the MCP OAuth 2.1 authorization server lives HERE, in alpha,
# because alpha is the host that holds the user's login session — the MCP server
# (mcp.pipermorgan.ai) stays a pure resource server. Not RouterInitializer: these
# are protocol-FIXED Starlette paths (/mcp/oauth/authorize|token|register|revoke
# plus the RFC 8414 well-known), not an APIRouter under /api/v1 — a documented
# exception in docs/internal/architecture/current/web-routes-conventions.md.
# They are appended INSIDE the middleware stack on purpose: AuthMiddleware is what
# requires a real session on /authorize (see web/routers/mcp_oauth.py's docstring).
try:
    from web.routers.mcp_oauth import mount_mcp_oauth_routes

    _mcp_oauth_paths = mount_mcp_oauth_routes(app)
    logger.info(f"✅ MCP OAuth AS mounted (#1462 unit 4): {_mcp_oauth_paths}")
except Exception as e:
    logger.error(f"⚠️ Failed to mount MCP OAuth AS (#1462 unit 4): {e}")

# #2342 (Arch 2026-11-12 06:51): GitHub App mode is on only when BOTH the App's client ID
# and its secret are configured. One alone is never a half-on mode: say which is missing.
try:
    from services.mcp.consumer.github_app_grant import (
        app_mode,
        app_mode_config_warning,
        connect_mode_log_line,
    )

    _github_app_warning = app_mode_config_warning()
    if _github_app_warning:
        logger.warning(f"⚠️ {_github_app_warning}")
    else:
        logger.info(connect_mode_log_line())  # issue 2261: no classic connect any more
        if app_mode():
            from services.mcp.consumer.github_app_grant import ENV_APP_SLUG, app_install_url

            if app_install_url() is None:
                logger.warning(
                    f"⚠️ {ENV_APP_SLUG} is not set: the Settings card's install step will "
                    "show CXO's line with no install link (#2342)"
                )
except Exception as e:
    logger.error(f"⚠️ GitHub App mode check failed (#2342): {e}")

# Web components (Jinja2 templates, config_parser, personality_enhancer) are now initialized
# in WebComponentsInitializationPhase during startup and stored in app.state (Phase 4)


# Mount static files (MUST be last - after all routes)
# FastAPI/Starlette routing: routes are checked first, mounts last
class _CachedStaticFiles(StaticFiles):
    """StaticFiles with an explicit cache policy (#1859).

    Starlette already sends ETag + Last-Modified but no Cache-Control, so browsers
    refetched all ~32 assets in full on every chat switch (a full-page navigation)
    — the blank window PM sees. A versioned URL (`?v=<sha>`) is safe to cache for
    a year; an unversioned one revalidates (304s carry no body). Assets are
    never served stale across a deploy either way.
    """

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if response.status_code in (200, 304):
            versioned = b"v=" in (scope.get("query_string") or b"")
            response.headers["Cache-Control"] = (
                "public, max-age=31536000, immutable"
                if versioned
                else "public, max-age=0, must-revalidate"
            )
        return response


app.mount(
    "/assets",
    _CachedStaticFiles(directory=os.path.join(os.path.dirname(__file__), "assets")),
    name="assets",
)

app.mount(
    "/static",
    _CachedStaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")),
    name="static",
)


if __name__ == "__main__":
    import uvicorn

    # Get port configuration locally for __main__ (Phase 4)
    local_port_config = get_port_configuration()

    print(f"🚀 Starting Piper Morgan Web Interface on {local_port_config.get_web_url()}")
    print(f"📊 Standup API: {local_port_config.get_web_url()}/api/standup")
    print(f"🌅 Standup UI: {local_port_config.get_web_url()}/standup")
    print(f"📖 API Docs: {local_port_config.get_web_url()}/docs")
    print(f"🔗 Backend API: {local_port_config.get_backend_url()}")
    print(
        f"\n🔧 Server Command: PYTHONPATH=. python -m uvicorn web.app:app --host {local_port_config.web_host} --port {local_port_config.web_port}"
    )
    uvicorn.run(app, host=local_port_config.web_host, port=local_port_config.web_port)
