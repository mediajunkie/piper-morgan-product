"""
Authentication Middleware - FastAPI Integration

FastAPI middleware for JWT-based authentication with OAuth 2.0 integration.
Provides secure authentication for API endpoints with flexible authorization.

Features:
- JWT token validation middleware
- OAuth 2.0 bearer token support
- Scope-based authorization
- MCP protocol compatibility
- Audit logging integration
"""

from typing import Any, Callable, Dict, Iterable, List, Optional
from uuid import uuid4

import structlog
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from services.api.client_address import client_address
from services.api.errors import (
    ADMIN_PERMISSIONS_COULD_NOT_BE_CHECKED_MESSAGE,
    PERMISSIONS_COULD_NOT_BE_CHECKED_MESSAGE,
    SESSION_COULD_NOT_BE_CHECKED_MESSAGE,
    UserFacingHTTPException,
)
from services.api.refusal_pages import refusal_page, wants_a_page
from services.domain.models import RequestContext

from .jwt_service import JWTClaims, JWTService

logger = structlog.get_logger(__name__)

# Issue 2432 (CXO, comment 7144095698): the two gates' 403 lines, marked so they keep their
# words. "Nothing was changed." is true: ``require_admin`` is a dependency, so it refuses
# before the route body runs (pinned in tests/unit/web/test_vetted_4xx_lines_2432.py).
ADMIN_ACCOUNT_NEEDED_FOR_CONFIG_LINE = (
    "This changes app-wide configuration, so it needs an admin account. Nothing was changed."
)
OPERATIONS_READERS_ONLY_LINE = "This page is for operations readers."


def sanitize_next_path(next_url: Optional[str], default: str = "/") -> str:
    """
    Open-redirect guard for post-login `next` targets (#1480).

    Accepts ONLY a same-origin relative path (optionally with a query
    string). Everything else — absolute URLs (https://evil.example),
    protocol-relative (//evil.example), backslash smuggling (/\\evil —
    browsers normalize \\ to /), scheme URLs (javascript:…), control
    characters, and auth-flow loop targets (/login, /logout) — falls back
    to `default`.

    Shared contract: web/static/js/auth.js applies the same predicates
    client-side before its post-login redirect; keep the two in sync.
    """
    from urllib.parse import urlsplit

    if not next_url or not isinstance(next_url, str):
        return default
    # Backslash smuggling: browsers treat \ as / when resolving, so
    # "/\evil.example" navigates like "//evil.example".
    if "\\" in next_url:
        return default
    # Header-injection / log-forgery hygiene: no control characters.
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in next_url):
        return default
    # Relative path only: refuses absolute URLs (no leading /) and
    # protocol-relative URLs (//host).
    if not next_url.startswith("/") or next_url.startswith("//"):
        return default
    try:
        split = urlsplit(next_url)
    except ValueError:
        return default
    # Belt-and-braces: urlsplit must agree there is no scheme/host.
    if split.scheme or split.netloc:
        return default
    # Auth-flow loop guard: next pointing back at login would loop; /logout
    # has no GET route (SessionTimeout's legacy default) and dead-ends.
    if split.path in ("/login", "/logout"):
        return default
    return next_url


# ─── Default exempt-path categories for AuthMiddleware ──────────────────────
# Refactored from a flat 34-entry list to named categories per #1014 (Apr 29).
# Each category corresponds to one architectural reason for skipping auth.
# When adding a new exempt path, slot it into the right category — or create
# a new category if none fit. Concatenated into `DEFAULT_EXCLUDE_PATHS` below.

# OpenAPI / API documentation surfaces. No user data; safe public access.
EXEMPT_OPENAPI_PATHS: List[str] = [
    "/docs",
    "/redoc",
    "/openapi.json",
]

# Health-check endpoints. Used by load balancers + uptime monitoring; must be
# auth-free or we lose observability of the auth layer itself.
EXEMPT_HEALTH_PATHS: List[str] = [
    "/health",
    "/api/v1/health",  # Issue #906: versioned health path
]

