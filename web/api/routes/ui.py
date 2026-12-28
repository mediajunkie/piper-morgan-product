"""
User Interface Template Routes

Provides endpoints for rendering UI pages with Jinja2 templates.

Routes:
- GET / - Home page
- GET /login - Login page (Issue #393)
- GET /setup - Setup wizard page (Issue #390)
- GET /standup - Standup UI
- GET /personality-preferences - Personality preferences configuration
- GET /learning - Learning dashboard
- GET /settings - Settings index page
- GET /account - Account settings page
- GET /files - Files management page
- GET /settings/integrations - Integrations management page
- GET /settings/connected-apps - Connected apps (MCP OAuth clients) page (#1918)
- GET /settings/usage - admin Usage overview (issue 2572)
- GET /settings/what-piper-may-do - What Piper may do (grants) page (issue 2135)
- GET /settings/spending-limit - Spending limit page (issue 2547)
- GET /lists - Lists management page
- GET /todos - Todos management page
- GET /projects - Projects management page
- GET /settings/privacy - Privacy & data settings page
- GET /settings/advanced - Advanced settings page

Issue #123: Phase 3 Route Organization (Part of INFR-MAINT-REFACTOR)
Previously: Inline in web/app.py (lines 411-874)
Now: Extracted to separate router module
"""

from pathlib import Path

import structlog
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from services.auth.auth_middleware import JWTClaims, require_admin
from services.auth.owner_first_signup import SIGNUP_PAGE_LINE
from web.api.routes.setup import (
    owner_first_signup_is_open,
    self_host_copy_has_an_account,
    wizard_is_hosted,
)

logger = structlog.get_logger()

# Router configuration
router = APIRouter(tags=["ui", "templates"])


def _get_templates(request: Request):
    """
    Get Jinja2Templates from app state.

    Templates are initialized in WebComponentsInitializationPhase during startup
    and stored in app.state for dependency injection (Phase 4 - INFR-MAINT-REFACTOR).

    Args:
        request: FastAPI Request object with templates in app.state

    Returns:
        Jinja2Templates instance from app.state

    Raises:
        RuntimeError: If templates not initialized in app state
    """
    if not hasattr(request.app.state, "templates"):
        raise RuntimeError("Jinja2Templates not initialized in app state")

    templates = request.app.state.templates
    if templates is None:
        raise RuntimeError("Jinja2Templates initialization failed")

    return templates


