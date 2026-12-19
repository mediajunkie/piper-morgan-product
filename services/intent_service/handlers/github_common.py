"""GitHub helpers that more than one GitHub handlers module reads (issue 2580, step 3).

Arch's sorting note (issue comment 7841696996) puts a helper here when the issue handlers, the list
handlers and the chat module all read it. Moved out of ``services/intent/intent_service.py``
without a change to any body: each function here was an ``IntentService`` method, and the method is
now a one-line delegator that passes itself as ``svc``. A helper reads from ``svc`` only what the
method read from ``self``, and its readers still reach it through the method.
The exception is a module-level function of the chat module (``_is_pr_item``): it moves here
whole, with no delegator, and its importers import it from here.

For a test: the names imported below are bound here at import. To replace one for these helpers,
patch it on this module (``services.intent_service.handlers.github_common``), not on the chat
module (Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict

from services.intent.intent_service import IntentProcessingResult
from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


def _github_list_read_failed(
    svc: "IntentService", rf, action: str, noun: str
) -> "IntentProcessingResult":
    """#1524: a GitHub list read that did not happen, said as that, never as "none".

    ``no_repository`` gets the REPO_UNRESOLVED words as an imperative, not a
    question: an unarmed question site is refused by the #1730 Gap-2 ratchet
    (the #2113 precedent). Anything else names the repo when known and says the
    read failed (the #2119 sentence, scoped to the list asked for)."""
    from services.mcp.consumer.connector import DegradationReason

    if rf.reason is DegradationReason.REPO_UNRESOLVED:
        message = (
            "I couldn't tell which repository you mean. Name one (e.g. `owner/name`), "
            "link a repo to your project, or set a default repo."
        )
    elif rf.reason is None and rf.detail == "no_credential":
        # #2151 (Arch 10-24 07:55): no_credential now means never connected.
        message = (
            "GitHub isn't connected yet. Connect it in Settings → Integrations, "
            f"and I can list its {noun}."
        )
    else:  # issue 2681: a stale grant gets the reconnect line, as on every GitHub ask
        message = rf.reconnect_line() or (
            f"I couldn't read {rf.repo or 'the repository'} with this account's GitHub "
            f"connection, so I can't list its {noun} yet."
        )
    svc.logger.warning(
        "github_list_read_failed", action=action, reason=rf.reason_code, detail=rf.detail
    )
    return IntentProcessingResult(
        success=False,
        message=message,
        intent_data={
            "category": "query",
            "action": action,
            "context": {"read_failed": rf.reason_code, "detail": rf.detail},
            # #2280: never connected is NOT_CONNECTED. Every other branch (repo
            # unresolved, a read that failed) is a connector degrade, so DEGRADED
            # (Arch 2026-11-05 13:15). An unmarked False is a real handler failure.
            NOT_PERFORMED_KEY: (
                NotPerformed.NOT_CONNECTED
                if rf.reason is None and rf.detail == "no_credential"
                else NotPerformed.DEGRADED
            ),
        },
    )


def _is_pr_item(item: Dict[str, Any]) -> bool:
    """A mixed open-issues item is a PR. #2151: ``list_github_issues_direct`` and the
    spatial read set ``is_pull_request``; a raw API item carries ``pull_request``.
    Filtering on ``pull_request`` alone made the native path see zero PRs."""
    return bool(item.get("is_pull_request") or item.get("pull_request"))
