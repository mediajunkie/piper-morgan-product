"""GitHub issue handlers for chat (issue 2580, step 1).

Moved out of ``services/intent/intent_service.py`` without a change to any body: each function here
was an ``IntentService`` method, and the method is now a one-line delegator that passes itself as
``svc``. A handler reads from ``svc`` only what the method read from ``self``.

The typed-number write gate (issues 2459 and 2460) lives in these functions unchanged.
"""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence, Tuple
from uuid import UUID

from services.domain.models import Intent
from services.intent.intent_service import (
    _CREATE_ISSUE_ACTIONS,
    _LIST_ISSUES_APPLIED_KEYS,
    _MAX_LIST_COUNT,
    _MAX_LIST_QUALIFIER_CHARS,
    GITHUB_NOT_ACCESSIBLE_MESSAGE,
    GITHUB_NOT_ACCESSIBLE_SENTENCE,
    LIST_COUNT_CAP_LINE,
    WRITE_TARGET_CREATE_QUESTION,
    WRITE_TARGET_ISSUE_QUESTION,
    WRITE_TARGET_NO_SESSION_LINE,
    IntentProcessingResult,
    _RepoRouteKwargs,
)
from services.intent_service.chat_helpers import (
    _clarification_truncation_tail,
    _principal_from_intent,
)
from services.intent_service.conversation_context import build_recent_history
from services.intent_service.handlers.github_common import (
    _is_pr_item,
    _router_unapplied_keys,
    _unapplied_sentences,
)
from services.intent_service.issue_write_gate import (
    CLOSE_ISSUE_NUMBER_ASK,
    COMMENT_ISSUE_NUMBER_ASK,
    REOPEN_ISSUE_NUMBER_ASK,
    UPDATE_ISSUE_NUMBER_ASK,
    IssueWriteVerdict,
    gate_issue_write,
    issue_number_arg,
    refusal_line,
    resolve_update_issue_values,
    typed_issue_number,
    update_field_values,
)
from services.intent_service.list_remainder import compose_capped_list
from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed, mark_said_instead
from services.intent_service.reminder_copy import markdown_literal, plain_text
from services.intent_service.shown_issue import (
    LEDGER_UNREADABLE,
    REFERENT_READ_FAILED_LINE,
    CreatedIssueRef,
    choose_issue_referent,
    last_shown_issue,
    record_shown_issues,
)
from services.mcp.consumer.github_adapter import github_degrade_reply
from services.security.consequential_outcomes import (
    github_write_outcome as _github_write_audit_outcome,
)
from services.utils.text_sanitation import display_title
from services.utils.utterance_log import utterance_preview

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


def comment_added_message(issue_number: Any, comment_body: str, url: Optional[str] = None) -> str:
    """The reply after a comment is posted: the issue, the start of the comment, its
    address. Issue 2894 (Web's served read on beta 2bcee90aa4): the comment is the
    person's text and was written bare, so a line starting with a dash became a
    bullet and stars became emphasis. CXO's ruling (mail 01MB244TPV2ZRWJ64T3TCGX94V):
    the echo is a one-line preview, so it is written as one line, escaped. The cut
    to fifty characters comes before the escape, so no mark is cut from its
    backslash. The words are unchanged."""
    preview = comment_body[:50] + "..." if len(comment_body) > 50 else comment_body
    lines = [
        f"Successfully added comment to issue #{issue_number}",
        f"Comment: {markdown_literal(preview)}",
    ]
    if url:
        lines.append(f"{url}")
    return "\n".join(lines)


def _router_list_issue_args(intent) -> Dict[str, Any]:
    """#2186: the live router's list qualifiers for a GitHub issue list read.

    Read from ``context["inversion_args"]`` (the #1943/#1976/#2069 family: the
    router decides meaning, the handler checks permission and does the read).
    Absent on the legacy-classifier path, where every field stays None and the
    read is byte-identical to before.

    Guards: ``milestone`` / ``label`` / ``state`` / ``repo`` must pass the #1976
    honesty guard (``user_said_every_word``: every word of the value occurs in
    the user's message); a value that fails is ignored as if absent. ``state``
    is honoured only as ``open`` or ``closed``. The count arrives as ``count``
    or ``limit`` and is honoured as a positive int up to ``_MAX_LIST_COUNT``.
    A declared qualifier the read can't honour (a state that is neither, a
    count over the cap) lands in ``unhonoured`` so the reply can name it.
    ``repo`` is an ``owner/name`` pair, or ``repo_bare`` when the router gave
    a bare name (the handler resolves that against the user's default repo).
    """
    out: Dict[str, Any] = {
        "repo": None,
        "repo_bare": None,
        "milestone": None,
        "label": None,
        "state": None,
        "count": None,
        "count_capped": None,
        "unhonoured": [],
    }
    args = (intent.context or {}).get("inversion_args")
    if not isinstance(args, dict):
        return out
    from services.onboarding.portfolio_service import user_said_every_word

    message = getattr(intent, "original_message", None) or (intent.context or {}).get(
        "original_message"
    )

    def _said(key: str) -> Optional[str]:
        raw = args.get(key)
        if not isinstance(raw, str) or len(raw) > _MAX_LIST_QUALIFIER_CHARS:
            return None
        return user_said_every_word(raw, message)

    out["milestone"] = _said("milestone")
    out["label"] = _said("label")

    state = _said("state")
    if state is not None:
        if state.lower() in ("open", "closed"):
            out["state"] = state.lower()
        else:
            out["unhonoured"].append(f'state "{markdown_literal(state)}"')

    repo = _said("repo")
    if repo is not None and " " not in repo:
        parts = repo.split("/")
        if len(parts) == 2 and all(parts):
            out["repo"] = repo
        elif len(parts) == 1:
            out["repo_bare"] = repo

    raw_count = args.get("count")
    if raw_count is None:
        raw_count = args.get("limit")
    count: Optional[int] = None
    if isinstance(raw_count, int) and not isinstance(raw_count, bool):
        count = raw_count
    elif isinstance(raw_count, str) and raw_count.strip().isdigit():
        count = int(raw_count.strip())
    if count is not None and count > 0:
        if count <= _MAX_LIST_COUNT:
            out["count"] = count
        else:
            # CXO 12:34: a cap, not a failed filter — show the first 50 and say so.
            out["count"] = _MAX_LIST_COUNT
            out["count_capped"] = count
    # #2186 Open 1: a key this read never consumes is named, never dropped.
    out["unhonoured"].extend(_router_unapplied_keys(intent, _LIST_ISSUES_APPLIED_KEYS))
    return out


async def _issue_write_refusal(
    svc: "IntentService",
    intent: Intent,
    workflow_id: str,
    issue_number: Optional[int],
    plain_ask: str,
    session_id: Optional[str],
    repository: Optional[str] = None,
    *,
    has_free_text_field: bool,
    source_created_head: bool = False,
    field_values: Sequence[str] = (),
) -> Tuple[Optional[IntentProcessingResult], IssueWriteVerdict]:
    """2459: run the issue-write gate for close, reopen and comment. ``(None,
    verdict)``: the number may be written (``verdict.number`` is it). Otherwise
    the handler's existing ask, with that ask's own flags (or the named ask in its
    place, same flags); nothing armed. ``has_free_text_field``: issue 2460's form
    (close/reopen False, comment True)."""
    verdict = await gate_issue_write(
        intent,
        issue_number,
        has_free_text_field=has_free_text_field,
        source_created_head=source_created_head,
        field_values=field_values,
        repository=repository,
        user_id=_principal_from_intent(intent),
        session_id=session_id,
        created_head=svc._issue_referent_from_ledger,
    )
    if verdict.accepted:
        return None, verdict
    return IntentProcessingResult(
        success=False,
        message=refusal_line(verdict, plain_ask),
        intent_data={
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
        },
        workflow_id=workflow_id,
        requires_clarification=True,
    ), verdict


async def _issue_referent_from_ledger(
    svc: "IntentService", user_id: Optional[str], session_id: Optional[str]
) -> Optional[CreatedIssueRef]:
    """#2114: the most recent issue THIS session created, as ``(repository, number)``
    plus, for 2459's newest-wins rule, the time the ledger row was written.

    "Show me that issue" right after "Created issue #22 …" names the issue the
    product just announced; the session's creation ledger (#2095) holds it as
    ``owner/repo#22``. Owner-scoped by construction (D1a): no principal or no
    session → None, no read. A ledger read failure returns ``LEDGER_UNREADABLE``
    (2459): the referent rule then chooses nothing (the caller asks for a number,
    exactly as before) and the issue-write gate accepts no head; never a
    fabricated target.
    """
    if not user_id or not session_id:
        return None
    from services.intent_service.session_activity_read import (
        issue_head,
        issue_head_created_at,
        list_session_activities,
    )

    try:
        activities = await list_session_activities(user_id, session_id)
    except Exception as e:  # silent-ok: logged; the handler falls back to asking for a number
        svc.logger.warning("review_issue_ledger_read_failed", error=str(e))
        # 2459: "unknown", not "nothing created": no referent is chosen over it.
        return LEDGER_UNREADABLE
    head = issue_head(activities)
    if head is None:
        return None
    return CreatedIssueRef(head[0], head[1], issue_head_created_at(activities))


async def handle_review_issue_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """
    Handle "Review issue #X" / "Show me issue #X" query.

    Issue #519: Canonical Query #60 - GitHub Issue Operations
    Fetches and displays details for a specific GitHub issue.

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID

    Returns:
        IntentProcessingResult with issue details or error
    """
    svc.logger.info(f"Processing review issue query: {intent.action}")
    # 2459 (CXO's words): set once the issue to read came from the session (the
    # created head or the last-shown issue), not from the words. A failed read of
    # that referent then says REFERENT_READ_FAILED_LINE.
    _from_referent = False

    try:
        import re

        _user_id = _principal_from_intent(intent)

        # Parse issue number FIRST (graceful ask if missing — no connector call wasted).
        original_message = intent.context.get("original_message", "")
        match = re.search(r"#?(\d+)", original_message)

        # #2114: no number in the words → the referent is the issue this session
        # just created ("Show me that issue." after "Created issue #22 …"), read
        # from the owner-scoped ledger, repo included. No match there → the ask.
        ledger_ref = None
        refused_repo = None if match else svc._last_create_refused_repo(session_id, _user_id)
        if refused_repo:
            # #2205 (CXO's A4 words): "that issue" is the create just refused, so
            # there is nothing to show. An earlier landed create is not the referent.
            return IntentProcessingResult(
                success=False,
                message=(
                    "I couldn't find an issue to show, because the last create in "
                    f"{refused_repo} didn't go through. Give me an issue number, or "
                    "ask me to create it again."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "last_create_refused": True,
                    "repository": refused_repo,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
            )
        if not match:
            # 2459 (Arch's rule 2): the NEWER of the created head (#2114) and the
            # issue the session's last read showed alone. Neither, a newest read
            # that showed several, or an order code can't tell: the ask below.
            ledger_ref = choose_issue_referent(
                await svc._issue_referent_from_ledger(_user_id, session_id),
                last_shown_issue(session_id, _user_id),
            )
            if ledger_ref is not None:
                svc.logger.info(
                    "review_issue_referent_resolved",
                    session_id=session_id,
                    resolved_ref=f"{ledger_ref[0]}#{ledger_ref[1]}",
                )

        if match:
            issue_number = int(match.group(1))
        elif ledger_ref is not None:
            issue_number = ledger_ref[1]
            _from_referent = True
        else:
            return IntentProcessingResult(
                success=False,
                message="I couldn't find an issue number in your request. Please specify an issue number (e.g., 'show me issue #123').",
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
            )

        # Optional explicit repo from "issue #N in owner/name" → threaded into resolve_repo;
        # a ledger-resolved referent carries its repo (#2114).
        explicit_repo: Optional[str] = ledger_ref[0] if ledger_ref is not None else None
        if match:
            repo_match = re.search(r"\bin\s+([\w.\-]+/[\w.\-]+)", original_message)
            if repo_match:
                explicit_repo = repo_match.group(1)

        # RECONNECT (#1327 gap 2): connector-first (issue_read method=get, repo via
        # resolve_repo); native-PAT fallback only when not OAuth-connected; honest-degrade
        # otherwise (REPO_UNRESOLVED "which repo?" / UNREACHABLE) — never silent PAT (#1231).
        from services.mcp.consumer.connector import DegradationReason
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        # 2459 rule 1, extended (Arch 2026-12-01, mail 01M8SDADMW): this turn is a
        # single-issue read, so until it shows the issue the last-shown slot says
        # "not a single issue" (a failed, degraded or not-found read below leaves
        # it so). After the referent above was read from that slot, never before.
        record_shown_issues(session_id, _user_id, [])
        connector_result = await GitHubMCPSpatialAdapter().get_issue_connector(
            _user_id, issue_number=issue_number, explicit_repo=explicit_repo
        )
        # The repository the connector read was scoped to. The native read below
        # resolves its repository internally, so it gets no such fallback.
        _read_repo: Optional[str] = None
        if connector_result.item is not None:
            issue = connector_result.item
            # getattr: recording is best-effort and must never change a reply.
            _read_repo = getattr(connector_result, "resolved_repo", None)
        elif (
            connector_result.degradation
            and connector_result.degradation.reason is DegradationReason.CONNECT_REQUIRED
        ):
            # Not connected via OAuth → transitional native-PAT fallback (#1042 path).
            from services.integrations.github.github_integration_router import (
                GitHubIntegrationRouter,
            )

            github_router = GitHubIntegrationRouter()
            await github_router.initialize(user_id=_user_id)
            from services.integrations.github.read_failed import GitHubReadFailed

            try:
                _github_available = await github_router.is_available()
            except GitHubReadFailed as _gate_failed:
                return svc._github_gate_failed(
                    _gate_failed, "review_issue", "show you that issue's details"
                )
            if not _github_available:
                return IntentProcessingResult(
                    success=False,  # #2280: not connected, so not performed
                    message=(
                        # CXO 10-24 16:11: the house not-connected form, never "I'd love to".
                        "GitHub isn't connected yet. Connect it in Settings → Integrations, "
                        "and I can show you that issue's details."
                    ),
                    intent_data={
                        NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                        "category": intent.category.value,
                        "action": intent.action,
                        "confidence": intent.confidence,
                    },
                    workflow_id=workflow_id,
                    requires_clarification=False,
                    implemented=False,  # Graceful degradation
                )
            # Fetch issue details (Issue #1042: router resolves repo internally)
            issue = await github_router.get_issue(issue_number)
        else:
            # Connected but degraded (REPO_UNRESOLVED "which repo?" / UNREACHABLE) → honest.
            # #2111 (CXO's words): a positive not-found names the issue and the repo
            # the read looked in, instead of the connector's shared line.
            _deg = connector_result.degradation
            _degraded_message = _deg.user_message if _deg is not None else ""
            _looked_in = connector_result.resolved_repo or explicit_repo
            if (
                _deg is not None
                and _deg.reason is DegradationReason.RESOURCE_NOT_FOUND
                and _looked_in
            ):
                _degraded_message = f"I couldn't find issue #{issue_number} in {_looked_in}."
            elif (
                _from_referent and _deg is not None and _deg.reason is DegradationReason.UNREACHABLE
            ):
                # 2459 (CXO's words): the referent resolved but the read failed.
                _degraded_message = REFERENT_READ_FAILED_LINE
            # #2188 (Arch 16:15): the read did not run, so success is False; the
            # marker says which kind, and the text is unchanged.
            _not_performed = (
                NotPerformed.NOT_FOUND
                if _deg is not None and _deg.reason is DegradationReason.RESOURCE_NOT_FOUND
                else NotPerformed.DEGRADED
            )
            return IntentProcessingResult(
                success=False,
                message=_degraded_message,
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "degraded": connector_result.degradation.reason.value,
                    NOT_PERFORMED_KEY: _not_performed,
                },
                workflow_id=workflow_id,
                requires_clarification=(
                    connector_result.degradation.reason is DegradationReason.REPO_UNRESOLVED
                    # #2342: the install step rides REPO_UNRESOLVED with a ``detail``.
                    # Its line is a statement ("install the app"), not "which repo?".
                    and not getattr(_deg, "detail", None)
                ),
            )

        # #969: Guard against None (API returns None if issue not found or not configured)
        if issue is None:
            # #2188 (Arch 16:15): nothing was read, so success is False with the
            # not-found marker; the text is unchanged.
            return IntentProcessingResult(
                success=False,
                message=(
                    f"I couldn't find issue #{issue_number} — it may not exist in this "
                    f"repository, or GitHub may not be fully connected. You can check "
                    f"the issue directly or verify your GitHub configuration in Settings."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    NOT_PERFORMED_KEY: NotPerformed.NOT_FOUND,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )

        # 2459 rule 1, extended: the read handed the person exactly one issue, so it
        # is the session's last-shown issue. Repository and number come from the
        # read's data (the item's own repository, else the repository the connector
        # read was scoped to; the item's own number), never from the reply text or
        # the request's words. It feeds the router's RECENT ISSUE line; it licenses
        # no write (rule 2's gate still needs a typed number or the created head).
        from services.intent_service.issue_list_header import repo_of_item

        record_shown_issues(
            session_id, _user_id, [(repo_of_item(issue) or _read_repo, issue.get("number"))]
        )

        # Format issue details. Labels/assignees may be dicts (raw GitHub API) OR plain
        # strings (the normalized native get_github_issue_direct shape + the #1327 connector
        # parser) — tolerate both so neither path crashes (was dict-only → crashed on the
        # normalized string shape).
        # #1628: degenerate GitHub titles never render verbatim
        title = display_title(issue.get("title"), f"(untitled issue #{issue_number})")
        state = issue.get("state", "unknown")
        labels = issue.get("labels", [])
        label_names = (
            [(lbl.get("name", "") if isinstance(lbl, dict) else lbl) for lbl in labels]
            if isinstance(labels, list)
            else []
        )
        # #1736 honest-empty (GatherOutcome contract): never render "No description"
        # when the truth is "the field wasn't in the payload". The connector shape
        # carries the body under BOTH "body" and "description"; the native PAT shape
        # (get_github_issue_direct) historically carried only "description" — reading
        # only "body" here fabricated an absence for issues that have a body (PM live
        # 2026-09-09, v70). Three states, three renders:
        #   delivered + non-empty → the preview; delivered + empty → a definite
        #   "(none)" with no hedge (verified empty); field absent → honest
        #   couldn't-retrieve, never an empty claim.
        body_delivered = "body" in issue or "description" in issue
        body = issue.get("body") or issue.get("description") or ""
        if body:
            body_preview = body[:200] + "..." if len(body) > 200 else body
        elif body_delivered:
            body_preview = "(none — this issue has no description)"
        else:
            body_preview = (
                "(I couldn't retrieve the description this turn — "
                "view the issue on GitHub to read it)"
            )
        assignees = issue.get("assignees", [])
        assignee_names = (
            [(a.get("login", "") if isinstance(a, dict) else a) for a in assignees]
            if isinstance(assignees, list)
            else []
        )
        # #1736 same shape-mismatch family: native PAT shape carries "uri", never
        # "html_url" — without the fallback the URL line silently vanished there.
        url = issue.get("html_url") or issue.get("uri") or ""

        lines = [
            f"**Issue #{issue_number}: {markdown_literal(title)}**\n",
            f"**State:** {state}",
        ]

        if label_names:
            lines.append(f"**Labels:** {', '.join(markdown_literal(n) for n in label_names)}")

        if assignee_names:
            lines.append(f"**Assignees:** {', '.join(markdown_literal(n) for n in assignee_names)}")

        lines.append(f"\n**Description:**\n{body_preview}")

        if url:
            lines.append(f"\n**URL:** {url}")

        message = "\n".join(lines)

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "issue_number": issue_number,
                "issue": issue,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"GitHub review issue query error: {e}")
        _error_result = svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="reviewing that issue",
            error_type="GitHubReviewIssueQueryError",
        )
        if _from_referent:
            # 2459 (CXO's words): code resolved "it", and the read of it failed.
            _error_result.message = REFERENT_READ_FAILED_LINE
        return _error_result