def _extract_user_context(request: Request) -> dict:
    """
    Extract user context from request state for template injection.

    Retrieves authenticated user information from request.state (set by auth middleware)
    and returns it as a dict for passing to templates. The navigation component uses this
    to populate the user dropdown menu with the actual username instead of the default
    "user" placeholder.

    Args:
        request: FastAPI Request object with user_claims/user_id in state

    Returns:
        dict with 'user_id', 'username', and 'is_admin' keys for template context
    """
    user_id = getattr(request.state, "user_id", "user")

    # Try to get username from user_claims if available
    # JWTClaims has user_email but not username, so we try multiple sources
    username = user_id  # Default to user_id (UUID)
    user_claims = getattr(request.state, "user_claims", None)
    if user_claims:
        # First try username attribute (if it exists)
        if hasattr(user_claims, "username") and user_claims.username:
            username = user_claims.username
        # Then try user_email - extract username part before @ for display
        elif hasattr(user_claims, "user_email") and user_claims.user_email:
            email = user_claims.user_email
            # Use part before @ as username for display
            username = email.split("@")[0] if "@" in email else email
        # Also handle dict-style claims
        elif isinstance(user_claims, dict):
            if "username" in user_claims:
                username = user_claims["username"]
            elif "user_email" in user_claims:
                email = user_claims["user_email"]
                username = email.split("@")[0] if "@" in email else email

    # users.is_admin, resolved live by the auth middleware per request (#1502);
    # the JWT carries no admin claim, so claims are never consulted for this.
    is_admin = bool(getattr(request.state, "is_admin", False))

    # #2259 (CXO 2026-11-02): the account's email, read-only, from the session's
    # claims (issued at sign-in from the users row; JWTClaims.user_email). Empty
    # when the claims carry none; the template then says so in CXO's words.
    email = ""
    if user_claims:
        if isinstance(user_claims, dict):
            email = str(user_claims.get("user_email") or "")
        else:
            email = str(getattr(user_claims, "user_email", "") or "")
    return {"user_id": user_id, "username": username, "is_admin": is_admin, "email": email.strip()}


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """
    Render home page or redirect to setup/login as needed.

    If user is authenticated: show home page
    If no users exist: redirect to setup wizard
    If setup complete but not authenticated: redirect to login

    Issue #390: Smart setup/login routing
    Issue #549: Post-setup orientation modal context
    Issue #419: Trust-gated home state (MUX-NAV-HOME)
    """
    from uuid import UUID

    from sqlalchemy import text

    from services.database.session_factory import AsyncSessionFactory
    from services.shared_types import TrustStage

    user_id = getattr(request.state, "user_id", None)

    # If user is authenticated, show home page
    if user_id and user_id != "user":
        templates = _get_templates(request)
        user_context = _extract_user_context(request)

        # Issue #549: Get setup_complete and orientation_seen for orientation modal
        setup_complete = False
        orientation_seen = True  # Default to True so modal doesn't show if lookup fails
        # ADR-086 (Arch's reader ruling, 2026-12-06): the home page reads no trust
        # stage. Its hardness floor and greeting hold the level every account has
        # always been served, NEW; only the "Recently" insights vary, by the
        # person's ``unprompted_updates`` grant, read below.
        trust_stage = TrustStage.NEW
        try:
            async with AsyncSessionFactory.session_scope_no_autocommit() as session:
                result = await session.execute(
                    text("SELECT setup_complete, orientation_seen FROM users WHERE id = :user_id"),
                    {"user_id": str(user_id)},  # Convert UUID to string for SQL comparison
                )
                row = result.fetchone()
                if row:
                    setup_complete = row[0]
                    orientation_seen = row[1]
        except Exception as e:
            logger.warning(f"Error fetching user setup status: {e}, skipping orientation modal")

        # Issue #1194 / #1033: surface composted reflections ("Recently" module) on
        # the home start-screen for a person who granted ``unprompted_updates``
        # (``has_grant`` fails closed). Degrades to [] on any failure so the home
        # page never breaks on surfacing.
        surfaced_insights = []
        try:
            from datetime import datetime as _dt
            from datetime import timezone as _tz

            from services.home.home_state_service import HomeStateContext, HomeStateService
            from services.trust.grants import UNPROMPTED_UPDATES, has_grant

            _hour = _dt.now().hour
            _tod = "morning" if 5 <= _hour < 12 else ("evening" if _hour >= 17 else "midday")
            _home = await HomeStateService().generate_home_state(
                HomeStateContext(
                    user_id=UUID(str(user_id)),
                    trust_stage=trust_stage,
                    timestamp=_dt.now(_tz.utc),
                    time_of_day=_tod,
                    may_surface_insights=await has_grant(user_id, UNPROMPTED_UPDATES),
                )
            )
            surfaced_insights = _home.surfaced_insights
        except Exception as e:
            logger.warning(f"home-state reflection surfacing failed: {e}")

        # #1498: the greeting header used to be computed purely client-side
        # from the browser's ambient clock/zone, with no notion of WHICH
        # conversation was on screen — so a historical thread (old turns)
        # rendered under a header claiming NOW. home.html now needs the
        # user's configured zone (not the browser's) to render a conversation's
        # own face honestly when a non-blank conversation is loaded — the
        # same getter #1576 established as THE zone resolver, so this can
        # never disagree with any other face rendered for the same user.
        # Total/safe by construction (degrades to DEFAULT_USER_TIMEZONE) —
        # no try/except needed here.
        from services.utils.datetime_utils import user_timezone_name

        user_timezone = await user_timezone_name(user_id)

        return templates.TemplateResponse(
            "home.html",
            {
                "request": request,
                "user": user_context,
                "setup_complete": setup_complete,
                "orientation_seen": orientation_seen,
                # Issue #419: Trust stage for trust-gated home state rendering
                # Note: Per ADR-053, trust is "invisible to users but effects noticeable"
                # We don't show "Stage 2" to users, just vary the experience
                "trust_stage": trust_stage.value,  # Pass as int for template logic
                "trust_stage_name": trust_stage.name,  # Pass name for debugging/logging
                # F2 #1266: home renders the INLINE chat → suppress the shell floating widget
                "hide_floating_widget": True,
                # #1280 v2: home gets the persistent 320px Radar column (app_shell aside)
                "show_radar": True,
                # Issue #1194 / #1033: composted reflections for the "Recently" module
                "surfaced_insights": surfaced_insights,
                # #1498: user's configured zone for the greeting/conversation-face header
                "user_timezone": user_timezone,
            },
        )

    # Check if any users exist in database
    try:
        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            result = await session.execute(text("SELECT COUNT(*) FROM users"))
            user_count = result.scalar_one()

        # If no users exist, show setup wizard
        if user_count == 0:
            return RedirectResponse(url="/setup", status_code=302)
    except Exception as e:
        # Issue #722: If database query fails (e.g., during startup race condition),
        # redirect to setup rather than login. First-time users shouldn't see login.
        # Setup wizard handles its own error states more gracefully.
        logger.warning(f"Error checking user count: {e}, redirecting to setup wizard")
        return RedirectResponse(url="/setup", status_code=302)

    # Users exist and user not authenticated - redirect to login
    return RedirectResponse(url="/login", status_code=302)


