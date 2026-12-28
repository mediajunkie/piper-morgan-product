"""
Intent Processing & Workflow Management API Routes

Provides endpoints for intent processing (Phase 2B: Thin HTTP adapter)
and workflow status tracking (Bug #166 fix).

Routes:
- POST /api/v1/intent - Process user intent message
- GET /api/v1/workflows/{workflow_id} - Get workflow status

Pattern-007: Implements graceful degradation (async error handling)
- Returns 200 OK with structured response even when services unavailable
- Provides user-friendly degradation messages
- Maintains consistent IntentResponse structure

Design decision (Issue #875): This endpoint returns 200 OK for ALL responses from
IntentService, including business-logic errors. Errors are conversational responses
(displayed in the chat window), not HTTP error codes. Pattern-007 degradation handles
infrastructure failures the same way. Only use validation_error()/HTTP 4xx for
actual malformed HTTP requests (missing body, bad JSON, etc).

Issue #878: workflow_id is stripped from responses unless the handler sets
async_work_started=True on IntentProcessingResult. Currently only _handle_generic_query
uses the orchestration engine for real async work. All other handlers are synchronous —
passing workflow_id through caused the frontend to poll for 60s then show timeout.
Future async handlers: set async_work_started=True to preserve workflow_id.

Issue #123: Phase 3 Route Organization (Part of INFR-MAINT-REFACTOR)
Previously: Inline in web/app.py (lines 419-658)
Now: Extracted to separate router module
"""

from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from services.auth.jwt_service import JWTClaims, JWTService
from services.domain.models import RequestContext
from services.llm.request_key import (
    AnonymousLLMKeyRequiredError,
    ConsentUnreadableError,
    UserLLMKeyRequiredError,
    request_api_key,
)
from services.ui_messages.user_friendly_errors import (
    UNKNOWN_FAILURE_LINE,
    make_error_user_friendly,
)
from services.utils.utterance_log import utterance_preview
from web.utils.error_responses import internal_error, validation_error
from web.utils.llm_key import resolve_user_llm_binding  # #1823 any-provider gate

logger = structlog.get_logger()

# Router configuration
router = APIRouter(prefix="/api/v1", tags=["intent", "workflows"])

# Security - optional bearer token for authentication
security = HTTPBearer(auto_error=False)