def _score_issue_match(search_terms: str, issue_title: str) -> int:
    """
    Score how well search terms match an issue title using word overlap.

    Returns count of matching words (0 means no match).
    """
    if not search_terms or not issue_title:
        return 0
    search_words = set(search_terms.lower().split())
    title_words = set(issue_title.lower().split())
    return len(search_words & title_words)


async def _fuzzy_find_issues(
    svc: "IntentService",
    github_router,
    search_terms: str,
    state: str,
    limit: int = 50,
) -> list:
    """
    Find issues matching search terms by fuzzy title matching.

    Args:
        github_router: Initialized GitHubIntegrationRouter
        search_terms: Cleaned search string
        state: 'open' or 'closed' — which issues to search
        limit: Max issues to fetch from API

    Returns:
        List of (score, issue_dict) tuples sorted by score descending
    """
    try:
        if state == "open":
            issues = await github_router.get_open_issues(limit=limit)
        else:
            issues = await github_router.get_closed_issues(limit=limit)
    except Exception as e:
        svc.logger.warning(f"Failed to fetch issues for fuzzy match: {e}")
        return []

    scored = []
    for issue in issues:
        title = issue.get("title", "")
        score = svc._score_issue_match(search_terms, title)
        if score > 0:
            scored.append((score, issue))

    # Sort by score descending, then by issue number descending (most recent)
    scored.sort(key=lambda x: (x[0], x[1].get("number", 0)), reverse=True)
    return scored


async def handle_close_issue_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """
    Handle "Close issue #X" query.

    Issue #519: Canonical Query #45 - GitHub Issue Operations
    Closes a specific GitHub issue.
    Issue #902: Fuzzy match by description when no issue number given.
    Issue #1567: honors an explicitly-named repository (owner/name or the
    natural "in the X repository" phrasing, resolved against the user's
    repos) instead of silently closing in the default repo; when no repo
    resolves at all, ARMS the repo-question carrier (session permitting)
    instead of dead-ending in a generic error. ``session_id`` is threaded
    (rail: run_close_issue_workflow) solely so that ask can bind via the
    #846 pending-offer store.

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID
        session_id: Chat session (None outside a bindable session)

    Returns:
        IntentProcessingResult with confirmation or error
    """
    svc.logger.info(f"Processing close issue query: {intent.action}")

    try:
        # Import GitHubIntegrationRouter
        from services.integrations.github.github_integration_router import (
            GitHubIntegrationRouter,
        )

        # Initialize router (Issue #891: pass user_id for token lookup)
        github_router = GitHubIntegrationRouter()
        _user_id = _principal_from_intent(intent)
        await github_router.initialize(user_id=_user_id)

        # Check if GitHub is configured
        from services.integrations.github.read_failed import GitHubReadFailed

        try:
            _github_available = await github_router.is_available()
        except GitHubReadFailed as _gate_failed:
            return svc._github_gate_failed(_gate_failed, "close_issue", "close that issue")
        if not _github_available:
            return IntentProcessingResult(
                success=False,  # #2280: not connected, so not performed
                message=(
                    # CXO 10-24 16:11: the house not-connected form, never "I'd love to".
                    "GitHub isn't connected yet. Connect it in Settings → Integrations, "
                    "and I can close its issues for you."
                ),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,  # Graceful degradation
            )

        # Parse issue number from message
        import re

        original_message = intent.context.get("original_message", "")
        # Issue 2460 (Arch): a close/reopen has no free-text field, so a bare
        # number counts as well as "#N", but only when exactly one distinct number
        # appears; none, or two or more, take the no-number path below.
        _typed_number = typed_issue_number(original_message, has_free_text_field=False)

        if _typed_number is None:
            # Issue #902: Fuzzy match by description
            search_terms = svc._extract_search_terms(original_message, "close")
            if search_terms:
                matches = await svc._fuzzy_find_issues(github_router, search_terms, state="open")
                if len(matches) == 1:
                    score, issue = matches[0]
                    num = issue.get("number")
                    # #1628: degenerate GitHub titles never render verbatim
                    title = display_title(issue.get("title"), f"(untitled issue #{num})")
                    return IntentProcessingResult(
                        success=False,
                        message=f"Did you mean issue #{num}: {markdown_literal(title)}? Say 'close issue #{num}' to confirm.",
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                            "confidence": intent.confidence,
                            "matched_issue_number": num,
                            "matched_issue_title": title,
                        },
                        workflow_id=workflow_id,
                        requires_clarification=True,
                    )
                elif len(matches) > 1:
                    lines = ["I found a few issues that might match:"]
                    for _score, issue in matches[:5]:
                        # #1628: degenerate GitHub titles never render verbatim
                        _t = display_title(
                            issue.get("title"), f"(untitled issue #{issue.get('number')})"
                        )
                        lines.append(f"- #{issue.get('number')}: {_t}")
                    # #1880 render-whole (display half): the turn's whole
                    # purpose is the user picking one — a truncated
                    # display without a signal means the user can't pick
                    # what isn't shown. (Copy ruled by CXO 2026-10-05.)
                    _tail = _clarification_truncation_tail(len(matches), 5)
                    if _tail:
                        lines.append(_tail.strip())
                    # CXO 2026-10-05 flag (#1766 class): "Which one would you like to close?"
                    # held nothing, so a bare "the second one" reached a router with no slot to
                    # bind to. Declarative, mirroring the single-match line above: it is true
                    # whether or not anything holds the slot.
                    lines.append("\nSay 'close issue #N' with the number you mean.")
                    return IntentProcessingResult(
                        success=False,
                        message="\n".join(lines),
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                            "confidence": intent.confidence,
                            # #1880 render-whole (belief half): the SYSTEM's
                            # own belief must never be truncated even when
                            # the display is — a follow-up reply resolves
                            # against the FULL matched set, not just the
                            # 5 rendered above.
                            "matched_issues": [
                                {"number": i.get("number"), "title": i.get("title", "")}
                                for _s, i in matches
                            ],
                        },
                        workflow_id=workflow_id,
                        requires_clarification=True,
                    )

            # No search terms or no matches. 2459: the named ask when the only
            # candidate referent is a single shown issue; else the line below.
            _no_number_gate = await gate_issue_write(
                intent,
                None,
                has_free_text_field=False,
                repository=None,
                user_id=_principal_from_intent(intent),
                session_id=session_id,
                created_head=svc._issue_referent_from_ledger,
            )
            return IntentProcessingResult(
                success=False,
                # #2120: no search ran, so no "couldn't find" claim; the honest
                # scope line (CXO's words replace these if they differ).
                message=refusal_line(_no_number_gate, CLOSE_ISSUE_NUMBER_ASK),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
            )

        issue_number = _typed_number
        # 2459 (Arch's gate): close/reopen act only on a number parsed from the
        # person's words, so this accepts; it stands in front of the write in
        # case another source is ever added.
        _refused, _ = await svc._issue_write_refusal(
            intent,
            workflow_id,
            issue_number,
            CLOSE_ISSUE_NUMBER_ASK,
            session_id,
            has_free_text_field=False,
        )
        if _refused is not None:
            return _refused

        # #1567: an explicitly-named repository (owner/name or the natural
        # "in the X repository" phrasing) is honored — a close aimed at a
        # named repo must never land in the default. Bare names resolve
        # against the user's actual repos; a named-but-unresolvable repo
        # ASKS (or refuses honestly with no session). When nothing is
        # named, the router's internal resolution (explicit → default →
        # env → #1590 recovery) stays exactly as before.
        _slots = svc._slotfill_issue_request(original_message)
        _close_repo = (
            intent.context.get("repository")
            or intent.context.get("repo")
            or _slots.get("repository")
        )
        if not _close_repo:
            # Issue 2502: the one reader the rail's gate shares
            # (``destructive_confirm.build_close_reopen_confirmation``).
            from services.intent_service.repo_clarification import named_repository_in

            _named, _res = await named_repository_in(original_message, _user_id)
            if _named and _res is not None:
                if _res.status == "resolved":
                    _close_repo = _res.full_name
                else:
                    ask = await svc._ask_for_repository(
                        intent,
                        issue_number,
                        session_id,
                        _user_id,
                        asked_name=_named,
                        resolution=_res,
                    )
                    if ask is not None:
                        return ask
                    return IntentProcessingResult(
                        success=False,
                        message=(
                            f"Cannot close issue #{issue_number}: I "
                            f"couldn't match '{markdown_literal(_named)}' to one of "
                            "your repositories. Tell me the "
                            "repository (owner/name) and I'll close "
                            "it."
                        ),
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                        },
                        workflow_id=workflow_id,
                        requires_clarification=True,
                        clarification_type="repository_required",
                    )
        _repo_kwargs: _RepoRouteKwargs = {}
        if _close_repo and "/" in _close_repo:
            _cr_owner, _cr_name = _close_repo.split("/", 1)
            _repo_kwargs = {"owner": _cr_owner, "repo_name": _cr_name}
        else:
            # #2205: no repository in the turn → only a user-designated default.
            _target_ask = await svc._write_target_ask(
                intent, issue_number, session_id, _user_id, workflow_id
            )
            if _target_ask is not None:
                return _target_ask

        # Issue #902: Check if this is a confirmed close (user already saw
        # the issue and confirmed). Pattern: "yes, close #123" or "confirm close #123"
        # #1190: the rail confirmation gate defers execution to an explicit
        # yes/no turn and re-dispatches the ORIGINAL intent with the
        # destructive_confirmed marker — honor it so the confirmed "yes"
        # executes in one turn instead of re-asking #902's question.
        confirmed = bool(intent.context.get("destructive_confirmed")) or bool(
            re.search(
                r"\b(yes|confirm|confirmed|sure|go ahead|do it)\b",
                original_message.lower(),
            )
        )

        if not confirmed:
            # First request: fetch issue details and ask for confirmation
            # (Issue #1042: router resolves repo internally)
            try:
                issue_details = await github_router.get_issue(issue_number, **_repo_kwargs)
                # #1628: degenerate GitHub titles never render verbatim
                title = display_title(
                    issue_details.get("title"), f"(untitled issue #{issue_number})"
                )
                state = issue_details.get("state", "unknown")

                if state == "closed":
                    return IntentProcessingResult(
                        success=True,
                        message=f"Issue #{issue_number}: {markdown_literal(title)} is already closed.",
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                            "confidence": intent.confidence,
                            "issue_number": issue_number,
                            "already_closed": True,
                        },
                        workflow_id=workflow_id,
                        requires_clarification=False,
                    )

                return IntentProcessingResult(
                    success=True,
                    message=(
                        f"Are you sure you want to close issue #{issue_number}: "
                        f"**{markdown_literal(title)}**?\n\n"
                        f"Say 'yes, close #{issue_number}' to confirm."
                    ),
                    intent_data={
                        "category": intent.category.value,
                        "action": intent.action,
                        "confidence": intent.confidence,
                        "issue_number": issue_number,
                        "pending_confirmation": True,
                    },
                    workflow_id=workflow_id,
                    requires_clarification=True,
                )
            except Exception as fetch_err:
                svc.logger.warning(
                    f"Could not fetch issue #{issue_number} for confirmation: {fetch_err}"
                )
                # Fall through to close without preview if fetch fails

        # Confirmed close (or fallback if fetch failed)
        # (Issue #1042: router resolves repo internally when no explicit
        # repo was named; #1567 threads a named repo through.)
        # #1680: the consequential row is written right after the call, on every outcome.
        from services.security.audit_logger import audit_logger

        _audit_kwargs: Dict[str, Any] = {
            "site": "github.chat.close_issue",
            "user_id": _user_id,
            "resource_type": "github_issue",
            "resource_id": str(issue_number),
            "message": f"Close issue #{issue_number}",
            "credits_spent": False,
            "session_id": session_id,
        }
        try:
            try:
                updated_issue = await github_router.update_issue(
                    issue_number, state="closed", **_repo_kwargs
                )
            except Exception as _write_err:
                _a_status, _a_details = _github_write_audit_outcome(_write_err)
                await audit_logger.log_consequential_action(
                    status=_a_status, details={**_a_details, **_repo_kwargs}, **_audit_kwargs
                )
                raise
        except RuntimeError as _rt_err:
            if "no repo could be resolved" not in str(_rt_err):
                raise
            # #1567: the repository-not-specified dead-end becomes a
            # bindable question (session permitting) instead of the
            # generic "closing that issue" error.
            ask = await svc._ask_for_repository(intent, issue_number, session_id, _user_id)
            if ask is not None:
                return ask
            return IntentProcessingResult(
                success=False,
                message=(
                    f"Cannot close issue #{issue_number}: repository not "
                    "specified and no default repo is set. Tell me the "
                    "repository (owner/name), or say 'set my default "
                    "repo to owner/name' and I'll use that from then on."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="repository_required",
            )
        await audit_logger.log_consequential_action(
            status="success" if updated_issue else "unconfirmed",
            details=dict(_repo_kwargs)
            if updated_issue
            else {**_repo_kwargs, "write_unconfirmed": "empty_result"},
            **_audit_kwargs,
        )

        # Get issue title for success message
        # #1628: degenerate GitHub titles never render verbatim
        title = display_title(updated_issue.get("title"), f"(untitled issue #{issue_number})")
        url = updated_issue.get("html_url", "")

        message_lines = [
            f"Closed issue #{issue_number}: {markdown_literal(title)}",
        ]

        if url:
            message_lines.append(f"{url}")

        message = "\n".join(message_lines)

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "issue_number": issue_number,
                "issue": updated_issue,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"GitHub close issue query error: {e}")
        unverified = svc._unverified_write_result(e, intent, workflow_id)
        if unverified is not None:
            return unverified
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="closing that issue",
            error_type="GitHubCloseIssueQueryError",
        )