@router.post("/api/v1/orientation/dismiss")
async def dismiss_orientation(request: Request):
    """
    Mark orientation modal as seen for current user.

    Issue #549: Post-setup orientation persistence
    """
    from fastapi.responses import JSONResponse
    from sqlalchemy import text

    from services.database.session_factory import AsyncSessionFactory

    user_id = getattr(request.state, "user_id", None)
    if not user_id or user_id == "user":
        return JSONResponse({"status": "error", "message": "Not authenticated"}, status_code=401)

    try:
        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            await session.execute(
                text("UPDATE users SET orientation_seen = true WHERE id = :user_id"),
                {"user_id": user_id},
            )
            await session.commit()
        return JSONResponse({"status": "ok"})
    except Exception as e:
        logger.error(f"Error dismissing orientation: {e}")
        return JSONResponse({"status": "error", "message": "Failed to save"}, status_code=500)


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """
    Serve login page.

    If user is already authenticated, redirect to homepage.
    If no users exist, redirect to setup wizard.
    Otherwise, show login form.

    Issue #393: CORE-UX-AUTH - Login UI
    Issue #722: Redirect to setup if no users exist
    Issue #1480: honor a sanitized `next` param (deep-link preservation)
    """
    from sqlalchemy import text

    from services.auth.auth_middleware import sanitize_next_path
    from services.database.session_factory import AsyncSessionFactory

    # #1480: where to land after (or instead of) login. Guarded — relative
    # paths only, so a crafted /login?next=https://evil.example can never
    # bounce a user off-site.
    next_url = sanitize_next_path(request.query_params.get("next"))

    # Check if user is already authenticated (has valid user_id in state).
    # Reachability depends on /login being OPTIONAL-auth in AuthMiddleware
    # (OPTIONAL_AUTH_UI_PATHS, #1640) — while /login sat in exclude_paths the
    # middleware never parsed the cookie and this branch was dead code.
    user_id = getattr(request.state, "user_id", None)
    if user_id and user_id != "user":  # "user" is the default placeholder
        # #1480: an already-authenticated visit to /login?next=… (e.g. the
        # Slack deep-link after the middleware round trip) continues to the
        # deep-link target, not blindly home.
        return RedirectResponse(url=next_url, status_code=302)

    templates = _get_templates(request)

    # Issue #722: Check if any users exist - if not, redirect to setup wizard
    # First-time users shouldn't see login page, they should see setup
    try:
        async with AsyncSessionFactory.session_scope_no_autocommit() as session:
            result = await session.execute(text("SELECT COUNT(*) FROM users"))
            user_count = result.scalar_one()

        if user_count == 0:
            return RedirectResponse(url="/setup", status_code=302)
    except Exception as e:
        # If database query fails, redirect to setup (safer for first-time users)
        logger.warning(f"Error checking user count on login page: {e}, redirecting to setup")
        return RedirectResponse(url="/setup", status_code=302)

    # #2283/#2281 (CXO's words): a signed-out browser coming back from a provider lands
    # here with ?connect=<connector>; the page says nothing was connected and what to do.
    from services.auth.oauth_callback_guard import sign_in_to_finish_line

    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "connect_notice": sign_in_to_finish_line(request.query_params.get("connect")),
        },
    )


