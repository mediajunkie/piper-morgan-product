"""Issue 2701 (Arch 12-17): one helper for "this GitHub connection is KNOWN to need
reconnecting", asked before a write's draft or confirm is offered.

A person is never walked through a draft, or asked yes/no, for a write that cannot be
saved. The helper asks the credential resolver directly (no router: a router built per
ask opens a session, issue 1279) and maps a degrade with ``from_degradation``, the
mapping the availability gate and the reads use, so its reply cannot differ from the
gate's. Only a stale grant answers (a cutover is one). Everything else returns None and
the caller goes on as before: a check that breaks, an unreachable or misconfigured
store, and a never-connected account (drafting needs no connector, issue 1510).
"""

from typing import Any, Optional


async def known_reconnect_reply(svc: Any, user_id: Any, action: str, verb: str) -> Optional[Any]:
    """The gate's own reply (``IntentService._github_gate_failed``) when ``user_id``'s
    GitHub grant is stale, else None. ``action`` and ``verb`` are the gate's: for create,
    ``"create_issue"`` and ``"create that issue"``."""
    if not user_id:
        return None
    from services.integrations.github.read_failed import from_degradation
    from services.mcp.consumer.connector import DegradationReason, DegradationResponse
    from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

    try:
        credential = await GitHubMCPSpatialAdapter().resolve_credential(str(user_id))
    except Exception:  # silent-ok: issue 2701, a check that breaks leaves the draft or confirm as it was; the write's own gate still checks (logged)
        svc.logger.warning("known_reconnect_check_failed", action=action, exc_info=True)
        return None
    if not isinstance(credential, DegradationResponse):
        return None
    if credential.reason is not DegradationReason.STALE_TOKEN:
        return None
    return svc._github_gate_failed(from_degradation(credential), action, verb)
