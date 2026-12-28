"""Settings handlers for chat (issue 2580, step 3): a setting the person asks Piper to remember.

Arch's sorting note (issue comment 7841696996), group B: setting the timezone, forgetting or
setting the remembered "clear" preference, and setting or reading the default repository, with the
default-repo validators only those handlers read. Moved out of ``services/intent/intent_service.py``
without a change to any body: each function here was an ``IntentService`` method, and the method
is now a one-line delegator that passes itself as ``svc``. A function reads from ``svc`` only what
the method read from ``self``.

For a test: the names imported below are bound here at import. To replace one for these
handlers, patch it on this module (``services.intent_service.handlers.settings``), not on the chat
module (Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, List, Optional

from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingResult
from services.intent_service.chat_helpers import _principal_from_intent

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


async def _validate_default_repo_for_account(
    svc: "IntentService", full_name: str, user_id: Any
) -> str:
    """#2230: check ``full_name`` against the user's own GitHub account.

    Returns ``exists`` / ``not_found`` / ``no_access`` / ``no_credential`` / ``not_checked``.
    Only a 200 writes, a 404 is ``not_found``, a 401 ``no_access``; a 403, any other status,
    a network error or an exception is ``not_checked`` (#2151: a failed read is never "not found").
    """
    try:
        from services.infrastructure.github_repo_validator import (
            validate_github_repo_for_account,
        )

        result = await validate_github_repo_for_account(
            full_name, str(user_id) if user_id else None
        )
    except (
        Exception
    ) as e:  # silent-ok: logged; the caller answers "couldn't check" and writes nothing
        svc.logger.warning("default_repo_validation_failed", error=str(e), exc_info=True)
        return "not_checked"
    if not result.validated:
        return "no_credential" if result.not_checked_reason == "no_credential" else "not_checked"
    if result.status_code == 200:
        return "exists"
    if result.status_code == 404:  # also a private repo the token can't see
        return "not_found"
    if result.status_code == 401:
        return "no_access"
    # 403 is not_checked: a rate limit and a permission failure look the same here.
    return "not_checked"  # 403, any other status: never read as not found


def _default_repo_not_written_result(
    svc: "IntentService", outcome: str, full_name: str, workflow_id: str
) -> IntentProcessingResult:
    """#2230: the reply when validation stopped the write (nothing was changed)."""
    if outcome == "not_found":
        message = (
            f"I couldn't find {full_name} on GitHub, so I haven't changed your default. "
            "Check the spelling and say it again as owner/name."
        )
    elif outcome == "no_access":
        # CXO 2026-10-30 17:4x: a 401 is the connection, not the repo (Arch's
        # classification: a failed sign-in is a failed read). The earlier
        # "can't see <repo>" line is retired; nothing in the validator can
        # honestly produce it.
        message = (
            f"GitHub no longer accepts your connection, so I couldn't check {full_name} "
            "and haven't changed your default. Open Settings \u2192 Integrations and choose "
            "Reconnect with GitHub."
        )
    elif outcome == "no_credential":
        message = (
            f"I can't check {full_name} from here, so I haven't changed your default. "
            "Set it in Settings \u2192 Integrations \u2192 GitHub."
        )
    else:
        message = (
            f"I couldn't check {full_name} just now, so I haven't changed your default. "
            "Try again in a moment."
        )
    intent_data = {
        "category": "query",
        "action": "set_default_repo",
        "context": {"error": f"repo_{outcome}"},
        "validation_outcome": outcome,
    }
    if outcome == "not_checked":
        return IntentProcessingResult(
            success=False,
            message=message,
            intent_data=intent_data,
            workflow_id=workflow_id,
            error="default repo validation did not run",
            error_type="set_default_repo_validation_unavailable",
        )
    return IntentProcessingResult(
        success=True,
        message=message,
        intent_data=intent_data,
        workflow_id=workflow_id,
        requires_clarification=True,
    )


# CXO's words (mail 01MAX8S1DVT9S4WVN48DJ0VRSX). A statement, not a question: no
# pending question is armed, so nothing here invites an answer Piper could not read
# (Arch, mail 01MAX8GP179CGNS05ZD39M46P0). The example names neither repository:
# code does not pick which one was meant (ADR-080).
SEVERAL_REPOSITORIES_LINE = (
    "I see {count} repositories in that: {named}. I haven't changed your default. "
    'Tell me which one it should be, like "set my default repo to owner/name".'
)
_COUNT_WORDS = {2: "two", 3: "three", 4: "four", 5: "five"}


def two_repositories_line(named: List[str]) -> str:
    """Issue 2875: the repositories as typed, comma separated, the last with "and"."""
    quoted = [f'"{n}"' for n in named]
    listed = ", ".join(quoted[:-1]) + " and " + quoted[-1]
    return SEVERAL_REPOSITORIES_LINE.format(
        count=_COUNT_WORDS.get(len(named), str(len(named))), named=listed
    )


def _owner_name_tokens(message: str) -> List[str]:
    """Every different ``owner/name`` in ``message``, as typed and in order, that
    ``parse_full_name`` accepts. A closed check on each word: split on spaces, strip
    the punctuation around it, one ``/``. No pattern."""
    from services.integrations.github.repo_resolver import parse_full_name

    found: List[str] = []
    for word in message.split():
        token = word.strip(".,;:!?\"'`()[]<>*")
        if token.count("/") != 1:
            continue
        try:
            parse_full_name(token)
        except ValueError:
            continue
        if token.lower() not in [f.lower() for f in found]:
            found.append(token)
    return found


async def handle_set_default_repo(
    svc: "IntentService", intent: Intent, workflow_id: str
) -> IntentProcessingResult:
    """Handle conversational "set my default repo to owner/name" (RECONNECT #1327).

    The conversational counterpart to the GUI default-repo setting. Persists the
    repo as THIS user's default in the DB-backed ``connector_configs`` store
    (ADR-070 D4) — the SAME key ``repo_resolver.resolve_repo`` reads at path 3
    (``_resolve_from_user_default``), so the value round-trips into every
    repo-resolving handler.

    Setting the default is a PREFERENCE, independent of the GitHub OAuth binding:
    it must work whether or not GitHub is connected (the value is consumed later by
    ``resolve_repo``), so this handler does NOT construct a GitHub router/connector
    and does NOT gate on connection state.

    Validation mirrors the close/reopen handlers' issue-number parse: the
    ``owner/name`` token is parsed out of ``original_message`` and validated with
    ``parse_full_name``. A bad shape yields a graceful chat nudge — never an
    exception.
    """
    import re

    svc.logger.info("Processing set-default-repo query")

    from services.integrations.github.repo_resolver import parse_full_name

    original_message = intent.original_message or intent.context.get(
        "original_message", ""
    )  # 1898: the inversion sets the top-level field only
    _user_id = _principal_from_intent(intent)

    _GRACEFUL_BAD_SHAPE = (
        "That doesn't look like an `owner/name` repo — try e.g. "
        "`set my default repo to mediajunkie/piper-morgan-product`."
    )

    def _bad_shape_result() -> IntentProcessingResult:
        return IntentProcessingResult(
            success=True,
            message=_GRACEFUL_BAD_SHAPE,
            intent_data={
                "category": "query",
                "action": "set_default_repo",
                "context": {"error": "invalid_repo_shape"},
            },
            workflow_id=workflow_id,
            requires_clarification=True,
        )

    # Find a candidate owner/name token in the message, then validate it strictly
    # with parse_full_name (the same validator resolve_repo trusts). The candidate
    # regex is permissive; parse_full_name is the authority on shape.
    candidate_match = re.search(r"[\w.\-]+/[\w.\-]+", original_message)
    # Issue 2875: "change my default repo from a/b to a/c" wrote a/b, the repository
    # the person is leaving. Two different owner/name tokens: ask, write nothing.
    # Nothing here reads which one was meant (Arch: no new reader pattern).
    named = _owner_name_tokens(original_message)
    if len(named) > 1:
        return IntentProcessingResult(
            success=True,
            message=two_repositories_line(named),
            intent_data={
                "category": "query",
                "action": "set_default_repo",
                "context": {"error": "several_repositories_named", "named": named},
            },
            workflow_id=workflow_id,
            requires_clarification=True,
        )
    if not candidate_match:
        # 1944 (PM live 2026-10-05): "my default repo should be
        # test-piper-morgan" — a bare name the user already registered.
        # Look it up in their own repo registry before giving up; this
        # is a lookup against their data, not a new phrase pattern.
        resolved = await svc._resolve_bare_repo_name(original_message, _user_id)
        if resolved is None:
            return _bad_shape_result()
        if isinstance(resolved, IntentProcessingResult):
            return resolved
        candidate = resolved
    else:
        candidate = candidate_match.group(0)
    try:
        owner, name = parse_full_name(candidate)
    except ValueError:
        return _bad_shape_result()

    full_name = f"{owner}/{name}"

    # #2230: the gate is the consent, and the value must be a repo this account can see.
    # A failed read never stands in for "not found" (#2151).
    outcome = await svc._validate_default_repo_for_account(full_name, _user_id)
    if outcome != "exists":
        return svc._default_repo_not_written_result(outcome, full_name, workflow_id)

    try:
        from services.connectors.config_service import ConnectorConfigService
        from services.database.session_factory import AsyncSessionFactory

        # session_scope() commits on clean exit (#1193), and set_default_repo
        # flushes-not-commits (caller owns the txn) — so the write persists here.
        async with AsyncSessionFactory.session_scope() as session:
            # #2205: the user said it in chat, so source "user".
            await ConnectorConfigService(session).set_default_repo(
                _user_id, full_name, source="user"
            )

        return IntentProcessingResult(
            success=True,
            message=(
                f"Done — your default repo is now **{full_name}**. "
                "I'll use it whenever you don't name a repo explicitly."
            ),
            intent_data={
                "category": "query",
                "action": "set_default_repo",
                "context": {"default_repo": full_name},
                "validation_outcome": "exists",
            },
            workflow_id=workflow_id,
        )
    except Exception as e:  # silent-ok: #1423 — top-level handler boundary; a FAILED WRITE must never report success=True — honest error result (success=False + error/error_type) with traceback
        svc.logger.error(f"Failed to set default repo: {e}", exc_info=True)
        return IntentProcessingResult(
            success=False,
            message=(
                "I wasn't able to save your default repo just now. " "Please try again in a moment."
            ),
            intent_data={
                "category": "query",
                "action": "set_default_repo",
                "context": {"error": str(e)},
            },
            workflow_id=workflow_id,
            error=str(e),
            error_type="set_default_repo_error",
        )


async def _resolve_bare_repo_name(
    svc: "IntentService", original_message: str, user_id: Optional[str]
):
    """1944: a default-repo ask that names a repo WITHOUT its owner
    ("...should be test-piper-morgan"). Resolve it against the user's
    own registered repositories: exactly one whose name (or full name)
    matches → that ``owner/name``; several → a result naming them;
    none, or no registry → None (the caller keeps its owner/name nudge).
    A registry failure is None too — never a crash on a preference ask."""
    import re

    m = re.search(
        r"(?:\bto|\bbe|\bis|\buse|=)\s+[\"'`]?([A-Za-z0-9][\w.\-]*)[\"'`]?\s*[.!]?\s*$",
        original_message,
        re.IGNORECASE,
    )
    if not m or not user_id:
        return None
    token = m.group(1).lower()
    if token in {"default", "repo", "repository", "it", "that", "this"}:
        return None
    hits = await svc._bare_repo_hits(user_id, token)
    if hits is None:
        return None
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        names = ", ".join(f"`{h}`" for h in hits)
        return IntentProcessingResult(
            success=True,
            message=(
                f"You have more than one registered repo called '{m.group(1)}': {names}. "
                "Tell me which one with its owner, e.g. "
                f"`set my default repo to {hits[0]}`."
            ),
            intent_data={
                "category": "query",
                "action": "set_default_repo",
                "context": {"error": "ambiguous_repo_name", "candidates": hits},
            },
            workflow_id=None,
            requires_clarification=True,
        )
    return None


async def handle_change_remembered_preference(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """#955: forget or set the person's remembered "clear" preference
    (``preference_change``; Arch 11-08 07:33, CXO 11-07 18:03 and 11-08 08:09)."""
    from services.intent_service.preference_change import change_remembered_preference

    outcome = await change_remembered_preference(
        intent,
        _principal_from_intent(intent),
        session_id=session_id,
        offer_service=getattr(svc, "workflow_offer_service", None),
    )
    armed = bool(outcome.get("armed"))
    return IntentProcessingResult(
        success=outcome["outcome"] not in ("failed", "unreadable", "no_principal"),
        message=outcome["message"],
        intent_data={
            "category": "query",
            "action": intent.action,
            "preference_change": outcome["outcome"],
            **({"preference_forget_pick_pending": True} if armed else {}),
        },
        workflow_id=workflow_id,
        requires_clarification=armed,
    )


async def handle_set_timezone(
    svc: "IntentService", intent: Intent, workflow_id: str
) -> IntentProcessingResult:
    """Handle conversational "set my timezone to Helsinki" / "... to Europe/Helsinki" (#1876).

    ``UserPreferenceManager.set_reminder_timezone`` (#1574's store) had ZERO
    callers before #1876 — no Settings page, no API route, no chat action —
    so every clock face (#1576) rendered on ``DEFAULT_USER_TIMEZONE`` for
    everyone. This is the chat-action leg; the other two are the Settings
    page and ``PUT /api/v1/preferences/timezone``.

    Resolution goes through the ONE shared resolver
    (``services.utils.datetime_utils.resolve_timezone_token``) so the chat
    action and the Settings page can never disagree about what counts as a
    valid or ambiguous zone. A bare city that maps to more than one IANA
    zone is NEVER guessed — the honest ask names every candidate (the
    no-guess floor rule). A city with no match at all gets the same honest
    ask, naming nothing and asking for the region.

    Candidate extraction mirrors #1327's set_default_repo: a permissive
    regex finds a candidate token; ``resolve_timezone_token`` is the sole
    authority on whether it names a real, unambiguous zone.
    """
    import re

    svc.logger.info("Processing set-timezone query")

    from services.utils.datetime_utils import (
        format_user_time,
        now_in_zone,
        resolve_timezone_token,
    )

    original_message = intent.original_message or intent.context.get(
        "original_message", ""
    )  # 1898: the inversion sets the top-level field only
    _user_id = _principal_from_intent(intent)

    def _honest_result(message: str) -> IntentProcessingResult:
        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": "query",
                "action": "set_timezone",
                "context": {"error": "unresolved_timezone_token"},
            },
            workflow_id=workflow_id,
            requires_clarification=True,
        )

    # An explicit "Continent/City" token wins if present; otherwise take
    # whatever follows the last to/as/is in the message. Permissive on
    # purpose — resolve_timezone_token is the authority on shape.
    iana_match = re.search(r"\b[A-Za-z][\w+\-]*(?:/[\w+\-]+)+\b", original_message)
    if iana_match:
        candidate = iana_match.group(0)
    else:
        token_match = re.search(
            r"\b(?:to|as|is)\s+([A-Za-z][\w\-]*(?:[ \t]+[A-Za-z][\w\-]*)*)\s*[.!?]?\s*$",
            original_message,
            re.IGNORECASE,
        )
        candidate = token_match.group(1).strip() if token_match else ""

    if not candidate:
        return _honest_result(
            "I didn't catch a timezone in that — try e.g. "
            '"set my timezone to Europe/Helsinki" or "... to Helsinki".'
        )

    zone, candidates = resolve_timezone_token(candidate)

    if zone is None and not candidates:
        return _honest_result(
            f'I don\'t know a timezone called "{candidate}" — try a city or '
            'zone name, e.g. "Helsinki", "Pacific time" or "Europe/Helsinki".'
        )
    if zone is None:  # ambiguous: 2+ zones share that city-name segment
        options = ", ".join(candidates)
        return _honest_result(
            f'"{candidate}" matches more than one timezone — did you mean '
            f"{options}? Tell me which."
        )

    try:
        from uuid import UUID

        from services.domain.user_preference_manager import UserPreferenceManager

        # set_reminder_timezone is UUID-typed; _principal_from_intent's
        # value is ALWAYS the stamped session principal in production (a
        # valid UUID string — see process_intent's user_id stamping), so
        # this conversion should never fail on a real chat turn. If it
        # somehow does (no principal, or a non-UUID system/test id), that
        # is caught below and reported honestly rather than silently
        # writing to an unscoped/global preference slot.
        await UserPreferenceManager().set_reminder_timezone(UUID(str(_user_id)), zone)

        face = format_user_time(now_in_zone(zone), zone)
        return IntentProcessingResult(
            success=True,
            message=f"Done — your clock is **{zone}** (now {face}).",
            intent_data={
                "category": "query",
                "action": "set_timezone",
                "context": {"timezone": zone},
            },
            workflow_id=workflow_id,
        )
    except Exception as e:  # silent-ok: #1423 — top-level handler boundary; a FAILED WRITE must never report success=True — honest error result (success=False + error/error_type) with traceback
        svc.logger.error(f"Failed to set timezone: {e}", exc_info=True)
        return IntentProcessingResult(
            success=False,
            message=(
                "I wasn't able to save your timezone just now. " "Please try again in a moment."
            ),
            intent_data={
                "category": "query",
                "action": "set_timezone",
                "context": {"error": str(e)},
            },
            workflow_id=workflow_id,
            error=str(e),
            error_type="set_timezone_error",
        )