async def handle_reopen_issue_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """
    Handle "Reopen issue #X" query.

    Issue #902: Mirror of close issue handler with state="open".
    Issue #1641: the #1567 shape, mirrored from the close handler —
    honors an explicitly-named repository (owner/name or the natural
    "in the X repository" phrasing, resolved against the user's repos);
    when no repo resolves at all, ARMS the repo-question carrier
    (session permitting) instead of dead-ending. ``session_id`` is
    threaded (rail: run_reopen_issue_workflow) solely so that ask can
    bind via the #846 pending-offer store.

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID
        session_id: Chat session (None outside a bindable session)

    Returns:
        IntentProcessingResult with confirmation or error
    """
    svc.logger.info(f"Processing reopen issue query: {intent.action}")

    try:
        # Import GitHubIntegrationRouter
        from services.integrations.github.github_integration_router import (
            GitHubIntegrationRouter,
        )

        # Initialize router (Issue #891: pass user_id for token lookup)
        github_router = GitHubIntegrationRouter()
        _user_id = _principal_from_intent(intent)
        await github_router.initialize(user_id=_user_id)

        # Check if GitHub is configured
        from services.integrations.github.read_failed import GitHubReadFailed

        try:
            _github_available = await github_router.is_available()
        except GitHubReadFailed as _gate_failed:
            return svc._github_gate_failed(_gate_failed, "reopen_issue", "reopen that issue")
        if not _github_available:
            return IntentProcessingResult(
                success=False,  # #2280: not connected, so not performed
                message=(
                    # CXO 10-24 16:11: the house not-connected form, never "I'd love to".
                    "GitHub isn't connected yet. Connect it in Settings → Integrations, "
                    "and I can reopen its issues for you."
                ),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,  # Graceful degradation
            )

        # Parse issue number from message
        import re

        original_message = intent.context.get("original_message", "")
        # Issue 2460 (Arch): a close/reopen has no free-text field, so a bare
        # number counts as well as "#N", but only when exactly one distinct number
        # appears; none, or two or more, take the no-number path below.
        _typed_number = typed_issue_number(original_message, has_free_text_field=False)

        if _typed_number is None:
            # Issue #902: Fuzzy match by description
            search_terms = svc._extract_search_terms(original_message, "reopen")
            if search_terms:
                matches = await svc._fuzzy_find_issues(github_router, search_terms, state="closed")
                if len(matches) == 1:
                    score, issue = matches[0]
                    num = issue.get("number")
                    # #1628: degenerate GitHub titles never render verbatim
                    title = display_title(issue.get("title"), f"(untitled issue #{num})")
                    return IntentProcessingResult(
                        success=False,
                        message=f"Did you mean issue #{num}: {markdown_literal(title)}? Say 'reopen issue #{num}' to confirm.",
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                            "confidence": intent.confidence,
                            "matched_issue_number": num,
                            "matched_issue_title": title,
                        },
                        workflow_id=workflow_id,
                        requires_clarification=True,
                    )
                elif len(matches) > 1:
                    lines = ["I found a few issues that might match:"]
                    for _score, issue in matches[:5]:
                        # #1628: degenerate GitHub titles never render verbatim
                        _t = display_title(
                            issue.get("title"), f"(untitled issue #{issue.get('number')})"
                        )
                        lines.append(f"- #{issue.get('number')}: {_t}")
                    # #1880 render-whole (display half): the turn's whole
                    # purpose is the user picking one — a truncated
                    # display without a signal means the user can't pick
                    # what isn't shown. (Copy ruled by CXO 2026-10-05.)
                    _tail = _clarification_truncation_tail(len(matches), 5)
                    if _tail:
                        lines.append(_tail.strip())
                    # CXO 2026-10-05 flag (#1766 class): "Which one would you like to reopen?"
                    # held nothing, so a bare "the second one" reached a router with no slot to
                    # bind to. Declarative, mirroring the single-match line above: it is true
                    # whether or not anything holds the slot.
                    lines.append("\nSay 'reopen issue #N' with the number you mean.")
                    return IntentProcessingResult(
                        success=False,
                        message="\n".join(lines),
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                            "confidence": intent.confidence,
                            # #1880 render-whole (belief half): the SYSTEM's
                            # own belief must never be truncated even when
                            # the display is — a follow-up reply resolves
                            # against the FULL matched set, not just the
                            # 5 rendered above.
                            "matched_issues": [
                                {"number": i.get("number"), "title": i.get("title", "")}
                                for _s, i in matches
                            ],
                        },
                        workflow_id=workflow_id,
                        requires_clarification=True,
                    )

            # No search terms or no matches. 2459: the named ask when the only
            # candidate referent is a single shown issue; else the line below.
            _no_number_gate = await gate_issue_write(
                intent,
                None,
                has_free_text_field=False,
                repository=None,
                user_id=_principal_from_intent(intent),
                session_id=session_id,
                created_head=svc._issue_referent_from_ledger,
            )
            return IntentProcessingResult(
                success=False,
                # #2120 (the reopen twin of the close line): no search ran.
                message=refusal_line(_no_number_gate, REOPEN_ISSUE_NUMBER_ASK),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
            )

        issue_number = _typed_number
        # 2459 (Arch's gate): close/reopen act only on a number parsed from the
        # person's words, so this accepts; it stands in front of the write in
        # case another source is ever added.
        _refused, _ = await svc._issue_write_refusal(
            intent,
            workflow_id,
            issue_number,
            REOPEN_ISSUE_NUMBER_ASK,
            session_id,
            has_free_text_field=False,
        )
        if _refused is not None:
            return _refused

        # #1641 (the #1567 close-handler shape): an explicitly-named
        # repository (owner/name or the natural "in the X repository"
        # phrasing) is honored — a reopen aimed at a named repo must
        # never land in the default. Bare names resolve against the
        # user's actual repos; a named-but-unresolvable repo ASKS (or
        # refuses honestly with no session). When nothing is named, the
        # router's internal resolution stays exactly as before.
        _slots = svc._slotfill_issue_request(original_message)
        _reopen_repo = (
            intent.context.get("repository")
            or intent.context.get("repo")
            or _slots.get("repository")
        )
        if not _reopen_repo:
            # Issue 2502: the one reader the rail's gate shares
            # (``destructive_confirm.build_close_reopen_confirmation``).
            from services.intent_service.repo_clarification import named_repository_in

            _named, _res = await named_repository_in(original_message, _user_id)
            if _named and _res is not None:
                if _res.status == "resolved":
                    _reopen_repo = _res.full_name
                else:
                    ask = await svc._ask_for_repository(
                        intent,
                        issue_number,
                        session_id,
                        _user_id,
                        asked_name=_named,
                        resolution=_res,
                    )
                    if ask is not None:
                        return ask
                    return IntentProcessingResult(
                        success=False,
                        message=(
                            f"Cannot reopen issue #{issue_number}: I "
                            f"couldn't match '{markdown_literal(_named)}' to one of "
                            "your repositories. Tell me the "
                            "repository (owner/name) and I'll reopen "
                            "it."
                        ),
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                        },
                        workflow_id=workflow_id,
                        requires_clarification=True,
                        clarification_type="repository_required",
                    )
        _repo_kwargs: _RepoRouteKwargs = {}
        if _reopen_repo and "/" in _reopen_repo:
            _rr_owner, _rr_name = _reopen_repo.split("/", 1)
            _repo_kwargs = {"owner": _rr_owner, "repo_name": _rr_name}
        else:
            # #2205: no repository in the turn → only a user-designated default.
            _target_ask = await svc._write_target_ask(
                intent, issue_number, session_id, _user_id, workflow_id
            )
            if _target_ask is not None:
                return _target_ask

        # Issue #902: Confirmation UX (mirrors close handler)
        # #1190: honor the rail confirmation gate's marker (see close handler).
        confirmed = bool(intent.context.get("destructive_confirmed")) or bool(
            re.search(
                r"\b(yes|confirm|confirmed|sure|go ahead|do it)\b",
                original_message.lower(),
            )
        )

        if not confirmed:
            # (Issue #1042: router resolves repo internally when no
            # explicit repo was named; #1641 threads a named repo through.)
            try:
                issue_details = await github_router.get_issue(issue_number, **_repo_kwargs)
                # #1628: degenerate GitHub titles never render verbatim
                title = display_title(
                    issue_details.get("title"), f"(untitled issue #{issue_number})"
                )
                state = issue_details.get("state", "unknown")

                if state == "open":
                    return IntentProcessingResult(
                        success=True,
                        message=f"Issue #{issue_number}: {markdown_literal(title)} is already open.",
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                            "confidence": intent.confidence,
                            "issue_number": issue_number,
                            "already_open": True,
                        },
                        workflow_id=workflow_id,
                        requires_clarification=False,
                    )

                return IntentProcessingResult(
                    success=True,
                    message=(
                        f"Reopen issue #{issue_number}: **{markdown_literal(title)}**?\n\n"
                        f"Say 'yes, reopen #{issue_number}' to confirm."
                    ),
                    intent_data={
                        "category": intent.category.value,
                        "action": intent.action,
                        "confidence": intent.confidence,
                        "issue_number": issue_number,
                        "pending_confirmation": True,
                    },
                    workflow_id=workflow_id,
                    requires_clarification=True,
                )
            except Exception as fetch_err:
                svc.logger.warning(
                    f"Could not fetch issue #{issue_number} for confirmation: {fetch_err}"
                )

        # Confirmed reopen (or fallback if fetch failed)
        # (Issue #1042: router resolves repo internally when no explicit
        # repo was named; #1641 threads a named repo through.)
        # #1680: the consequential row is written right after the call, on every outcome.
        from services.security.audit_logger import audit_logger

        _audit_kwargs: Dict[str, Any] = {
            "site": "github.chat.reopen_issue",
            "user_id": _user_id,
            "resource_type": "github_issue",
            "resource_id": str(issue_number),
            "message": f"Reopen issue #{issue_number}",
            "credits_spent": False,
            "session_id": session_id,
        }
        try:
            try:
                updated_issue = await github_router.update_issue(
                    issue_number, state="open", **_repo_kwargs
                )
            except Exception as _write_err:
                _a_status, _a_details = _github_write_audit_outcome(_write_err)
                await audit_logger.log_consequential_action(
                    status=_a_status, details={**_a_details, **_repo_kwargs}, **_audit_kwargs
                )
                raise
        except RuntimeError as _rt_err:
            if "no repo could be resolved" not in str(_rt_err):
                raise
            # #1641 (the #1567 close-handler shape): the
            # repository-not-specified dead-end becomes a bindable
            # question (session permitting) instead of the generic
            # "reopening that issue" error.
            ask = await svc._ask_for_repository(intent, issue_number, session_id, _user_id)
            if ask is not None:
                return ask
            return IntentProcessingResult(
                success=False,
                message=(
                    f"Cannot reopen issue #{issue_number}: repository not "
                    "specified and no default repo is set. Tell me the "
                    "repository (owner/name), or say 'set my default "
                    "repo to owner/name' and I'll use that from then on."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="repository_required",
            )
        await audit_logger.log_consequential_action(
            status="success" if updated_issue else "unconfirmed",
            details=dict(_repo_kwargs)
            if updated_issue
            else {**_repo_kwargs, "write_unconfirmed": "empty_result"},
            **_audit_kwargs,
        )

        # Get issue title for success message
        # #1628: degenerate GitHub titles never render verbatim
        title = display_title(updated_issue.get("title"), f"(untitled issue #{issue_number})")
        url = updated_issue.get("html_url", "")

        message_lines = [
            f"Reopened issue #{issue_number}: {markdown_literal(title)}",
        ]

        if url:
            message_lines.append(f"{url}")

        message = "\n".join(message_lines)

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "issue_number": issue_number,
                "issue": updated_issue,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"GitHub reopen issue query error: {e}")
        # #2205: a refused (or unconfirmed / not-found) reopen is said as such,
        # like close, comment and update, never as a generic error.
        unverified = svc._unverified_write_result(e, intent, workflow_id)
        if unverified is not None:
            return unverified
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="reopening that issue",
            error_type="GitHubReopenIssueQueryError",
        )