@router.get("/reset-password", response_class=HTMLResponse)
async def reset_password_page(request: Request):
    """Serve the password-reset page (#441/#1261).

    Pre-login by definition (a forgotten password is why you're here), so no
    auth/redirect logic — the page itself is inert without a valid PM-issued
    reset code (the POST endpoint enforces the real gate).
    """
    templates = _get_templates(request)
    # Issue 2438: the page states the whole password rule, read from the validator.
    from services.auth.password_validator import PASSWORD_RULE_HELPER_LINE, PasswordValidator

    return templates.TemplateResponse(
        "reset_password.html",
        {
            "request": request,
            "password_rule_helper": PASSWORD_RULE_HELPER_LINE,
            # The fields' minlength is the validator's number, never a literal.
            "password_min_length": PasswordValidator.MIN_LENGTH,
        },
    )


@router.get("/setup", response_class=HTMLResponse)
async def setup_page(request: Request):
    """
    Setup wizard page (Issue #390).

    Renders multi-step setup wizard for new installations.
    Accessible without authentication.
    """
    templates = _get_templates(request)
    # #2089/#2088: hosted has no System step and asks for the invite first.
    # #2237: connectors outside the offered set render greyed as "coming".
    from services.auth.password_validator import PASSWORD_RULE_HELPER_LINE, PasswordValidator
    from services.integrations import integration_status_service

    return templates.TemplateResponse(
        "setup.html",
        {
            "request": request,
            # Issue 2438: the wizard states the whole password rule before a person types.
            "password_rule_helper": PASSWORD_RULE_HELPER_LINE,
            # The fields' minlength is the validator's number, never a literal.
            "password_min_length": PasswordValidator.MIN_LENGTH,
            "hosted": wizard_is_hosted(),
            # Issue 2474: true only on a self-hosted copy whose owner turned owner-first
            # sign-up on, and only until the first account exists. The page then shows
            # CXO's line in place of the invite field, never both.
            "owner_first_open": await owner_first_signup_is_open(),
            "owner_first_line": SIGNUP_PAGE_LINE,
            # Issue 2879 (HOST): a boolean only, self-host only, False on a failed read.
            "copy_has_an_account": await self_host_copy_has_an_account(),
            "offered_connectors": list(
                integration_status_service.offered_connectors()
            ),  # #2238: this host's set
        },
    )


@router.get("/standup", response_class=HTMLResponse)
async def standup_ui(request: Request):
    """Render standup UI"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse("standup.html", {"request": request, "user": user_context})


@router.get("/personality-preferences", response_class=HTMLResponse)
async def personality_preferences_ui(request: Request):
    """Serve the personality preferences interface"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "personality-preferences.html", {"request": request, "user": user_context}
    )


@router.get("/learning", response_class=HTMLResponse)
async def learning_dashboard_ui(request: Request):
    """Serve the learning dashboard interface"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "learning-dashboard.html", {"request": request, "user": user_context}
    )


@router.get("/settings", response_class=HTMLResponse)
async def settings_index_ui(request: Request):
    """Serve the settings index page (G2: Settings Index Page)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings-index.html", {"request": request, "user": user_context}
    )


@router.get("/settings/invites", response_class=HTMLResponse)
async def invites_admin_page(request: Request, admin: JWTClaims = Depends(require_admin)):
    """Admin Invites page (#2081): mint, list (masked) and revoke alpha invite
    codes from the signed-in admin's own browser. Admin only (users.is_admin,
    live read, fail closed): a non-admin gets the same 403 the global
    credential writes give. HOST's security shape is on the issue; the API is
    web/api/routes/admin_invites.py.
    """
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_invites.html", {"request": request, "user": user_context}
    )