# Auth endpoints themselves — login/logout/register can't require auth or you
# can't bootstrap a session. Setup-wizard endpoints similarly need to run
# pre-account-creation. /login and /setup are the template UI routes (not
# the API endpoints, which live under /api/v1/auth and /api/v1/setup
# respectively per #1013 Apr 28).
EXEMPT_AUTH_AND_SETUP_PATHS: List[str] = [
    # "/login" moved to OPTIONAL_AUTH_UI_PATHS 2026-08-18 (#1640): full exemption
    # skipped cookie parsing, so login_page's already-authenticated next-bounce
    # (one of the four #1480 fix surfaces) could never fire — the same failure
    # shape "/" had under #1399's first cut. /login still never REQUIRES auth.
    "/reset-password",  # #441/#1261: reset UI page (pre-login by definition)
    "/setup",  # Issue #390: setup-wizard UI template
    "/api/v1/auth/login",
    "/api/v1/auth/logout",
    # "/api/v1/auth/register" pruned 2026-08-08 (#1504 audit): no /register route
    # is mounted anywhere — a dead exempt entry is a hole waiting for a route.
    "/api/v1/auth/refresh",  # Issue #857: refresh endpoint hit with expired access token
    "/api/v1/auth/reset-password",  # #441/#1261: forgot-password (see AUTH_EXEMPT_JUSTIFIED)
    "/api/v1/setup",  # All /api/v1/setup/* sub-routes (path_is_exempt's "/" boundary)
]

# Routes where auth is optional + handled inline. The route itself accepts
# both authenticated and unauthenticated requests; user_id is populated when
# present. Issue #490 established this pattern.
EXEMPT_OPTIONAL_AUTH_PATHS: List[str] = [
    "/api/v1/intent",
    "/api/v1/workflows",  # workflow status checks paired with intent
    # "/api/v1/standup" removed 2026-12-08 (HOST's and Arch's condition): every standup
    # route that reads an account requires a session in the route itself, so the prefix
    # bought nothing, and its only effect was to let a later route on it arrive
    # unauthenticated. Its three descriptive routes (modes, formats, health) had no
    # signed-out caller and now need a session like everything else.
]

# OAuth callback URLs. Third-party OAuth providers POST here; the request
# carries an OAuth code, not a session token. Auth is established via the
# code exchange, not the middleware.
EXEMPT_OAUTH_CALLBACK_PATHS: List[str] = [
    # "/slack/oauth/callback" and "/github/oauth/callback" pruned 2026-09-23 (#1499
    # route audit), same reasoning as the "/api/v1/auth/register" prune above: a dead
    # exempt entry is a hole waiting for a route. The first is defined ONLY on
    # SlackWebhookRouter, which no app mounts (#1496 — the handlers run over Socket
    # Mode; the HTTP surface is dead), so exempting it pre-authorizes a path that does
    # not exist yet — and if #1496 ever mounts that router, it would arrive already
    # unauthenticated. The second was defined by no router at all, mounted or not.
    # Re-add either DELIBERATELY, in the change that mounts the route it belongs to.
    # Issue #528: Settings → Integrations OAuth flow. #2283 (Arch 2026-11-04 21:11): a
    # callback is exempt from the MIDDLEWARE only so that its route answers a signed-out
    # browser with an HTML sign-in page instead of a 401 JSON body; the route itself
    # refuses unless the browser's session user equals the state's user, before any code
    # exchange (services/auth/oauth_callback_guard.py; pinned in
    # tests/unit/services/auth/test_oauth_callback_session_match_2283.py). The connect-start
    # routes left this list: they need the session to bind the state, and their own
    # get_current_user dependency already requires it.
    "/api/v1/settings/integrations/slack/callback",
    "/api/v1/settings/integrations/calendar/callback",
    "/api/v1/settings/integrations/github/callback",
]

# Static assets. CSS/JS/images don't have user-bound responses.
EXEMPT_STATIC_ASSET_PATHS: List[str] = [
    "/static/",
    "/assets/",
]

# Localhost-only scaffolds. Not exposed externally; auth would be ceremony.
EXEMPT_LOCALHOST_SCAFFOLD_PATHS: List[str] = [
    "/api/v1/admin/trust",  # Issue #1148: dev trust-stage UI (router 404s in production)
]

# Read-only integration-status checks the setup wizard fires PRE-account-creation (#1320).
# The onboarding flow runs before login, so these GET "are app credentials configured?"
# checks 401'd and popped the browser's basic-auth dialog. They return ONLY booleans
# (configured / has_client_id / has_client_secret — never the secret values; see
# SlackAppCredentialsStatusResponse), so exempting them is safe. GET-only → no
# AUTH_EXEMPT_JUSTIFIED entry required (#1308: read-only exempt routes need none). The
# WRITE siblings (POST .../app-credentials) are intentionally NOT here — they still require auth.
EXEMPT_SETUP_READONLY_STATUS_PATHS: List[str] = [
    "/api/v1/settings/integrations/slack/app-credentials/status",
    "/api/v1/settings/integrations/calendar/app-credentials/status",
]

