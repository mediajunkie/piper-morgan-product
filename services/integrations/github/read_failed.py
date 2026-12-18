"""One exception for "a GitHub read that did not happen" (#1965, #2128, #1524; unified by
Arch's ruling of 2026-10-22).

Raised by the adapter's reads (strict and list), propagated by the router, caught by the
handlers that would otherwise report "none" or a zero. ``[]`` from a list read means the
repo answered and has none; this exception means it did not answer for us.

``reason`` is the connector taxonomy (``DegradationReason``), one taxonomy for every
GitHub failure, so "re-authorize", "not found" and "down" stay distinct downstream:

| condition                          | reason                        |
|------------------------------------|-------------------------------|
| no repository resolved             | ``REPO_UNRESOLVED``           |
| no response, or a transport error  | ``UNREACHABLE``               |
| an HTTP status                     | ``_reason_for_status`` (#1965) |
| no credential for the account      | ``None`` (CXO: no credential is not "not connected") |
| anything else                      | ``None`` (unclassified)       |

``repo`` (``owner/name``) is for the sentence the person reads; ``detail`` is a short code
or exception type name for the log. Neither ever carries a token or response text.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:  # the connector package imports the adapter, which imports this module
    from services.mcp.consumer.connector import DegradationReason


class GitHubReadFailed(Exception):
    """A GitHub read that did not happen."""

    def __init__(
        self,
        message: str = "",
        reason: Optional["DegradationReason"] = None,
        *,
        repo: Optional[str] = None,
        detail: Optional[str] = None,
    ):
        super().__init__(message or detail or "GitHub read failed")
        self.reason = reason
        self.repo = repo
        self.detail = detail

    @property
    def reason_code(self) -> str:
        """``reason.value`` or ``"unclassified"``: what ``intent_data`` and logs carry."""
        return self.reason.value if self.reason is not None else "unclassified"

    def reconnect_line(self) -> Optional[str]:
        """Issue 2681: the reconnect line when this read failed on a stale grant, else
        None. The words live with the other GitHub lines (``github_read_failed_way_on``);
        the import is local because the adapter imports this module."""
        from services.mcp.consumer.github_adapter import github_read_failed_way_on

        return github_read_failed_way_on(self)

    def gate_stale_line(self, verb: str, *, cutover: bool) -> str:
        """Issue 2682: the line for an ask stopped at the availability gate on a stale
        grant. With ``cutover`` (a read ask) and a grant whose detail is ``cutover``, the
        line every list ask gives that account (CXO 12-17: word for word, no verb tail).
        Otherwise the verb-tailed sentence CXO passed on 10-24, unchanged.

        The caller decides read or write by ``_GITHUB_WRITE_GATE_ACTIONS`` (Arch 12-17):
        that is a deny-list, so a new gate caller gets the read line by default. The same
        set decides "Nothing was changed", so a new write action missing from it is wrong
        in two places; add it there."""
        from services.mcp.consumer.github_app_grant import REASON_CUTOVER

        line = self.reconnect_line() if cutover and self.detail == REASON_CUTOVER else None
        return line or (
            "Your GitHub connection isn't working anymore. Reconnect it in Settings → "
            f"Integrations, and I can {verb}."
        )


def from_degradation(credential, *, repo: Optional[str] = None) -> GitHubReadFailed:
    """Issue 2682 (Arch 12-17): the one mapping from a resolver degrade to a failed read,
    used by the availability gate and by the read, so the two never describe one account
    differently. A classic grant met after the move to the GitHub app keeps its ``cutover``
    detail (issue 2681); every other failed credential keeps the reason's own name.
    CONNECT_REQUIRED is the caller's to handle first: it is not a failed read."""
    from services.mcp.consumer.connector import DegradationReason
    from services.mcp.consumer.github_app_grant import REASON_CUTOVER

    cutover = (
        credential.reason is DegradationReason.STALE_TOKEN
        and getattr(credential, "detail", None) == REASON_CUTOVER
    )
    return GitHubReadFailed(
        "the account's GitHub credential failed",
        credential.reason,
        repo=repo,
        detail=REASON_CUTOVER if cutover else credential.reason.value,
    )


def transport_reason(exc: BaseException) -> Optional["DegradationReason"]:
    """UNREACHABLE for a transport fault (timeout, connection, OS error); None otherwise."""
    import aiohttp

    from services.mcp.consumer.connector import DegradationReason

    transport = (asyncio.TimeoutError, TimeoutError, OSError, aiohttp.ClientError)
    return DegradationReason.UNREACHABLE if isinstance(exc, transport) else None


def repo_unresolved() -> GitHubReadFailed:
    """No repository resolved for the read (REPO_UNRESOLVED). A factory so callers
    need not import the connector package (the import cycle above)."""
    from services.mcp.consumer.connector import DegradationReason

    return GitHubReadFailed(
        "no repository resolved", DegradationReason.REPO_UNRESOLVED, detail="no_repository"
    )