@router.get("/settings/usage", response_class=HTMLResponse)
async def usage_admin_page(request: Request, admin: JWTClaims = Depends(require_admin)):
    """Admin Usage page (issue 2572): counts and dates per account, never what anyone
    wrote. Admin only (users.is_admin, live read, fail closed). Every sentence comes
    from ``services.admin.usage_words``. When the read fails the page says so and shows
    no headline and no table: it never shows a zero it could not read."""
    from services.admin import usage_overview, usage_words

    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    overview, load_failed = None, False
    try:
        overview = await usage_overview.read_usage_overview()
    except Exception as e:
        logger.error("usage_overview_read_failed", error=type(e).__name__)
        load_failed = True
    return templates.TemplateResponse(
        "settings_usage.html",
        {
            "request": request,
            "user": user_context,
            "words": usage_words,
            "overview": overview,
            "load_failed": load_failed,
        },
    )


@router.get("/settings/people", response_class=HTMLResponse)
async def people_admin_page(request: Request, admin: JWTClaims = Depends(require_admin)):
    """Admin People page (issue 2573): the list of people xian invited or may invite.
    Admin only (users.is_admin, live read, fail closed). Every sentence comes from
    ``services.admin.people_words``. The link refresh never fails the page: if it raises,
    the page still renders from the read. When the read fails the page says so and shows
    no table and no counts: never a zero it could not read. Nothing here logs an address,
    a name or a note."""
    from services.admin import people_store, people_words

    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    try:
        await people_store.link_accounts()
    except Exception as e:
        logger.error("people_link_refresh_failed", error=type(e).__name__)
    people, counts, load_failed = [], None, False
    try:
        people = await people_store.list_people()
        counts = people_store.counts_of(people)
    except Exception as e:
        logger.error("people_read_failed", error=type(e).__name__)
        load_failed = True
    page = templates.TemplateResponse(
        "settings_people.html",
        {
            "request": request,
            "user": user_context,
            "words": people_words,
            "people": people,
            "counts": counts,
            "load_failed": load_failed,
        },
    )
    # HOST (mail 01M99J0HB1): the page carries addresses; no browser or shared machine
    # keeps a copy.
    page.headers["Cache-Control"] = "no-store"
    return page


@router.get("/settings/account-flags", response_class=HTMLResponse)
async def account_flags_admin_page(request: Request, admin: JWTClaims = Depends(require_admin)):
    """Account flags page (#2327): an admin gives one named account a narrow flag
    (the closed list in services/auth/narrow_flags.py; never is_admin). Admin only
    (users.is_admin, live read, fail closed). The API is
    web/api/routes/admin_ops.py.
    """
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_account_flags.html", {"request": request, "user": user_context}
    )


@router.get("/feedback", response_class=HTMLResponse)
async def feedback_page(request: Request):
    """Send feedback page (#2096, CXO's shape): one box, one button; success only
    after the row is stored; a failure line that names support@. Signed-in users
    (the POST requires a session; the page itself renders behind the app's auth
    middleware like every other page)."""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "feedback.html",
        {
            "request": request,
            "user": user_context,
            "from_path": request.query_params.get("from", ""),
        },
    )


@router.get("/settings/what-piper-may-do", response_class=HTMLResponse)
async def what_piper_may_do_page(request: Request):
    """ "What Piper may do" (issue 2135, ADR-086): the signed-in person's grants,
    readable and changeable by them. The rows are read on the server for the session's
    own account and rendered from ``services.trust.grant_words`` (CXO's words, written
    by code). When they cannot be read the page says so and shows no rows: it never
    shows a state it could not read. Turning one off goes through
    ``web/api/routes/grants.py``."""
    from services.trust import grant_words, grants

    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    rows, load_failed = [], False
    try:
        rows = grant_words.rows_for(
            await grants.list_grants(getattr(request.state, "user_id", None))
        )
    except Exception as e:
        logger.error("what_piper_may_do_read_failed", error=type(e).__name__)
        load_failed = True
    return templates.TemplateResponse(
        "settings_what_piper_may_do.html",
        {
            "request": request,
            "user": user_context,
            "words": grant_words,
            "rows": rows,
            "load_failed": load_failed,
        },
    )