# #1462 unit 4 — the MCP OAuth 2.1 authorization server's MACHINE-TO-MACHINE
# endpoints (web/routers/mcp_oauth.py). An MCP client (ChatGPT) calls these
# directly, server-to-server, with no browser and no Piper session: discovery
# metadata is public by RFC 8414, and /register + /token + /revoke authenticate
# the *client* (registration is open by RFC 7591; token/revoke via the OAuth
# client credential + PKCE) rather than a user.
#
# ⚠️ `/mcp/oauth/authorize` is DELIBERATELY ABSENT and must stay absent. It is the
# one endpoint that must resolve a real logged-in Piper user, and it gets that for
# free from this middleware: a non-/api/ HTML request with no session becomes
# `302 /login?next=…`, which is exactly the flow the OAuth redirect needs. Adding
# it here would let a code be issued with no authenticated identity — the precise
# failure Arch's unit-4 review condition names. `path_is_exempt` matches an entry
# and everything under it, so these are listed as exact full paths and never as a
# `/mcp/oauth/` prefix (which would swallow /authorize).
EXEMPT_MCP_OAUTH_AS_PATHS: List[str] = [
    "/.well-known/oauth-authorization-server",  # covers the RFC 8414 …/mcp/oauth suffix
    "/mcp/oauth/.well-known/oauth-authorization-server",
    "/mcp/oauth/register",
    "/mcp/oauth/token",
    "/mcp/oauth/revoke",
]

# UI paths that are OPTIONAL-auth via an explicit dispatch branch, NOT via the
# exclude list. The middleware never BLOCKS these (missing/invalid cookie falls
# through as anonymous — no 401, no redirect), but it DOES parse a valid auth
# cookie and populate request.state.user_id so the route can branch on it.
#   "/"      — #1399: home shows the app when logged in; the smart redirect
#              handles fresh visitors. Full exemption broke this once ("pulse
#              and stay", 2026-07-12).
#   "/login" — #1640: login_page's already-authenticated next-bounce (#1480)
#              was structurally unreachable while /login sat in exclude_paths:
#              dispatch early-returned without parsing the cookie, so
#              request.state.user_id was never set and an authenticated
#              GET /login?next=… showed the form instead of bouncing (found
#              live by the #1597 run).
# Exact-match on purpose (contrast path_is_exempt, which also takes sub-paths).
OPTIONAL_AUTH_UI_PATHS = ("/", "/login")

# The flat list AuthMiddleware compares against, assembled from category
# constants above. This keeps the constructor signature unchanged.
DEFAULT_EXCLUDE_PATHS: List[str] = [
    *EXEMPT_OPENAPI_PATHS,
    *EXEMPT_HEALTH_PATHS,
    *EXEMPT_AUTH_AND_SETUP_PATHS,
    *EXEMPT_OPTIONAL_AUTH_PATHS,
    *EXEMPT_OAUTH_CALLBACK_PATHS,
    *EXEMPT_STATIC_ASSET_PATHS,
    *EXEMPT_LOCALHOST_SCAFFOLD_PATHS,
    *EXEMPT_SETUP_READONLY_STATUS_PATHS,
    *EXEMPT_MCP_OAUTH_AS_PATHS,
]