async def handle_comment_issue_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """
    Handle "Comment on issue #X saying..." query.

    Issue #519: Canonical Query #59 - GitHub Issue Operations
    Adds a comment to a specific GitHub issue.
    Issue #1641: the #1567 shape — honors an explicitly-named repository
    (owner/name or the natural "in the X repository" phrasing, resolved
    against the user's repos, scanned with the comment text scrubbed out
    so body prose never reads as routing); when no repo resolves at all,
    ARMS the repo-question carrier (session permitting) instead of
    dead-ending. ``session_id`` was already threaded (#1122).

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID
        session_id: Chat session (None outside a bindable session)

    Returns:
        IntentProcessingResult with confirmation or error
    """
    svc.logger.info(f"Processing comment issue query: {intent.action}")

    try:
        # Import GitHubIntegrationRouter
        from services.integrations.github.github_integration_router import (
            GitHubIntegrationRouter,
        )

        # Initialize router (Issue #891: pass user_id for token lookup)
        github_router = GitHubIntegrationRouter()
        _user_id = _principal_from_intent(intent)
        await github_router.initialize(user_id=_user_id)

        # Check if GitHub is configured
        from services.integrations.github.read_failed import GitHubReadFailed

        try:
            _github_available = await github_router.is_available()
        except GitHubReadFailed as _gate_failed:
            return svc._github_gate_failed(_gate_failed, "comment_issue", "comment on that issue")
        if not _github_available:
            return IntentProcessingResult(
                success=False,  # #2280: not connected, so not performed
                message=(
                    # CXO 10-24 16:11: the house not-connected form, never "I'd love to".
                    "GitHub isn't connected yet. Connect it in Settings → Integrations, "
                    "and I can comment on its issues for you."
                ),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,  # Graceful degradation
            )

        # Issue #1124 Phase 2: LLM-driven slot extraction (extract_slots) replaces
        # the brittle hand-regex (`re.search(r"#?(\d+)")` + the `comment_patterns`
        # list) that hit Pattern-045 — narrow canonical phrasings worked, natural
        # language flunked. COMMENT_ISSUE_TEMPLATE recovers issue_number +
        # comment_text from arbitrary phrasings.
        import re

        original_message = intent.context.get("original_message", "")

        # Lazy-init LLM client (test-mockable; same pattern as update_document #1121).
        if not hasattr(svc, "llm_client") or svc.llm_client is None:
            from services.llm.clients import LLMClient

            svc.llm_client = LLMClient()

        from services.slot_filling.slot_extractor import extract_slots
        from services.slot_filling.slot_template import COMMENT_ISSUE_TEMPLATE

        # #1122: pass conversation history so the extractor can resolve antecedents
        # ("that issue", "it") against entities from prior turns. Uses the
        # shared builder (the DRY follow-on this comment used to promise).
        # session_id is the threaded handler param — intent.context never
        # carried one (same live-wiring gap as update_document).
        _ictx = intent.context or {}
        conversation_history = build_recent_history(
            session_id,
            _ictx.get("user_id"),
            max_turns=8,
        )

        # Issue 2501 (Arch's option (a)): a "yes" to the question shown after a
        # repository answer posts exactly the text that question showed, bound from
        # the ONE reading made on the turn the person asked. No extraction here.
        from services.intent_service.write_confirm_words import bound_write_values

        _bound_comment = bound_write_values(intent, "comment_issue")
        if _bound_comment:
            extracted = {
                "issue_number": str(_bound_comment["issue_number"]),
                "comment_text": _bound_comment["comment_text"],
            }
        else:
            extracted = await extract_slots(
                message=original_message,
                template=COMMENT_ISSUE_TEMPLATE,
                llm_service=svc.llm_client,
                conversation_history=conversation_history or None,
                user_id=_principal_from_intent(intent),  # #2131
            )

        # issue_number arrives as an ENTITY string — pull the digits.
        issue_number = None
        _raw_issue = extracted.get("issue_number")
        if _raw_issue is not None:
            _digits = re.search(r"\d+", str(_raw_issue))
            if _digits:
                issue_number = int(_digits.group(0))

        # 2459 (Arch's gate): the extractor's number (a model's reading, which may
        # come from earlier turns) is written only when the person typed it in
        # this message or it is the session's created head; otherwise the ask
        # (the named ask when a single shown issue is the only candidate).
        # Issue 2460: a comment has a free-text body, so only one distinct "#N"
        # typed counts; with none typed, the created head (when it is the
        # referent) is the number.
        _refused, _comment_gate = await svc._issue_write_refusal(
            intent,
            workflow_id,
            issue_number,
            COMMENT_ISSUE_NUMBER_ASK,
            session_id,
            repository=intent.context.get("repository") or intent.context.get("repo"),
            has_free_text_field=True,
            source_created_head=True,
            field_values=[
                v for v in (extracted.get("comment_text"),) if isinstance(v, str) and v.strip()
            ],
        )
        if _refused is not None:
            return _refused
        issue_number = issue_number or _comment_gate.number
        if issue_number is None:
            # The gate refuses a write with no number, so this cannot be reached;
            # it keeps the write below from ever being called without one.
            raise RuntimeError("issue write gate accepted a comment with no issue number")

        from services.intent_service.repo_clarification import (
            COMMENT_TEXT_ASK as _COMMENT_TEXT_ASK,
        )
        from services.intent_service.repo_clarification import hold_comment as _hold_comment

        comment_body = extracted.get("comment_text")
        if comment_body:
            # A bound text is posted byte for byte; a fresh reading is trimmed, as before.
            comment_body = comment_body if _bound_comment else comment_body.strip()
        if comment_body and not _bound_comment:
            # Issue 2501: the one reading, recorded before any repository question
            # can hold this intent; that question's answer shows it and posts it.
            _hold_comment(intent, issue_number, comment_body)

        if not comment_body:
            return IntentProcessingResult(
                success=False,
                message=_COMMENT_TEXT_ASK,
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
            )

        # #1641 (the #1567 shape): an explicitly-named repository is
        # honored — a comment aimed at a named repo must never land in
        # the default. The repo scan runs over the message with the
        # extracted comment text scrubbed out (best-effort): "comment on
        # #12 saying we should track this in the config repository" must
        # not read its BODY as repo routing.
        _scan_message = original_message
        if comment_body and comment_body in _scan_message:
            _scan_message = _scan_message.replace(comment_body, " ")
        _comment_repo = (
            intent.context.get("repository")
            or intent.context.get("repo")
            or svc._slotfill_issue_request(_scan_message).get("repository")
        )
        if _comment_gate.reason == "created_head":
            # 2459: a number accepted as the created head is that issue, in its
            # repository; a different repository named in the words is refused
            # with the ask (never the head's number in another repository).
            if (
                _comment_repo
                and str(_comment_repo).casefold() != str(_comment_gate.repository).casefold()
            ):
                return IntentProcessingResult(
                    success=False,
                    message=COMMENT_ISSUE_NUMBER_ASK,
                    intent_data={
                        "category": intent.category.value,
                        "action": intent.action,
                        "confidence": intent.confidence,
                    },
                    workflow_id=workflow_id,
                    requires_clarification=True,
                )
            _comment_repo = _comment_repo or _comment_gate.repository
        if not _comment_repo:
            from services.intent_service.repo_clarification import (
                extract_natural_repo_name,
                resolve_repo_name,
            )

            _named = extract_natural_repo_name(_scan_message)
            if _named:
                if "/" in _named:
                    _comment_repo = _named
                else:
                    _res = await resolve_repo_name(_user_id, _named)
                    if _res.status == "resolved":
                        _comment_repo = _res.full_name
                    else:
                        ask = await svc._ask_for_repository(
                            intent,
                            issue_number,
                            session_id,
                            _user_id,
                            asked_name=_named,
                            resolution=_res,
                        )
                        if ask is not None:
                            return ask
                        return IntentProcessingResult(
                            success=False,
                            message=(
                                f"Cannot comment on issue "
                                f"#{issue_number}: I couldn't match "
                                f"'{markdown_literal(_named)}' to one of your "
                                "repositories. Tell me the repository "
                                "(owner/name) and I'll post it."
                            ),
                            intent_data={
                                "category": intent.category.value,
                                "action": intent.action,
                            },
                            workflow_id=workflow_id,
                            requires_clarification=True,
                            clarification_type="repository_required",
                        )
        _repo_kwargs: _RepoRouteKwargs = {}
        if _comment_repo and "/" in _comment_repo:
            _cm_owner, _cm_name = _comment_repo.split("/", 1)
            _repo_kwargs = {"owner": _cm_owner, "repo_name": _cm_name}
        else:
            # #2205: no repository in the turn → only a user-designated default.
            _target_ask = await svc._write_target_ask(
                intent, issue_number, session_id, _user_id, workflow_id
            )
            if _target_ask is not None:
                return _target_ask

        # Add the comment (Issue #1042: router resolves repo internally
        # when no explicit repo was named; #1641 threads a named repo
        # through, and the no-repo dead-end becomes a bindable question).
        # #1680: the consequential row is written right after the call, on every
        # outcome. credits_spent=True: extract_slots called the LLM above.
        from services.security.audit_logger import audit_logger

        _audit_kwargs: Dict[str, Any] = {
            "site": "github.chat.comment_issue",
            "user_id": _user_id,
            "resource_type": "github_issue",
            "resource_id": str(issue_number),
            "message": f"Comment on issue #{issue_number}",
            "credits_spent": True,
            "session_id": session_id,
        }
        try:
            try:
                comment_result = await github_router.add_comment(
                    issue_number, comment_body, **_repo_kwargs
                )
            except Exception as _write_err:
                _a_status, _a_details = _github_write_audit_outcome(_write_err)
                await audit_logger.log_consequential_action(
                    status=_a_status, details={**_a_details, **_repo_kwargs}, **_audit_kwargs
                )
                raise
        except RuntimeError as _rt_err:
            if "no repo could be resolved" not in str(_rt_err):
                raise
            ask = await svc._ask_for_repository(intent, issue_number, session_id, _user_id)
            if ask is not None:
                return ask
            # No session to bind to → the pre-#1641 honest #1159 copy.
            return IntentProcessingResult(
                success=True,
                message=(
                    "I can add that comment, but I couldn't tell which repository "
                    "the issue is in. Tell me the repo (for example, "
                    '"comment on owner/repo#123 saying ...") or set a default '
                    "repository, and I'll post it."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="repository_required",
            )

        # #1680: a None result is CXO's outcome-unknown case below → "unconfirmed".
        await audit_logger.log_consequential_action(
            status="success" if comment_result else "unconfirmed",
            details=dict(_repo_kwargs)
            if comment_result
            else {**_repo_kwargs, "write_unconfirmed": "add_comment_returned_none"},
            **_audit_kwargs,
        )

        # #2152: never "Successfully…" over an unchecked result. The native POST
        # returns None for a refused write (401/403/other status) AND for an
        # exception such as a timeout after the request went out, so a None
        # can't say the comment isn't there: CXO's outcome-unknown line (10-23).
        if not comment_result:
            svc.logger.warning(
                "comment_issue_unconfirmed", issue_number=issue_number, user_id=_user_id
            )
            return IntentProcessingResult(
                success=False,
                message=(
                    "I couldn't finish adding that comment just now, and I can't confirm "
                    f"whether it went through. Check the comments on #{issue_number} "
                    "before you ask again, so it isn't done twice."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "issue_number": issue_number,
                    "context": {"write_unconfirmed": True},
                },
                workflow_id=workflow_id,
            )

        message = comment_added_message(
            issue_number, comment_body, (comment_result or {}).get("html_url")
        )

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "issue_number": issue_number,
                "comment_body": comment_body,
                "comment": comment_result,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"GitHub comment issue query error: {e}")
        unverified = svc._unverified_write_result(e, intent, workflow_id)
        if unverified is not None:
            return unverified
        # #1159: a repo-resolution failure is a graceful "which repo?" case,
        # not an opaque crash. Detect it and ask, instead of rendering the
        # generic "something unexpected happened" via _make_error_result.
        if "no repo could be resolved" in str(e).lower():
            return IntentProcessingResult(
                success=True,
                message=(
                    "I can add that comment, but I couldn't tell which repository "
                    "the issue is in. Tell me the repo (for example, "
                    '"comment on owner/repo#123 saying ...") or set a default '
                    "repository, and I'll post it."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="repository_required",
            )
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="adding a comment to that issue",
            error_type="GitHubCommentIssueQueryError",
        )