async def handle_get_default_repo(
    svc: "IntentService", intent: Intent, workflow_id: str
) -> IntentProcessingResult:
    """Handle conversational "what's my default repo?" (RECONNECT #1327 build #2).

    The READ counterpart to ``_handle_set_default_repo``. PM UAT (2026-06-30):
    asked "what is my default repo again?", Piper floored honestly ("I don't have
    it in the context I have") — correct per the no-guess floor rule, but unhelpful,
    because the default IS persisted in the DB-backed ``connector_configs`` store
    (ADR-070 D4). This handler reads it via ``ConnectorConfigService.get_default_repo``
    — the SAME key the set handler writes and ``repo_resolver.resolve_repo`` reads at
    path 3 (``_resolve_from_user_default``) — and reports it.

    Reading the default is a PREFERENCE read, independent of the GitHub OAuth
    binding: it must work whether or not GitHub is connected (the value is a stored
    string), so this handler does NOT construct a GitHub router/connector and does
    NOT gate on connection state. When no default is set it returns a graceful,
    helpful nudge telling the user how to set one — never an exception.
    """
    svc.logger.info("Processing get-default-repo query")

    _user_id = _principal_from_intent(intent)

    try:
        from services.connectors.config_service import ConnectorConfigService
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope() as session:
            repo = await ConnectorConfigService(session).get_default_repo(_user_id)

        if repo:
            return IntentProcessingResult(
                success=True,
                message=(
                    f"Your default repo is **{repo}**. "
                    "I use it whenever you don't name a repo explicitly."
                ),
                intent_data={
                    "category": "query",
                    "action": "get_default_repo",
                    "context": {"default_repo": repo},
                },
                workflow_id=workflow_id,
            )

        return IntentProcessingResult(
            success=True,
            message=(
                "You haven't set a default repo yet — tell me "
                "`set my default repo to owner/name` "
                "(e.g. `mediajunkie/piper-morgan-product`) and I'll remember it."
            ),
            intent_data={
                "category": "query",
                "action": "get_default_repo",
                "context": {"default_repo": None},
            },
            workflow_id=workflow_id,
        )
    except Exception as e:  # silent-ok: #1423 — top-level handler boundary; failure now returns an honest error result (success=False + error/error_type) with traceback instead of success=True
        svc.logger.error(f"Failed to get default repo: {e}", exc_info=True)
        return IntentProcessingResult(
            success=False,
            message=(
                "I wasn't able to look up your default repo just now. "
                "Please try again in a moment."
            ),
            intent_data={
                "category": "query",
                "action": "get_default_repo",
                "context": {"error": str(e)},
            },
            workflow_id=workflow_id,
            error=str(e),
            error_type="get_default_repo_error",
        )