# ─── #1308: auth-exempt WRITABLE routes must be JUSTIFIED (the exempt list is a
#     security boundary) ────────────────────────────────────────────────────────
# Once the perimeter (Caddy) gate is removed (#1162), this exempt list IS the entire
# attack surface. Every exempt route with a WRITE method (POST/PUT/PATCH/DELETE) must
# appear here with a reason, or the `TestAuthExemptListIsASecurityBoundary` lint
# (tests/test_exempt_list_boundary_1308.py) fails the build — making the #1307 class
# (exempt + writable + prod-reachable) impossible by omission. A key is an exact path
# OR a trailing-"/" prefix. Read-only exempt routes need no entry. Env-gated dev routes
# are listed here with reason "env-gated" (they 404 in prod via require_dev_environment).
AUTH_EXEMPT_JUSTIFIED: Dict[str, str] = {
    # Auth bootstrap — can't require auth to authenticate.
    "/api/v1/auth/login": "auth bootstrap (login)",
    "/api/v1/auth/logout": "auth bootstrap (logout)",
    "/api/v1/auth/refresh": "auth bootstrap (token refresh, #857)",
    # Setup wizard — runs pre-account-creation.
    "/api/v1/setup/": "setup wizard, pre-account-creation",
    # #1344 (Gap-A closure): create-user's justification is NOT "runs pre-account-creation"
    # alone (that was the pre-#1344 gap — true, but not a real gate once the Caddy perimeter
    # that used to restrict wizard access was removed Jun 29). It now requires a valid,
    # unused, atomically-consumed invite token enforced IN THE HANDLER — a real app-layer
    # gate independent of any perimeter. Specific entry (not just the blanket prefix above)
    # so this route's true protection is legible on its own, not implied by the group.
    "/api/v1/setup/create-user": "requires a valid invite token (#1344), atomically consumed "
    "in create_user — see services/auth/invite_token_service.py",
    # Optional-auth — handles auth inline; the LLM call is gated by BYO-key (#490 / #1185).
    "/api/v1/intent": "optional-auth (inline user resolution); LLM gated by BYO-key",
    # Env-gated dev tooling — 404s in production via dev_trust's require_dev_environment.
    "/api/v1/admin/trust/set-stage": "env-gated dev-only (dev_trust); 404s in prod",
    # #441/#1261: forgot-password — the caller can't authenticate by definition. The real
    # gate is IN THE HANDLER (same shape as create-user's #1344 justification): a valid,
    # unused, unexpired, account-BOUND reset code, atomically consumed in the same
    # transaction as the password write. The request never names an account — the code
    # does — so the endpoint can't be aimed at an arbitrary user.
    "/api/v1/auth/reset-password": "requires a valid PM-issued reset code (single-use, "
    "expiring, account-bound), atomically consumed — see services/auth/password_reset_service.py",
    # #1462 unit 4 — MCP OAuth AS, machine-to-machine POSTs. None of the three can
    # reach user data: /register creates an APPLICATION record with no user_id at
    # all (RFC 7591 open registration, capped redirect_uris, https-or-loopback
    # only); /token and /revoke authenticate the OAuth client and then require a
    # credential that could ONLY have been issued by an authenticated user's
    # consent (a PKCE-bound single-use code, or a refresh token minted from one) —
    # the real gate is IN THE HANDLER, the same justification shape as
    # create-user's #1344 invite token and reset-password's reset code.
    # /mcp/oauth/authorize is NOT exempt and must never be: see
    # EXEMPT_MCP_OAUTH_AS_PATHS.
    "/mcp/oauth/register": "RFC 7591 dynamic client registration — creates an application "
    "record with no user_id and no access to user data; limits enforced in "
    "services/mcp/server/oauth_provider.py:register_client",
    "/mcp/oauth/token": "OAuth token endpoint — requires a PKCE-verified, single-use, "
    "user-consented authorization code (or a refresh token minted from one), enforced in "
    "services/mcp/server/oauth_provider.py:exchange_authorization_code",
    "/mcp/oauth/revoke": "RFC 7009 revocation — client-authenticated, and only ever "
    "REVOKES a credential the caller already holds",
}


def path_is_exempt(path: str, entries: Iterable[str]) -> bool:
    """True when `path` is one of `entries` or sits under one.

    An entry matches itself and any path below it at a "/" boundary: "/setup"
    matches "/setup" and "/setup/step", never "/setupx". The middleware and the
    exempt-list boundary test (tests/test_exempt_list_boundary_1308.py) both call
    this, so the list that is checked is the list that is enforced (2610).
    """
    return any(path == entry or path.startswith(entry.rstrip("/") + "/") for entry in entries)


