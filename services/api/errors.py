from typing import Any, Dict

from fastapi import HTTPException


class APIError(Exception):
    """Base class for all application-specific API errors."""

    def __init__(self, status_code: int, error_code: str, details: Dict[str, Any] = None):
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}
        super().__init__(f"API Error [{error_code}]")


class UserFacingHTTPException(HTTPException):
    """An HTTP error whose detail is vetted product copy: the app's error handler keeps
    it for a 5xx instead of masking it (#2154).

    Use it only where the detail is a fixed line the CXO has worded. A detail built from
    an exception's text, a path or a name stays a plain ``HTTPException``, which the
    handler masks (issue 2428 pins this for the setup routes).

    Lives here, beside ``APIError``, so a ``services/`` gate can raise it without a
    ``services`` -> ``web`` import (Arch, issue 2429); ``web.api.exceptions`` re-exports
    it. The guard in ``tests/unit/web/test_setup_lines_reach_the_page_2428.py`` reads
    every ``UserFacingHTTPException(...)`` call under ``web/`` and ``services/`` and
    refuses an import that renames it."""

    user_facing = True


# --- The three "couldn't be checked" lines (CXO, mail 01M8785ZVZ; issue 2429) ---
# One constant per line. "Nothing was changed." is a claim about behaviour: every site
# that says it refuses before any write, pinned in
# tests/unit/web/test_couldnt_be_checked_lines_2429.py.

SESSION_COULD_NOT_BE_CHECKED_MESSAGE = (
    "Your session couldn't be checked just now. Nothing was changed. "
    "Try again in a moment; if it keeps failing, tell us."
)
ADMIN_PERMISSIONS_COULD_NOT_BE_CHECKED_MESSAGE = (
    "Admin permissions couldn't be checked just now. Nothing was changed. "
    "Try again in a moment; if it keeps failing, tell us."
)
PERMISSIONS_COULD_NOT_BE_CHECKED_MESSAGE = (
    "Permissions couldn't be checked just now. "
    "Try again in a moment; if it keeps failing, tell us."
)


# --- The sign-in limit's two lines (CXO, mail 01M9NXFTPD, HOST accepting; issue 2646) ---
# The first is the same whether or not an account has the name being tried, and names no
# account. "Up to 15 minutes" is the window in ``services/auth/sign_in_limit.py``; a test
# pins the two together. The second is for the counters' store being out of reach: not
# the person's doing, so it does not send them to wait or reset. Both refusals happen
# before any write.
SIGN_IN_LIMITED_MESSAGE = (
    "Too many sign-in attempts. Nothing was changed. "
    "Wait up to 15 minutes and try again, or reset your password."
)
SIGN_IN_COULD_NOT_BE_CHECKED_MESSAGE = (
    "Piper can't check your sign-in right now. Nothing was changed. " "Try again in a few minutes."
)
# Issue 2653. The 429 is CXO's line (mail 01M9NXFTPD, 2026-12-12). The 503 is Lead's draft
# in the same family, sent to CXO (01M9PR9N8N); swap in CXO's words if they differ.
CODE_TRIES_LIMITED_MESSAGE = "Too many tries with that code. Wait an hour and try again."
CODE_COULD_NOT_BE_CHECKED_MESSAGE = (
    "Piper can't check that code right now. Nothing was changed. Try again in a few minutes."
)


# --- The capacity guard's three refusals (CXO, issue 2431) ---
# One constant per line. Each refusal happens before the route runs, so "Nothing was
# changed." is true for every request it answers (pinned in
# tests/unit/web/test_outage_replies_2431.py). The `error` codes stay in the JSON for code
# and the log, never on screen. `{seconds}` is filled only as
# `RATE_LIMITED_MESSAGE.format(seconds=int(...))`, the one shape the guard allows (Arch,
# mail 01M87EY4N7).

PIPER_CANT_TAKE_REQUESTS_MESSAGE = (
    "Piper can't take requests just now. Nothing was changed. "
    "Try again in a moment; if it keeps failing, tell us."
)
RATE_LIMITED_MESSAGE = (
    "That's more than I can take in a minute. Nothing was changed. "
    "Try again in {seconds} seconds."
)
PIPER_IS_FULL_MESSAGE = (
    "Piper is full right now. Nothing was changed. "
    "Try again in a minute; if it keeps happening, tell us."
)


# --- The 4xx status lines (CXO, issue 2432 comment 7144095698; Arch's ruling, decisions.log
# 2026-11-24 11:50) ---
# An unmarked 4xx answers its status's line; the raiser's own detail goes to the log only.
# A ``UserFacingHTTPException`` with a 4xx status keeps its words. 401 and 404 are not here:
# they keep their own lines in the handler (``web/app.py``). The one place a line is picked
# by status is ``status_line_for``.

BAD_REQUEST_LINE = "I couldn't use that request. Check what you entered and try again."
FORBIDDEN_LINE = "You don't have permission to do that."
METHOD_NOT_ALLOWED_LINE = "That isn't something I can do here."
CONFLICT_LINE = "That conflicts with something that is already there."
GONE_LINE = "That is no longer available."
TOO_LARGE_LINE = "That is too large for me to take."
UNSUPPORTED_TYPE_LINE = "I can't use that kind of file."
# Also the reply to FastAPI's own request validation (``RequestValidationError``).
UNREADABLE_REQUEST_LINE = "I couldn't read that request. Check what you entered and try again."
TOO_MANY_REQUESTS_LINE = "That's more than I can take in a minute. Try again in a moment."
OTHER_CLIENT_ERROR_LINE = "I couldn't do that. Try again; if it keeps failing, tell us."

FOUR_XX_STATUS_LINES: Dict[int, str] = {
    400: BAD_REQUEST_LINE,
    403: FORBIDDEN_LINE,
    405: METHOD_NOT_ALLOWED_LINE,
    409: CONFLICT_LINE,
    410: GONE_LINE,
    413: TOO_LARGE_LINE,
    415: UNSUPPORTED_TYPE_LINE,
    422: UNREADABLE_REQUEST_LINE,
    429: TOO_MANY_REQUESTS_LINE,
}


def status_line_for(status_code: int) -> str:
    """The line an unmarked 4xx answers (never 401 or 404, which the handler words)."""
    return FOUR_XX_STATUS_LINES.get(status_code, OTHER_CLIENT_ERROR_LINE)


# --- Intent Errors ---


class IntentClassificationFailedError(APIError):
    def __init__(self, details: Dict[str, Any] = None):
        super().__init__(500, "INTENT_CLASSIFICATION_FAILED", details)


# --- Integration Errors ---


class SlackAuthFailedError(APIError):
    def __init__(self, details: Dict[str, Any] = None):
        super().__init__(502, "SLACK_AUTH_FAILED", details)


class SlackInitializationError(APIError):
    """Raised when Slack service initialization fails"""

    def __init__(self, details: str):
        super().__init__(503, "SLACK_INIT_FAILED", {"message": details})


# --- Enhanced User Experience Errors ---


class AuthenticationRequiredError(APIError):
    def __init__(self, details: Dict[str, Any] = None):
        super().__init__(401, "AUTHENTICATION_REQUIRED", details)


class PermissionDeniedError(APIError):
    def __init__(self, resource: str = "this resource", details: Dict[str, Any] = None):
        details = details or {}
        details["resource"] = resource
        super().__init__(403, "PERMISSION_DENIED", details)


class ServiceUnavailableError(APIError):
    def __init__(self, service: str = "the service", details: Dict[str, Any] = None):
        details = details or {}
        details["service"] = service
        super().__init__(503, "SERVICE_UNAVAILABLE", details)