@router.get("/settings/spending-limit", response_class=HTMLResponse)
async def spending_limit_page(request: Request):
    """ "Spending limit" (issue 2547): the signed-in person's own limit and Piper's
    count against it, read on the server for the session's own account. Every sentence
    comes from ``services.llm.account_spend_words`` (CXO's words). When the count can't
    be read the page says so and shows no number. Saving goes through
    ``web/api/routes/spending_limit.py``."""
    from services.llm import account_spend_store, account_spend_words

    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    view, load_failed = None, False
    try:
        view = await account_spend_store.view(str(getattr(request.state, "user_id", None)))
    except Exception as e:
        logger.error("spending_limit_read_failed", error=type(e).__name__)
        load_failed = True
    # Issue 2651: where today's count went. Read after the total and apart from it: a
    # failure here shows CXO's line under the heading and leaves the total as read.
    split_lines, split_failed = [], False
    if view is not None:
        try:
            rows = [
                (row.provider, row.model, row.usd)
                for row in await account_spend_store.split_view(
                    str(getattr(request.state, "user_id", None)), view.period_key
                )
            ]
            if account_spend_words.split_exceeds_total(view.used_usd, rows):
                logger.error("spending_limit_split_exceeds_total")
            split_lines = account_spend_words.split_lines(view.used_usd, rows)
        except Exception as e:
            logger.error("spending_limit_split_read_failed", error=type(e).__name__)
            split_failed = True
    return templates.TemplateResponse(
        "settings_spending_limit.html",
        {
            "request": request,
            "user": user_context,
            "words": account_spend_words,
            "view": view,
            "used_line": account_spend_words.used_line(view.used_usd) if view else "",
            "cap_value": f"{view.cap_usd:.2f}" if view else "",
            "load_failed": load_failed,
            "split_lines": split_lines,
            "split_failed": split_failed,
        },
    )


@router.get("/settings/connected-apps", response_class=HTMLResponse)
async def connected_apps_settings_page(request: Request):
    """Connected apps settings page (#1918) — lets a signed-in user see which
    MCP OAuth clients (ChatGPT, Claude, etc.) hold access to their Piper
    account, and revoke any of them. Backend: web/api/routes/mcp_connections.py.
    CXO design: docs/internal/design/mcp-consent-and-connected-apps-2026-10-02.md.
    """
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_connected_apps.html", {"request": request, "user": user_context}
    )


