"""Local-git handler for chat (issue 2580, step 3): the "what branch am I on?" read.

Arch's sorting note (issue comment 7841696996), group B: the server's working-tree status is not
GitHub, so it does not join the GitHub modules. Moved out of ``services/intent/intent_service.py``
without a change to the body: the function here was an ``IntentService`` method, and the method is
now a one-line delegator that passes itself as ``svc``. The handler reads from ``svc`` only what
the method read from ``self``.

For a test: the names imported below are bound here at import. To replace one for this handler,
patch it on this module (``services.intent_service.handlers.local_git``), not on the chat module
(Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from services.domain.models import Intent
from services.intent.intent_service import LOCAL_GIT_DECLINE_LINE, IntentProcessingResult

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


async def handle_local_git_status_query(
    svc: "IntentService", intent: Intent, workflow_id: str
) -> IntentProcessingResult:
    """Handle local-git status queries (Issue #1044).

    Returns the server's working-tree state: current branch, dirty/clean,
    ahead/behind from upstream. Distinct from #1040 list_branches_query
    which targets GitHub-remote branches via REST.

    Per Pattern-073 discipline: returns verification-bounded observations.
    Errors (not a git repo, GitPython missing) surface as structured
    states with honest messaging rather than fake-OK assertions.
    """
    svc.logger.info("Processing local-git status query")
    from services.infrastructure.deployment import is_hosted_deployment
    from services.integrations.local_git import LocalGitInspector
    from services.integrations.local_git.inspector import LocalGitStatus

    # #2151 (CXO + Arch 10-23): on a hosted server this read would be the SERVER's
    # working tree presented as the user's (a substituted read), so it declines by
    # the deployment signal, never by probing for a tree. A local install whose
    # read fails gets the same plain decline, not the raw error string.
    hosted = is_hosted_deployment()
    status = LocalGitStatus(error="hosted") if hosted else LocalGitInspector().get_status()

    if hosted or status.error:
        if not hosted:
            svc.logger.info("local_git_status_unreadable", error=status.error)
        return IntentProcessingResult(
            success=True,
            message=LOCAL_GIT_DECLINE_LINE,
            intent_data={
                "category": "query",
                "action": "local_git_status_query",
                "context": {
                    "declined": "hosted" if hosted else "unreadable",
                    **({} if hosted else {"error": status.error}),
                },
            },
            workflow_id=workflow_id,
            requires_clarification=False,
            clarification_type=None,
        )

    parts = [f"You're on **`{status.current_branch}`**"]

    if status.upstream:
        parts.append(f"tracking `{status.upstream}`")

    # Working-tree state — verification-bounded phrasing
    if status.is_clean is True:
        parts.append("with a clean working tree")
    elif status.is_clean is False:
        uncommitted_str = (
            f"{status.uncommitted_files_count} uncommitted file(s)"
            if status.uncommitted_files_count is not None
            else "uncommitted changes"
        )
        untracked_str = ""
        if status.untracked_files_count and status.untracked_files_count > 0:
            untracked_str = f" + {status.untracked_files_count} untracked"
        parts.append(f"with {uncommitted_str}{untracked_str}")
    # else: is_clean is None — we couldn't determine; omit the claim

    message = ", ".join(parts) + "."

    # Ahead/behind on a second line if available
    if status.commits_ahead is not None and status.commits_behind is not None:
        if status.commits_ahead > 0 or status.commits_behind > 0:
            ab_parts = []
            if status.commits_ahead > 0:
                ab_parts.append(f"{status.commits_ahead} ahead")
            if status.commits_behind > 0:
                ab_parts.append(f"{status.commits_behind} behind")
            message += f"\n\n📊 {' / '.join(ab_parts)} from `{status.upstream}`."
        else:
            message += f"\n\nIn sync with `{status.upstream}`."

    return IntentProcessingResult(
        success=True,
        message=message,
        intent_data={
            "category": "query",
            "action": "local_git_status_query",
            "context": {
                "current_branch": status.current_branch,
                "is_clean": status.is_clean,
                "uncommitted": status.uncommitted_files_count,
                "untracked": status.untracked_files_count,
                "ahead": status.commits_ahead,
                "behind": status.commits_behind,
                "upstream": status.upstream,
            },
        },
        workflow_id=workflow_id,
        requires_clarification=False,
        clarification_type=None,
    )