async def handle_list_issues_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """
    Handle "How many open issues?" and similar issue listing queries.

    Issue #845: Routes issue queries to GitHub issue data instead of
    falling through to project status.
    """
    svc.logger.info("Processing list issues query")
    # #1762 (epic 6): set before any early return so every path below has
    # a defined answer to 'did this render promise a remainder?'. The
    # empty-list and honest-degrade returns leave it None, which is
    # correct: those turns make no claim to cash.
    _remainder = None
    _complete = None  # #2040: the whole-list fact, when the render earns it

    try:
        _user_id = _principal_from_intent(intent)
        # 2459 (Arch's rule 1): this turn is an issue read, so until it shows
        # exactly one issue the last-shown slot says "not a single issue" (a
        # failed or degraded read below leaves it so). Best-effort, never blocks.
        record_shown_issues(session_id, _user_id, [])

        # RECONNECT (#1322): prefer the per-user OAuth connector (binding + grant →
        # search_issues, user-wide assignee:@me). Fall back to the native PAT ONLY when
        # the user hasn't connected GitHub via OAuth yet (CONNECT_REQUIRED) — the
        # layer-then-migrate transition (D6 retires the PAT path). If they ARE connected
        # but the connector is degraded (server unreachable / re-auth), degrade honestly
        # (#1231) rather than masking the real connection state with a silent PAT fallback.
        from services.mcp.consumer.connector import DegradationReason
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        # #1388: an explicitly-named repo in the request must beat the
        # user-wide default scope (the read-path sibling of #1220's
        # slotfilled-repo-beats-default rule for writes).
        # #2186: the router's qualifiers (milestone/label/state/repo/count),
        # honesty-guarded; all None on the legacy path. A router-named
        # owner/repo beats the regex, which stays the fallback (#1388).
        _rargs = _router_list_issue_args(intent)
        # #2184: scope bound by CODE at the milestone-pick seam (never
        # LLM-written), so the #1976 word-set guard above does not apply.
        _ctx_in = intent.context or {}
        if isinstance(_ctx_in.get("list_scope_milestone"), str) and _ctx_in["list_scope_milestone"]:
            _rargs["milestone"] = _ctx_in["list_scope_milestone"]
        if (
            isinstance(_ctx_in.get("list_scope_repository"), str)
            and "/" in _ctx_in["list_scope_repository"]
        ):
            _rargs["repo"] = _ctx_in["list_scope_repository"]
        _unhonoured: List[str] = list(_rargs["unhonoured"])
        _named_repo = _rargs["repo"] or svc._slotfill_issue_request(
            intent.original_message or intent.context.get("original_message") or ""
        ).get("repository")
        _repo_unresolved: Optional[str] = None
        if not _named_repo and _rargs["repo_bare"]:
            _named_repo = await svc._resolve_router_bare_repo(_user_id, _rargs["repo_bare"])
            if not _named_repo:
                _repo_unresolved = _rargs["repo_bare"]
        _qualifiers = {
            k: v
            for k, v in (
                ("milestone", _rargs["milestone"]),
                ("label", _rargs["label"]),
                ("state", "closed" if _rargs["state"] == "closed" else None),
            )
            if v is not None
        }
        _count = _rargs["count"]
        connector_result = await GitHubMCPSpatialAdapter().list_open_issues(
            _user_id, limit=50, repository=_named_repo, **_qualifiers
        )
        _filters_applied = False
        # #2040: which scope did the read take? The connector's default
        # query is ``assignee:@me`` (user-wide); a named repo is repo-wide;
        # the native-PAT fallback lists the resolved default repo. Only the
        # first is "assigned to you", and only it can hide a repo's issues.
        _assignee_scoped = False
        _issues_window_full = False  # Arch 15:29 gap A: set by the native read only
        if connector_result.issues is not None:
            _assignee_scoped = not _named_repo
            _filters_applied = bool(_qualifiers)
            issues = connector_result.issues
            total_count = (
                connector_result.total if connector_result.total is not None else len(issues)
            )
        elif (
            connector_result.degradation
            and connector_result.degradation.reason is DegradationReason.CONNECT_REQUIRED
        ):
            # Not connected via OAuth → transitional native-PAT fallback (#1042 path).
            from services.integrations.github.github_integration_router import (
                GitHubIntegrationRouter,
            )
            from services.integrations.github.read_failed import GitHubReadFailed

            github_router = GitHubIntegrationRouter()
            await github_router.initialize(user_id=_user_id)
            # #2151 GH-NONSTRICT: strict, as this account; a failed read (or a repo
            # that doesn't resolve) is said, never "You don't have any open issues".
            # The direct read mixes in PRs; the list is of issues.
            try:
                open_items = await github_router.get_open_items_strict(limit=100)
            except GitHubReadFailed as rf:
                return svc._github_list_read_failed(rf, "list_issues_query", "issues")
            _all_issues = [i for i in open_items if not _is_pr_item(i)]
            # Arch 15:29 gap A: the native read is ONE 100-item page of open items, so
            # a full page makes this count a floor (said below), never the total. Arch
            # 15:58: count before slicing for display (60 issues read is "60", not "50").
            total_count = len(_all_issues)
            issues = _all_issues[:50]
            _issues_window_full = (
                getattr(github_router, "last_open_window_full", None) is True
                or len(open_items) >= 100
            )
            # #2186: the native read takes no qualifiers; name each one.
            if "milestone" in _qualifiers:
                _unhonoured.append(f'milestone "{markdown_literal(_qualifiers["milestone"])}"')
            if "label" in _qualifiers:
                _unhonoured.append(f'label "{markdown_literal(_qualifiers["label"])}"')
            if "state" in _qualifiers:
                _unhonoured.append('state "closed"')
        else:
            # Connected but degraded → honest message, never a silent PAT fallback (#1231).
            return IntentProcessingResult(
                success=False,  # #2188: the read did not run
                message=github_degrade_reply(connector_result.degradation),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.DEGRADED,
                    "category": "query",
                    "action": "list_issues_query",
                    "context": {"degraded": connector_result.degradation.reason.value},
                },
            )

        # #2194 (CXO 10-29 08:51): ONE composer builds the scope words from
        # the qualifiers the read applied (issue_list_header). The connector's
        # default read is assignee:@me across every repo; a named/bound repo
        # read is repo-wide with no assignee term (#2185); a milestone on the
        # assignee read keeps "assigned to you" and names the milestone's repo
        # (the one repo the items share, else the default repo, else nothing).
        from services.intent_service.issue_list_header import (
            compose_count_header,
            compose_empty_line,
            compose_scope,
            repo_of_item,
            shared_repo,
        )

        _state_word = "open"
        _ms: Optional[str] = None
        _lbl: Optional[str] = None
        if _filters_applied:
            _ms = _qualifiers.get("milestone")
            _lbl = _qualifiers.get("label")
            if "state" in _qualifiers:
                _state_word = "closed"
        _ms_repo: Optional[str] = None
        if _ms and _assignee_scoped and not _named_repo:
            _ms_repo = shared_repo(issues or [])
            if _ms_repo is None and not issues:
                # None came back: the default repo names where the read looked.
                # Items that carry no repository field, or span several, leave
                # the repo OUT rather than name a wrong one (Arch 10-29 09:48,
                # CXO 09:50: "omit a repo rather than name a wrong one").
                _ms_repo = await svc._user_default_repo_or_none(_user_id)
        _scope_kw: Dict[str, Any] = {
            "named_repo": _named_repo,
            "assignee_scoped": _assignee_scoped,
            "milestone": _ms,
            "label": _lbl,
            "milestone_repo": _ms_repo,
        }
        _repo_open: Optional[Tuple[str, int]] = None
        if issues:
            # total_count is the TRUE match count (search_issues total_count); `issues` is
            # only a page (e.g. 30 of 179) — count by total_count, show a few recent (#1322).
            _scope = compose_scope(**_scope_kw)
            if _issues_window_full:
                # CXO 10-24 16:11 (final): a full window is a floor, never a bare total.
                # The 100 are open items (issues and PRs), so N can be under 100.
                message = (
                    f"You have **at least {total_count} open "
                    f"issue{'s' if total_count != 1 else ''}**{_scope}. "
                    "I read only the first 100 open items, so there may be more."
                )
            else:
                message = compose_count_header(
                    total=total_count, state_word=_state_word, scope=_scope
                )
            # #2186 (CXO): what the read could not apply goes HERE, under
            # the count header and above the list, where it changes the reading.
            _unapplied = _unapplied_sentences(_unhonoured, _repo_unresolved)
            if _unapplied:
                message += " " + _unapplied
            if _rargs.get("count_capped"):
                message += " " + LIST_COUNT_CAP_LINE.format(cap=_MAX_LIST_COUNT)
            message += "\n\nHere are the most recent:"
            # #1762 epic 6: render the WHOLE held set into lines, then let
            # the shared renderer decide what to show and what to store —
            # the cap now produces a remainder we can cash, not a claim we
            # can't (GatherOutcome §5b).
            _lines = []
            for issue in issues:
                number = issue.get("number", "?")
                # #1628: degenerate GitHub titles never render verbatim
                title = display_title(issue.get("title"), f"(untitled issue #{number})")
                labels = ", ".join(
                    markdown_literal(label.get("name", "")) for label in issue.get("labels", [])
                )
                label_str = f" ({labels})" if labels else ""
                _lines.append(f"\n- **#{number}**: {markdown_literal(title)}{label_str}")
            _capped = compose_capped_list(
                lines=_lines,
                # #2186: an asked-for count shows exactly that many (CXO's
                # count-aware trailer; the rest of the page stays cashable).
                cap=_count if _count is not None else 5,
                asked_count=_count,
                kind=f"{_state_word} issues",
                # total_count is the TRUE match count; `issues` is only a
                # page, so the held set can be strictly smaller — the one
                # site in the six where the offer must say what it can
                # actually cash instead of promising "the rest".
                source_total=total_count,
            )
            message += _capped.body
            _remainder = _capped.remainder
            _complete = _capped.complete
            # 2459 (Arch's rule 1): what this read showed, from the read's data:
            # each item's own repository, else the repository the connector read
            # was scoped to (the native read lists the default repo, so it gets no
            # such fallback). A full native window may hold more: never a single.
            _read_repo = _named_repo if connector_result.issues is not None else None
            record_shown_issues(
                session_id,
                _user_id,
                [(repo_of_item(i) or _read_repo, i.get("number")) for i in issues],
                total=max(total_count, 2) if _issues_window_full else total_count,
            )
        elif _filters_applied:
            # #2186: a filtered read that found nothing names its whole
            # scope; the #2040 default-repo count would not share the filter.
            # #2194: same scope rule as the count header.
            message = compose_empty_line(state_word=_state_word, **_scope_kw)
        else:
            if _named_repo:
                # A named repo is read repo-wide, so this line already
                # names its whole scope.
                message = f"No open issues in {_named_repo} right now."
            elif _assignee_scoped:
                # #2040 (CXO): the empty line names its scope, and when the
                # default repo has open issues the scope excluded, says so
                # as a statement pointing at them. One extra read, only here.
                message = "You have no open issues assigned to you."
                _repo_open = await svc._default_repo_open_issue_count(_user_id)
                if _repo_open is not None and _repo_open[1] > 0:
                    _repo, _n = _repo_open
                    _there = (
                        f"There is 1 open issue in {_repo}."
                        if _n == 1
                        else f"There are {_n} open issues in {_repo}."
                    )
                    message += f" {_there} Say 'show open issues in {_repo}' to see them."
            else:
                message = "You don't have any open issues right now."

        if not issues:
            # #2186 (E4): on the empty branches there is no list to sit above;
            # the sentence follows the one-line answer.
            _unapplied = _unapplied_sentences(_unhonoured, _repo_unresolved)
            if _unapplied:
                message += " " + _unapplied

        _ctx: Dict[str, Any] = {"issue_count": total_count if issues else 0}
        if _assignee_scoped:
            _ctx["scope"] = "assigned_to_you"
        if _filters_applied:
            _ctx["filters"] = dict(_qualifiers)
        if _unhonoured:
            # Issue 2893 (Arch, mail 01MB1GHF8YZHVHKN5ZECY1RCXT): the list holds each
            # qualifier as the reply writes it, escaped. What is stored is the words as
            # typed (2896: a stored value carries no backslash).
            _ctx["unhonoured_qualifiers"] = [plain_text(q) for q in _unhonoured]
        if _repo_unresolved:
            _ctx["unresolved_repo"] = _repo_unresolved
        if _repo_open is not None:
            # The OUTCOME for next-turn context (#1738), not just the string.
            _ctx["default_repo"] = _repo_open[0]
            _ctx["default_repo_open_issue_count"] = _repo_open[1]

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": "query",
                "action": "list_issues_query",
                "context": _ctx,
                **svc._arm_list_remainder(
                    session_id, _principal_from_intent(intent), _remainder, complete=_complete
                ),
            },
        )

    except Exception as e:  # silent-ok: #1423 — top-level handler boundary; failure now returns an honest error result (success=False + error/error_type) with traceback instead of success=True
        svc.logger.error(f"Failed to list issues: {e}", exc_info=True)
        return IntentProcessingResult(
            success=False,
            message="I wasn't able to fetch your issues right now. Please try again in a moment.",
            intent_data={
                "category": "query",
                "action": "list_issues_query",
                "context": {"error": str(e)},
            },
            error=str(e),
            error_type="list_issues_error",
        )


async def _default_repo_open_issue_count(
    svc: "IntentService", user_id: Optional[str]
) -> Optional[Tuple[str, int]]:
    """#2040: ``(default_repo, open issue count)`` for the empty
    assigned-to-you line, or None when it can't be stated honestly.

    The cheapest existing call that returns a count: the same adapter's
    ``list_open_issues`` scoped to the user's default repo with a one-item
    page; ``total`` is the search's own ``total_count``. No new adapter
    method. The repo comes from ``get_user_default_repo`` (the user-scoped
    store, no env fallback, no recovery write). Any miss or failure returns
    None and the reply keeps only the scoped line: no count we couldn't read.
    """
    if not user_id:
        return None
    try:
        from services.integrations.github.repo_resolver import get_user_default_repo
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        repo = await get_user_default_repo(UUID(str(user_id)))
        if not repo:
            return None
        result = await GitHubMCPSpatialAdapter().list_open_issues(user_id, limit=1, repository=repo)
        if result.issues is None:
            return None
        total = result.total if result.total is not None else len(result.issues)
        return repo, int(total)
    except Exception as e:  # silent-ok: logged; the reply keeps only the scoped line
        svc.logger.warning("default_repo_open_issue_count_failed", error=str(e))
        return None


def _slotfill_issue_request(message: str) -> dict:
    """Deterministic slot-fill for issue-write requests (2026-07-09).

    Root cause this covers: the classification prompt's JSON schema carries
    NO entity fields and ENTITY_EXTRACTION_PROMPT has zero callers, so
    ``intent.context``'s repository/title/body keys were a consumer contract
    with no producer — every chat-created issue silently used the fallback
    title and the user's DEFAULT repo (live-proven on alpha: a write aimed
    at an explicitly-named repo landed on the stale default instead). Same
    house pattern as the #1066 issue-number regex fallback. The general fix
    (entity-bearing classifier schema / wiring the orphaned extraction
    stage) is flagged for ADR-073.
    """
    import re as _re

    out: dict = {}
    if not message:
        return out
    # owner/repo — URL form first (else "github.com/owner" would match as
    # the pair); then a bare pair NOT preceded by a dot/slash (domain guard).
    m = _re.search(r"github\.com/([A-Za-z0-9._-]+/[A-Za-z0-9._-]+)", message)
    if not m:
        # owner must contain a letter — excludes fractions/dates ("1/2",
        # "7/9"); all-digit orgs (rare) can still use the URL form above.
        m = _re.search(
            r"(?<![./\w])((?=[A-Za-z0-9-]*[A-Za-z])[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?/[A-Za-z0-9._-]+)\b",
            message,
        )
    if m:
        out["repository"] = m.group(1).removesuffix(".git")
    # #1649: paired-quote alternation \u2014 each quote style closes with its
    # own mate, so an apostrophe INSIDE a double-quoted span ("the issue's
    # body") can't truncate the capture the way the older shared
    # open/close class does. Group helper picks whichever pair matched.
    _qspan = '(?:"([^"]+)"' "|\u201c([^\u201d]+)\u201d" "|'([^']+)'" "|\u2018([^\u2019]+)\u2019)"

    def _qcap(match) -> str:
        return next((g for g in match.groups() if g is not None), "")

    # #1649: True when the title came from the DERIVED about-form rather
    # than an explicit marker word (titled/subject/title/called/named/
    # colon/to-form). The bare unquoted description form below is only
    # unambiguous in a marker-dictated ask.
    _title_from_about = False

    # #1649 live find (2026-08-18): PM's exact form \u2014 `open a new
    # issue, with the subject "issue body test" and description "\u2026"`
    # \u2014 carried "subject", a marker word NO extraction knew, so the
    # gate asked "What's it about?" with the answer already in hand
    # (teach-then-ignore). A quoted span introduced by titled/subject/
    # title/called/named IS the title, verbatim. Anchored to the
    # marker word \u2014 never a loose quoted string on its own.
    # #1649 REWORK (PM live 2026-08-29, v64): the old standalone
    # titled-form pattern that ran before this one used a SHARED
    # open/close quote class that knew straight and curly-DOUBLE quotes
    # but not curly-single \u2014 `titled \u2018Login timeout\u2019` (smart-quote
    # input) extracted NOTHING while the description pattern below
    # (paired _qspan) captured its slot fine: byte-exact the
    # "description captured, title dropped" asymmetry PM hit. One
    # pattern now \u2014 every marker word, every quote style, the same
    # paired-quote alternation the body form uses.
    m = _re.search(
        r"\b(?:subject|titled?|called|named)\b\s*"
        r"(?:(?:of|is|being|should\s+be|must\s+be)\s+|[:,]\s*)?" + _qspan,
        message,
        _re.IGNORECASE,
    )
    if m:
        out["title"] = _qcap(m)
    if "title" not in out:
        # #1386-B2 live find (2026-07-12): the natural colon-introduced form —
        # `create an issue [in owner/repo]: 'Title here'` — carried no
        # "titled" keyword, missed extraction, and shipped the garbage
        # fallback title. A quoted span introduced by a colon after
        # issue/ticket wording is the title.
        # #2110 (CXO, 2026-10-20): the colon-and-quotes form may end with the
        # repo clause the invitation's example carries ("… in owner/repo"); the
        # title is the quoted span, the clause is read by the repository pattern
        # above. Same literal, one optional tail; no new binder.
        m = _re.search(
            r"\b(?:issue|ticket)\b[^:\n]*:\s*['\"\u2018\u201c](.+?)['\"\u2019\u201d]"
            r"(?:\s+(?:in|for|on)\s+\S+)?\s*$",
            message,
        )
        if m:
            out["title"] = m.group(1)
    if "title" not in out:
        # #1386-B3' live find (2026-07-12): the natural update form —
        # `change/update/rename the title [of issue #N] to 'X'` — carried
        # neither "titled" nor a colon; the update fired with no fields.
        m = _re.search(
            r"\btitle\b[^'\"\u2018\u201c\n]*\bto\s*['\"\u2018\u201c](.+?)['\"\u2019\u201d]",
            message,
        )
        if m:
            out["title"] = m.group(1)
    if "title" not in out:
        # #1543/#1411 live find (2026-08-09): the UNQUOTED to-form -- PM's
        # natural "change the title of issue #108 to test new regressions"
        # carries no quotes, so the #1386-B3' quoted pattern above missed it
        # and the update reached the handler with NO fields ("no fields to
        # update"). Requires an update verb before "the title" so "add the
        # title to the issue" can't capture "the issue" as a title.
        m = _re.search(
            r"\b(?:change|update|rename|edit|modify|set)\b[^\n]*?"
            r"\bthe\s+title\b[^\n]*?\bto\s+(.+)$",
            message,
            _re.IGNORECASE,
        )
        if m:
            _t = m.group(1).strip()
            # #1567: a trailing repo-routing clause ("in owner/repo" /
            # "in the test-piper-morgan repository") is routing, not
            # title, not subject: same treatment the about-form below gives
            # the owner/name shape.
            from services.intent_service.repo_clarification import (
                strip_trailing_repo_clause,
            )

            _t = strip_trailing_repo_clause(_t)
            _t = _t.strip().strip("\"'\u2018\u2019\u201c\u201d").rstrip(" .!?,;:")
            if _t:
                out["title"] = _t
    if "title" not in out:
        # #1649: the UNQUOTED equivalent of the subject form — `open an
        # issue with the subject login flakiness [and description …]`.
        # Anchored to the explicit marker chain (issue/ticket wording,
        # then with/whose/using + subject/title) so loose nouns are
        # never scavenged — a wrong confident title is worse than the
        # question. Bounded by a following description/body marker, a
        # newline, or end of message.
        m = _re.search(
            r"\b(?:issue|ticket|bug)\b[^\n]*?"
            r"\b(?:with|whose|using)\s+(?:the\s+|a\s+)?(?:subject|title)\s+"
            r"(?:(?:of|is|being)\s+)?(.+?)"
            r"(?=\s*,?\s*(?:and|with)\s+(?:the\s+|a\s+)?"
            r"(?:description|body)\b|\s*(?:\n|$))",
            message,
            _re.IGNORECASE,
        )
        if m:
            _t = m.group(1).strip()
            # a trailing "in owner/repo" / "in the X repository" clause
            # is repo routing, not subject (#1567).
            from services.intent_service.repo_clarification import (
                strip_trailing_repo_clause,
            )

            _t = strip_trailing_repo_clause(_t)
            _t = _t.strip().strip("\"'‘’“”").rstrip(" .!?,;:")
            if _t:
                out["title"] = _t
    if "title" not in out:
        # #1543: the "about X" form -- `create an issue [in owner/repo]
        # about X`. Verify-first finding (2026-08-09): this extraction
        # NEVER existed -- git -S/-G over this function's whole history
        # (042cee411 -> ff9febf01 -> HEAD) shows titled/colon/to-form only --
        # while the #1212 no-repo degrade copy below has been TEACHING
        # exactly this phrasing ('create an issue in owner/repo about
        # testing.'). Live result: the raw command, truncated, shipped as
        # the title (#108: "Issue: create an issue in mediajunkie/test-pi...").
        # #1649: bounded by a following `and/with (the) description/body`
        # marker — `…about the login and the description is "…"` titles
        # "the login", not the whole tail (the description clause is the
        # body's, extracted below). The boundary only fires when the
        # marker is followed by a filler word, colon, or quote — i.e.
        # when it is actually GIVING a description — so a noun phrase
        # ("…about the title and description fields being swapped")
        # keeps the whole tail as the title, exactly as before.
        m = _re.search(
            r"\b(?:issue|ticket|bug)\b[^\n]*?\babout\s+(.+?)"
            r"(?=\s*,?\s*(?:and|with)\s+(?:the\s+|a\s+)?"
            r"(?:description|body)\s*(?:(?:of|is|being|saying)\b"
            r"|[:\"“'‘])|\s*$)",
            message,
            _re.IGNORECASE,
        )
        if m:
            _t = m.group(1).strip()
            # a trailing "in owner/repo" / "in the X repository" clause is
            # repo routing, not subject (#1567: natural form added).
            from services.intent_service.repo_clarification import (
                strip_trailing_repo_clause,
            )

            _t = strip_trailing_repo_clause(_t)
            _t = _t.strip().strip("\"'\u2018\u2019\u201c\u201d").rstrip(" .!?,;:")
            if _t:
                out["title"] = _t
                _title_from_about = True
    # with body "..." / body '...' \u2014 #1649: `description "\u2026"` added (PM's
    # live form), plus the of/is/colon fillers and the paired-quote
    # alternation so an apostrophe inside the quoted description
    # survives the capture.
    m = _re.search(
        r"\b(?:body|description)\b\s*" r"(?:(?:of|is|being|saying)\s+|[:,]\s*)?" + _qspan,
        message,
        _re.IGNORECASE,
    )
    if m:
        _b = _qcap(m)
        if _b:
            out["body"] = _b
    if "body" not in out:
        # #1649: the UNQUOTED equivalent \u2014 `\u2026and (the) description users
        # can't log in reliably` (to end of message). Anchored to the
        # explicit marker (with/and/whose + description/body). BARE
        # content after the marker (no filler word/colon) is only
        # unambiguous in a marker-DICTATED ask (an explicit subject/
        # titled marker earlier in the message); otherwise a noun phrase
        # like "\u2026with the description field bug" would scavenge "field
        # bug" as the body. Unmarked asks require the filler/colon \u2014
        # `\u2026and the description is X` \u2014 to count as slot-giving.
        _marker_dictated = "title" in out and not _title_from_about
        # No comma in the filler set: "…title and description, both
        # broken" must not read the comma as slot-giving.
        _filler = r"(?:(?:of|is|being|saying)\s+|:\s*)"
        m = _re.search(
            r"\b(?:with|and|whose)\s+(?:the\s+|a\s+)?(?:description|body)\b"
            r"\s*" + (_filler + "?" if _marker_dictated else _filler) + r"\s*(.+)$",
            message,
            _re.IGNORECASE | _re.DOTALL,
        )
        if m:
            _b = m.group(1).strip().strip("\"'\u2018\u2019\u201c\u201d").strip()
            if _b:
                out["body"] = _b
    return out