@router.get("/account", response_class=HTMLResponse)
async def account_settings_ui(request: Request):
    """Serve the account settings page (Coming Soon)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse("account.html", {"request": request, "user": user_context})


@router.get("/transparency", response_class=HTMLResponse)
async def transparency_ui(request: Request):
    """Serve the transparency & audit log page (#1099 MUX/UI Round 2 Surface 7).

    Renders audit-envelope entries for the user's active conversation, fetched
    client-side from /api/v1/transparency/audit-log/{session_id} (shipped via
    #1095 with Pattern-071 user-binding + uniform 403). Per ADR-063
    (User-Facing Audit Envelope Read Surface).
    """
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "transparency.html", {"request": request, "user": user_context}
    )


@router.get("/files", response_class=HTMLResponse)
async def files_ui(request: Request):
    """Serve the files page (Coming Soon)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    # Issue 2443: the page's hint and its file picker read the one readable-types table.
    from services.analysis.document_analyzer import readable_extensions, readable_types_hint

    return templates.TemplateResponse(
        "files.html",
        {
            "request": request,
            "user": user_context,
            "readable_types_hint": readable_types_hint(),
            "readable_accept": ",".join(sorted(readable_extensions())),
        },
    )


@router.get("/documents", response_class=HTMLResponse)
async def documents_ui(request: Request):
    """
    #1270 beta band-aid (PM-approved 2026-06-19): /documents and /files read as
    near-duplicates (PM UAT 2026-06-17). Collapsed to the single working surface —
    /files (the fuller file browser, 22 JS fns vs documents.html's 7) — presented under
    the "Documents" nav label. /documents redirects here so old links/bookmarks survive.

    The old page (templates/documents.html, with components/document_window.html) was
    deleted in issue 2815 (2026-12): it had been unreachable since this redirect. A
    Q&A-perspective view is #1270's question; the old render is in git history.
    """
    return RedirectResponse(url="/files", status_code=302)


@router.get("/insights", response_class=HTMLResponse)
async def insights_ui(request: Request):
    """
    Insight Journal page (#424 MUX-IMPLEMENT-COMPOST).

    Browse all learnings organized by topic.
    Control actions: Correct, Delete, Confirm, "Why?"
    Design: D2 Control Interface Patterns

    `window.trustStage` is the constant 1 here, as on every other page (the shell's
    default): ADR-086 retired the stage as a gate, and no account was ever served
    another value (Arch's reader ruling, 2026-12-06). The page's `data-min-stage`
    gating therefore shows what it has always shown.
    """
    templates = _get_templates(request)
    user_context = _extract_user_context(request)

    trust_stage = 1

    return templates.TemplateResponse(
        "insights.html",
        {"request": request, "user": user_context, "trust_stage": trust_stage},
    )


@router.get("/settings/integrations", response_class=HTMLResponse)
async def integrations_page(request: Request):
    """Integrations management page - Coming soon"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    # #2237: the page's connectable cards come from the one offered-set constant, read
    # at request time. Everything else renders greyed as "coming".
    from services.connectors.disconnect_words import page_all_words
    from services.integrations import integration_status_service

    return templates.TemplateResponse(
        "integrations.html",
        {
            "request": request,
            "user": user_context,
            "offered_connectors": list(
                integration_status_service.offered_connectors()
            ),  # #2238: this host's set
            # CXO and Arch 2026-11-18: Disconnect All's closing lines, from the one map.
            "disconnect_all": page_all_words(),
        },
    )


@router.get("/settings/llm-keys", response_class=HTMLResponse)
async def llm_keys_settings_page(request: Request):
    """LLM API key management (#1380) — the Settings surface for the
    /api/v1/keys backend, which was UI-orphaned outside the setup wizard."""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_llm_keys.html", {"request": request, "user": user_context}
    )


@router.get("/settings/preferences", response_class=HTMLResponse)
async def preferences_settings_page(request: Request):
    """Timezone preference management (#1876) — the Settings surface for
    UserPreferenceManager.set_reminder_timezone, which was UI-orphaned: the
    store persisted (#1574) and every clock face rendered on it (#1576), but
    nothing could ever change it. Zone choices are server-rendered (not
    hardcoded in the template) so a tzdata update changes the list for free.
    """
    from services.utils.datetime_utils import timezone_choices

    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_preferences.html",
        {"request": request, "user": user_context, "timezones": timezone_choices()},
    )


@router.get("/settings/integrations/notion", response_class=HTMLResponse)
async def notion_settings_page(request: Request):
    """Notion API key settings page (Issue #540)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_notion.html", {"request": request, "user": user_context}
    )


@router.get("/settings/integrations/github", response_class=HTMLResponse)
async def github_settings_page(request: Request):
    """GitHub token settings page (Issue #541).

    Issue 2261: the Connect step is offered only in GitHub App mode, read here at request
    time from the same predicate the connect route refuses on; otherwise the page shows
    CXO's card line in its place, above the personal-token form."""
    from services.integrations.github.token_validator import (
        GITHUB_FINE_GRAINED_TOKEN_PAGE_TEXT,
        GITHUB_FINE_GRAINED_TOKEN_PAGE_URL,
        GITHUB_PERSONAL_TOKEN_HINT,
    )
    from services.mcp.consumer.github_app_grant import app_mode
    from services.mcp.consumer.github_oauth_handler import GITHUB_CONNECT_NOT_SET_UP_CARD_LINE

    # Issue 2261: the hint's one sentence, split around the page address so the page
    # makes that address a link without retyping any of the words.
    hint_before, _, hint_after = GITHUB_PERSONAL_TOKEN_HINT.partition(
        GITHUB_FINE_GRAINED_TOKEN_PAGE_TEXT
    )
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_github.html",
        {
            "request": request,
            "user": user_context,
            "github_connect_available": app_mode(),
            "github_connect_not_set_up_line": GITHUB_CONNECT_NOT_SET_UP_CARD_LINE,
            "github_token_hint_before": hint_before,
            "github_token_hint_link_text": GITHUB_FINE_GRAINED_TOKEN_PAGE_TEXT,
            "github_token_hint_link_url": GITHUB_FINE_GRAINED_TOKEN_PAGE_URL,
            "github_token_hint_after": hint_after,
        },
    )


@router.get("/settings/integrations/slack", response_class=HTMLResponse)
async def slack_settings_page(request: Request):
    """Slack OAuth settings page (Issue #528)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_slack.html", {"request": request, "user": user_context}
    )


@router.get("/settings/integrations/calendar", response_class=HTMLResponse)
async def calendar_settings_page(request: Request):
    """Google Calendar OAuth settings page (Issue #537)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_calendar.html", {"request": request, "user": user_context}
    )


@router.get("/settings/projects", response_class=HTMLResponse)
async def settings_projects_page(request: Request):
    """Project integration and repository management settings (Issue #861)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "settings_projects.html", {"request": request, "user": user_context}
    )


@router.get("/lists", response_class=HTMLResponse)
async def lists_ui(request: Request):
    """Lists management page with permission-aware UI (Issue #376)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    lists_data = []
    return templates.TemplateResponse(
        "lists.html", {"request": request, "user": user_context, "lists": lists_data}
    )


@router.get("/todos", response_class=HTMLResponse)
async def todos_ui(request: Request):
    """Todos management page with permission-aware UI (Issue #376)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    todos_data = []
    return templates.TemplateResponse(
        "todos.html", {"request": request, "user": user_context, "todos": todos_data}
    )


@router.get("/projects", response_class=HTMLResponse)
async def projects_ui(request: Request):
    """Projects management page with permission-aware UI (Issue #376)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    projects_data = []
    return templates.TemplateResponse(
        "projects.html", {"request": request, "user": user_context, "projects": projects_data}
    )


@router.get("/projects/{project_id}", response_class=HTMLResponse)
async def project_detail_ui(request: Request, project_id: str):
    """Project detail view with lifecycle indicators (#711 MUX-PROJECT-DETAIL-VIEW)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "project_detail.html",
        {"request": request, "user": user_context, "project_id": project_id},
    )


@router.get("/work-items", response_class=HTMLResponse)
async def work_items_ui(request: Request):
    """Work Items view with lifecycle indicators (Issue #710)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse("work_items.html", {"request": request, "user": user_context})


@router.get("/settings/privacy", response_class=HTMLResponse)
async def privacy_settings_ui(request: Request):
    """Serve the privacy & data settings page (#2065 copy)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "privacy-settings.html", {"request": request, "user": user_context}
    )


@router.get("/settings/advanced", response_class=HTMLResponse)
async def advanced_settings_ui(request: Request):
    """Serve the advanced settings page (Coming Soon)"""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "advanced-settings.html", {"request": request, "user": user_context}
    )


# ---------------------------------------------------------------------------
# #2039: guessable URLs that map to a page that exists. 302 (not 301): these
# are guesses, not renames -- a permanent redirect would be cached by the
# browser and pin a mapping we may later want to change. Only mappings whose
# target is a real page above; nothing is invented (/settings/account and
# /settings/profile deliberately fall through to the human 404).
# ---------------------------------------------------------------------------
GUESSED_PATH_REDIRECTS: dict[str, str] = {
    "/settings/github": "/settings/integrations/github",
    "/settings/notion": "/settings/integrations/notion",
    "/settings/slack": "/settings/integrations/slack",
    "/settings/calendar": "/settings/integrations/calendar",
    "/settings/google-calendar": "/settings/integrations/calendar",
    "/integrations": "/settings/integrations",
    "/settings/api-keys": "/settings/llm-keys",
    "/settings/llm": "/settings/llm-keys",
}


def _make_guess_redirect(target: str):
    async def _redirect() -> RedirectResponse:
        return RedirectResponse(target, status_code=302)

    return _redirect


for _guess, _target in GUESSED_PATH_REDIRECTS.items():
    router.add_api_route(
        _guess,
        _make_guess_redirect(_target),
        methods=["GET"],
        include_in_schema=False,
        name=f"guess_redirect_{_guess.strip('/').replace('/', '_').replace('-', '_')}",
    )


async def render_human_not_found(request: Request):
    """#2039: the browser-facing 404 -- app shell, CXO's wording, status 404."""
    templates = _get_templates(request)
    user_context = _extract_user_context(request)
    return templates.TemplateResponse(
        "not_found.html",
        {"request": request, "user": user_context},
        status_code=404,
    )