async def get_current_user_optional(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[JWTClaims]:
    """
    Issue #490: Get current user from JWT if present, otherwise return None.

    This allows the /intent endpoint to work both authenticated and unauthenticated,
    but when authenticated, we get the user_id for features like portfolio onboarding.

    Issue #455: Checks both Authorization header AND auth_token cookie
    to support web UI authentication with credentials: 'include'.

    Issue #840: Sets request.state.auth_expired = True when a token was present
    but expired, so the route can signal the frontend to re-authenticate.
    """
    from services.auth.jwt_service import TokenExpired

    # Extract token from Authorization header or cookie (Issue #455)
    token = None
    if credentials:
        token = credentials.credentials
    else:
        # Try auth_token cookie (for web UI)
        token = request.cookies.get("auth_token")

    if not token:
        return None

    try:
        jwt_service = getattr(request.app.state, "jwt_service", None)
        if jwt_service is None:
            jwt_service = JWTService()

        # Issue #490: Use validate_token (async) not verify_token (doesn't exist)
        claims = await jwt_service.validate_token(token)
        return claims
    except TokenExpired:
        # Issue #840: Token was present but expired — flag for route to signal frontend
        request.state.auth_expired = True
        logger.warning(
            "auth_token_expired", detail="Token present but expired, flagging for frontend redirect"
        )
        return None
    except Exception as e:
        logger.debug(f"JWT verification failed (continuing as unauthenticated): {e}")
        return None


# Helper functions for graceful degradation (Pattern-007)
# Issue 2882 (CXO's words, mail 01MAYK1ZSG0BS98PWK3SCJ870A): what a person reads when a
# turn fails on a connection the route cannot name. Its last sentence is there because
# this catch can sit after a write: the line never says or implies that nothing was
# changed (ADR-080: a reply about a write comes from the write's result).
LOST_CONNECTION_LINE = (
    "I lost a connection I need, so I couldn't finish that. Try again in a moment. "
    "If you asked me to change something, check it first so you don't repeat it."
)


def _extract_degradation_message(error: Exception) -> str:
    """Extract a user-friendly message from an exception.

    Converts technical exceptions into user-understandable messages
    for graceful degradation (Pattern-007).

    Args:
        error: The exception to extract message from

    Returns:
        User-friendly degradation message string
    """
    # #1414: APIError wrappers (e.g. IntentClassificationFailedError) stringify
    # to just "API Error [CODE]" — the real cause lives in
    # details["original_error"]. Unwrap it BEFORE pattern-matching, or a dead
    # key's quota error matches nothing and the user gets the generic
    # "Something unexpected happened" (PM's Scenario-A incident) instead of the
    # actionable #1404 key message.
    wrapped_details = getattr(error, "details", None)
    if isinstance(wrapped_details, dict) and wrapped_details.get("original_error"):
        error = Exception(str(wrapped_details["original_error"]))

    error_str = str(error).lower()

    # LLM/provider errors — route through the humanizer (UserFriendlyErrorService)
    # so a PERMANENT config problem (a dead or invalid API key) is reported as
    # something the user can fix, not a transient "try again" that never
    # recovers (PM 2026-07-14 honest-degrade). The humanizer distinguishes
    # quota/auth (fix your key in Settings) from a genuine brief outage.
    if (
        "llm" in error_str
        or "openai" in error_str
        or "anthropic" in error_str
        or "api key" in error_str
        or "insufficient_quota" in error_str
        or "all configured llm providers failed" in error_str
        or "api" in error_str
    ):
        friendly = make_error_user_friendly(error)
        recovery = friendly.get("recovery")
        message = friendly["message"]
        return f"{message} {recovery}".strip() if recovery else message

    # Database/Connection errors — AFTER the LLM branch: a provider failure whose
    # Details say "Connection error" is an LLM fact, not a database one (#1872).
    if "database" in error_str or "connection" in error_str or "timeout" in error_str:
        return LOST_CONNECTION_LINE

    # Issue 2882 (CXO, mail 01MAYK1ZSG0BS98PWK3SCJ870A): the file-system and
    # configuration lines told a person to check things they cannot see, and were
    # chosen by "file", "path" or "config" anywhere in the error text ("profile"
    # matched). Every other failure gets the humanizer's own unknown-error line, so a
    # failure has one generic line whichever way it arrives (CXO, mail
    # 01MAYN3FA9B7XB7CQ857XMGK82; the two had differed).
    return UNKNOWN_FAILURE_LINE


def _create_degradation_response(original_message: str, degradation_msg: str) -> dict:
    """Create a structured IntentResponse with degradation message.

    Returns a properly formatted response even when services fail,
    following Pattern-007 (graceful degradation).

    Args:
        original_message: Original user message that failed to process (for context)
        degradation_msg: User-friendly error message

    Returns:
        Structured IntentResponse dict with degradation values

    Issue #560: Fixed echo bug - response.message should be the degradation
    message (what Piper says), not the original user message.
    """
    return {
        "message": degradation_msg,
        "intent": {
            "type": "unknown",
            "confidence": 0,
            "action": "clarify",
        },
        "workflow_id": None,
        "requires_clarification": True,
        "clarification_type": "service_unavailable",
        "suggestions": [
            f"Unable to process your request right now ({degradation_msg})",
            "Please try again in a moment",
        ],
        "preferences": {},
        "error": degradation_msg,
        "error_type": "service_unavailable",
    }


def _create_anonymous_key_required_response(original_message: str) -> dict:
    """#1320: the honest response when an anonymous (no login, no X-User-Api-Key)
    request is refused. NOT `_create_degradation_response` — that message ("service
    unavailable... try again") is misleading here: retrying changes nothing, the
    remediation is signing in or bringing a key. Same IntentResponse shape, honest
    case-specific copy (mirrors the #1231/#1333 honest-degrade discipline).
    """
    # #1823 copy half (CXO): the policy is OWNERSHIP, not a vendor — provider-neutral.
    msg = (
        "I can't process this without you being signed in or supplying your own "
        "LLM API key — sign in, or connect your own key."
    )
    return {
        "message": msg,
        "intent": {"type": "unknown", "confidence": 0, "action": "clarify"},
        "workflow_id": None,
        "requires_clarification": True,
        "clarification_type": "auth_or_key_required",
        "suggestions": ["Sign in to continue", "Or connect your own LLM API key"],
        "preferences": {},
        "error": msg,
        "error_type": "anonymous_key_required",
    }


def _create_user_key_required_response(
    original_message: str, session_id: Optional[str] = None
) -> dict:
    """#1807: the honest response when a SIGNED-IN user has no LLM key of their own.

    This is the third member of the refusal family, and the distinction from its two
    siblings is the whole point (#1520 is the cautionary case — serving the wrong one
    of these blames the user for something that isn't their situation):
      - anonymous (#1320) → "sign in, or bring a key"
      - expired session (#1520) → "sign in again", never key-talk
      - HERE → they ARE signed in and their session is fine. The one thing missing is
        their own key, so that is the only thing this says.

    Deliberately NOT `_create_degradation_response`: nothing is unavailable and
    retrying changes nothing. Deliberately not a 500 either — a refusal is a correct
    answer, not a server fault. Honest-degrade shape per #1425/#1792.
    """
    # CXO 2026-09-15, from OBSERVED transcripts rather than a source read: the
    # previous sentence said "I can't run THIS", and the #1807 gate fires before
    # classification — so a keyless user who types "hi" got it too, while the
    # greeting is a deterministic handler that needs no key at all. The copy
    # asserted something untrue about the very first thing a new tester types.
    # Same shape as the over-broad auth bucket: ONE STRING SPANNING STATES WHOSE
    # TRUTH CONDITIONS DIFFER — here the states are request types, not error
    # causes. This wording is true for both.
    #
    # #1818 RULED (b), 2026-09-20: the routing question above is answered — a
    # greeting does NOT pass the gate; the gate answers it like a person would.
    # The first refused turn of a session gets CXO's kind-matched acknowledgment
    # + the ONE shared key sentence; a repeated bare pleasantry gets the short
    # form; a repeated substantive request falls through to this gate string
    # (— #1823's branch-one string when it lands). keyless_pleasantry owns the
    # (b) copy; this string remains the gate's own voice for the fall-through.
    from services.ui_messages.keyless_pleasantry import keyless_gate_message

    ruled_b = keyless_gate_message(session_id, original_message)
    # #1823 (CXO's ruled string, verbatim): the whole sentence is about
    # OWNERSHIP, which is what the policy was always about — provider-neutral,
    # matching FLOOR_FALLBACK_NO_PROVIDER's convention, so the product stops
    # answering "what key do I need?" two different ways. One stored key of ANY
    # spendable provider passes this gate now, so naming a single vendor would
    # also simply be wrong.
    msg = ruled_b or (
        "I need an LLM key of your own before I can help — Piper doesn't bill "
        "anyone else's account. Add an OpenAI or Anthropic key in Settings and "
        "I'll pick right back up."
    )
    return {
        "message": msg,
        "intent": {"type": "unknown", "confidence": 0, "action": "clarify"},
        "workflow_id": None,
        "requires_clarification": True,
        "clarification_type": "user_key_required",
        "suggestions": ["Add your OpenAI or Anthropic key in Settings"],
        "preferences": {},
        "error": msg,
        "error_type": "user_key_required",
        # Issue 2725: the refused turn is saved under this id, which may have been minted
        # for this request; return it so the client can continue the same conversation.
        "session_id": session_id,
    }


def _create_spend_refusal_response(line: str, kind: str, session_id: Optional[str]) -> dict:
    """Issue 2547: the reply when a turn is stopped before it starts, by the person's
    own spending limit (``cap``) or by a count that can't be read (``unreadable``).
    ``line`` is CXO's, chosen by code. A refusal is a correct answer, so 200 with the
    message in the chat, the same shape as the key refusals above."""
    error_type = "spend_limit_reached" if kind == "cap" else "spend_count_unreadable"
    return {
        "message": line,
        "intent": {"type": "unknown", "confidence": 0, "action": "clarify"},
        "workflow_id": None,
        "requires_clarification": True,
        "clarification_type": error_type,
        # No chip for the limit: the line itself points to Settings, and a chip would
        # be words CXO hasn't read. "Try again" is the consent refusal's existing chip.
        "suggestions": [] if kind == "cap" else ["Try again"],
        "preferences": {},
        "session_id": session_id,
        "error": line,
        "error_type": error_type,
    }


def _spend_refusal_from_mark(spend_turn: Any, session_id: Optional[str]) -> Optional[dict]:
    """Issue 2547 (Arch, mail 01M998E8N3): for an exit from the chat route that is
    outside the key binding. Reads the turn's own record (kept by the route from inside
    the binding); if a spending-limit refusal is marked on it, the reply is CXO's line.
    None when nothing is marked, and the caller answers as it always did. The exception
    itself is never inspected."""
    if spend_turn is None or getattr(spend_turn, "refused", None) is None:
        return None
    from services.llm.account_spend_words import no_reply_line_for_turn

    kind = spend_turn.refused
    line = no_reply_line_for_turn(spend_turn)
    if line is None:
        return None
    logger.warning("intent_spend_refusal_at_route_exit_2547", kind=kind)
    return _create_spend_refusal_response(line, kind, session_id)


def _create_consent_unreadable_response(original_message: str) -> dict:
    """#1816/#1815 Gap 2: the honest response when the CONSENT list could not be read.

    The fourth member of the refusal family, and the one whose truth conditions
    differ most from its siblings — which is why it does not reuse their copy
    (CXO, 2026-09-15, correcting the ruling that said it could):
      - anonymous (#1320) → "sign in, or bring a key"
      - no key of their own (#1807) → "add your key"; never "try again"
      - expired session (#1520) → "sign in again", never key-talk
      - HERE → they may well HAVE a key. What failed is the read of WHICH
        providers they authorized. "Add your key" would recommend a
        known-failing action, and "try again" — inadmissible for the three
        above — is the correct advice here, because a credential-store hiccup
        is genuinely transient.

    Copy is CXO's, verbatim from their 2026-09-15 memo; the same string as
    ``FLOOR_FALLBACK_CONSENT_UNREADABLE`` so the two surfaces cannot drift.
    """
    from services.intent_service.conversational_floor import (
        FLOOR_FALLBACK_CONSENT_UNREADABLE,
    )

    msg = FLOOR_FALLBACK_CONSENT_UNREADABLE
    return {
        "message": msg,
        "intent": {"type": "unknown", "confidence": 0, "action": "clarify"},
        "workflow_id": None,
        "requires_clarification": True,
        "clarification_type": "consent_unreadable",
        # ONE action, per CXO 2026-09-15. The previous second entry was a
        # sentence fragment from their memo's PROSE sitting in a slot that
        # renders ACTIONS — not clickable, not an utterance. That is the #1108
        # failure (an affordance that cannot be taken). And "Try again" over
        # "Try again in a moment": a chip is a thing you DO, not a thing you
        # wait to do — the timing lives in the sentence, the chip is the verb.
        "suggestions": ["Try again"],
        "preferences": {},
        "error": msg,
        "error_type": "consent_unreadable",
    }


async def _persist_keyless_refusal_turn(
    session_id: str,
    user_id: str,
    user_message: str,
    assistant_message: str,
) -> None:
    """#1838: the #1807 gate refuses BEFORE ``intent_service`` runs, so the
    normal turn-persistence path never executes for a refused exchange —
    ``intent_service.process_intent`` never starts, so nothing calls
    ``IntentService._save_conversation_turn`` -> ``ConversationManager.
    save_conversation_turn`` -> ``ConversationRepository.save_turn`` for it.
    The user's message and Piper's refusal vanish, and the conversation row
    the #731 block just created (or an earlier one) sits empty. On return
    from Settings, the frontend fetches
    ``/api/v1/conversations/{id}/turns``, gets an empty list, and the "chat"
    looks gone (PM's live report, 2026-09-20).

    Persists via the SAME repository call every other caller uses —
    ``ConversationRepository.save_turn`` — writing one ``ConversationTurn``
    row that carries both the user's message and Piper's reply, exactly the
    shape every other turn in this system takes. Uses
    ``AsyncSessionFactory.session_scope_no_autocommit()`` (not the plain
    ``session_scope()`` the normal path uses), matching the #731 auto-create
    block immediately above in this same route: this runs at the route
    boundary before ``intent_service``, and commits for itself (issue 2582
    step 3: the global engine, no auto-commit). ``save_turn`` handles
    first-turn auto-titling (#598) itself — no separate title step needed —
    and falls back to creating the conversation row
    (``ensure_conversation_exists``) if it is somehow missing, same as any
    other caller.

    Best-effort, mirroring the #731 auto-create block's own try/except: a
    persistence failure is logged and swallowed, never allowed to change the
    refusal response the caller already decided on.
    """
    try:
        from uuid import uuid4

        from services.database.repositories import ConversationRepository
        from services.database.session_factory import AsyncSessionFactory
        from services.domain.models import ConversationTurn

        async with AsyncSessionFactory.session_scope_no_autocommit() as db_session:
            repo = ConversationRepository(db_session)
            turn_number = await repo.get_next_turn_number(session_id)
            turn = ConversationTurn(
                id=str(uuid4()),
                conversation_id=session_id,
                turn_number=turn_number,
                user_message=user_message,
                assistant_response=assistant_message,
                created_at=datetime.now(),
            )
            await repo.save_turn(turn, user_id=user_id)
        logger.debug(
            "keyless_refusal_turn_persisted_1838",
            session_id=session_id,
            turn_number=turn_number,
        )
    except Exception as e:  # silent-ok: best-effort turn persistence — logged as a
        # warning below; a persistence miss must not change the refusal response
        # already decided by the caller.
        logger.warning(f"Failed to persist keyless-refusal turn (#1838): {e}")


def _create_session_expired_response(original_message: str) -> dict:
    """#1520: the honest response when a token was PRESENT but EXPIRED.

    PM's live failure (2026-08-08): an expired session fell through the #1320
    anonymous gate and got the "supplying your own Anthropic API key" copy —
    wrong blame served to a signed-in user of the hosted app. An expired
    session is not an anonymous caller: the remediation is signing in again,
    never bringing a key. Key-talk belongs only on the genuinely-anonymous path.

    Carries `auth_expired: True` (the #840 signal this early-return path used
    to drop) so the frontend can attempt a silent #857 refresh / show the
    expiry banner instead of failing silently.
    """
    msg = (
        "Your session has expired, so I couldn't process that message. "
        "Please sign in again to continue — your draft is preserved."
    )
    return {
        "message": msg,
        "intent": {"type": "unknown", "confidence": 0, "action": "clarify"},
        "workflow_id": None,
        "requires_clarification": True,
        "clarification_type": "session_expired",
        "suggestions": ["Sign in again to continue"],
        "preferences": {},
        "error": msg,
        "error_type": "session_expired",
        "auth_expired": True,
    }


@router.get("/workflows/{workflow_id}")
async def get_workflow_status(workflow_id: str, request: Request):
    """Get workflow status to prevent UI polling hang (Bug #166 fix)"""
    try:
        # Validate workflow_id
        if not workflow_id or not workflow_id.strip():
            return validation_error(
                "Workflow ID required",
                {"field": "workflow_id", "issue": "Cannot be empty"},
            )

        # Get OrchestrationEngine from app state
        orchestration_engine = getattr(request.app.state, "orchestration_engine", None)

        if orchestration_engine is None:
            # Service unavailable - return 500
            logger.error("OrchestrationEngine not available for workflow status check")
            return internal_error("OrchestrationEngine not available")

        # For GREAT-1B, return a simple status response
        # This prevents the infinite polling that causes UI hangs
        # Bug #xpv: Changed message to not claim completion when status unknown
        return {
            "workflow_id": workflow_id,
            "status": "processing",  # Neutral status (not "completed" - may need clarification)
            "message": "",  # No message - avoids misleading "completed" claim
            "tasks": [],
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }

    except ValueError as e:
        # Known validation errors
        return validation_error(str(e))
    except Exception as e:
        # Unexpected errors - log and return 500
        logger.error(f"Error getting workflow {workflow_id}: {e}", exc_info=True)
        return internal_error()


@router.post("/intent")
async def process_intent(
    request: Request,
    current_user: Optional[JWTClaims] = Depends(get_current_user_optional),
):
    """
    Phase 2B: Thin HTTP adapter for intent processing

    Delegates all business logic to IntentService.
    Route only handles HTTP concerns (request parsing, response formatting, status codes).

    Issue #490: Now accepts optional authentication to pass user_id for features
    like portfolio onboarding that require user context.

    Implements Pattern-007 (Async Error Handling) graceful degradation:
    - Returns 200 OK with structured response even when services unavailable
    - Provides user-friendly degradation messages
    - Maintains consistent IntentResponse structure

    Business logic: services/intent/intent_service.py
    """
    try:
        # Parse HTTP request
        request_data = await request.json()
        message = request_data.get("message", "")
        # Issue 2725: a session id is the client's own, unchanged, or one minted for this
        # request. No shared default: an absent, null, blank or non-string id gets its own,
        # which the response returns so the client can keep it and continue.
        _client_session_id = request_data.get("session_id")
        session_id = (
            _client_session_id
            if isinstance(_client_session_id, str) and _client_session_id.strip()
            else str(uuid4())
        )

        # #1332 diagnostic: capture the exact payload when the message arrives empty,
        # so the (intermittent) "your message came through empty" can be root-caused on
        # next occurrence — distinguishes {message: ""} (frontend sent blank) vs no
        # "message" key (payload shape) vs an empty body (content-length 0 / transport).
        if not message or not message.strip():
            logger.warning(
                "intent_empty_message_payload_1332",
                request_keys=sorted(request_data.keys()),
                message_repr=repr(message),
                content_length=request.headers.get("content-length"),
                content_type=request.headers.get("content-type"),
                ua_chars=len(request.headers.get("user-agent") or ""),
                session_id=session_id,
                has_auth=current_user is not None,
            )

        # Issue #490: Extract user_id from authenticated user if available
        user_id = current_user.sub if current_user else None

        # ADR-051 Phase 2: Create RequestContext at boundary (when authenticated)
        # session_id semantically IS conversation_id (ADR-051 resolution)
        # ctx is None for unauthenticated requests - services handle gracefully
        ctx: Optional[RequestContext] = None
        if current_user:
            try:
                ctx = RequestContext.from_jwt_and_request(
                    claims=current_user,
                    conversation_id=session_id,
                )
                logger.debug(
                    "request_context_created",
                    context=str(ctx),
                )
            except ValueError as e:
                # Malformed JWT claims - log but continue without context
                logger.warning(
                    "request_context_creation_failed",
                    error=str(e),
                    has_sub=bool(current_user.sub),
                )

        logger.info(
            "intent_route_auth_trace",
            has_current_user=current_user is not None,
            user_id=user_id,
            session_id=session_id,
            has_request_context=ctx is not None,
            message_preview=utterance_preview(message) if message else None,
            has_auth_cookie="auth_token" in request.cookies,
        )

        # Get IntentService from app state (dependency injection)
        intent_service = getattr(request.app.state, "intent_service", None)

        if intent_service is None:
            # Pattern-007: Graceful degradation - return 200 with user-friendly message.
            # #1116 Finding 1 fix: previous message claimed Docker was the cause, which
            # was misleading — the actual cause is app.state.intent_service is None
            # (silent init failure during server startup, see Finding 2 + the Phase 1.5
            # fix in web/startup.py). The honest remediation is server restart + log
            # inspection, not Docker.
            logger.error(
                "intent_service_unavailable_returning_degradation_response - "
                "app.state.intent_service is None; check startup logs for IntentService init errors"
            )
            return _create_degradation_response(
                message,
                "Intent service is currently unavailable. The server may need a restart — "
                "check startup logs for IntentService initialization errors.",
            )

        # Issue #731: Auto-create conversation if none exists for this session
        # This ensures conversations are persisted even when user types directly
        # in the chat input without clicking "+ New Chat" button
        # Issue #787: Track if conversation was created to signal frontend sidebar refresh
        conversation_created = False
        conversation_owner_mismatch = False
        if user_id and session_id:
            try:
                from services.database.models import ConversationDB
                from services.database.session_factory import AsyncSessionFactory

                async with AsyncSessionFactory.session_scope_no_autocommit() as db_session:
                    # Check if conversation exists
                    existing = await db_session.get(ConversationDB, session_id)
                    if not existing:
                        # Create new conversation with the session_id as its ID
                        # This ensures the frontend's localStorage session_id matches the DB
                        conversation = ConversationDB(
                            id=session_id,
                            user_id=user_id,
                            session_id=session_id,
                            title="New conversation",
                            context={},
                            is_active=True,
                        )
                        db_session.add(conversation)
                        await db_session.commit()
                        conversation_created = True
                        logger.info(
                            "Auto-created conversation for session",
                            session_id=session_id,
                            user_id=user_id,
                        )
                    elif str(existing.user_id) != str(user_id):
                        # #1532 F3: the chat path checked EXISTENCE only, never
                        # owner — mirror the REST ownership rule
                        # (conversations.py:173). A different owner — including
                        # a hypothetical anonymous-owned row — is treated as
                        # not-found for this account (never confirm existence).
                        # Flag here, refuse below: raising inside this try would
                        # be swallowed by the except that guards auto-creation.
                        conversation_owner_mismatch = True
                        logger.warning(
                            "conversation_session_owner_mismatch",
                            session_id=session_id,
                            conversation_owner=str(existing.user_id),
                            requesting_user=str(user_id),
                        )
            except Exception as e:
                # Don't fail the intent if conversation creation fails
                logger.warning(f"Failed to auto-create conversation: {e}")
        if conversation_owner_mismatch:
            # #1532 F3: refuse BEFORE process_intent — no hydration, no append.
            # (The service layer enforces ownership independently; this gives
            # the honest HTTP answer instead of a silently empty conversation.)
            raise HTTPException(
                status_code=404,
                detail="Conversation not found for this account.",
            )

        # Issue #490: Pass user_id to service for user-specific features
        # ADR-051 Phase 3: Pass RequestContext alongside old params (dual pattern)
        # ctx is None for unauthenticated requests - service handles gracefully
        # #1162/#1185/#1823 BYOC: resolve this request's LLM key binding — the
        # X-User-Api-Key header (Claude Desktop BYOC) wins; else the user's STORED
        # keys (hosted web, #1185), where ONE key of ANY spendable provider is
        # enough (#1823 branch one, PPM-ruled: the gate matches the spend, which
        # #1819 already made multi-provider); else an honest refusal (#1807/#1812
        # — there is no server key). Bound to the request-scoped ContextVar
        # (reset in finally; never logged).
        try:
            key_binding = await resolve_user_llm_binding(
                request.headers.get("X-User-Api-Key"),
                user_id,
            )
        except UserLLMKeyRequiredError:
            # #1807: signed in, session fine, no key of their own.
            # Refuse BEFORE intent_service/the LLM — an authenticated identity is not
            # authorization to spend anyone else's money (#1812: no operator exemption).
            logger.warning("intent_user_key_required_1807", session_id=session_id, user_id=user_id)
            refusal_response = _create_user_key_required_response(message, session_id)
            # #1838: this gate returns before intent_service ever runs, so the
            # normal turn-persistence path is skipped entirely — persist the
            # refused exchange ourselves (best-effort; never blocks the
            # response). Mirrors the #731 auto-create block's own guard: only
            # for a signed-in turn (issue 2725: every turn now has its own session id)
            # (UserLLMKeyRequiredError implies user_id is present).
            if user_id and session_id:
                await _persist_keyless_refusal_turn(
                    session_id=session_id,
                    user_id=user_id,
                    user_message=message,
                    assistant_message=refusal_response["message"],
                )
            return refusal_response
        except AnonymousLLMKeyRequiredError:
            # #1320: refuse BEFORE touching intent_service/the LLM at all — never
            # silently bill the server's own key to a fully anonymous caller.
            # #1520: but an EXPIRED session is not an anonymous caller. The #840
            # dependency flagged token-present-but-expired on request.state;
            # this early return used to drop that flag, so expired users got
            # the wrong-blame "bring your own key" copy and the frontend never
            # saw auth_expired. Distinguish the two honestly.
            if getattr(request.state, "auth_expired", False):
                logger.warning("intent_session_expired_1520", session_id=session_id)
                return _create_session_expired_response(message)
            logger.warning("intent_anonymous_key_required_1320", session_id=session_id)
            return _create_anonymous_key_required_response(message)
        # #1819/#1823: `key_binding` is already the provider-keyed form — the
        # user's stored keys, whichever exist, so provider selection (#1415)
        # routes each turn to a leg their own key can serve. Refusal rungs ran
        # inside the resolver; the binding never grants what resolution refused.
        # Issue 2547: the signed-in account rides with the keys, header key or stored.
        # An anonymous header caller has no account and is outside the account cap.
        with request_api_key(key_binding, account_id=user_id):
            # Issue 2547 (Arch 01M98GHKM1): asked once before the turn runs. At or past
            # the person's spending limit, or with a count that can't be read, no
            # handler runs and the reply is CXO's line. A refusal DURING the turn is
            # marked on the binding and its line is appended inside process_intent.
            from services.llm.account_spend_words import precheck_line
            from services.llm.request_key import request_turn_spend
            from services.llm.spend_cap import precheck_account_turn

            # Kept so that an exit OUTSIDE this binding (the catch-alls below) can still
            # read the turn's mark (Arch, mail 01M998E8N3: every exit reads it).
            spend_turn = request_turn_spend()

            spend_stop = await precheck_account_turn()
            if spend_stop is not None:
                logger.warning("intent_spend_refusal_2547", user_id=user_id, kind=spend_stop)
                stop_response = _create_spend_refusal_response(
                    precheck_line(spend_stop) or "", spend_stop, session_id
                )
                if user_id and session_id:
                    await _persist_keyless_refusal_turn(
                        session_id=session_id,
                        user_id=user_id,
                        user_message=message,
                        assistant_message=stop_response["message"],
                    )
                return stop_response
            result = await intent_service.process_intent(
                message=message, session_id=session_id, user_id=user_id, ctx=ctx
            )

        # Format HTTP response from service result
        response = {
            "message": result.message,
            "intent": result.intent_data,
            "workflow_id": result.workflow_id,
            "requires_clarification": result.requires_clarification,
            "clarification_type": result.clarification_type,
            "suggestions": result.suggestions,  # Phase 3: Pattern suggestions
            "preferences": result.preferences,  # Issue #248: Preference detection results
            "session_id": session_id,  # Issue #787: Return session_id for frontend sync
            "conversation_created": conversation_created,  # Issue #787: Signal sidebar refresh
            # Issue #840: Signal frontend when auth has expired so it can redirect to login
            "auth_expired": getattr(request.state, "auth_expired", False),
        }

        # Issue #878/#883: Strip workflow_id unless the handler started async work.
        # Issue #883: Workflows are no longer pre-created. workflow_id is None by
        # default. This guard remains for future handlers that create workflows
        # on demand and set async_work_started=True.
        if not result.async_work_started:
            response["workflow_id"] = None

        # Issue #875: Business-logic errors from IntentService are conversational
        # responses, not HTTP errors. Return 200 OK with error data in body so
        # frontend displays the message in the chat window (not as a red error box).
        # This restores the pre-refactor (#385) behavior accidentally changed Nov 2025.
        if result.error:
            response["error"] = result.error
            if result.error_type:
                response["error_type"] = result.error_type

        return response

    except HTTPException:
        # #1532 F3: deliberate HTTP refusals (ownership 404) must reach the
        # client as-is — never converted to a 200 degradation response.
        raise
    except ConsentUnreadableError:
        spend_reply = _spend_refusal_from_mark(
            locals().get("spend_turn"), locals().get("session_id")
        )
        if spend_reply is not None:
            return spend_reply
        # #1816/#1815 Gap 2: the consent boundary refused this turn. Serve the
        # honest refusal, NOT `_extract_degradation_message`'s generic "service
        # unavailable" — nothing is unavailable, and the user did nothing wrong.
        # (The floor renders the same string for turns that reach it; this
        # handler covers the paths where the refusal escapes process_intent.)
        logger.warning("intent_consent_unreadable_1816", session_id=session_id)
        return _create_consent_unreadable_response(
            request_data.get("message", "") if "request_data" in locals() else ""
        )
    except Exception as e:
        # Issue 2547 (Arch, mail 01M998E8N3): a spending-limit refusal is never answered
        # with the generic line. The safety net behind process_intent's own handling.
        spend_reply = _spend_refusal_from_mark(
            locals().get("spend_turn"), locals().get("session_id")
        )
        if spend_reply is not None:
            return spend_reply
        # Pattern-007: Graceful degradation - return 200 with user-friendly message
        logger.error(f"Intent route error: {str(e)}", exc_info=True)

        # Extract user-friendly degradation message from exception
        degradation_msg = _extract_degradation_message(e)

        # Return structured IntentResponse instead of 500 error
        return _create_degradation_response(
            request_data.get("message", "") if "request_data" in locals() else "",
            degradation_msg,
        )
