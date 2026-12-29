"""GitHub list handlers for chat (issue 2580, step 2): pull requests, milestones, releases,
labels and branches. Step 3 adds the other two reads of the GitHub read cohort in
``workflow_entries.py``: what shipped this week, and stale pull requests.
It also holds ``_milestone_pick_no_match_result``, the floor doors' read of the milestone pick
that ``handle_list_milestones_query`` arms (moved 2026-12-24).

Moved out of ``services/intent/intent_service.py`` without a change to any body: each function here
was an ``IntentService`` method, and the method is now a one-line delegator that passes itself as
``svc``. A handler reads from ``svc`` only what the method read from ``self``.

For a test: the names imported below from the chat module and from ``chat_helpers``
(``_principal_from_intent`` among them) are bound here at import. To replace one for a list handler, patch it on this module
(``services.intent_service.handlers.github_lists``), not on the chat module (Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingResult
from services.intent_service.chat_helpers import _principal_from_intent
from services.intent_service.handlers.github_common import (
    _is_pr_item,
    _router_unapplied_keys,
    _unapplied_sentences,
)
from services.intent_service.list_remainder import compose_capped_list, page_floor
from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed
from services.intent_service.reminder_copy import markdown_literal
from services.mcp.consumer.github_adapter import github_degrade_reply
from services.utils.text_sanitation import display_title

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


async def handle_list_prs_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """
    Handle "Show my PRs" and similar PR listing queries.

    Issue #851: Routes PR listing queries to GitHub PR data instead of
    falling through to the LLM classifier.
    """
    svc.logger.info("Processing list PRs query")
    # #1762 (epic 6): set before any early return so every path below has
    # a defined answer to 'did this render promise a remainder?'. The
    # empty-list and honest-degrade returns leave it None, which is
    # correct: those turns make no claim to cash.
    _remainder = None
    _complete = None  # #2040: the whole-list fact, when the render earns it
    # #1782: True only on the native-PAT branch when its issues-page census
    # was full (pr_count is then a floor). The OAuth branch's total comes
    # from search (honest) and never sets this.
    _pr_census_capped = False

    try:
        _user_id = _principal_from_intent(intent)

        # RECONNECT (#1322 P3): prefer the OAuth connector (search_pull_requests, author:@me).
        # Native-PAT fallback only when not OAuth-connected; honest-degrade otherwise (#1231).
        from services.mcp.consumer.connector import DegradationReason
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        connector_result = await GitHubMCPSpatialAdapter().list_open_prs(_user_id, limit=50)
        if connector_result.issues is not None:
            prs = connector_result.issues
            pr_count = connector_result.total if connector_result.total is not None else len(prs)
        elif (
            connector_result.degradation
            and connector_result.degradation.reason is DegradationReason.CONNECT_REQUIRED
        ):
            # Not connected via OAuth → transitional native-PAT fallback (#851 path).
            from services.integrations.github.github_integration_router import (
                GitHubIntegrationRouter,
            )

            github_router = GitHubIntegrationRouter()
            await github_router.initialize(user_id=_user_id)
            from services.integrations.github.read_failed import GitHubReadFailed

            try:
                _github_available = await github_router.is_available()
            except GitHubReadFailed as _gate_failed:
                return svc._github_gate_failed(_gate_failed, "list_prs", "list your pull requests")
            if not _github_available:
                return IntentProcessingResult(
                    success=False,  # #2280: not connected, so not performed
                    message=(
                        # CXO 10-24 15:58: the house not-connected form.
                        "GitHub isn't connected yet. Connect it in Settings → Integrations, "
                        "and I can list its pull requests."
                    ),
                    intent_data={
                        NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                        "category": "query",
                        "action": "list_prs_query",
                        "context": {"configured": False},
                    },
                )
            # Native path mixes issues + PRs → filter to PRs (#2151: see _is_pr_item).
            # #2151 GH-NONSTRICT: strict, as this account (a failed read is said).
            from services.integrations.github.read_failed import GitHubReadFailed

            try:
                open_items = await github_router.get_open_items_strict(limit=100)
            except GitHubReadFailed as rf:
                return svc._github_list_read_failed(rf, "list_prs_query", "pull requests")
            prs = [item for item in open_items if _is_pr_item(item)]
            pr_count = len(prs)
            # #1782: the census ran over ONE page of open ISSUES — a full
            # page means pr_count is "PRs among the first 100 open issues",
            # a floor on the true PR count, not the count itself. (Arch 15:29: the page
            # is of open items now, and the router says whether it came back full.)
            _pr_census_capped = (
                getattr(github_router, "last_open_window_full", None) is True
                or len(open_items) >= 100
            )
        else:
            # Connected but degraded → honest message, never a silent PAT fallback (#1231).
            return IntentProcessingResult(
                success=False,  # #2188: the read did not run
                message=github_degrade_reply(connector_result.degradation),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.DEGRADED,
                    "category": "query",
                    "action": "list_prs_query",
                    "context": {"degraded": connector_result.degradation.reason.value},
                },
            )

        if prs:
            if _pr_census_capped:
                # CXO 10-24 16:11 (final; replaces the #1782 "N+ …" line).
                message = (
                    f"You have **at least {pr_count} open PR{'s' if pr_count != 1 else ''}**. "
                    "I read only the first 100 open items, so there may be more."
                )
            else:
                message = f"You have **{pr_count} open PR{'s' if pr_count != 1 else ''}**."
            # #2186 Open 1 (E4): the PR read applies no router key yet; name
            # every one it was given, under the header, above the list.
            _pr_unapplied = _unapplied_sentences(_router_unapplied_keys(intent, frozenset()), None)
            if _pr_unapplied:
                message += " " + _pr_unapplied
            message += "\n\nHere are the most recent:"
            # #1762 epic 6 — render the whole held set, cap at the shared
            # renderer, store what the cap hid (GatherOutcome §5b).
            _lines = []
            for pr in prs:
                number = pr.get("number", "?")
                # #1628: degenerate GitHub titles never render verbatim
                title = display_title(pr.get("title"), f"(untitled PR #{number})")
                url = pr.get("html_url", "")
                _line = f"\n- **#{number}**: {markdown_literal(title)}"
                if url:
                    _line += f"\n  {url}"
                _lines.append(_line)
            _capped = compose_capped_list(
                lines=_lines, cap=5, kind="open pull requests", source_total=pr_count
            )
            message += _capped.body
            _remainder = _capped.remainder
            _complete = _capped.complete
        else:
            message = "You don't have any open pull requests right now."
            _pr_unapplied = _unapplied_sentences(_router_unapplied_keys(intent, frozenset()), None)
            if _pr_unapplied:
                message += " " + _pr_unapplied

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": "query",
                "action": "list_prs_query",
                "context": {
                    "pr_count": pr_count,
                },
                **svc._arm_list_remainder(
                    session_id, _principal_from_intent(intent), _remainder, complete=_complete
                ),
            },
        )

    except Exception as e:  # silent-ok: #1423 slice 2 (#1524) — top-level handler boundary; failure now returns an honest error result (success=False + error/error_type) with traceback instead of success=True
        svc.logger.error(f"Failed to list PRs: {e}", exc_info=True)
        return IntentProcessingResult(
            success=False,
            message="I wasn't able to fetch your pull requests right now. Please try again in a moment.",
            intent_data={
                "category": "query",
                "action": "list_prs_query",
                "context": {"error": str(e)},
            },
            error=str(e),
            error_type="list_prs_error",
        )


async def handle_list_milestones_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """Handle 'Show milestones' and similar queries (Issue #1039).

    Routes milestone listing through the GitHub integration router which
    resolves the repo via repo_resolver (#1042). Default state is "open"
    (state-filter UX deferred to #1051).
    """
    svc.logger.info("Processing list milestones query")
    # #1762 (epic 6): set before any early return so every path below has
    # a defined answer to 'did this render promise a remainder?'. The
    # empty-list and honest-degrade returns leave it None, which is
    # correct: those turns make no claim to cash.
    _remainder = None
    _complete = None  # #2040: the whole-list fact, when the render earns it
    try:
        from services.integrations.github.github_integration_router import (
            GitHubIntegrationRouter,
        )
        from services.integrations.github.read_failed import GitHubReadFailed

        # #1524: the router reads for the acting principal (its grant, its default
        # repo); an unresolved repo or a failed read is said, never "no milestones".
        github_router = GitHubIntegrationRouter()
        await github_router.initialize(user_id=_principal_from_intent(intent))
        try:
            milestones = await github_router.list_milestones_via_mcp()
        except GitHubReadFailed as rf:
            return svc._github_list_read_failed(rf, "list_milestones_query", "milestones")

        # #2197 (Arch 2026-11-01; #2184's "next"/deadline asks): with a
        # non-empty read, the resolver says whether the message is about
        # ONE of these milestones. picked / code's "next" → the one-milestone
        # render (and the one-title offer); named_absent / tie → the fixed
        # line before today's list; none / failed / skipped → today's list.
        _list_prefix = ""
        if milestones:
            from services.intent_service.milestone_render import (
                LIST_LEAD_IN,
                NAMED_ABSENT_LINE,
                TIE_LINE,
                prefix_lines,
            )
            from services.intent_service.milestone_resolve import (
                OUTCOME_NAMED_ABSENT,
                OUTCOME_NEXT,
                OUTCOME_PICKED,
                OUTCOME_TIE,
                pick_next_index,
            )

            _candidates = [m for m in milestones if isinstance(m, dict)]
            _resolution = await svc._resolve_milestone_in_read(intent, _candidates)
            _one: Optional[int] = None
            if _resolution.outcome == OUTCOME_PICKED:
                _one = _resolution.index
            elif _resolution.outcome == OUTCOME_NEXT:
                _one = pick_next_index(_candidates)
                if _one is None:
                    _list_prefix = prefix_lines(TIE_LINE, LIST_LEAD_IN)
            elif _resolution.outcome == OUTCOME_NAMED_ABSENT:
                _list_prefix = prefix_lines(NAMED_ABSENT_LINE, LIST_LEAD_IN)
            elif _resolution.outcome == OUTCOME_TIE:
                _list_prefix = prefix_lines(TIE_LINE, LIST_LEAD_IN)
            if _one is not None:
                return await svc._render_resolved_milestone(
                    intent,
                    session_id,
                    _candidates[_one],
                    github_router,
                    category="query",
                    action="list_milestones_query",
                    outcome=_resolution.outcome,
                )

        if milestones:
            count = len(milestones)
            # #1781: full page -> floor, not total.
            count_display, count_is_floor = page_floor(count)
            message = f"You have **{count_display} open milestone" f"{'s' if count != 1 else ''}**."
            if count > 0:
                # Sort by due_on (None last); show top 5
                sorted_ms = sorted(
                    milestones,
                    key=lambda m: (m.get("due_on") is None, m.get("due_on") or ""),
                )
                message += "\n\nUpcoming:"
                # #2324 gap A: the person's local date marks a past due date.
                from services.intent_service.context_assembler import _user_local_today
                from services.intent_service.milestone_render import overdue_note

                _today = await _user_local_today(_principal_from_intent(intent))
                # #1762 epic 6 — see the issues handler; same shared shape.
                _lines = []
                for m in sorted_ms:
                    # #1628: degenerate GitHub titles never render verbatim
                    title = display_title(m.get("title"), "(untitled milestone)")
                    due_raw = m.get("due_on")
                    # #2200 (CXO's words, 2026-10-29): two strings, never one
                    # template with the absence dropped into the date slot
                    # ("Ongoing — due no due date").
                    due = (
                        f"Due {due_raw.split('T')[0]}{overdue_note(m, _today)}."
                        if due_raw
                        else "no due date."
                    )
                    open_count = m.get("open_issues", 0)
                    suffix = f" ({open_count} open issue" f"{'s' if open_count != 1 else ''})"
                    _lines.append(f"\n- **{markdown_literal(title)}** — {due}{suffix}")
                _capped = compose_capped_list(
                    lines=_lines,
                    cap=5,
                    kind="open milestones",
                    source_total=count,
                    source_total_display=count_display if count_is_floor else None,
                )
                message += _capped.body
                _remainder = _capped.remainder
                _complete = _capped.complete
        else:
            message = "You don't have any open milestones right now."

        # #2184 (Arch 12:45 10-28, rung 1): the list THIS handler just read
        # arms an exact-title pick carrying the repo it was read from; the
        # next turn's bare title runs the milestone issues read in code.
        # Only from this read (D2), never when the list armed a remainder
        # offer (same one-slot store; the printed promise wins).
        _pick_armed = False
        if milestones and _remainder is None and session_id:
            try:
                from services.intent_service.milestone_pick import arm_milestone_pick

                _resolved = await github_router._resolve_default_repo()
                _repo_full = (
                    f"{_resolved[0]}/{_resolved[1]}"
                    if isinstance(_resolved, tuple) and len(_resolved) == 2 and all(_resolved)
                    else None
                )
                # Arch 15:29 10-28 (condition 1): no repo, no arm — a bound read
                # without the listed repo would be assignee:@me across all repos
                # and its count would disagree with the list just shown.
                if _repo_full:
                    _pick_armed = arm_milestone_pick(
                        session_id=session_id,
                        principal=_principal_from_intent(intent),
                        offer_service=svc.workflow_offer_service,
                        titles=[
                            display_title(m.get("title"), "(untitled milestone)")
                            for m in milestones
                            if isinstance(m, dict)
                        ],
                        repository=_repo_full,
                        original_message=intent.original_message or "",
                    )
                else:
                    svc.logger.info("milestone_pick_not_armed_no_repo", session_id=session_id)
            except Exception as e:  # silent-ok: logged; an un-armed pick leaves today's behaviour
                svc.logger.warning("milestone_pick_arm_failed", error=str(e))
        # #2184 two-step (Arch 10-29; CXO 09:01): an armed pick ends the reply
        # with the which-milestone question; an unarmed list asks nothing.
        if _pick_armed:
            from services.intent_service.milestone_pick import (
                MILESTONE_PICK_ARM_QUESTION,
            )

            message += f"\n\n{MILESTONE_PICK_ARM_QUESTION}"
        return IntentProcessingResult(
            success=True,
            message=_list_prefix + message,
            intent_data={
                "category": "query",
                "action": "list_milestones_query",
                **({"milestone_pick_pending": True} if _pick_armed else {}),
                "context": {
                    "milestone_count": len(milestones) if milestones else 0,
                },
                **svc._arm_list_remainder(
                    session_id, _principal_from_intent(intent), _remainder, complete=_complete
                ),
            },
        )

    except Exception as e:  # silent-ok: #1423 slice 2 (#1524) — top-level handler boundary; failure now returns an honest error result (success=False + error/error_type) with traceback instead of success=True
        svc.logger.error(f"Failed to list milestones: {e}", exc_info=True)
        return IntentProcessingResult(
            success=False,
            message=(
                "I wasn't able to fetch milestones right now. " "Please try again in a moment."
            ),
            intent_data={
                "category": "query",
                "action": "list_milestones_query",
                "context": {"error": str(e)},
            },
            error=str(e),
            error_type="list_milestones_error",
        )


async def handle_list_releases_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """Handle 'Recent releases' / 'What version are we on?' (Issue #1039).

    Routes release listing through the GitHub integration router which
    resolves the repo via repo_resolver (#1042). Returns all releases;
    prerelease flag shown inline (prerelease-only filter UX deferred
    to #1051). Q5 disposition: "What version are we on?" infers latest
    non-prerelease at the top of the response.
    """
    svc.logger.info("Processing list releases query")
    # #1762 (epic 6): set before any early return so every path below has
    # a defined answer to 'did this render promise a remainder?'. The
    # empty-list and honest-degrade returns leave it None, which is
    # correct: those turns make no claim to cash.
    _remainder = None
    _complete = None  # #2040: the whole-list fact, when the render earns it
    try:
        _user_id = _principal_from_intent(intent)

        # RECONNECT (#1327 gap 2): connector-first (list_releases, repo via resolve_repo);
        # native-PAT fallback only when not OAuth-connected; honest-degrade otherwise (#1231).
        from services.mcp.consumer.connector import DegradationReason
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        connector_result = await GitHubMCPSpatialAdapter().list_releases_connector(_user_id)
        if connector_result.items is not None:
            releases = connector_result.items
        elif (
            connector_result.degradation
            and connector_result.degradation.reason is DegradationReason.CONNECT_REQUIRED
        ):
            from services.integrations.github.github_integration_router import (
                GitHubIntegrationRouter,
            )
            from services.integrations.github.read_failed import GitHubReadFailed

            github_router = GitHubIntegrationRouter()
            await github_router.initialize(user_id=_user_id)
            try:
                releases = await github_router.list_releases_via_mcp()
            except GitHubReadFailed as rf:
                return svc._github_list_read_failed(rf, "list_releases_query", "releases")
        else:
            return IntentProcessingResult(
                success=False,  # #2188: the read did not run
                message=github_degrade_reply(connector_result.degradation),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.DEGRADED,
                    "category": "query",
                    "action": "list_releases_query",
                    "context": {"degraded": connector_result.degradation.reason.value},
                },
            )

        if releases:
            count = len(releases)
            # #1781: full page -> floor, not total.
            count_display, count_is_floor = page_floor(count)
            # Sort by published_at descending (most recent first); None last
            sorted_releases = sorted(
                releases,
                key=lambda r: r.get("published_at") or "",
                reverse=True,
            )
            # Q5 disposition: surface latest non-prerelease as headline
            latest_stable = next(
                (r for r in sorted_releases if not r.get("prerelease")),
                None,
            )
            if latest_stable:
                tag = latest_stable.get("tag_name", "")
                name = latest_stable.get("name") or tag
                message = f"Current version: **{tag}** ({markdown_literal(name)})."
            else:
                message = (
                    f"You have **{count_display} release{'s' if count != 1 else ''}**, "
                    "all pre-releases."
                )
            # Show top 5 recent (regardless of stable/prerelease)
            message += "\n\nRecent releases:"
            # #1762 epic 6 — see the issues handler; same shared shape.
            _lines = []
            for r in sorted_releases:
                tag = r.get("tag_name", "")
                name = r.get("name") or tag
                pub_raw = r.get("published_at")
                pub = pub_raw.split("T")[0] if pub_raw else "unpublished"
                flag = " (pre-release)" if r.get("prerelease") else ""
                _lines.append(f"\n- **{tag}**{flag} — {markdown_literal(name)} ({pub})")
            _capped = compose_capped_list(
                lines=_lines,
                cap=5,
                kind="releases",
                source_total=count,
                source_total_display=count_display if count_is_floor else None,
            )
            message += _capped.body
            _remainder = _capped.remainder
            _complete = _capped.complete
        else:
            message = "You don't have any releases yet."

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": "query",
                "action": "list_releases_query",
                "context": {
                    "release_count": len(releases) if releases else 0,
                    "latest_version": (
                        next(
                            (r.get("tag_name") for r in releases if not r.get("prerelease")),
                            None,
                        )
                        if releases
                        else None
                    ),
                },
                **svc._arm_list_remainder(
                    session_id, _principal_from_intent(intent), _remainder, complete=_complete
                ),
            },
        )

    except Exception as e:  # silent-ok: #1423 slice 2 (#1524) — top-level handler boundary; failure now returns an honest error result (success=False + error/error_type) with traceback instead of success=True
        svc.logger.error(f"Failed to list releases: {e}", exc_info=True)
        return IntentProcessingResult(
            success=False,
            message=("I wasn't able to fetch releases right now. " "Please try again in a moment."),
            intent_data={
                "category": "query",
                "action": "list_releases_query",
                "context": {"error": str(e)},
            },
            error=str(e),
            error_type="list_releases_error",
        )


async def handle_list_labels_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """Handle 'What labels do we use?' / 'Show issue labels' (Issue #1040).

    Routes label listing through the GitHub integration router which
    resolves the repo via repo_resolver (#1042). Plain-text presentation
    per Q3 disposition; visual swatches deferred to CXO copy review (#1043).

    NATIVE path (NOT the OAuth connector): github-mcp-server has NO list-labels tool —
    only ``get_label`` (fetch ONE label by name). The #1327 gap-2 cutover to a
    ``list_label`` connector tool was reverted (live, ``list_label`` returned
    ``unknown tool`` → labels degraded UNREACHABLE for OAuth users). Labels therefore
    stays native, exactly like milestones (also no github-mcp-server tool).
    """
    svc.logger.info("Processing list labels query")
    # #1762 (epic 6): set before any early return so every path below has
    # a defined answer to 'did this render promise a remainder?'. The
    # empty-list and honest-degrade returns leave it None, which is
    # correct: those turns make no claim to cash.
    _remainder = None
    _complete = None  # #2040: the whole-list fact, when the render earns it
    try:
        from services.integrations.github.github_integration_router import (
            GitHubIntegrationRouter,
        )
        from services.integrations.github.read_failed import GitHubReadFailed

        github_router = GitHubIntegrationRouter()
        await github_router.initialize(user_id=_principal_from_intent(intent))
        try:
            labels = await github_router.list_labels_via_mcp()
        except GitHubReadFailed as rf:
            return svc._github_list_read_failed(rf, "list_labels_query", "labels")

        if labels:
            count = len(labels)
            # #1781: a full page means the count is a FLOOR ("100+"), not a total.
            count_display, count_is_floor = page_floor(count)
            message = f"You have **{count_display} label{'s' if count != 1 else ''}**."
            # Sort alphabetically for stable presentation
            sorted_labels = sorted(labels, key=lambda lbl: lbl.get("name", ""))
            message += "\n"
            # #1762 epic 6 — see the issues handler; same shared shape.
            _lines = []
            for lbl in sorted_labels:
                name = lbl.get("name", "")
                desc = lbl.get("description") or ""
                desc_suffix = f" — {desc}" if desc else ""
                _lines.append(f"\n- **{markdown_literal(name)}**{desc_suffix}")
            _capped = compose_capped_list(
                lines=_lines,
                cap=20,
                kind="labels",
                source_total=count,
                source_total_display=count_display if count_is_floor else None,
            )
            message += _capped.body
            _remainder = _capped.remainder
            _complete = _capped.complete
        else:
            message = "I don't see any labels for this repository."

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": "query",
                "action": "list_labels_query",
                "context": {
                    "label_count": len(labels) if labels else 0,
                },
                **svc._arm_list_remainder(
                    session_id, _principal_from_intent(intent), _remainder, complete=_complete
                ),
            },
        )

    except Exception as e:  # silent-ok: #1423 slice 2 (#1524) — top-level handler boundary; failure now returns an honest error result (success=False + error/error_type) with traceback instead of success=True
        svc.logger.error(f"Failed to list labels: {e}", exc_info=True)
        return IntentProcessingResult(
            success=False,
            message=("I wasn't able to fetch labels right now. " "Please try again in a moment."),
            intent_data={
                "category": "query",
                "action": "list_labels_query",
                "context": {"error": str(e)},
            },
            error=str(e),
            error_type="list_labels_error",
        )


async def handle_list_branches_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: Optional[str] = None
) -> IntentProcessingResult:
    """Handle 'Active branches' / 'Show feature branches' (Issue #1040).

    Returns ALL branches (per Q5 disposition: "all non-default") with
    default-branch first. The colloquial "feature branches" query also
    routes here — handler treats it as a synonym for "all non-default".
    Filter syntax (e.g., claude/* patterns) deferred to post-MVP.
    Local-git "what branch are we on?" tracked by #1044.
    """
    svc.logger.info("Processing list branches query")
    # #1762 (epic 6): set before any early return so every path below has
    # a defined answer to 'did this render promise a remainder?'. The
    # empty-list and honest-degrade returns leave it None, which is
    # correct: those turns make no claim to cash.
    _remainder = None
    _complete = None  # #2040: the whole-list fact, when the render earns it
    try:
        _user_id = _principal_from_intent(intent)

        # RECONNECT (#1327 gap 2): prefer the per-user OAuth connector (binding + grant →
        # list_branches), resolving the repo via resolve_repo(). Fall back to the native PAT
        # ONLY when not OAuth-connected (CONNECT_REQUIRED). REPO_UNRESOLVED → "which repo?";
        # any other degrade → honest message — never a silent PAT fallback (#1231).
        from services.mcp.consumer.connector import DegradationReason
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        connector_result = await GitHubMCPSpatialAdapter().list_branches_connector(_user_id)
        if connector_result.items is not None:
            branches = connector_result.items
            # The connector tool returns branches only; default-branch identification is a
            # separate repo-info read (native path enriches it). Connector path omits it for
            # now — render without the "(default: …)" annotation, never fabricate one.
            default_branch = ""
        elif (
            connector_result.degradation
            and connector_result.degradation.reason is DegradationReason.CONNECT_REQUIRED
        ):
            from services.integrations.github.github_integration_router import (
                GitHubIntegrationRouter,
            )
            from services.integrations.github.read_failed import GitHubReadFailed

            github_router = GitHubIntegrationRouter()
            await github_router.initialize(user_id=_user_id)
            try:
                payload = await github_router.list_branches_via_mcp()
            except GitHubReadFailed as rf:
                return svc._github_list_read_failed(rf, "list_branches_query", "branches")
            branches = payload.get("branches", [])
            default_branch = payload.get("default_branch", "") or ""
        else:
            # Connected but degraded (REPO_UNRESOLVED "which repo?" / UNREACHABLE / stale) →
            # honest message, never a silent PAT fallback (#1231).
            return IntentProcessingResult(
                success=False,  # #2188: the read did not run
                message=github_degrade_reply(connector_result.degradation),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.DEGRADED,
                    "category": "query",
                    "action": "list_branches_query",
                    "context": {"degraded": connector_result.degradation.reason.value},
                },
            )

        if branches:
            count = len(branches)
            # #1781: full page -> floor, not total.
            count_display, count_is_floor = page_floor(count)

            # Sort: default branch first (if found), then alphabetical
            def _sort_key(b):
                name = b.get("name", "")
                return (0 if name == default_branch else 1, name)

            sorted_branches = sorted(branches, key=_sort_key)
            message = f"You have **{count_display} branch{'es' if count != 1 else ''}**"
            if default_branch:
                message += f" (default: `{default_branch}`)."
            else:
                message += "."
            message += "\n"
            # #1762 epic 6 — see the issues handler; same shared shape.
            _lines = []
            for b in sorted_branches:
                name = b.get("name", "")
                flags = []
                if name == default_branch:
                    flags.append("default")
                if b.get("protected"):
                    flags.append("protected")
                flag_suffix = f" ({', '.join(flags)})" if flags else ""
                _lines.append(f"\n- **{markdown_literal(name)}**{flag_suffix}")
            _capped = compose_capped_list(
                lines=_lines,
                cap=20,
                kind="branches",
                source_total=count,
                source_total_display=count_display if count_is_floor else None,
            )
            message += _capped.body
            _remainder = _capped.remainder
            _complete = _capped.complete
        else:
            message = "I don't see any branches for this repository."

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": "query",
                "action": "list_branches_query",
                "context": {
                    "branch_count": len(branches) if branches else 0,
                    "default_branch": default_branch or None,
                },
                **svc._arm_list_remainder(
                    session_id, _principal_from_intent(intent), _remainder, complete=_complete
                ),
            },
        )

    except Exception as e:  # silent-ok: #1423 slice 2 (#1524) — top-level handler boundary; failure now returns an honest error result (success=False + error/error_type) with traceback instead of success=True
        svc.logger.error(f"Failed to list branches: {e}", exc_info=True)
        return IntentProcessingResult(
            success=False,
            message=("I wasn't able to fetch branches right now. " "Please try again in a moment."),
            intent_data={
                "category": "query",
                "action": "list_branches_query",
                "context": {"error": str(e)},
            },
            error=str(e),
            error_type="list_branches_error",
        )


async def handle_shipped_this_week(
    svc: "IntentService", intent: Intent, workflow_id: str
) -> IntentProcessingResult:
    """
    Handle "What did we ship this week?" query.

    Issue #518: Canonical Query #41 - GitHub Cluster
    Returns closed issues/PRs from the past 7 days as a release summary.

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID

    Returns:
        IntentProcessingResult with shipped items or graceful fallback
    """
    svc.logger.info(f"Processing shipped this week query: {intent.action}")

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
            return svc._github_gate_failed(
                _gate_failed, "shipped_this_week", "show you what shipped"
            )
        if not _github_available:
            return IntentProcessingResult(
                success=False,  # #2280: not connected, so not performed
                message=(
                    # CXO 10-24 16:11: the house not-connected form, never "I'd love to".
                    "GitHub isn't connected yet. Connect it in Settings → Integrations, "
                    "and I can show you what shipped."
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

        # Get closed issues from the past 7 days
        from datetime import datetime, timedelta, timezone

        try:
            closed_items = await github_router.get_closed_issues(limit=50, user_id=_user_id)
        except GitHubReadFailed as rf:
            # #2128: a read that did not happen is said as that, never as "nothing shipped"
            svc.logger.warning(
                "shipped_this_week_read_failed",
                reason=rf.reason_code,
                detail=rf.detail,
                repo=rf.repo,
            )
            return IntentProcessingResult(
                success=False,
                message=(
                    # #2151 (Arch 10-24 07:55): no_credential means never connected.
                    "GitHub isn't connected yet. Connect it in Settings → Integrations, "
                    "and I can show you what shipped."
                    if rf.reason is None and rf.detail == "no_credential"
                    else rf.reconnect_line()  # issue 2682: stale grant, as on every ask
                    or f"I couldn't read {rf.repo or 'the repository'} with this "
                    "account's GitHub connection, so there's nothing to report yet."
                ),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "read_failed": rf.reason_code,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=True,
            )

        # Filter to past 7 days
        now = datetime.now(timezone.utc)
        week_ago = now - timedelta(days=7)

        recent_closed = []
        for item in closed_items:
            closed_at_str = item.get("closed_at")
            if closed_at_str:
                closed_at = datetime.fromisoformat(closed_at_str.replace("Z", "+00:00"))
                if closed_at >= week_ago:
                    recent_closed.append(item)

        # Format response.
        # #1096 (Pattern-073): verification-bounded phrasing — report
        # what was actually checked (the get_closed_issues window) rather
        # than asserting an unverifiable global ("no issues were closed").
        if not recent_closed:
            total_checked = len(closed_items)
            if total_checked == 0:
                # #2128: the read happened and came back empty; a read that did
                # not happen raised above, so the old "auth issue" hedge is gone.
                message = (
                    "No closed issues or PRs came back for this repo, so nothing "
                    "closed in the window I checked."
                )
            else:
                message = (
                    f"No closures in the past 7 days among the "
                    f"{total_checked} most-recent closed items I checked."
                )
        else:
            lines = [f"**Shipped This Week** ({len(recent_closed)} items):\n"]
            for item in recent_closed:
                number = item.get("number", "?")
                # The adapter normalizes GitHub's `pull_request` object to
                # `is_pull_request` (#986); read either shape.
                is_pr = _is_pr_item(item)
                item_type = "PR" if is_pr else "Issue"
                # #1628: degenerate GitHub titles (the literal "{" class) never render verbatim
                title = display_title(item.get("title"), f"(untitled {item_type} #{number})")
                url = item.get("html_url", "")
                lines.append(f"- {item_type} #{number}: {markdown_literal(title)}")
                if url:
                    lines.append(f"  {url}")

            message = "\n".join(lines)

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "shipped_count": len(recent_closed),
                "items": recent_closed,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"GitHub shipped query error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="fetching what was shipped this week",
            error_type="GitHubShippedQueryError",
        )


async def handle_stale_prs(
    svc: "IntentService", intent: Intent, workflow_id: str
) -> IntentProcessingResult:
    """
    Handle "Show me stale PRs" query.

    Issue #518: Canonical Query #42 - GitHub Cluster
    Returns open PRs older than 7 days with age and title.

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID

    Returns:
        IntentProcessingResult with stale PRs or graceful fallback
    """
    svc.logger.info(f"Processing stale PRs query: {intent.action}")

    try:
        from datetime import datetime, timedelta, timezone

        _user_id = _principal_from_intent(intent)

        # RECONNECT (#1322 P3): prefer the OAuth connector (search_pull_requests, author:@me);
        # native-PAT fallback only when not OAuth-connected; honest-degrade otherwise (#1231).
        from services.mcp.consumer.connector import DegradationReason
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        connector_result = (
            await GitHubMCPSpatialAdapter().list_open_prs(_user_id, limit=100) if _user_id else None
        )
        if connector_result is not None and connector_result.issues is not None:
            # search_pull_requests already returns PRs (no pull_request-field filter needed).
            pr_items = connector_result.issues
        elif connector_result is not None and (
            connector_result.degradation.reason is not DegradationReason.CONNECT_REQUIRED
        ):
            # Connected but degraded → honest message, never a silent PAT fallback (#1231).
            return IntentProcessingResult(
                success=False,  # #2188: the read did not run
                message=github_degrade_reply(connector_result.degradation),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.DEGRADED,
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )
        else:
            # No principal, OR not OAuth-connected (CONNECT_REQUIRED) → native-PAT fallback.
            from services.integrations.github.github_integration_router import (
                GitHubIntegrationRouter,
            )

            github_router = GitHubIntegrationRouter()
            await github_router.initialize(user_id=_user_id)
            from services.integrations.github.read_failed import GitHubReadFailed

            try:
                _github_available = await github_router.is_available()
            except GitHubReadFailed as _gate_failed:
                return svc._github_gate_failed(_gate_failed, "stale_prs", "list your stale PRs")
            if not _github_available:
                return IntentProcessingResult(
                    success=False,  # #2280: not connected, so not performed
                    message=(
                        # CXO 10-24 16:11: the house not-connected form, never "I'd love to".
                        "GitHub isn't connected yet. Connect it in Settings → Integrations, "
                        "and I can list your stale PRs."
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
            # Native path mixes issues + PRs → filter to PRs. #2151: the direct and
            # spatial reads set ``is_pull_request``; raw API items carry ``pull_request``.
            # #2151 GH-NONSTRICT: strict, as this account (a failed read is said).
            from services.integrations.github.read_failed import GitHubReadFailed

            try:
                open_items = await github_router.get_open_items_strict(limit=100)
            except GitHubReadFailed as rf:
                return svc._github_list_read_failed(rf, "stale_prs", "pull requests")
            pr_items = [item for item in open_items if _is_pr_item(item)]

        # Filter to PRs older than 7 days
        now = datetime.now(timezone.utc)
        stale_threshold = now - timedelta(days=7)

        stale_prs = []
        for item in pr_items:
            created_at_str = item.get("created_at")
            if created_at_str:
                created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                if created_at <= stale_threshold:
                    age_days = (now - created_at).days
                    item["age_days"] = age_days
                    stale_prs.append(item)

        # Sort by age (oldest first)
        stale_prs.sort(key=lambda x: x.get("age_days", 0), reverse=True)

        # Format response.
        # #1096 (Pattern-073 instance): the empty-result branch must
        # report what was actually verified, not assert a stronger claim.
        # `open_items` came from `get_open_issues(limit=100)` — if the API
        # returned zero, that could mean "no open PRs" OR "scope/auth issue"
        # OR "transient failure swallowed silently". Either way, we only
        # know we checked up to 100 items + none of them were PRs older
        # than 7 days. The prior wording ("All open PRs are less than
        # 7 days old") asserted more than the handler verified.
        if not stale_prs:
            # Pattern-073: report what was actually checked (the PR set), not a stronger claim.
            checked_count = len(pr_items)
            if checked_count == 0:
                message = (
                    "No open PRs returned from GitHub. This could mean you have none "
                    "open, or there's a connection/auth issue worth checking."
                )
            else:
                message = (
                    f"No stale PRs among the {checked_count} open PR(s) I checked. "
                    f"(Older PRs may exist beyond the 100-item scan limit.)"
                )
        else:
            lines = [f"**Stale PRs** ({len(stale_prs)} found):\n"]
            for pr in stale_prs:
                number = pr.get("number", "?")
                # #1628: degenerate GitHub titles never render verbatim
                title = display_title(pr.get("title"), f"(untitled PR #{number})")
                url = pr.get("html_url", "")
                age_days = pr.get("age_days", 0)
                lines.append(f"- PR #{number} ({age_days} days old): {markdown_literal(title)}")
                if url:
                    lines.append(f"  {url}")

            message = "\n".join(lines)

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "stale_count": len(stale_prs),
                "items": stale_prs,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"GitHub stale PRs query error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="checking for stale pull requests",
            error_type="GitHubStalePRsQueryError",
        )


def _milestone_pick_no_match_result(
    svc: "IntentService", session_id: Optional[str]
) -> Optional[IntentProcessingResult]:
    """#2209 (Arch 2026-10-29 20:29/20:42/20:55): consulted at the head of
    the two floor doors only (``_handle_floor_with_context``, except its
    GUIDANCE branch, and ``_handle_unknown_intent``; not the ethics denial
    door, not the guidance door). A turn that committed to a registered
    operation dropped the marker at dispatch (Arch 2026-10-30 08:57,
    ``_drop_milestone_pick_marker_at_dispatch``), so this answers only on a
    turn that dispatched nothing. Consumes this turn's no-match marker;
    with none, returns None. No GitHub read, no write; the pick re-arms
    once."""
    from services.intent_service.milestone_pick import take_no_match_reply

    reply = take_no_match_reply(svc, session_id)
    if reply is None:
        return None
    return IntentProcessingResult(
        success=True,
        message=reply["message"],
        intent_data=reply["intent_data"],
        requires_clarification=reply["requires_clarification"],
    )