async def handle_create_issue(
    svc: "IntentService",
    intent: Intent,
    workflow_id: str,
    session_id: str,
    user_id: Optional[str] = None,
) -> IntentProcessingResult:
    """
    Handle create_issue/create_ticket action.

    Creates GitHub issue using domain service.

    GREAT-4D Phase 1: First EXECUTION handler implementation.
    Issue #494: Added better defaults from PIPER.md config.
    Issue #943: Added pre-flight check for GitHub configuration.
    Issue #1510: Collaborate-first gate — compose-phrased/ambiguous
    requests draft-and-ask instead of executing, unless the user has
    declared execute mode.
    """
    # ── #1510 collaborate-first gate (BEFORE the GitHub preflight: drafting
    # together needs no connector). The Jake shape — "help me write a
    # ticket about X" — classified as create_ticket and executed, because
    # the classifier has no compose-side action name AND this handler had
    # no mode awareness. The gate holds for compose framing always, for
    # ambiguous framing under the (default) collaborate mode, and never
    # for explicit imperatives; declared mode is per-user, persisted in
    # users.preferences (see collaboration_gate.py).
    from services.intent_service import collaboration_gate as _collab_gate

    _gate_message = intent.original_message or (
        (intent.context or {}).get("original_message") or ""
    )
    _gate_user = user_id or _principal_from_intent(intent)
    # #1571: a confirmed drafted-issue acceptance carries the
    # destructive_confirmed marker (#1190's CONFIRMED_CONTEXT_KEY) — the
    # explicit "file it" turn already gave consent, so the gate never
    # re-asks (the double-confirm friction PM hit live 2026-08-15).
    from services.intent_service.destructive_confirm import (
        CONFIRMED_CONTEXT_KEY as _confirmed_key,
    )

    _already_confirmed = bool((intent.context or {}).get(_confirmed_key))
    if not _already_confirmed and await _collab_gate.gate_holds(
        intent.action, _gate_message, _gate_user
    ):
        _gate_slots = svc._slotfill_issue_request(_gate_message)
        _gate_subject = (intent.context or {}).get("title") or _gate_slots.get("title")
        # #1649: an explicitly-stated description (`…and description
        # "Y"` / `with the body "Y"`) is a GIVEN slot with the same
        # standing as the subject — the gate must never re-ask for what
        # the ask already said (PM live 2026-08-18: both slots given in
        # quotes, still got "What's it about?").
        _gate_body = (intent.context or {}).get("description") or _gate_slots.get("body")
        _gate_repo = (intent.context or {}).get("repository") or _gate_slots.get("repository")
        # #1695: the finalized execute/file path (below, strip_repo_phrase_for
        # at the repository-resolution site) already strips a trailing
        # "...in test-piper-morgan" routing phrase from the title once
        # `repository` resolves — but the ARMED draft echoed to the user
        # HERE, before any resolution runs, still carried it verbatim
        # (PM's compose-framed repro: "draft an issue about the login bug
        # in test-piper-morgan" armed with subject "the login bug in
        # test-piper-morgan"). Resolve-or-strip at arm time, using the
        # SAME resolver the execute path falls back to (get_user_default_repo
        # — a DB read via ConnectorConfigService, not a GitHub connector
        # call, so this holds the gate's "drafting needs no connector"
        # invariant): an already-known slash-form repo first (zero-cost,
        # already extracted above), else the user's configured default.
        # No match (bare name isn't the default, or no default set) means
        # the phrase is left untouched rather than guessed at — the
        # about-form's #1567 slot-fill already stripped anything
        # svc-evidently repo-shaped (owner/name, "the X repository").
        if _gate_subject:
            _strip_target = _gate_repo
            if not _strip_target and _gate_user:
                try:
                    from uuid import UUID as _UUID

                    from services.integrations.github.repo_resolver import (
                        get_user_default_repo as _get_default_repo,
                    )

                    _strip_target = await _get_default_repo(_UUID(str(_gate_user)))
                except (ValueError, TypeError):
                    _strip_target = None
            if _strip_target:
                from services.intent_service.repo_clarification import (
                    strip_repo_phrase_for as _strip_repo_phrase_for,
                )

                _gate_subject = _strip_repo_phrase_for(_gate_subject, _strip_target)
        # Issue 2701 (CXO and Arch 12-17): a connection KNOWN to need reconnecting
        # (a stale or cutover grant) is answered here, before any draft is offered or
        # armed, with the reply the create gate gives. Anything else lets the draft go
        # ahead as before (see the helper).
        from services.intent_service.handlers.github_reconnect import known_reconnect_reply

        _gate_reconnect = await known_reconnect_reply(
            svc, _gate_user, "create_issue", "create that issue"
        )
        if _gate_reconnect is not None:
            return _gate_reconnect
        # #2379 (Arch 2026-11-15 15:49; CXO 2026-11-16 16:08: "it must replace the
        # confirm and the create's draft offer entirely"). On a GitHub App
        # connection, a draft aimed at a repository the App isn't installed on is
        # answered here, before any draft is offered or armed. The repository is
        # the one named, else the default a write would use (a database read).
        # Drafting still needs no connector: with no App grant, or if this check
        # itself fails, the answer is None and the draft goes ahead.
        _gate_target = _gate_repo
        if not _gate_target and _gate_user:
            try:
                from services.integrations.github.repo_resolver import (
                    get_user_write_target as _gate_write_target,
                )

                _gate_target = await _gate_write_target(_gate_user)
            except Exception:  # silent-ok: #2379 — an unreadable default leaves the draft as it was; the write's own check still holds (logged)
                svc.logger.warning("draft_gate_write_target_read_failed", exc_info=True)
                _gate_target = None
        from services.mcp.consumer.github_adapter import (
            github_app_write_refusal_line as _gate_app_refusal_line,
        )

        # drafting=True (Arch 2026-11-16 16:45): if the check itself breaks, the
        # draft goes ahead; it arms no write, and the confirm makes the check.
        _gate_refusal = await _gate_app_refusal_line(_gate_user, _gate_target, drafting=True)
        if _gate_refusal is not None:
            return IntentProcessingResult(
                success=False,  # nothing was drafted or written
                message=_gate_refusal,
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    NOT_PERFORMED_KEY: NotPerformed.DEGRADED,
                    "repository": _gate_target,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )
        # #1970 step 1: resolve the (unverified) router hint and log it
        # ALONGSIDE the regex read — this backstop path does not yet
        # thread the hint into gate_holds's own decision (only the rail
        # block does, above), so this is observation only: both values
        # on the record, plus the structured disagreement event when
        # they differ (evidence for retiring _EXECUTE_RE alternatives).
        from services.intent_service import consent_gate as _consent_telemetry
        from services.intent_service.inversion_live import (
            resolve_framing_hint as _resolve_framing_hint_gate,
        )
        from services.shared_types import Outwardness

        _gate_raw_hint = _resolve_framing_hint_gate(intent)
        _gate_regex_framing = _collab_gate.classify_framing(_gate_message)
        _gate_valid_hint = _gate_raw_hint if _collab_gate.is_valid_framing(_gate_raw_hint) else None
        _consent_telemetry.log_framing_disagreement_if_any(
            intent.action,
            _gate_valid_hint,
            _gate_regex_framing,
            _consent_telemetry.outwardness_for_action(intent.action) or Outwardness.PRIVATE,
        )
        svc.logger.info(
            "collaboration_gate_held",
            action=intent.action,
            framing=_gate_regex_framing,
            framing_hint=_gate_valid_hint,
            user_id=_gate_user,
            subject_given=bool(_gate_subject),
            body_given=bool(_gate_body),
        )
        # #1649: mirror the given slots onto the filing intent NOW (the
        # _bind_body_prose mirroring, one turn earlier): "file it as is"
        # re-dispatches THIS intent through the create rail, where
        # context wins the title/description precedence chains — so the
        # STATED subject and description are what actually file.
        if _gate_subject or _gate_body:
            intent.context = dict(intent.context or {})
            if _gate_subject:
                intent.context["title"] = _gate_subject
            if _gate_body:
                intent.context["description"] = _gate_body
        # #1571: bind the rendered draft as a pending action (kind
        # drafted_issue) so "file it (as is)" next turn IS the
        # confirmation and files THIS draft through the real rail —
        # no re-classification, no second ask, no lost draft. The
        # drafted_issue_pending flag is the _apply_soft_offer clobber
        # guard (#1605 belt).
        # #1630: armed with subject=None too — a subjectless ask
        # ("help me write a ticket") used to arm nothing, so the answer
        # to "What's it about?" was a bare prose turn stealable by the
        # greedy chain (the exact #1627 theft, one turn earlier). The
        # minimal subjectless carrier puts the #1627 hold over that
        # first answer; the first bound prose names the draft
        # (drafted_issue.derive_subject_from_prose) and seeds its body.
        _draft_bound = False
        if session_id:
            from services.intent_service import drafted_issue as _di

            # Issue 2500 (Arch 01M8W234ET): in this one branch, about to arm the
            # SUBJECTLESS carrier, text after the ask's first colon is the person's
            # first answer ("draft an issue: login page fails to load on Safari"),
            # bound by the code the next turn uses. Only what the draft shows.
            _first_answer = (
                None if (_gate_subject or _gate_body) else _di.first_answer_in_ask(_gate_message)
            )
            if _first_answer:
                _started = _di.start_draft_from_first_answer(
                    intent,
                    _first_answer,
                    repository=_gate_repo,
                    session_id=session_id,
                    user_id=_gate_user,
                    intent_service=svc,
                )
                return IntentProcessingResult(
                    success=True,
                    message=_started["message"],
                    intent_data={
                        **(_started.get("intent_data") or {}),
                        "category": intent.category.value,
                        "action": intent.action,
                        "confidence": intent.confidence,
                        "collaboration_gate": True,
                        # False only when the store failed; the reply then says so.
                        "drafted_issue_pending": bool(_started.get("requires_clarification")),
                    },
                    workflow_id=workflow_id,
                    requires_clarification=True,
                    clarification_type="collaboration_draft",
                )
            svc.workflow_offer_service.set_pending_offer(
                session_id,
                _di.build_drafted_issue_offer(
                    intent,
                    subject=_gate_subject,
                    repository=_gate_repo,
                    body=_gate_body,
                    # #1665: the per-state open ask, from the SAME
                    # function build_collaboration_response embeds below
                    # (draft_bound=True — the offer only arms with a
                    # session) — stored verbatim, never re-rendered.
                    question=_collab_gate.draft_open_question(
                        _gate_subject, _gate_body, draft_bound=True
                    ),
                ),
                user_id=_gate_user,
            )
            _draft_bound = True
        return IntentProcessingResult(
            success=True,
            message=_collab_gate.build_collaboration_response(
                subject=_gate_subject,
                repository=_gate_repo,
                draft_bound=_draft_bound,
                body=_gate_body,
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "collaboration_gate": True,
                "drafted_issue_pending": _draft_bound,
            },
            workflow_id=workflow_id,
            requires_clarification=True,
            clarification_type="collaboration_draft",
        )

    # Issue #943 pre-flight, rebuilt for #1220/#1382 (2026-07-09): the old gate
    # checked GITHUB_TOKEN/PAT only, so a user connected via the OAuth flow
    # (the tester path on hosted — no PAT anywhere) was told "not connected"
    # before any call could run. The router's is_available() recognizes the
    # per-user OAuth binding OR the legacy PAT config.
    from services.integrations.github.github_integration_router import (
        GitHubIntegrationRouter,
    )

    github_router = GitHubIntegrationRouter()
    _user_id = user_id or _principal_from_intent(intent)
    await github_router.initialize(user_id=_user_id)

    from services.integrations.github.read_failed import GitHubReadFailed

    try:
        _github_available = await github_router.is_available()
    except GitHubReadFailed as _gate_failed:
        return svc._github_gate_failed(_gate_failed, "create_issue", "create that issue")
    if not _github_available:
        from services.intent_service.write_confirm_words import (
            ISSUE_NOT_WORKING_TODO_HINT,
        )

        return IntentProcessingResult(
            success=False,  # #2280: not connected, so not performed
            # Issue 2411 (CXO 11-22, 01M82HRJC4): what a new tester gets. No code
            # word on screen; it says nothing was added and how to ask for a todo.
            # The words stay a literal here: the #2280 pin finds not-connected
            # replies by their text at the call site.
            message=(
                "GitHub isn't connected yet. Connect it in Settings → Integrations and "
                f"I can create GitHub issues for you. {ISSUE_NOT_WORKING_TODO_HINT}"
            ),
            intent_data={
                NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    try:
        from services.configuration.piper_config_loader import piper_config_loader

        # Issue #494: Load GitHub config for defaults
        github_config = piper_config_loader.load_github_config()

        # Extract issue details from intent. #1543 (2026-08-09): the old
        # fallback here -- f"Issue: {intent.original_message[:50]}" -- shipped
        # the RAW COMMAND, truncated mid-word, as the live title of #108
        # ("Issue: create an issue in mediajunkie/test-piper-morgan a").
        # No fallback title: if neither context nor slot-fill yields a
        # subject, we ASK below (the #1490 shape) instead of titling garbage.
        title = intent.context.get("title")
        # 2026-07-09: deterministic slot-fill BEFORE defaults — see
        # _slotfill_issue_request's docstring for why context is empty here.
        slots = svc._slotfill_issue_request(
            intent.original_message or intent.context.get("original_message") or ""
        )
        # Permanent write-path diagnostic (2026-07-09): the live first-real-write
        # chase burned four deploy loops because THIS hop had zero observability
        # on hosted. One INFO line = message seen, context carried, slots
        # extracted, action taken. Keep it.
        _slog_diag = __import__("structlog").get_logger(__name__)
        _slog_diag.info(
            "create_issue_inputs",
            action=intent.action,
            original_message_head=utterance_preview(intent.original_message or "", 120),
            context_keys=sorted(intent.context.keys()) if intent.context else [],
            context_repo=intent.context.get("repository") or intent.context.get("repo"),
            slots=slots,
        )
        title = title or slots.get("title")
        from services.intent_service.write_confirm_words import bound_write_values

        # #2304 (Arch 11-06 13:23): a confirmed "yes" creates the title in the repo
        # its question showed, bound at ask time; no second extraction or strip.
        _bound_issue = bound_write_values(intent, "create_issue")
        if _bound_issue:
            title = _bound_issue["title"]
        # #1543 REWORK (PM live 2026-08-29, v64): the raw-capture MOVED
        # — with the garbage fallback TITLE gone, the old
        # `or intent.original_message` fallback here shipped the raw
        # command verbatim as the issue BODY (test-piper-morgan#111;
        # filed as #1554, confirmed live in the v64 round). The body is
        # described content or NOTHING: no extractable description
        # means an empty body, never an echo of the command that asked
        # for the issue.
        description = intent.context.get("description") or slots.get("body") or ""
        # Issue 2501: a question armed after a repository answer bound the held
        # body too; the "yes" writes exactly that.
        if _bound_issue and "body" in _bound_issue:
            description = _bound_issue["body"] or ""
        repository = (
            intent.context.get("repository")
            or intent.context.get("repo")
            or slots.get("repository")
        )
        if _bound_issue:
            repository = _bound_issue["repository"]

        # #1641: natural "in the X repository" phrasing — the SAME
        # extraction the #1567 answers use — now resolves on the create
        # path too (owner/name keeps working via the slot-fill above).
        # A user-NAMED repo that doesn't resolve ASKS (session
        # permitting, via the #1567 carrier) or refuses honestly — it is
        # never silently second-guessed by the default (the wrong-repo
        # write is the worse failure).
        if not repository:
            from services.intent_service.repo_clarification import (
                extract_natural_repo_name,
                resolve_repo_name,
            )

            _named = extract_natural_repo_name(
                intent.original_message or intent.context.get("original_message") or ""
            )
            if _named:
                if "/" in _named:
                    repository = _named
                else:
                    _res = await resolve_repo_name(_user_id, _named)
                    if _res.status == "resolved":
                        repository = _res.full_name
                    else:
                        ask = await svc._ask_for_repository(
                            intent,
                            None,
                            session_id,
                            _user_id,
                            asked_name=_named,
                            resolution=_res,
                            operation="create the issue",
                        )
                        if ask is not None:
                            return ask
                        return IntentProcessingResult(
                            success=True,
                            message=(
                                f"I couldn't match '{markdown_literal(_named)}' to one of "
                                "your repositories, so I haven't created "
                                "the issue. Tell me the repository "
                                "(owner/name) and I'll create it there."
                            ),
                            intent_data={
                                "category": intent.category.value,
                                "action": intent.action,
                                "confidence": intent.confidence,
                            },
                            workflow_id=workflow_id,
                            requires_clarification=True,
                            clarification_type="repository_required",
                        )

        # Issue #494: Fall back to default repository from config
        # #1366 Component A: default_repository must come from the per-user,
        # DB-backed ConnectorConfigService, not the single unscoped file — on a
        # shared instance the file read would hand every user PM's own default repo.
        # #2205 (Arch 2026-10-29 13:48): a WRITE uses only a default the user
        # designated; an auto-picked or source-less default asks CXO's question.
        if not repository:
            _target_ask = await svc._write_target_ask(
                intent, None, session_id, user_id or _user_id, workflow_id
            )
            if _target_ask is not None:
                return _target_ask
            from services.integrations.github.repo_resolver import (
                get_user_write_target,
            )

            repository = await get_user_write_target(user_id or _user_id)
            svc.logger.info(
                f"Using default repository from config: {repository}",
                extra={"repository": repository, "session_id": session_id},
            )

        # Issue #1212: graceful degradation. If no repo was named in the
        # request AND no valid default is configured, `repository` is empty /
        # not "owner/repo" — calling create_issue with it raises "Repository
        # must be in 'owner/repo' format", which UserFriendlyErrorService has
        # no pattern for, so it surfaced the generic "Something unexpected
        # happened" (Q16). Degrade honestly + actionably instead, like the
        # missing-token pre-flight above.
        if not repository or "/" not in repository:
            return IntentProcessingResult(
                success=True,
                message=(
                    "I couldn't tell which repository to create the issue in. "
                    "Set a default repository in Settings → GitHub, or tell me "
                    'which one — e.g. "create an issue in owner/repo about testing."'
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )

        # #1543 REWORK (PM live 2026-08-29, v64): the about-form kept a
        # bare trailing "in test-piper-morgan" in the title — no slash,
        # no "repository" word, so strip_trailing_repo_clause could not
        # KNOW it was a repo at extraction time. HERE the write's actual
        # target is known: a trailing phrase NAMING the routed repo is
        # routing, not subject — strip it. A phrase naming anything
        # else ("…timeout in production") stays untouched: we don't
        # guess which bare nouns are repos.
        if title and not _bound_issue:
            from services.intent_service.repo_clarification import (
                strip_repo_phrase_for,
            )

            title = strip_repo_phrase_for(title, repository)

        # #1543 honest-ask (the #1490 shape: ask rather than guess). No
        # extractable subject anywhere -- context, quoted/colon/to/about
        # slot-fill -- means we do NOT know what the issue is about; the
        # old behavior invented a title from the raw command text. Ask,
        # and teach the forms that work (incl. the about-form the #1212
        # copy above has always promised).
        if not title:
            # 2461 (CXO 2026-11-27): the question always carries the sentence the
            # never-connected reply already ends with, so a person who wanted a
            # list item has a way out. On a connected account "add a task to the
            # Launch project: …" reached this question and was offered only an
            # issue. Keyed on the route, not on the person's words; the route
            # itself is 2425 and 2461.
            from services.intent_service.write_confirm_words import ISSUE_TODO_HINT

            return IntentProcessingResult(
                success=True,
                message=(
                    "What should the issue be about? Give me a subject — "
                    'e.g. "create an issue in owner/repo about flaky login '
                    "tests\" or a quoted title — and I'll create it. "
                    f"{ISSUE_TODO_HINT}"
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="issue_title_required",
            )

        # Issue #494: Use default labels from config if none specified
        labels = intent.context.get("labels")
        if not labels and github_config.default_labels:
            labels = github_config.default_labels

        # Create issue — through the ROUTER (#1220 write-path cutover):
        # connector-first over the user's OAuth grant with the #1322
        # read-back guard; native PAT only when the connector write
        # definitively never fired. The legacy GitHubDomainService call
        # this replaces bypassed the guard entirely (the miss the
        # 2026-07-09 first-real-write attempt exposed).
        _owner, _repo = repository.split("/", 1)
        # #2097: before a SECOND create of a title already open in the repo,
        # ask (armed through the drafted-issue carrier; "yes" re-dispatches
        # this intent with the allow marker, "no" sets it aside). A failed
        # check never blocks the write.
        from services.intent_service import drafted_issue as _di_dup

        if session_id and not (intent.context or {}).get(_di_dup.ALLOW_DUPLICATE_CONTEXT_KEY):
            _existing = await github_router.find_open_issue_by_title(
                title, owner=_owner, repo_name=_repo
            )
            if _existing and _existing.get("number"):
                _dup_intent = copy.copy(intent)
                _dup_intent.context = dict(intent.context or {})
                _dup_intent.context[_di_dup.ALLOW_DUPLICATE_CONTEXT_KEY] = True
                _dup_intent.context["title"] = title
                _dup_intent.context["description"] = description
                _dup_question = _di_dup.duplicate_issue_question(
                    title, repository, int(_existing["number"])
                )
                _dup_offer = _di_dup.build_drafted_issue_offer(
                    _dup_intent,
                    subject=title,
                    repository=repository,
                    body=description,
                    question=_dup_question,
                )
                _dup_offer["decline_message"] = (
                    f"Okay — nothing new was filed. #{int(_existing['number'])} stays as it is."
                )
                svc.workflow_offer_service.set_pending_offer(
                    session_id, _dup_offer, user_id=user_id
                )
                return IntentProcessingResult(
                    success=True,
                    message=_dup_question,
                    intent_data={
                        "category": intent.category.value,
                        "action": intent.action,
                        "confidence": intent.confidence,
                        "duplicate_issue_number": int(_existing["number"]),
                        "drafted_issue_pending": True,
                    },
                    workflow_id=workflow_id,
                    requires_clarification=True,
                )
        # #1680: the consequential row is written right after the call, on every outcome.
        from services.security.audit_logger import audit_logger

        _audit_kwargs: Dict[str, Any] = {
            "site": "github.chat.create_issue",
            "user_id": _user_id,
            "resource_type": "github_repository",
            "resource_id": repository,
            "message": f"Create issue in {repository}",
            "credits_spent": False,
            "session_id": session_id,
        }
        try:
            issue = await github_router.create_issue(
                title=title,
                body=description,
                labels=labels or [],
                assignees=intent.context.get("assignees", []),
                owner=_owner,
                repo_name=_repo,
            )
        except Exception as _write_err:
            _a_status, _a_details = _github_write_audit_outcome(_write_err)
            await audit_logger.log_consequential_action(
                status=_a_status, details=_a_details, **_audit_kwargs
            )
            raise
        await audit_logger.log_consequential_action(
            status="success" if issue else "unconfirmed",
            details={"issue_number": issue.get("number")}
            if issue
            else {"write_unconfirmed": "empty_result"},
            **_audit_kwargs,
        )

        # #2097 (CXO's words): the number, the title and the full repo —
        # the reply a user can check against GitHub without guessing.
        _issue_number = issue.get("number")
        svc._mark_last_create(
            session_id, user_id or _principal_from_intent(intent), refused_repo=None
        )
        return IntentProcessingResult(
            success=True,
            message=(
                f'Created issue #{_issue_number}, "{markdown_literal(issue.get("title") or title)}", '
                f"in {markdown_literal(repository)}."
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "issue_number": _issue_number,
                "issue_url": issue.get("html_url"),
                "repository": repository,
                "used_default_repo": not intent.context.get(
                    "repository"
                ),  # Issue #494: Track if default was used
                # ADR-078 OQ-3 (#1394): the uniform "creation-result" shape the
                # central observer recognizes → one session_activity ledger row.
                # The handler stays ledger-ignorant; it just declares what it made.
                "created_activity": {
                    "action_type": "issue_created",
                    "target_ref": f"{repository}#{_issue_number}",
                    "target_title": issue.get("title") or title,
                }
                if _issue_number is not None
                else None,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Failed to create issue: {e}")
        error_str = str(e).lower()
        # #943: Detect configuration issues and give actionable message
        unverified = svc._unverified_write_result(
            e, intent, workflow_id, repository=locals().get("repository")
        )
        if unverified is not None:
            if (unverified.intent_data or {}).get("write_refused"):
                # #2205: a definite refusal, remembered for "Show me that issue."
                svc._mark_last_create(
                    session_id,
                    user_id or _principal_from_intent(intent),
                    refused_repo=(unverified.intent_data or {}).get("repository")
                    or locals().get("repository")
                    or "that repository",
                )
            return unverified
        if any(
            term in error_str
            for term in [
                "not configured",
                "no response",
                "unauthorized",
                "401",
                "403",
                "bad credentials",
                "token",
                "authentication",
                "api session",
            ]
        ):
            return IntentProcessingResult(
                success=True,
                message=(
                    "I wasn't able to create that GitHub issue — it looks like GitHub "
                    "isn't fully connected yet. Check that your GITHUB_TOKEN is set and valid "
                    "in your environment or Settings. Once that's sorted, I can create and "
                    "manage issues for you!"
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="creating a new issue",
            error_type="GitHubError",
        )


async def handle_update_issue(
    svc: "IntentService",
    intent: Intent,
    workflow_id: str,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
) -> IntentProcessingResult:
    """
    Handle update_issue/update_ticket action.

    Updates existing GitHub issue using domain service.

    GREAT-4D Phase 1: FULLY IMPLEMENTED
    Issue #943: Added pre-flight check for GitHub configuration.
    Issue #1411 (PM live 2026-08-13): the slot-fill consults the user's
    default repo (resolve_repo) before erroring, and an unmapped
    close-shaped status value asks ("By 'Done' do you mean close the
    issue?") instead of the dead-end "no fields" error. ``session_id``
    is threaded (rail: pass_session_id) solely so that ask can bind via
    the #846 pending-offer store.
    """
    # Issue #943 pre-flight, rebuilt for #1220/#1382 (2026-07-09) — same
    # binding-aware gate as _handle_create_issue: the old PAT-only check
    # told OAuth-connected users "not connected".
    from services.integrations.github.github_integration_router import (
        GitHubIntegrationRouter,
    )

    github_router = GitHubIntegrationRouter()
    _user_id = user_id or _principal_from_intent(intent)
    await github_router.initialize(user_id=_user_id)

    from services.integrations.github.read_failed import GitHubReadFailed

    try:
        _github_available = await github_router.is_available()
    except GitHubReadFailed as _gate_failed:
        return svc._github_gate_failed(_gate_failed, "update_issue", "update that issue")
    if not _github_available:
        return IntentProcessingResult(
            success=False,  # #2280: not connected, so not performed
            # CXO 11-22 (01M82NBZQE): no code word on a person's screen.
            message=(
                "GitHub isn't connected yet. Connect it in Settings → "
                "Integrations and I can manage GitHub issues for you."
            ),
            intent_data={
                NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    try:
        # Extract parameters from intent — deterministic slot-fill first
        # (2026-07-09; see _slotfill_issue_request: context arrives empty).
        slots = svc._slotfill_issue_request(
            intent.original_message or intent.context.get("original_message") or ""
        )
        # 2459: the one normaliser for the issue key (``issue_number`` / ``issue``).
        issue_number = issue_number_arg(intent.context)
        repository = (
            intent.context.get("repository")
            or intent.context.get("repo")
            or slots.get("repository")
        )
        # Issue 2469 (Arch's condition 1): the one read the confirm question shares
        # (context, slot-fill, then the router's args), and which keys the router
        # filled. Router-filled values take part in the number gate below (2460's
        # rule applies to them too) and are written only from a confirmed "yes".
        _update_values, _router_filled = resolve_update_issue_values(
            intent.context,
            slots,
            intent.original_message or intent.context.get("original_message") or "",
        )
        title = _update_values["title"]
        body = _update_values["body"]
        state = _update_values["state"]
        labels = _update_values["labels"]
        assignees = _update_values["assignees"]
        from services.intent_service.write_confirm_words import (
            NOT_SURE_STATEMENT,
            bound_write_values,
        )

        # #2304 (Arch 11-06 13:23): a confirmed "yes" changes exactly the issue,
        # repo and fields its question showed, bound at ask time.
        _bound_update = bound_write_values(intent, "update_issue")
        if _bound_update:
            issue_number = _bound_update["issue_number"]
            repository = _bound_update["repository"]
            title = _bound_update.get("title")
            body = _bound_update.get("body")
            state = _bound_update.get("state")
            labels = _bound_update.get("labels")
            assignees = _bound_update.get("assignees")

        # Issue #1066: Fall back to parsing #N from original_message if LLM
        # extraction didn't populate issue_number. Matches the pattern
        # already used by _handle_review_issue_query (line 3181) and the
        # other GitHub mutation handlers.
        # Issue 2460 (Arch, amended) replaces the #1066 "#?(\d+)" fallback for this
        # write: with a title or body, only one distinct "#N" / "issue N" outside
        # that value counts ("issue 2" inside "rename it to Test issue 2" never
        # picks the target); with neither, one distinct number, marked or bare.
        # Issue 2460 (as amended, Arch 11-27): EVERY field value this update will
        # write (its own slots: title, body, each label, each assignee) takes part;
        # a bare number counts only when it writes none (a state-only change).
        _field_values = update_field_values(
            title=title, body=body, labels=labels, assignees=assignees
        )
        _free_text = bool(_field_values)
        if not issue_number:
            issue_number = typed_issue_number(
                intent.original_message or intent.context.get("original_message", ""),
                has_free_text_field=_free_text,
                field_values=_field_values,
            )

        def _update_number_ask(
            message: str = UPDATE_ISSUE_NUMBER_ASK,
        ) -> IntentProcessingResult:
            return IntentProcessingResult(
                success=False,
                message=message,
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="issue_number_required",
            )

        if not _bound_update:
            # 2459 (Arch's gate): a number typed in this message, or the session's
            # created head when it is the referent; anything else gets the ask,
            # before any question is armed or any write is sent (the named ask
            # when the only candidate referent is a single shown issue). A
            # confirmed "yes" carries the values its (gated) question bound.
            _gate = await gate_issue_write(
                intent,
                issue_number,
                has_free_text_field=_free_text,
                field_values=_field_values,
                source_created_head=_free_text,
                repository=repository,
                user_id=_user_id,
                session_id=session_id,
                created_head=svc._issue_referent_from_ledger,
            )
            if not _gate.accepted:
                return _update_number_ask(refusal_line(_gate, UPDATE_ISSUE_NUMBER_ASK))
            issue_number = issue_number or _gate.number
            repository = repository or _gate.repository

        # Validate required parameters
        if not issue_number:
            return _update_number_ask()

        if not repository:
            # #1567: natural repo phrasing in the ORIGINAL ask ("in the
            # test-Piper-Morgan repository" — PM's literal transcript
            # turn) short-circuits the question entirely. A bare name
            # resolves against the user's actual repos; a NAMED repo that
            # doesn't resolve ASKS — it is never silently second-guessed
            # by the default (the wrong-repo write is the worse failure).
            # Issue 2492: the one reader the confirm question shares
            # (``write_confirm_words.update_issue_write_ask``).
            from services.intent_service.repo_clarification import named_repository_in

            _named, _res = await named_repository_in(
                intent.original_message or intent.context.get("original_message") or "",
                _user_id,
            )
            if _named and _res is not None:
                if _res.status == "resolved":
                    repository = _res.full_name
                else:
                    ask = await svc._ask_for_repository(
                        intent,
                        issue_number,
                        session_id,
                        _user_id,
                        asked_name=_named,
                        resolution=_res,
                    )
                    if ask is not None:
                        return ask
                    return IntentProcessingResult(
                        success=False,
                        message=(
                            f"Cannot update issue: I couldn't match "
                            f"'{markdown_literal(_named)}' to one of your repositories. "
                            "Tell me the repository (owner/name), or "
                            "say 'set my default repo to owner/name' "
                            "and I'll use that from then on."
                        ),
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                        },
                        workflow_id=workflow_id,
                        requires_clarification=True,
                        clarification_type="repository_required",
                    )

        if not repository:
            # #1411 (PM live 2026-08-13): consult the user's default repo
            # BEFORE erroring — PM said "in my default repository" and
            # still got the refusal because this path never called the
            # resolver that already powers first_contact/#1590.
            # #2205: a write takes only a user-designated default; otherwise ask.
            _target_ask = await svc._write_target_ask(
                intent, issue_number, session_id, _user_id, workflow_id
            )
            if _target_ask is not None:
                return _target_ask
            repository = await svc._resolve_default_repository(_user_id)

        if not repository:
            # #1567: with a session to bind to, the refusal is no longer
            # a dead-end — ARM the repo-question carrier so the next
            # turn's answer slot-fills and the operation proceeds.
            ask = await svc._ask_for_repository(intent, issue_number, session_id, _user_id)
            if ask is not None:
                return ask
            return IntentProcessingResult(
                success=False,
                message=(
                    "Cannot update issue: repository not specified and no "
                    "default repo is set. Tell me the repository "
                    "(owner/name), or say 'set my default repo to "
                    "owner/name' and I'll use that from then on."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="repository_required",
            )

        # Ensure at least one field to update is provided
        if not any([title, body, state, labels, assignees]):
            # #1411 / clarify-first (PM ruling 2026-08-13): a close-shaped
            # status value ("status → Done") ASKS instead of erroring.
            clarify = svc._offer_status_close_clarification(
                intent,
                intent.original_message or intent.context.get("original_message") or "",
                issue_number,
                session_id,
                _user_id,
            )
            if clarify is not None:
                return clarify
            # #2113 (CXO's content, provisional form): not an error — the
            # routing landed on the right issue; only the field is missing.
            # CXO's wording is a question; the #1730 Gap-2 ratchet lets a
            # site ask only when it arms a pending offer, and this site has
            # no armed "which field" carrier yet, so the sentence is
            # imperative until that arm is built (tracked on #2113).
            return IntentProcessingResult(
                success=False,
                message=(
                    f"Tell me what to change on #{issue_number} in one message, like "
                    f'"change the title of #{issue_number} to …". I can update the '
                    "title, the body, the state, the labels or the assignees."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="update_fields_required",
            )

        # Issue 2469 (Arch's condition 7): a value the router filled reaches the
        # write only through a confirm that showed it. A turn that got here with
        # one and without the bound values of a confirmed "yes" writes nothing.
        if _router_filled and not _bound_update:
            svc.logger.warning(
                "update_issue_router_value_unconfirmed",
                fields=list(_router_filled),
                session_id=session_id,
            )
            return IntentProcessingResult(
                success=False,
                message=NOT_SURE_STATEMENT,
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="update_fields_unconfirmed",
            )

        # Update issue — through the ROUTER (#1220 cutover): connector-first
        # with the #1322 read-back guard; the legacy GitHubDomainService call
        # this replaces bypassed it.
        _owner, _repo = repository.split("/", 1)
        # #1680: the consequential row is written right after the call, on every outcome.
        from services.security.audit_logger import audit_logger

        _audit_kwargs: Dict[str, Any] = {
            "site": "github.chat.update_issue",
            "user_id": _user_id,
            "resource_type": "github_issue",
            "resource_id": str(issue_number),
            "message": f"Update issue #{issue_number} in {repository}",
            "credits_spent": False,
            "session_id": session_id,
        }
        _fields = sorted(
            k
            for k, v in {
                "title": title,
                "body": body,
                "state": state,
                "labels": labels,
                "assignees": assignees,
            }.items()
            if v
        )
        try:
            updated_issue = await github_router.update_issue(
                issue_number=issue_number,
                title=title,
                body=body,
                state=state,
                labels=labels,
                assignees=assignees,
                owner=_owner,
                repo_name=_repo,
            )
        except Exception as _write_err:
            _a_status, _a_details = _github_write_audit_outcome(_write_err)
            await audit_logger.log_consequential_action(
                status=_a_status, details={**_a_details, "fields": _fields}, **_audit_kwargs
            )
            raise
        await audit_logger.log_consequential_action(
            status="success" if updated_issue else "unconfirmed",
            details={"fields": _fields}
            if updated_issue
            else {"fields": _fields, "write_unconfirmed": "empty_result"},
            **_audit_kwargs,
        )

        return IntentProcessingResult(
            success=True,
            message=f"Updated issue #{updated_issue.get('number')}: {updated_issue.get('title')}",
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "issue_number": updated_issue.get("number"),
                "title": updated_issue.get("title"),
                "state": updated_issue.get("state"),
                # #2201: a title change on something this session created is
                # declared here; the central observer retitles the ledger row
                # (owner-scoped), so "what did we create?" shows the new name.
                "retitled_activity": {
                    "target_ref": f"{repository}#{updated_issue.get('number')}",
                    "target_title": updated_issue.get("title"),
                }
                if title and updated_issue.get("number") is not None
                else None,
                "issue_url": updated_issue.get("html_url"),
                "repository": repository,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Failed to update issue: {e}")
        unverified = svc._unverified_write_result(e, intent, workflow_id)
        if unverified is not None:
            return unverified
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="updating that issue",
            error_type="GitHubError",
        )


def _mark_last_create(
    session_id: Optional[str], user_id: Optional[str], *, refused_repo: Optional[str]
) -> None:
    """#2205: record this session's last issue create as refused (its repo) or
    landed (None) on the owner-scoped conversation context. No session, no mark."""
    if not session_id:
        return
    from services.intent_service.conversation_context import get_or_create_context

    get_or_create_context(session_id, user_id=user_id).last_create_refused_repo = refused_repo


def _last_create_refused_repo(session_id: Optional[str], user_id: Optional[str]) -> Optional[str]:
    """#2205: the repo of this session's last create when GitHub refused it, else None."""
    if not session_id:
        return None
    from services.intent_service.conversation_context import get_or_create_context

    return get_or_create_context(session_id, user_id=user_id).last_create_refused_repo


def _extract_search_terms(message: str, action: str) -> str:
    """
    Extract search terms from a close/reopen message by stripping command words.

    Args:
        message: The original user message
        action: 'close' or 'reopen'

    Returns:
        Cleaned search string for fuzzy matching against issue titles
    """
    import re as _re

    text = message.lower().strip()
    # Strip common command words and filler
    strip_words = [
        "close",
        "reopen",
        "re-open",
        "issue",
        "the",
        "that",
        "this",
        "please",
        "can",
        "you",
        "a",
        "an",
        "my",
        "our",
        "it",
    ]
    for word in strip_words:
        text = _re.sub(rf"\b{word}\b", "", text)
    # Collapse whitespace
    text = _re.sub(r"\s+", " ", text).strip()
    return text


def _unverified_write_result(svc: "IntentService", e, intent, workflow_id, repository=None):
    """#1220/#1322: a fired-but-unverified connector write raises with the
    "may or may not have landed" phrasing. Surface that honest uncertainty
    verbatim — never let it fall into a generic error (which would imply
    clean failure) and never invite a blind retry (double-write hazard).
    Returns a result, or None when e isn't that case."""
    from services.integrations.github.github_integration_router import (
        GitHubIssueNotFound,
        GitHubWriteRefused,
        GitHubWriteRejected,
        GitHubWriteTargetUndesignated,
    )

    if isinstance(e, GitHubWriteTargetUndesignated):
        # #2205 condition 1: the router refused a write with no user-designated
        # repository. The handlers ask before this; if one did not, nothing was
        # written and the reply says what is needed (no unarmed question here).
        return IntentProcessingResult(
            success=True,
            message=WRITE_TARGET_NO_SESSION_LINE,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "write_target_undesignated": True,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )
    if isinstance(e, GitHubWriteRejected):
        # #2205 (CXO's words, 2026-10-29): GitHub refused the write; say so in
        # GitHub's own words, never as an unknown outcome. A refused create invites
        # another repository; any other refused write is said and left there.
        where = e.repository or repository or "that repository"
        reason = e.message.strip()
        reason_end = reason if reason.endswith((".", "!", "?")) else f"{reason}."
        # Issue 2487: GitHub's words first and whole, then what they usually mean,
        # for the one message a person cannot act on as it stands.
        _plain = reason.rstrip(".!?").strip().casefold()
        usually = (
            f" {GITHUB_NOT_ACCESSIBLE_SENTENCE}"
            if _plain == GITHUB_NOT_ACCESSIBLE_MESSAGE.casefold()
            else ""
        )
        if e.verb == "create":
            message = (
                f"GitHub wouldn't create it in {where}: {reason_end}{usually} "
                "Tell me another repository and I'll try there."
            )
        else:
            target = f" #{e.issue_number}" if e.issue_number is not None else ""
            message = f"GitHub wouldn't {e.verb}{target} in {where}: {reason_end}{usually}"
        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "write_refused": True,
                "github_status": e.status,
                "github_message": e.message,
                "repository": e.repository or repository,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )
    if isinstance(e, GitHubWriteRefused):
        # #2106: the server refused the tool by name; nothing was written.
        # Say so, with the connector's hint; no "check the repository".
        # #2399 (Arch 2026-11-24 07:10): nothing was performed. The exception
        # carries no kind of its own (2379's choke point raises the same class),
        # so the kind is REFUSED_BEFORE_WRITE.
        hint = f" {e.action_hint}" if e.action_hint else ""
        return IntentProcessingResult(
            success=False,
            message=f"{e.user_message}{hint}",
            intent_data=mark_said_instead(
                {
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "write_refused": True,
                },
                NotPerformed.REFUSED_BEFORE_WRITE,
            ),
            workflow_id=workflow_id,
            requires_clarification=False,
        )
    if isinstance(e, GitHubIssueNotFound):
        # #1858: definitive not-found — a different bucket from
        # unverified. Say so plainly; no "check the repository" for a
        # write that provably never happened, no duplicate warning.
        # CXO 2026-11-04 08:52 (one sentence for close, update and comment):
        # "I couldn't find" and "nothing was changed" are true both when the
        # issue is missing and when the credential cannot see the repository
        # (both answer 404 on both legs); "There's no issue" asserted a fact
        # two 404s do not prove. The next step stays: "show open issues" lists
        # what the credential can see, which exposes the second case too.
        where = f" in {e.owner}/{e.repo}" if e.owner and e.repo else ""
        return IntentProcessingResult(
            success=False,  # #2188: the write was not performed
            message=(
                f"I couldn't find issue #{e.issue_number}{where}, so nothing was changed. "
                "Check the number and try again, or say 'show open issues' to find it."
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                NOT_PERFORMED_KEY: NotPerformed.NOT_FOUND,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )
    if "may or may not have landed" not in str(e):
        return None
    if intent.action in _CREATE_ISSUE_ACTIONS:
        # #2097 (CXO's words): the request was sent and GitHub did not
        # confirm it. Say where to look; never invite a retry (the invited
        # retry made the duplicate on alpha e801b1a309). Every alias that
        # maps to create_issue_entry takes this branch (Web's direct create
        # on ef907b2cd7 arrived as create_github_issue and got the generic
        # line, 2026-10-20).
        where = f" in {markdown_literal(repository)}" if repository else ""
        return IntentProcessingResult(
            success=True,
            message=(
                f"I sent the request to create it{where}, but GitHub didn't confirm it. "
                "Check there before trying again."
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "write_unconfirmed": True,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )
    return IntentProcessingResult(
        success=True,
        message=(
            "I attempted the GitHub write but couldn't verify it landed — "
            "it may or may not have gone through. Please check the "
            "repository directly before retrying, so we don't create a "
            "duplicate."
        ),
        intent_data={
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
        },
        workflow_id=workflow_id,
        requires_clarification=False,
    )


async def _write_target_ask(
    svc: "IntentService",
    intent: Intent,
    issue_number: Optional[int],
    session_id: Optional[str],
    user_id: Optional[str],
    workflow_id: Optional[str] = None,
) -> Optional[IntentProcessingResult]:
    """#2205 (Arch 2026-10-29 13:48; CXO's line 13:54): a GitHub write with no
    repository in the turn goes only to a default the USER designated. With none
    (unset, auto-picked by #1314/#1590, or legacy with no source), ask, arming the
    #1567 repo-question carrier with ``persist_default`` so the answer is kept as
    the user's default (the line says so) and the held write re-dispatches there.
    None = a user-designated default exists; the caller writes as before."""
    from services.integrations.github.repo_resolver import get_user_write_target

    if await get_user_write_target(user_id):
        return None
    if issue_number is None:
        question = WRITE_TARGET_CREATE_QUESTION
    else:
        question = WRITE_TARGET_ISSUE_QUESTION.format(number=issue_number)
    ask = await svc._ask_for_repository(
        intent,
        issue_number,
        session_id,
        user_id,
        operation="create the issue" if issue_number is None else None,
        question_override=question,
        persist_default=True,
    )
    if ask is not None:
        return ask
    # No session to bind an answer to: say what is needed, no dangling question.
    return IntentProcessingResult(
        success=True,
        message=WRITE_TARGET_NO_SESSION_LINE,
        intent_data={
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
            "write_target_undesignated": True,
        },
        workflow_id=workflow_id,
        requires_clarification=False,
    )