class AuthMiddleware(BaseHTTPMiddleware):
    """
    JWT Authentication middleware for FastAPI.

    Validates JWT tokens and sets user context for authenticated requests.
    Integrates with existing OAuth flows and provides audit logging.
    """

    def __init__(
        self,
        app,
        jwt_service: JWTService,
        exclude_paths: Optional[List[str]] = None,
    ):
        """
        Initialize authentication middleware.

        Args:
            app: FastAPI application instance
            jwt_service: JWT service for token validation
            exclude_paths: Paths to exclude from authentication

        #936 (May 9 2026): user_service param removed. The previous UserService
        was wired in but never populated in production — `get_session()` always
        returned None. Real auth flow uses `users` PostgreSQL table + AuthService
        + JWT claims; user identity is set on `request.state.user_id` from JWT
        claims directly (line 172). The dead `request.state.session` write below
        also removed.
        """
        super().__init__(app)
        self.jwt_service = jwt_service
        # Default exempt list assembled from category constants above.
        # See module-level EXEMPT_* lists for the categorical breakdown.
        self.exclude_paths = exclude_paths or list(DEFAULT_EXCLUDE_PATHS)

        logger.info("AuthMiddleware initialized", exclude_paths=len(self.exclude_paths))

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request through authentication middleware.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/handler in chain

        Returns:
            HTTP response
        """
        # OPTIONAL-auth UI paths ("/" per #1399, "/login" per #1640 — see
        # OPTIONAL_AUTH_UI_PATHS for the histories): populate user_id when a
        # valid cookie is present ("/" shows the authenticated app; /login
        # bounces to the sanitized `next` target per #1480); fall through with
        # no user_id (never 401, never redirect) for fresh visitors and for
        # invalid/expired cookies. Full exemption skipped token extraction
        # entirely, which made both routes' authenticated branches dead code —
        # "/" in the 2026-07-12 "pulse and stay" incident, /login in the
        # 2026-08-16 #1597 live finding. Checked BEFORE the exclude list on
        # purpose: re-adding one of these to exclude_paths must not silently
        # re-kill its cookie parse (#1640's exact regression shape).
        if request.url.path in OPTIONAL_AUTH_UI_PATHS:
            token = self._extract_token(request)
            if token:
                try:
                    claims = await self.jwt_service.validate_token(token)
                    if claims:
                        request.state.user_claims = claims
                        request.state.user_id = claims.user_id
                        request.state.scopes = claims.scopes
                        request.state.is_admin = await _admin_state_for(claims.user_id)
                except Exception:
                    # invalid/expired cookie on an optional-auth path →
                    # treat as anonymous (show the form / smart redirect)
                    pass
            return await call_next(request)

        # Skip authentication for excluded paths
        if self._should_exclude_path(request.url.path):
            return await call_next(request)

        # Extract and validate JWT token
        try:
            token = self._extract_token(request)
            if token:
                # Import exceptions for specific handling
                from services.auth.jwt_service import (
                    BlacklistUnavailable,
                    TokenExpired,
                    TokenInvalid,
                    TokenRevoked,
                )

                try:
                    claims = await self.jwt_service.validate_token(token)
                    if claims:
                        # Set user context in request state
                        request.state.user_claims = claims
                        request.state.user_id = claims.user_id
                        request.state.scopes = claims.scopes
                        request.state.is_admin = await _admin_state_for(claims.user_id)

                        # #936 (May 9 2026): removed dead UserService.get_session()
                        # call here. UserService was wired in but never populated;
                        # request.state.session never fired in production.

                        logger.debug(
                            "Request authenticated",
                            user_id=claims.user_id,
                            scopes=claims.scopes,
                            path=request.url.path,
                        )
                    else:
                        logger.warning(
                            "Invalid token provided",
                            path=request.url.path,
                            client_ip=self._get_client_ip(request),
                        )
                        return self._unauthorized_response("Invalid or expired token", request)

                except TokenRevoked:
                    logger.warning(
                        "Revoked token rejected",
                        path=request.url.path,
                        client_ip=self._get_client_ip(request),
                    )
                    return self._unauthorized_response("Token has been revoked", request)
                except BlacklistUnavailable as e:
                    # #1792: the revocation store is down, so we do NOT know
                    # whether this token was revoked. Refuse (fail closed),
                    # but say what is actually true. Logged at a distinct
                    # event name so incident response can tell a store
                    # outage apart from a real mass-revocation event.
                    logger.error(
                        "token_revocation_check_unavailable",
                        path=request.url.path,
                        client_ip=self._get_client_ip(request),
                        error=str(e),
                    )
                    # Issue 2429: CXO's line, one constant. This 503 is the
                    # middleware's own response, so it never passes the app's
                    # handler and is not masked.
                    return self._service_unavailable_response(
                        SESSION_COULD_NOT_BE_CHECKED_MESSAGE, request
                    )
                except TokenExpired:
                    logger.warning(
                        "Expired token rejected",
                        path=request.url.path,
                        client_ip=self._get_client_ip(request),
                    )
                    return self._unauthorized_response("Token has expired", request)
                except TokenInvalid as e:
                    logger.warning(
                        "Invalid token rejected",
                        path=request.url.path,
                        client_ip=self._get_client_ip(request),
                        error=str(e),
                    )
                    return self._unauthorized_response("Invalid token", request)
            else:
                logger.warning("No authentication token provided", path=request.url.path)
                return self._unauthorized_response("Authentication required", request)

        except Exception as e:
            logger.error("Authentication middleware error", error=str(e), path=request.url.path)
            return self._unauthorized_response("Authentication error", request)

        # Process request with authentication context
        response = await call_next(request)

        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"

        return response

    def _should_exclude_path(self, path: str) -> bool:
        """Check if path should be excluded from authentication"""
        return path_is_exempt(path, self.exclude_paths)

    def _extract_token(self, request: Request) -> Optional[str]:
        """
        Extract JWT token from request.

        Supports Authorization header and auth_token cookie.
        Issue #390: Added cookie support for web UI authentication.

        R5/#1845-security (2026-10-04): the `?token=` query-parameter path
        was removed. Tokens in URLs end up in access logs, shell/browser
        history and the Referer header on any outbound link or asset —
        exposure that a header or cookie doesn't have. Confirmed before
        removal: no production route (no EventSource/SSE, no WebSocket
        endpoint, no frontend `fetch`/`<script src>`) and no test relies on
        it — grep for `?token=`, `EventSource`, `new WebSocket` across
        templates/, static/, web/ and tests/ turned up nothing. If a future
        flow genuinely cannot set a header (e.g. a browser `EventSource`,
        which cannot set custom headers), scope query-param acceptance to
        that one route with a short-lived, single-use token — do not
        reopen this for every route.
        """
        # Try Authorization header first (standard OAuth 2.0)
        auth_header = request.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header[7:]  # Remove "Bearer " prefix

        # Try auth_token cookie (for web UI, Issue #390)
        auth_cookie = request.cookies.get("auth_token")
        if auth_cookie:
            return auth_cookie

        return None

    def _get_client_ip(self, request: Request) -> str:
        """The caller's address for the sign-in log lines.

        Issue 2644's rule, one function (``services.api.client_address``): the platform's
        header on the platform, the socket's peer address otherwise, never a
        forwarded-for value. A caller could otherwise write any address into these lines.
        """
        return client_address(request)[0]

    def _service_unavailable_response(
        self, message: str, request: Optional[Request] = None
    ) -> Response:
        """Create a 503 for a check we could not COMPLETE (#1792).

        Deliberately does NOT redirect browsers to /login the way
        `_unauthorized_response` does. Bouncing a user to the login form
        during a revocation-store outage tells them their session ended —
        the same false story in a different costume — and since login does
        not consult the blacklist they would land straight back here.

        Shape follows the in-repo precedent `require_admin` set for the
        analogous case (#1485/#1598): a 503 that says the check could not be
        made. ``message`` reaches the client as written, so every caller passes
        a literal or an UPPER_CASE constant (issue 2429's guard reads each call).

        Issue 2431 (Arch's ruling): a page load gets a plain page with the same line and
        a reload link, status 503 and ``Retry-After`` kept, and still no redirect to
        ``/login``. Every other request keeps this JSON.
        """
        from fastapi.responses import JSONResponse

        if request is not None and wants_a_page(request):
            return refusal_page(message, status.HTTP_503_SERVICE_UNAVAILABLE, 5)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error": "verification_unavailable",
                "message": message,
                "type": "service_unavailable",
            },
            headers={"Retry-After": "5"},
        )

    def _unauthorized_response(self, message: str, request: Optional[Request] = None) -> Response:
        """
        Create unauthorized response.

        For browser requests to UI routes (non-API), redirect to /login.
        For API requests, return JSON 401.
        """
        from fastapi.responses import JSONResponse, RedirectResponse

        # A page load (not under /api/, accepts HTML) is redirected to /login. Issue
        # 2431: the rule lives once, in services.api.refusal_pages.wants_a_page.
        if request:
            if wants_a_page(request):
                # Redirect to login with return URL. #1480: percent-encode the
                # WHOLE original path+query into a single `next` param —
                # unencoded, a multi-param query (the #1466 Slack deep-link
                # carries slack_user_id AND slack_team_id) split at its '&'
                # and everything after it leaked out of `next` as stray
                # /login params. Fragments (#link-slack) never reach the
                # server; the settings page auto-scrolls off the query params.
                from urllib.parse import quote

                return_url = str(request.url.path)
                if request.url.query:
                    return_url += f"?{request.url.query}"
                return RedirectResponse(
                    url=f"/login?next={quote(return_url, safe='')}", status_code=302
                )

        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={
                "error": "authentication_required",
                "message": message,
                "type": "authentication_error",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )


# FastAPI dependency for route-level authentication
security = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> JWTClaims:
    """
    FastAPI dependency to get current authenticated user.

    Usage:
        @app.get("/protected")
        async def protected_route(current_user: JWTClaims = Depends(get_current_user)):
            return {"user_id": current_user.user_id}

    Args:
        request: FastAPI request object (for cookie access)
        credentials: HTTP bearer credentials

    Returns:
        JWT claims for authenticated user

    Raises:
        APIError: If authentication fails (Issue #283 - for friendly error messages)

    Note:
        Issue #455: Now checks both Authorization header AND auth_token cookie
        to support web UI authentication with credentials: 'include'.
    """
    from services.api.errors import APIError
    from services.auth.container import AuthContainer
    from services.auth.jwt_service import (
        BlacklistUnavailable,
        TokenExpired,
        TokenInvalid,
        TokenRevoked,
    )

    # Extract token from Authorization header or cookie (Issue #455)
    token = None
    if credentials:
        token = credentials.credentials
    else:
        # Try auth_token cookie (for web UI)
        token = request.cookies.get("auth_token")

    if not token:
        # Issue #283: Use APIError so exception handler can convert to friendly message
        raise APIError(
            status_code=401,
            error_code="AUTHENTICATION_REQUIRED",
            details={"detail": "Authentication required"},
        )

    # Get JWT service singleton with blacklist support
    jwt_service = AuthContainer.get_jwt_service()

    try:
        claims = await jwt_service.validate_token(token)
        if not claims:
            raise APIError(
                status_code=401,
                error_code="INVALID_TOKEN",
                details={"detail": "Invalid or expired token"},
            )

        return claims

    except TokenRevoked:
        raise APIError(
            status_code=401,
            error_code="TOKEN_REVOKED",
            details={"detail": "Token has been revoked"},
        )
    except BlacklistUnavailable as e:
        # #1792: unknown ≠ revoked. Fail closed, but honestly.
        logger.error("token_revocation_check_unavailable", error=str(e))
        # Issue 2429: APIError's handler never shows `details` to a person, so this
        # raises the user-facing exception with CXO's line; still 503.
        raise UserFacingHTTPException(status_code=503, detail=SESSION_COULD_NOT_BE_CHECKED_MESSAGE)
    except TokenExpired:
        raise APIError(
            status_code=401,
            error_code="TOKEN_EXPIRED",
            details={"detail": "Token has expired"},
        )
    except TokenInvalid:
        raise APIError(
            status_code=401,
            error_code="INVALID_TOKEN",
            details={"detail": "Invalid token"},
        )


# Note: `require_request_context` removed 2026-05-16 per #1015 Phase 2 + Pattern-073
# instance disposition. The function was defined for a Phase 2 RequestContext-everywhere
# migration that has been descoped via ADR-051 amendment (RequestContext is now
# intent-path-specific; see services/domain/models.py RequestContext docstring + ADR-051
# amendment section). The dependency had zero production callers; keeping it around was
# itself the doc-drift shape Pattern-073 names ("documentation/code asserting a contract
# the system doesn't honor"). If the Pattern-072 second-coordination-surface trigger
# fires later, re-introducing the dependency is a ~10-line edit.


async def get_current_user_or_none(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[JWTClaims]:
    """#2283: the browser's signed-in user, or None when there is no valid session. For the
    OAuth callbacks, which must compare it with the state's user and answer a signed-out
    browser with an HTML page rather than a 401."""
    try:
        return await get_current_user(request, credentials)
    except Exception:  # silent-ok: no valid session is the None this returns
        return None


async def _admin_state_for(user_id) -> bool:
    """`request.state.is_admin` for an authenticated request (#1502).

    The files routes and the template user context read this flag; until
    2026-09-23 nothing ever set it, so every admin branch behind it was dead
    while the templates already rendered admin affordances the backend then
    refused. Fail CLOSED: a DB failure here yields False, never a grant —
    `require_admin` stays the fail-closed gate for admin-only routes.
    """
    try:
        return await _user_is_admin(user_id)
    except (
        Exception
    ) as e:  # silent-ok: fail-closed to non-admin, logged; the request itself proceeds
        logger.warning(
            "is_admin_lookup_failed_treating_as_non_admin", user_id=user_id, error=str(e)
        )
        return False


async def _user_is_admin(user_id) -> bool:
    """Live DB read of users.is_admin (#357 SEC-RBAC) for the given user id.

    Kept as a one-line boundary so tests can patch the DB read while
    require_admin's refuse/allow logic runs for real. Raises on DB failure —
    require_admin converts that into a fail-closed refusal.
    """
    from services.database.models import User
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope_fresh() as session:
        row = await session.get(User, user_id)
        return bool(row and row.is_admin)


async def require_admin(
    current_user: JWTClaims = Depends(get_current_user),
) -> JWTClaims:
    """FastAPI dependency: authenticated AND an admin (users.is_admin, #357).

    #1485: a GLOBAL (app-wide) credential write must require authority
    proportional to its blast radius — mere authentication is not enough.
    The privileged-user concept in this codebase is the `users.is_admin` DB
    column (SEC-RBAC #357; migration cd320b81e4c6 seeds the founder account).
    It is checked LIVE against the DB, not trusted from token claims —
    JWTClaims carries no admin flag today, and a live check means revoking
    admin takes effect immediately rather than at token expiry.

    Fail-closed: a lookup failure refuses (503), never allows. Refusals are
    logged with actor identity (issue AC: global-effect writes log who).

    Usage (replaces get_current_user on admin-only routes):
        @router.post("/some/global/write")
        async def route(current_user: JWTClaims = Depends(require_admin)):
            ...
    """
    try:
        is_admin = await _user_is_admin(current_user.user_id)
    except Exception as e:
        logger.warning(
            "admin_check_unavailable",
            user_id=str(current_user.user_id),
            error=str(e),
        )
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ADMIN_PERMISSIONS_COULD_NOT_BE_CHECKED_MESSAGE,
        )

    if not is_admin:
        logger.warning(
            "global_credential_write_refused_non_admin",
            user_id=str(current_user.user_id),
        )
        raise UserFacingHTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=ADMIN_ACCOUNT_NEEDED_FOR_CONFIG_LINE
        )

    return current_user


async def _user_can_read_ops(user_id) -> bool:
    """Live DB read: an admin, or an account holding the narrow ``ops_reader`` flag.
    A one-line boundary, as ``_user_is_admin`` is; raises on DB failure."""
    from services.database.models import User
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope_fresh() as session:
        row = await session.get(User, user_id)
        return bool(row and (row.is_admin or row.ops_reader))


async def require_ops_reader(
    current_user: JWTClaims = Depends(get_current_user),
) -> JWTClaims:
    """FastAPI dependency: an admin OR an account with ``users.ops_reader`` (#2327).

    Arch's ruling (2026-11-14): the read-only operations counters get their own
    narrow gate. Making an account an admin so it can read one counter would open
    every admin route to it; "any signed-in user" would show cross-account
    aggregates to testers who have no use for them. The flag opens ONLY the routes
    that declare this dependency (pinned: the counter read and nothing else) and
    grants no write. Checked live, never from token claims. Fail-closed: a lookup
    failure refuses (503), never allows.
    """
    try:
        allowed = await _user_can_read_ops(current_user.user_id)
    except Exception as e:
        logger.warning(
            "ops_reader_check_unavailable", user_id=str(current_user.user_id), error=str(e)
        )
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=PERMISSIONS_COULD_NOT_BE_CHECKED_MESSAGE,
        )
    if not allowed:
        logger.warning("ops_read_refused", user_id=str(current_user.user_id))
        raise UserFacingHTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=OPERATIONS_READERS_ONLY_LINE
        )
    return current_user


def require_scopes(required_scopes: List[str]):
    """
    FastAPI dependency to require specific scopes.

    Usage:
        @app.get("/admin")
        async def admin_route(
            current_user: JWTClaims = Depends(get_current_user),
            _: None = Depends(require_scopes(["admin", "write"]))
        ):
            return {"message": "Admin access granted"}

    Args:
        required_scopes: List of required scopes

    Returns:
        Dependency function
    """

    def scope_checker(current_user: JWTClaims = Depends(get_current_user)):
        user_scopes = set(current_user.scopes)
        required_scope_set = set(required_scopes)

        if not required_scope_set.issubset(user_scopes):
            missing_scopes = required_scope_set - user_scopes
            # Issue 2432 (CXO): unmarked, so a person reads the 403 status line; the
            # scope names reach only the log (the handler logs every detail).
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Missing scopes: {', '.join(missing_scopes)}",
            )

        return current_user

    return scope_checker


class MCPAuthAdapter:
    """
    MCP Protocol Authentication Adapter.

    Provides authentication compatibility for MCP (Model Context Protocol)
    integration with standardized token validation.
    """

    def __init__(self, jwt_service: JWTService):
        """Initialize MCP auth adapter"""
        self.jwt_service = jwt_service
        logger.info("MCP authentication adapter initialized")

    async def validate_mcp_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Validate token for MCP protocol compatibility.

        Args:
            token: JWT token to validate

        Returns:
            MCP-compatible authentication info or None
        """
        from services.auth.jwt_service import TokenExpired, TokenInvalid, TokenRevoked

        try:
            claims = await self.jwt_service.validate_token(token)
            if not claims or not claims.mcp_compatible:
                return None

            return {
                "user_id": claims.user_id,
                "scopes": claims.scopes,
                "session_id": claims.session_id,
                "workspace_id": claims.workspace_id,
                "valid": True,
            }
        except (TokenRevoked, TokenExpired, TokenInvalid):
            return None
        # #1792: BlacklistUnavailable is deliberately NOT caught here. `None`
        # from this adapter means "this token is not valid", which is the same
        # false claim in a quieter form. An MCP caller should see the store
        # outage propagate rather than be told its credential is bad.

    def create_mcp_context(self, claims: JWTClaims) -> Dict[str, Any]:
        """
        Create MCP execution context from JWT claims.

        Args:
            claims: Validated JWT claims

        Returns:
            MCP execution context
        """
        return {
            "user": {"id": claims.user_id, "email": claims.user_email, "scopes": claims.scopes},
            "session": {"id": claims.session_id, "workspace_id": claims.workspace_id},
            "auth": {
                "method": "jwt",
                "token_id": claims.jti,
                "issued_at": claims.iat,
                "expires_at": claims.exp,
            },
        }
