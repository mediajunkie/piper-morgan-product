"""
GitHub MCP Spatial Adapter

GitHub-specific MCP spatial adapter implementation following the established
spatial adapter pattern for external system integration.
"""

import asyncio
import contextlib
import dataclasses
import html
import json
import logging
import re
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, AsyncIterator, Dict, List, Literal, Optional, Tuple, Union

import aiohttp

from services.connectors.binding_repository import ConnectorBindingRepository
from services.database.session_factory import AsyncSessionFactory

# The one failed-read type (Arch 2026-10-22: unified; the #1965 class moved there).
from services.integrations.github.read_failed import (
    GitHubReadFailed,
    from_degradation,
    is_cutover,
    transport_reason,
)
from services.integrations.github.repo_resolver import (
    ResolvedRepo,
    UnresolvedRepoError,
    parse_full_name,
    resolve_repo,
)
from services.integrations.mcp.token_counter import TokenCounter
from services.integrations.spatial_adapter import (
    BaseSpatialAdapter,
    SpatialContext,
    SpatialPosition,
)
from services.utils.utterance_log import utterance_preview

from .connector import (
    Binding,
    ConnectorStatus,
    ConnectorStatusState,
    ConnectRequired,
    ConnectResult,
    DegradationReason,
    DegradationResponse,
    ResolveMiss,
    ResolveResult,
    ResourceHandle,
    ResourceQuery,
    stale_fact,
)
from .connector_grant_store import ConnectorGrantStore
from .github_app_grant import REASON_CUTOVER, app_install_url, app_mode, looks_like_record
from .github_app_install import (
    DETAIL_APP_INSTALL_LINK_MISSING,
    DETAIL_APP_NOT_INSTALLED,
    DETAIL_APP_NOT_ON_REPOSITORY,
    DETAIL_APP_TOO_MANY_REPOSITORIES,
    InstallationReadFailed,
    InstalledRepositories,
    list_installed_repositories,
)
from .github_app_refresh import app_grant_verdict
from .mcp_client import MCPClient

_GITHUB = "github"

# The github-mcp-server tool that resolves a resource to a handle. PROVISIONAL
# (#1230 / #1220 provisioning): the concrete tool name + args depend on the chosen
# github-mcp-server; isolated here so the resolve() rail is testable against a fixture.
_RESOLVE_TOOL = "resolve_resource"

# The Settings route that starts the GitHub OAuth connect flow (#1317 inc.2 slice E) —
# surfaced as the connect action_hint on a CONNECT_REQUIRED honest-degrade.
_CONNECT_URL = "/api/v1/settings/integrations/github/connect"
# Issue 2261 (Arch 2026-11-27): with GitHub App mode off the connect route only refuses,
# so the hint sends a person to Settings, GitHub, where the card line and the
# personal-token form are. Same ``app_mode()`` predicate as the route and the card.
_GITHUB_SETTINGS_URL = "/settings/integrations/github"
# CXO, 2026-11-27 (issue 2261): the connect-required line with App mode off.
GITHUB_CONNECT_REQUIRED_NO_APP_LINE = (
    "Add a GitHub personal access token in Settings, under Integrations, to continue."
)
# CXO, 2026-11-27 (issue 2261): the same state on Settings' own GitHub Test result, where
# "in Settings, under Integrations" would point a person at where they already are.
GITHUB_CONNECT_REQUIRED_NO_APP_TEST_LINE = (
    "Add a GitHub personal access token on the GitHub settings page to continue."
)
# CXO, 2026-11-27 (issue 2261): the Test toast's fix line in the same state. The toast
# prints the guidance row's message and fix, so this keeps the row's own shape.
GITHUB_CONNECT_REQUIRED_NO_APP_FIX_LINE = (
    "In Settings → Integrations → GitHub, add a personal access token."
)
# #2151 (Arch 10-24 16:49): the resolver's degrade when a stored-token read failed. A store
# that didn't answer is a failed read, never "not connected".
# CXO 2026-11-04 13:26 (#2266, #2188): the two degrades a person may read alone each
# name the way on. The store-failed line composes with nothing, so it changes in
# place; the stale line is rendered alone through github_degrade_reply, because the
# standup, Radar and default-repo sentences compose with the short phrase.
CREDENTIAL_STORE_FAILED_MESSAGE = (
    "I couldn't read your GitHub connection just now, so I haven't checked GitHub. "
    "Try again in a moment. If it keeps failing, reconnect GitHub in Settings, under Integrations."
)
# CXO 2026-11-18: one name per fact, in chat as on the Integrations card.
GITHUB_STALE_TOKEN_REPLY = (
    "GitHub no longer accepts your connection. Reconnect GitHub in Settings, under Integrations."
)
# #2342 (CXO's FINAL lines, 2026-11-11 19:38): a classic grant met after the move to the
# GitHub App. "choose which repositories I can see" is the App's install choice; "saved
# settings" are the kept ``connector_configs`` rows. Chosen by the stored
# ``status_reason``, never inferred.
GITHUB_CUTOVER_STALE_REPLY = (
    "GitHub now connects through the Piper GitHub app, so your connection needs to be set "
    "up again. Reconnect GitHub in Settings, under Integrations, and choose which "
    "repositories I can see. Your saved settings are unchanged."
)


def github_degrade_reply(degradation) -> str:
    """The line a person reads when a GitHub degrade is the whole reply (CXO 2026-11-04):
    a stale grant gets the way on; every other reason keeps its ``user_message``. The
    sentences that COMPOSE with the short stale phrase (the standup disclosure, Radar,
    the default-repo check) keep reading ``user_message`` and are unchanged."""
    reason = getattr(degradation, "reason", None)
    # #2342 (Arch 2026-11-12 07:35): ``detail`` is a closed set of named constants
    # (``cutover``, ``app_not_installed``, ``app_install_link_missing``), and every
    # surface picks its line by it, never by reading a message.
    detail = getattr(degradation, "detail", None)
    if detail == DETAIL_APP_NOT_INSTALLED:
        return GITHUB_APP_NOT_INSTALLED_REPLY
    if detail == DETAIL_APP_INSTALL_LINK_MISSING:
        return GITHUB_APP_INSTALL_LINK_MISSING_REPLY
    if detail == DETAIL_APP_NOT_ON_REPOSITORY:
        return GITHUB_APP_NOT_ON_REPOSITORY_REPLY
    if detail == DETAIL_APP_TOO_MANY_REPOSITORIES:
        return GITHUB_APP_TOO_MANY_REPOSITORIES_REPLY
    if reason is DegradationReason.STALE_TOKEN:
        if detail == REASON_CUTOVER:
            return GITHUB_CUTOVER_STALE_REPLY
        return GITHUB_STALE_TOKEN_REPLY
    return getattr(degradation, "user_message", "") or "The GitHub connector is degraded."


# Issue 2430 (CXO, mail 01M878T7RJ): the Settings repository list's own line for a stale
# grant (both stale reasons: the grant no longer accepted, and a classic grant met after the
# move to the GitHub app). The page carries the Reconnect with GitHub button, so the line
# names it. The too-many-repositories line is not built: the list read paginates the
# installation read to the end and cannot produce that reason (pinned by a test in
# tests/unit/web/api/routes/test_github_repository_list_line_2430.py).
GITHUB_REPOSITORY_LIST_RECONNECT_LINE = (
    "GitHub needs reconnecting, so I can't load your repositories. "
    "Use Reconnect with GitHub on this page."
)


def github_degrade_fixed_line(degradation) -> Optional[str]:
    """Issue 2430 (Arch, mail 01M8786G87): the fixed line the Settings repository list
    shows for a degrade, or None when the reason has none (the route then raises its
    masked 502 and the page keeps its own words). Every ``return`` is an UPPER_CASE
    constant or None, with no fall-back to ``user_message``: the route raises this as a
    user-facing detail, and the guard of issue 2428 reads this body to check it.
    ``github_degrade_reply`` (chat) is separate and unchanged; a test pins both side by
    side for every reason and detail.

    The two stale cases are the plain one (no detail) and the cutover. As in the chat
    function, an app-install ``detail`` outranks the reason, so a stale reason carrying
    one is not named here."""
    reason = getattr(degradation, "reason", None)
    detail = getattr(degradation, "detail", None)
    if reason is DegradationReason.STALE_TOKEN and detail in (None, REASON_CUTOVER):
        return GITHUB_REPOSITORY_LIST_RECONNECT_LINE
    return None


def github_read_failed_way_on(read_failed) -> Optional[str]:
    """Issue 2681 (CXO): the reconnect line for a GitHub READ that failed because the
    account's grant is stale, or None for every other failure. The same connection state
    gets the same reply and the same next step on every GitHub ask: these are the two
    lines ``github_degrade_reply`` gives a stale connector degrade. ``read_failed`` is a
    ``GitHubReadFailed``; its ``detail`` is ``cutover`` only when the credential resolver
    said so (``_grant_headers_or_raise``). Every ``return`` is a constant or None."""
    if getattr(read_failed, "reason", None) is not DegradationReason.STALE_TOKEN:
        return None
    if getattr(read_failed, "detail", None) == REASON_CUTOVER:
        return GITHUB_CUTOVER_STALE_REPLY
    return GITHUB_STALE_TOKEN_REPLY


def github_reconnect_line(stored_reason: Optional[str]) -> str:
    """Issue 2687 (CXO): the reconnect line for a GitHub connection known to need
    reconnecting, from the binding's stored ``status_reason``. The same two constants
    ``github_read_failed_way_on`` returns, so a setup ask and a list ask say the same
    thing for the same state."""
    if stored_reason == REASON_CUTOVER:
        return GITHUB_CUTOVER_STALE_REPLY
    return GITHUB_STALE_TOKEN_REPLY


def github_write_refusal_reply(degradation) -> str:
    """#2379: the line for a WRITE that was refused before it was fired. The App not
    being on the repository has its own write wording; every other state reads as
    ``github_degrade_reply`` has it."""
    if getattr(degradation, "detail", None) == DETAIL_APP_NOT_ON_REPOSITORY:
        return GITHUB_APP_NOT_ON_REPOSITORY_WRITE_REPLY
    return github_degrade_reply(degradation)


# Issue 2437 (Arch decisions.log 2026-11-25 08:55 and 09:04; CXO's words, mails 01M89T1XXR
# and 01M89TNSJK): the close/reopen gate's lines for a probe that came back degraded. Said
# in place of the confirm; nothing is armed. One constant per verb, never a format, so a
# fact has one spelling. The stale pair is the same fact the after-yes reply states
# (``IntentService._github_gate_failed``), which returns these constants for close_issue
# and reopen_issue.
GITHUB_CLOSE_STALE_REPLY = (
    "Your GitHub connection isn't working anymore. Reconnect it in Settings → Integrations, "
    "and I can close that issue."
)
GITHUB_REOPEN_STALE_REPLY = (
    "Your GitHub connection isn't working anymore. Reconnect it in Settings → Integrations, "
    "and I can reopen that issue."
)
GITHUB_CLOSE_NOT_CONNECTED_REPLY = (
    "GitHub isn't connected yet. Connect it in Settings → Integrations, and I can close "
    "that issue."
)
GITHUB_REOPEN_NOT_CONNECTED_REPLY = (
    "GitHub isn't connected yet. Connect it in Settings → Integrations, and I can reopen "
    "that issue."
)
# Said BEFORE any question, so it says nothing was done. The after-yes handler line
# ("... so I can't close that issue yet. Nothing was changed. ...") is a different fact and
# stays separate (Arch 09:05).
GITHUB_ISSUE_COULD_NOT_CHECK_REPLY = (
    "I couldn't check that issue just now, so I haven't done anything. Try again in a "
    "moment; if it keeps failing, tell us."
)

# Issue 2448 (CXO, mails 01M8CVRV9K and 01M8CX1FXS; Arch on the issue and 01M8CXG89D):
# when the close/reopen gate cannot check something, it says which thing and arms nothing.
# Three lines, one family (the same last sentence), chosen by WHICH read failed:
# - the connection itself (the credential resolver raised);
# - the issue (any GitHub read after the connection is known good), which is the line
#   above, ``GITHUB_ISSUE_COULD_NOT_CHECK_REPLY``;
# - Piper's own record of the person's default repository: the one failure that is ours
#   and not GitHub's, so it names what we could not look up.
GITHUB_CONNECTION_COULD_NOT_CHECK_REPLY = (
    "I couldn't check your GitHub connection just now, so I haven't done anything. Try "
    "again in a moment; if it keeps failing, tell us."
)
GITHUB_DEFAULT_REPOSITORY_COULD_NOT_LOOK_UP_REPLY = (
    "I couldn't look up which repository to use just now, so I haven't done anything. Try "
    "again in a moment; if it keeps failing, tell us."
)

CLOSE_VERB = "close"
REOPEN_VERB = "reopen"


def close_reopen_degrade_line(degradation, verb: str) -> str:
    """Issue 2437: the close/reopen gate's line for a degraded probe. Picked by the
    degrade's ``detail`` and ``reason`` in code, never by reading a message. Every
    ``return`` is an UPPER_CASE constant, and every ``DegradationReason`` member is named
    here (both pinned by tests). An App ``detail`` outranks the reason, as in
    ``github_degrade_reply``; the App lines are the ones the gate's 2379 check already
    says for a write (``github_write_refusal_reply``)."""
    if verb not in (CLOSE_VERB, REOPEN_VERB):
        raise ValueError(f"not a close/reopen verb: {verb!r}")
    close = verb == CLOSE_VERB
    reason = getattr(degradation, "reason", None)
    detail = getattr(degradation, "detail", None)
    if detail == DETAIL_APP_NOT_ON_REPOSITORY:
        return GITHUB_APP_NOT_ON_REPOSITORY_WRITE_REPLY
    if detail == DETAIL_APP_NOT_INSTALLED:
        return GITHUB_APP_NOT_INSTALLED_REPLY
    if detail == DETAIL_APP_INSTALL_LINK_MISSING:
        return GITHUB_APP_INSTALL_LINK_MISSING_REPLY
    if detail == DETAIL_APP_TOO_MANY_REPOSITORIES:
        return GITHUB_APP_TOO_MANY_REPOSITORIES_REPLY
    if is_cutover(degradation):  # issue 2701: the line every ask gives a cutover account
        return GITHUB_CUTOVER_STALE_REPLY
    if reason is DegradationReason.STALE_TOKEN:
        if close:
            return GITHUB_CLOSE_STALE_REPLY
        return GITHUB_REOPEN_STALE_REPLY
    if reason is DegradationReason.CONNECT_REQUIRED:
        if close:
            return GITHUB_CLOSE_NOT_CONNECTED_REPLY
        return GITHUB_REOPEN_NOT_CONNECTED_REPLY
    if reason in (
        DegradationReason.NOT_CONFIGURED,
        DegradationReason.UNREACHABLE,
        DegradationReason.MISCONFIGURED,
        DegradationReason.REPO_UNRESOLVED,
        # After the probe's own 404 check did not match: never a not-found claim.
        DegradationReason.RESOURCE_NOT_FOUND,
    ):
        return GITHUB_ISSUE_COULD_NOT_CHECK_REPLY
    # A reason added later and not mapped above: the test that every member is named fails.
    return GITHUB_ISSUE_COULD_NOT_CHECK_REPLY


async def github_app_write_refusal_line(
    user_id, repository: Optional[str], *, drafting: bool = False
) -> Optional[str]:
    """#2379 (Arch 2026-11-15 15:49): the line to say INSTEAD of a write's confirm when
    the account is on a GitHub App grant and the App isn't installed on ``repository``
    (or is installed nowhere, or that couldn't be read). None when the confirm may be
    offered. One place for the confirm builders (create, update, close, reopen) and
    the create draft step.

    When the check itself breaks (Arch 2026-11-16 16:45, CXO 16:31 and 17:27): CXO's
    couldn't-check line, in place of the confirm. The check raises only when the credential resolver
    or the check breaks, and the write goes through the same resolver, so a confirm
    offered after that is a yes to a write that can't succeed. ``drafting=True`` (the
    draft step) answers None instead: a draft arms no write, and the confirm that
    follows makes this check."""
    if not user_id or not repository or not _is_repo_full_name(repository):
        return None
    try:
        refusal = await GitHubMCPSpatialAdapter().app_write_refusal(str(user_id), repository)
    except Exception:
        logger.warning("GitHub App write-target check failed before the confirm", exc_info=True)
        return None if drafting else GITHUB_APP_WRITE_CHECK_FAILED_REPLY
    return github_write_refusal_reply(refusal) if refusal is not None else None


# #2342 (CXO 2026-11-11 19:08): authorized, but the App is installed on no repository. A
# named state, never an empty list. The card line needs a working install link and a
# Refresh that really re-reads; it must not show once any repository is installed.
GITHUB_APP_NOT_INSTALLED_CARD_LINE = (
    "GitHub is connected, but the Piper GitHub app isn't installed on any of your "
    "repositories yet, so I can't see any. Install it on the ones you want me to use, "
    "then refresh this list."
)
GITHUB_APP_NOT_INSTALLED_REPLY = (
    "You're connected to GitHub, but the Piper GitHub app isn't installed on any of your "
    "repositories yet, so there's nothing for me to read. Install it on the ones you want "
    "in Settings, under Integrations."
)
# CXO 2026-11-12 07:30: no install link to give (``GITHUB_APP_SLUG`` unset). Never say
# "install it" with no way to; it is our configuration problem, so say that. Neither
# line names the variable; the startup warning is the operator's line. The chat line
# names no Settings page, so the connector uses it as it is.
GITHUB_APP_INSTALL_LINK_MISSING_CARD_LINE = (
    "GitHub is connected, but I can't show you where to install the Piper GitHub app just "
    "now. This is on our side, so please tell us."
)
GITHUB_APP_INSTALL_LINK_MISSING_REPLY = (
    "You're connected to GitHub, but I can't point you to where the Piper GitHub app gets "
    "installed just now. This is on our side, so please tell us."
)
# CXO 2026-11-12 07:30: under a non-empty list in App mode, so an absent repository is
# explained. Never beside the empty-state line. CXO 2026-11-15 evening: this is the form
# with NO install link to give, so it says only what the list is. Its 11-12 second
# sentence ("To add another, install the app on it.") told the person to do something
# with no way to do it, and is gone.
GITHUB_APP_INSTALLED_LIST_NOTE = "These are the repositories the Piper GitHub app is installed on."
# CXO 2026-11-15 (xian's screen: "It's not clear how I'd add a new one from here"): the
# same list with a way to GitHub's install page beside it. Used only when the response
# also carries the install link, so the sentence never names a button that isn't there.
GITHUB_APP_INSTALLED_LIST_NOTE_WITH_BUTTON = (
    "These are the repositories the Piper GitHub app is installed on. To add another, "
    "press Add another repository, then refresh this list."
)
GITHUB_CONNECTOR_APP_NOT_INSTALLED_REPLY = (
    "You're connected to GitHub, but the Piper GitHub app isn't installed on any of your "
    "repositories yet, so there's nothing for me to read. Install it on the ones you want "
    "in the Piper Morgan app, in Settings under Integrations."
)
# #2374 (CXO 2026-11-15 15:33): a repository named in the request that the App isn't
# installed on. Never a public read of it (Arch, the issue's mechanism). "If it's
# yours": a person can name a public repository they can't install anything on. The
# lines name no repository, so they stay constants picked by ``detail``.
GITHUB_APP_NOT_ON_REPOSITORY_REPLY = (
    "The Piper GitHub app isn't installed on that repository, so I can't read it. "
    "If it's yours, install it there in Settings, under Integrations."
)
# #2379 (Arch 2026-11-15 15:49): the same state when the turn is a WRITE (create, update,
# close, reopen, comment). It shows in place of the confirm, so nobody confirms a write
# that can't happen. CXO 2026-11-16 16:08 (mail 01M7KDAEDF): yes to this line, unchanged;
# it must replace the confirm and the create's draft offer entirely. No connector
# variant exists because Piper's MCP server has no write tool; CXO's words for one are
# on issue 2379.
GITHUB_APP_NOT_ON_REPOSITORY_WRITE_REPLY = (
    "The Piper GitHub app isn't installed on that repository, so I can't change anything "
    "there. If it's yours, install it there in Settings, under Integrations."
)
# CXO 2026-11-16 17:27 (mail 01M7KHVSPF), verbatim: the pre-confirm check itself broke.
# Said in place of the confirm by the four confirm builders; nothing is armed. It names
# no cause, so it is true whether GitHub or our own lookup failed. The read-side
# unreachable line is a separate line and is unchanged.
GITHUB_APP_WRITE_CHECK_FAILED_REPLY = (
    "I couldn't check whether the Piper GitHub app is installed on that repository, so I "
    "haven't done anything. Try again in a moment."
)
GITHUB_CONNECTOR_APP_NOT_ON_REPOSITORY_REPLY = (
    "The Piper GitHub app isn't installed on that repository, so I can't read it. "
    "If it's yours, install it there in the Piper Morgan app, in Settings under Integrations."
)
# #2374 (CXO 2026-11-15 15:33): the App is installed on more repositories than one
# read's searches cover. Said plainly, never part of a list as if it were complete.
# CXO's condition, and Arch's on the mechanism: a repository named in the request is
# still read in this state when the App is installed on it.
GITHUB_APP_TOO_MANY_REPOSITORIES_REPLY = (
    "The Piper GitHub app is installed on more repositories than I can search at once. "
    "Ask me about one repository by name."
)

# #2342 (CXO 2026-11-12 07:19; Arch 07:08): the connector's own lines. A person in the
# Claude connector reads the MCP tool's text and may never have opened the web app, so
# "Settings" is named as being in the Piper Morgan app, and UNREACHABLE reads as a wait,
# never as a reason to reconnect. STALE is the only state that asks for a reconnect.
GITHUB_CONNECTOR_UNREACHABLE_REPLY = (
    "I couldn't reach GitHub just now. This is temporary, so please try again in a moment."
)
GITHUB_CONNECTOR_STALE_REPLY = (
    "GitHub no longer accepts your connection. Reconnect GitHub in the Piper Morgan app, "
    "in Settings under Integrations."
)
GITHUB_CONNECTOR_CUTOVER_STALE_REPLY = (
    "GitHub now connects through the Piper GitHub app, so your connection needs to be set "
    "up again. Reconnect GitHub in the Piper Morgan app, in Settings under Integrations, "
    "and choose which repositories I can see. Your saved settings are unchanged."
)

# Issue 2468 (Arch 2026-11-27): the connector's own connect-required line. The MCP app
# never holds the GitHub App's client secret, so app_mode() is always False in its
# process, whatever the install offers; this line must never be chosen by it. The words
# are what the connector said before issue 2261 (CXO may reword them for the connector).
GITHUB_CONNECTOR_CONNECT_REQUIRED_REPLY = "Connect GitHub to continue."

#: Issue 2468: every DegradationReason either has a branch in ``github_connector_reply``
#: or is named here as falling through to ``user_message`` on purpose. A test fails on a
#: reason in neither, so a mode-dependent ``user_message`` cannot reach the connector
#: unseen. These four messages in ``degrade()`` do not depend on the process's mode.
CONNECTOR_REPLY_FALLS_THROUGH = frozenset(
    {
        DegradationReason.NOT_CONFIGURED,
        DegradationReason.RESOURCE_NOT_FOUND,
        DegradationReason.MISCONFIGURED,
        DegradationReason.REPO_UNRESOLVED,
    }
)
#: The reasons ``github_connector_reply`` answers with a connector line of its own.
CONNECTOR_REPLY_BRANCHES = frozenset(
    {
        DegradationReason.CONNECT_REQUIRED,
        DegradationReason.UNREACHABLE,
        DegradationReason.STALE_TOKEN,
    }
)


def github_connector_reply(degradation) -> str:
    """The line a person in the Claude connector reads for a GitHub degrade (#2342).
    The MCP app is the connector path by construction (Arch 2026-11-12 07:08), so its
    tool text calls this; no flag marks a request as coming through the connector.
    Reasons CXO gave no connector line for keep their ``user_message``."""
    reason = getattr(degradation, "reason", None)
    detail = getattr(degradation, "detail", None)
    if detail == DETAIL_APP_NOT_INSTALLED:
        return GITHUB_CONNECTOR_APP_NOT_INSTALLED_REPLY
    if detail == DETAIL_APP_INSTALL_LINK_MISSING:
        return GITHUB_APP_INSTALL_LINK_MISSING_REPLY
    if detail == DETAIL_APP_NOT_ON_REPOSITORY:
        return GITHUB_CONNECTOR_APP_NOT_ON_REPOSITORY_REPLY
    if detail == DETAIL_APP_TOO_MANY_REPOSITORIES:
        return GITHUB_APP_TOO_MANY_REPOSITORIES_REPLY
    if reason is DegradationReason.CONNECT_REQUIRED:
        # Issue 2468: never ``user_message`` here; that one follows app_mode() (issue
        # 2261), which describes the beta app's process, not the MCP app's.
        return GITHUB_CONNECTOR_CONNECT_REQUIRED_REPLY
    if reason is DegradationReason.UNREACHABLE:
        return GITHUB_CONNECTOR_UNREACHABLE_REPLY
    if reason is DegradationReason.STALE_TOKEN:
        if getattr(degradation, "detail", None) == REASON_CUTOVER:
            return GITHUB_CONNECTOR_CUTOVER_STALE_REPLY
        return GITHUB_CONNECTOR_STALE_REPLY
    return getattr(degradation, "user_message", "") or "The GitHub connector is degraded."


# The github-mcp-server tool + canonical query for the user's open issues (#1322 cutover).
# search_issues is user-wide (assignee:@me, across repos) → no repo resolution, sidestepping
# the vestigial resolve_repo / #1230. De-risked live (179 issues). Isolated for testability.
_ISSUES_TOOL = "search_issues"
# #2185: archived repos are not what a person means by "my open issues" (CXO 14:45
# 10-28: no words needed for excluding them).
_MY_OPEN_ISSUES_QUERY = "assignee:@me is:open is:issue archived:false"
# PRs (#1322 P3): search_pull_requests, same payload shape, user-wide "PRs I opened".
_PRS_TOOL = "search_pull_requests"
_MY_OPEN_PRS_QUERY = "author:@me is:open is:pr"
# #2186/#2241: the one ordering every search page is read in. The MCP github resource
# renders its scope sentence FROM these two names (resources.render_issues_scope), so a
# change here changes the sentence and its pin, never a sentence left describing an old
# call (Arch's ruling on #2241, 2026-10-31).
_SEARCH_SORT = "created"
_SEARCH_ORDER = "desc"


def _search_quote(value: str) -> str:
    """#2186: a qualifier value as a double-quoted search term, any embedded
    double quote dropped so the value can't close the term early."""
    return '"' + value.replace('"', "") + '"'


def _qualified_search_query(
    base: str,
    *,
    milestone: Optional[str] = None,
    label: Optional[str] = None,
    state: Optional[str] = None,
) -> str:
    """#2186: append the router's qualifiers to a search ``base`` in code.

    ``is:open`` becomes ``is:closed`` only when ``state`` is exactly ``closed``;
    any other state reads open. ``milestone:"X"`` and ``label:"Y"`` are appended
    quoted. A blank value (or one that is only quotes) adds nothing.
    """
    query = base
    if state == "closed":
        query = query.replace("is:open", "is:closed")
    for key, value in (("milestone", milestone), ("label", label)):
        if isinstance(value, str) and value.replace('"', "").strip():
            query += f" {key}:{_search_quote(value.strip())}"
    return query


# #2375: the states ``app_install_state`` answers with. The card's script reads these.
INSTALL_STATE_NONE = "none"
INSTALL_STATE_SOME = "some"
INSTALL_STATE_UNKNOWN = "unknown"
INSTALL_STATE_NOT_APP = "not_app"

# #2374: the installed-repository qualifiers of one search. GitHub accepted 85 ``repo:``
# qualifiers (2,289 characters) in one issue search on 2026-11-15 (unauthenticated read
# of public repositories), so one query's qualifiers stay under 2,000 characters. Five
# queries is the bound for one read; beyond it the read says so.
_REPO_QUALIFIER_BUDGET = 2000
_INSTALLED_SEARCH_MAX_QUERIES = 5
_REPO_NAME_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")


def _is_repo_full_name(value: str) -> bool:
    """``owner/name`` in GitHub's own characters, so it can go into a query as it is."""
    owner, sep, name = value.partition("/")
    return bool(sep and owner and name) and all(ch in _REPO_NAME_CHARS for ch in owner + name)


def _repo_qualifier_chunks(names: List[str]) -> List[str]:
    """``repo:owner/name`` for every name, packed into strings no longer than the
    budget. Every name appears exactly once; the order is the listing's."""
    chunks: List[str] = []
    current = ""
    for name in names:
        qualifier = f"repo:{name}"
        if current and len(current) + 1 + len(qualifier) > _REPO_QUALIFIER_BUDGET:
            chunks.append(current)
            current = qualifier
        else:
            current = f"{current} {qualifier}" if current else qualifier
    if current:
        chunks.append(current)
    return chunks


def _newest_first(items: List[Any]) -> List[Any]:
    """Search items by ``created_at``, newest first (the sort every search here asks
    for). ISO timestamps in one zone sort as text; an item without one goes last."""
    return sorted(
        items,
        key=lambda it: str(it.get("created_at") or "") if isinstance(it, dict) else "",
        reverse=True,
    )


# Repos (#1327 gap 3): the Settings repo-config dropdown — the user's OWN repos. search_repositories
# is user-wide (user:@me, across the user's repos) → no repo resolution, mirroring the search_issues
# rail. De-risked live (18 repos via user:@me; payload {total_count, incomplete_results, items[]} —
# same shape as search_issues). Isolated for testability.
_REPOS_TOOL = "search_repositories"
_MY_REPOS_QUERY = "user:@me"

# ── #1327 gap 2: repo-scoped read tools (github-mcp-server, authoritative tool names) ──
# These REQUIRE a target repo (resolve_repo) — unlike the user-wide search tools above.
# NOTE: github-mcp-server has NO list tool for milestones OR labels → both stay native-PAT
# (#1039 / #1040), NOT here. (Labels was briefly cut to a `list_label` connector tool in gap 2
# and reverted: live, `list_label` returned `unknown tool`; the server exposes only `get_label`,
# fetching ONE label by name, with no list-labels tool.)
_BRANCHES_TOOL = "list_branches"  # args: owner, repo, page, perPage
_RELEASES_TOOL = "list_releases"  # args: owner, repo, page, perPage
# Single-issue read is the CONSOLIDATED issue_read tool (method="get"), not a get_issue tool.
_ISSUE_READ_TOOL = "issue_read"  # args: owner, repo, issue_number, method
_ISSUE_READ_GET = "get"

# Stored non-BOUND binding statuses → the honest ResolveMiss reason (#1231).
_NONBOUND_REASON = {
    ConnectorStatusState.STALE.value: DegradationReason.STALE_TOKEN,
    ConnectorStatusState.UNREACHABLE.value: DegradationReason.UNREACHABLE,
}

logger = logging.getLogger(__name__)
# #1220 (2026-07-09): failure-path evidence must reach the hosted docker logs;
# the stdlib logger above demonstrably didn't during the live first-real-write
# failure. structlog is what the rest of services/ emits through (its JSON
# lines ARE visible in `docker compose logs app`) — use it for the paths a
# deploy-night debugging session will need.
import structlog

_slog = structlog.get_logger(__name__)


# #1965's GitHubReadFailed now lives in services/integrations/github/read_failed.py
# (one class, one taxonomy; Arch 2026-10-22). Imported above, so this module still exports it.


class GitHubGrantMissing(Exception):
    """#2266 (2026-11-04): a connector call was about to go to the sidecar WITHOUT a
    per-user bearer. Never allowed: the official github-mcp-server answers an
    unauthenticated request with its own token, and one beta tester reached xian's
    repositories that way. Raised by ``_mcp_client_ctx`` before any connect; the call
    sites' ``except Exception`` rail degrades it as STALE_TOKEN (re-authorize)."""


class GitHubToolError(Exception):
    """#1965 (OAuth leg): github-mcp-server answered a tool call with ``isError: true``.

    The MCP SDK returns such a result instead of raising, and its content is the error
    text ("... 401 Bad credentials"), not JSON; left unchecked it fell into the tolerant
    payload parsers and read as an EMPTY list, so a revoked grant looked like "verified
    empty" (#1965's title). Raised by ``_tool_text`` so the call sites' existing
    ``except Exception`` rail degrades it with the reason the text names.
    """

    def __init__(self, text: str):
        super().__init__(text or "github-mcp-server tool error")
        self.text = text or ""
        self.reason = _reason_for_tool_error(self.text)


_AUTH_FAILURE_MARKERS = ("401", "bad credentials", "requires authentication", "unauthorized")


def _reason_for_tool_error(text: str) -> "DegradationReason":
    """Tool-error text → the connector taxonomy: an auth failure is STALE_TOKEN (re-authorize),
    a 404 is RESOURCE_NOT_FOUND, anything else UNREACHABLE (mirrors ``_reason_for_status``)."""
    low = (text or "").lower()
    if any(m in low for m in _AUTH_FAILURE_MARKERS):
        return DegradationReason.STALE_TOKEN
    if "404" in low or "not found" in low:
        return DegradationReason.RESOURCE_NOT_FOUND
    return DegradationReason.UNREACHABLE


def _reason_for_status(status: int) -> "Optional[DegradationReason]":
    """#1965: HTTP status → the connector taxonomy (unknown codes → UNREACHABLE)."""
    if status == 401:
        return DegradationReason.STALE_TOKEN
    if status == 404:
        return DegradationReason.RESOURCE_NOT_FOUND
    return DegradationReason.UNREACHABLE


@dataclass(frozen=True)
class GitHubCredential:
    """#1965 (b) — the ONE resolver's verdict for a user's GitHub read (Arch 2026-10-08:
    one credential resolver per connector; every read goes through it).

    ``leg``: ``"oauth"`` (a BOUND binding + its stored grant) or ``"pat"`` (the
    user's OWN personal access token — never the env/system token for a real
    user, #1812/#1461). ``stale_oauth_reason``: when the PAT leg serves because
    the OAuth binding is not BOUND, the binding's mapped reason is carried so a
    status surface (#1966) can say "using your token; your OAuth connection needs
    re-authorizing" while the read itself succeeds quietly.

    Duck-compatible with a binding row for ``_mcp_client_ctx`` (``owner_id`` +
    ``mcp_server_ref``), and carries the token so the client never re-looks-up.
    """

    owner_id: Any
    mcp_server_ref: Optional[str]
    token: Optional[str]
    leg: str
    stale_oauth_reason: Optional[DegradationReason] = None
    # #2342: True when ``token`` is the access token of a GitHub App grant record. A
    # fact about the stored grant, not about this process's configuration, so the MCP
    # app (which holds no App client secret) can tell an App grant from a classic one.
    app_grant: bool = False


@dataclass
class GitHubIssuesResult:
    """Connector issue-fetch result (#1322): issues on success, else an honest degrade.

    Exactly one of ``issues`` / ``degradation`` is set. Chat handlers branch on it —
    issues → answer; degradation → the honest "Connect GitHub" message (+ connect link),
    never a silent empty list (#1231).
    """

    issues: Optional[List[Dict[str, Any]]] = None
    total: Optional[int] = None  # TRUE match count (search_issues total_count); issues is a page
    degradation: Optional[DegradationResponse] = None


@dataclass
class GitHubReposResult:
    """Connector repo-LISTING result (#1327 gap 3): the user's own repos, else honest degrade.

    The Settings repo-config dropdown counterpart to ``GitHubIssuesResult`` — a user-wide
    ``search_repositories`` (``user:@me``, no repo resolution). Exactly one of ``repositories`` /
    ``degradation`` is set; the handler branches on it (repos → dropdown; degradation → the honest
    "Connect GitHub" / re-auth / unreachable message), never a silent empty list (#1231). Each repo
    dict is normalized to the ``GitHubRepositoryInfo`` shape (``id/name/full_name/description``).
    """

    repositories: Optional[List[Dict[str, Any]]] = None
    degradation: Optional[DegradationResponse] = None
    # #2342: True when the list is the GitHub App's installed repositories (an App
    # grant), not the ``user:@me`` search.
    from_installation: bool = False


@dataclass
class GitHubRepoScopedResult:
    """Connector repo-scoped LIST-read result (#1327 gap 2): items on success, else honest degrade.

    The repo-scoped counterpart to ``GitHubIssuesResult`` — for branches / releases,
    which target ONE repo (resolved via ``resolve_repo``). Exactly one of ``items`` /
    ``degradation`` is set. ``resolved_repo`` (``owner/name``) is surfaced on success so the
    handler can name the repo it read. ``REPO_UNRESOLVED`` degradation = the "which repo?" case
    (no target repo) — never a silent empty, never get-all (#1231 / #1327 doc-of-record).
    """

    items: Optional[List[Dict[str, Any]]] = None
    resolved_repo: Optional[str] = None  # "owner/name" on a hit (which repo we read)
    degradation: Optional[DegradationResponse] = None


@dataclass
class GitHubIssueResult:
    """Connector single-issue read result (#1327 gap 2, "review issue #N"): item or honest degrade.

    Like ``GitHubRepoScopedResult`` but a single ``item`` dict (one issue) rather than a list.
    """

    item: Optional[Dict[str, Any]] = None
    resolved_repo: Optional[str] = None
    degradation: Optional[DegradationResponse] = None


@dataclass
class GitHubWriteResult:
    """#1220 write-path cutover result — carries the #1322 hard-gate verdict.

    ``verified`` is the deterministic action-success guard (ruled 2026-07-01):
    True ONLY when a read-back through the same connector session confirmed the
    artifact exists in the expected state — never from trusting the write
    tool's own response text. Handlers may claim success ONLY on
    ``verified=True``; ``verified=False`` with a populated ``raw`` means "the
    write may have landed but could not be confirmed" (honest-uncertain, never
    a confident ✓). ``degradation`` set = the write did not happen (no binding
    / unreachable / tool failure) — the standard honest-degrade rail.
    """

    verified: bool = False
    # Whether the write tool call was actually FIRED. False only for pre-call
    # rail failures (no binding / stale) — the one state where a native-PAT
    # fallback can't double-write. True + verified=False = "may have landed,
    # unconfirmed": callers must surface honest uncertainty, never retry
    # through another credential path (#1220 double-write hazard).
    attempted: bool = True
    issue_number: Optional[int] = None
    url: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None
    degradation: Optional[DegradationResponse] = None
    # #1858: DEFINITIVE not-found for update-shaped writes (the artifact was
    # supposed to pre-exist). True ONLY on positive evidence from BOTH legs —
    # the write response AND the same-session read-back each say not-found.
    # An update of a nonexistent artifact cannot have landed, so this is a
    # different bucket from verified=False ("may have landed"): callers say
    # "no such issue" instead of sending the user to check the repository
    # for a write that provably never happened.
    not_found: bool = False
    # #2106: the server refused the write tool BY NAME, so the write provably never
    # fired. attempted stays True (no native fallback may double-write on a
    # misconfigured connection); the caller says nothing was created.
    refused: bool = False
    # #2205: GitHub itself answered the write with a 4xx error body (410 issues
    # disabled, 403 not accessible, 422 validation failed): the write was
    # refused and nothing landed. Definite, never the "may or may not" hedge;
    # ``github_status``/``github_message`` are GitHub's own, carried verbatim.
    rejected: bool = False
    github_status: Optional[int] = None
    github_message: Optional[str] = None


# #2205: go-github's error text, as github-mcp-server returns it in-band:
# "failed to create issue: POST https://api.github.com/repos/o/r/issues: 410 Issues are
# disabled for this repo []" (method, URL, status, GitHub's message, the errors list).
_GO_GITHUB_ERROR = re.compile(
    r"\b(?:GET|POST|PATCH|PUT|DELETE)\s+https?://\S+:\s+(\d{3})\s+(.+?)(?:\s+\[.*\])?\s*$",
    re.DOTALL,
)
# 401 belongs to the auth rail and 404 to #1858's two-leg not-found; every other 4xx
# from GitHub is a refusal of this write.
_NOT_A_REJECTION = frozenset({401, 404})


def _github_rejection(text: Optional[str]) -> Optional[Tuple[int, str]]:
    """#2205: ``(status, message)`` when a write's response is GitHub REFUSING it — its
    JSON error body (``{"message": …, "status": "410"}``, no ``number``) or go-github's
    error text — with a 4xx status other than 401/404. None otherwise (an issue
    payload, unparseable text, a 5xx: the outcome stays unknown)."""
    if not text:
        return None
    status: Optional[int] = None
    message: Optional[str] = None
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        data = None
    if isinstance(data, dict):
        if "number" in data:
            return None
        raw_status, raw_message = data.get("status"), data.get("message")
        if isinstance(raw_message, str) and str(raw_status or "").isdigit():
            status, message = int(str(raw_status)), raw_message
    else:
        m = _GO_GITHUB_ERROR.search(text.strip())
        if m:
            status, message = int(m.group(1)), m.group(2)
    if status is None or not message or not message.strip():
        return None
    if not 400 <= status < 500 or status in _NOT_A_REJECTION:
        return None
    return status, message.strip()


def _github_404(text: Optional[str]) -> bool:
    """1959 (Lead review): positive evidence that GITHUB said the issue is missing — its
    404 shape carries BOTH the 404 status and "Not Found" ("failed to get issue: GET …:
    404 Not Found", or the JSON body {"message": "Not Found", "status": "404"}). An
    MCP-layer error that merely says "not found" ("Tool issue_read not found", a missing
    binding) must never read as "There's no issue #N"; it stays unknown."""
    if not text:
        return False
    low = text.lower()
    return "not found" in low and "404" in low


class GitHubMCPSpatialAdapter(BaseSpatialAdapter):
    """
    GitHub MCP spatial adapter implementation.

    Maps GitHub issue numbers to spatial positions using MCP protocol
    for external service integration.
    """

    def __init__(self):
        super().__init__("github_mcp")
        self._lock = asyncio.Lock()
        self._issue_to_position: Dict[str, int] = {}
        self._position_to_issue: Dict[int, str] = {}
        self._context_storage: Dict[str, Dict[str, Any]] = {}

        # GitHub API configuration
        self._github_token: Optional[str] = None
        self._github_api_base = "https://api.github.com"
        self._session: Optional[aiohttp.ClientSession] = None
        self._rest_headers: Optional[Dict[str, str]] = None  # #2102: per-call sessions

        # Token counting for MCP operations (Issue #369)
        self.token_counter = TokenCounter()

        logger.info("GitHubMCPSpatialAdapter initialized")

    # ── #1232 (RECONNECT WS-5) Connector-protocol conformance (ADR-070 D5) ──
    # #1317 port, increment 1 (2026-06-26): connect()/status() now read the per-user
    # ConnectorBinding store (#1229 / ADR-070 D3 — Piper stores bindings, never raw
    # tokens). The OAuth redirect-orchestrator + callback that CREATES the binding
    # (ADR-070 OQ-5: MCP server owns OAuth) is increment 2; resolve() via the MCP
    # client is increment 3. Honest-degrade throughout (never silently empty).
    IMPLEMENTS_CONNECTOR = (
        True  # #1232: AST-guard (test_connector_contract_1232) enforces the 4 methods
    )

    async def connect(self, user_id: str) -> ConnectResult:
        """Bound already → return the Binding; otherwise the must-be-handled ConnectRequired.

        (#1317 inc.2 adds the redirect-orchestrator + callback that creates the binding —
        until then an unbound user honestly gets "connect me", never a fake success.)
        """
        async with AsyncSessionFactory.session_scope() as session:
            binding = await ConnectorBindingRepository(session).get(user_id, _GITHUB)
        if binding is not None and binding.status == ConnectorStatusState.BOUND.value:
            return Binding(binding_id=str(binding.id))
        return ConnectRequired(degradation=await self.degrade(DegradationReason.CONNECT_REQUIRED))

    async def status(self, user_id: str) -> ConnectorStatus:
        """The user's GitHub binding health (ADR-070 D5) — read from the binding store, no
        resource fetch, no token (D3). No binding → UNBOUND (the user must connect)."""
        async with AsyncSessionFactory.session_scope() as session:
            binding = await ConnectorBindingRepository(session).get(user_id, _GITHUB)
        if binding is None:
            return ConnectorStatus(
                state=ConnectorStatusState.UNBOUND,
                detail="No GitHub binding — connect to continue.",
            )
        try:
            state = ConnectorStatusState(binding.status)
        except ValueError:
            state = ConnectorStatusState.UNBOUND  # unknown stored status → honest UNBOUND
        return ConnectorStatus(state=state, detail=f"GitHub binding status: {binding.status}")

    async def resolve(self, user_id: str, resource: ResourceQuery) -> ResolveResult:
        """Resolve a GitHub resource to a handle over the real MCP transport (#1220) —
        honest-degrade throughout (#1231 / ADR-070 D5: never silently empty).

        #2379 (Arch 2026-11-16 16:45): this call makes NO installed-set check, and has
        no caller in ``services/`` or ``web/`` today. Before it gains one, it needs
        ``_app_repository_degrade`` on the repository it resolves: on a GitHub App grant
        the token can read a public repository the person never gave the App.

        The binding-aware degrade rail (no binding / stale / unreachable / server-down →
        the matching ``ResolveMiss``) is server-agnostic and fully real. The concrete
        github-mcp-server resolution (#1230) rides the real ``MCPClient`` transport; its
        tool mapping + server provisioning are gated on the #1220 infra decision (see
        ``_resolve_via_mcp`` / ``_server_params_for``), so a BOUND-but-unprovisioned
        binding honestly degrades to UNREACHABLE rather than faking a result.
        """
        # ── honest-degrade rail (#1231), via the one credential resolver (#1965 b) ──
        binding = await self.resolve_credential(user_id)
        if isinstance(binding, DegradationResponse):
            return ResolveMiss(binding)

        # ── bound → resolve over the real MCP transport; any failure → honest UNREACHABLE ──
        try:
            async with self._mcp_client_ctx(binding) as client:
                handle = await self._resolve_via_mcp(client, resource)
        except Exception as exc:
            logger.warning(
                "GitHub MCP resolve failed (server unreachable/unprovisioned)", exc_info=True
            )
            return ResolveMiss(await self._degrade_for_exc(binding, exc))

        if not handle:
            return ResolveMiss(await self.degrade(DegradationReason.RESOURCE_NOT_FOUND))
        return ResourceHandle(handle=handle, kind=resource.kind)

    @staticmethod
    def _degrade_reason_for_exc(exc: BaseException) -> DegradationReason:
        """#1398/A4: a config-resolution failure degrades as MISCONFIGURED, everything
        else as UNREACHABLE. One place so the 6 MCP call-sites stay uniform — they all
        catch ``Exception`` and defer the reason to here rather than hard-coding it."""
        # The MCP session's task group wraps an exception raised inside ``_mcp_client_ctx``
        # in an ExceptionGroup, so classify the LEAVES (``_leaf_exceptions``), not the wrapper.
        from mcp.shared.exceptions import McpError

        from services.connectors.server_ref_resolver import ServerRefResolutionError

        for leaf in GitHubMCPSpatialAdapter._leaf_exceptions(exc):
            if isinstance(leaf, ServerRefResolutionError):
                return DegradationReason.MISCONFIGURED
            if isinstance(leaf, GitHubGrantMissing):
                return DegradationReason.STALE_TOKEN  # #2266: re-authorize, never an outage
            if isinstance(leaf, GitHubToolError):
                return leaf.reason  # #1965 OAuth leg: GitHub's 401 is STALE_TOKEN, not an outage
            if isinstance(leaf, McpError):
                # #2111 (PA's closing-run read, 2026-10-20): the live server answers a
                # missing issue with a JSON-RPC error whose text carries GitHub's status
                # ("failed to get issue: GET …/99999: 404 Not Found"). That is the
                # resource, not the server: read the text through the same mapper the
                # tool-error path uses (404 → RESOURCE_NOT_FOUND, 401 → STALE_TOKEN).
                return _reason_for_tool_error(str(leaf))
        return DegradationReason.UNREACHABLE

    async def _degrade_for_exc(self, credential, exc: BaseException) -> DegradationResponse:
        """A connector call's exception → the honest degrade, and (#2029) GitHub's 401 on the
        OAuth leg marks the binding STALE, so every status surface (Settings → GitHub's
        ``oauth-status``, the Integrations card, the resolver's next pick) agrees from one
        stored state instead of each re-deriving it."""
        reason = self._degrade_reason_for_exc(exc)
        if reason is DegradationReason.STALE_TOKEN:
            if await self._rejected_token_was_replaced(credential):
                # #2342 (Arch 2026-11-12 06:52, #2288's rule): a refresh landed while this
                # request held the old token. The connection is fine; never mark it
                # stale or tell the person to reconnect. They can simply ask again.
                return await self.degrade(DegradationReason.UNREACHABLE)
            await self._mark_oauth_binding_stale(credential)
        return await self.degrade(reason)

    async def _rejected_token_was_replaced(self, credential) -> bool:
        """#2342: after GitHub's 401 on the OAuth leg, re-read the store once. True only
        when the stored value is an App grant whose access token is no longer the one
        GitHub rejected. Any doubt (a classic grant, a PAT, an unreadable row) is False,
        so the existing stale rule applies."""
        if not isinstance(credential, GitHubCredential) or credential.leg != "oauth":
            return False
        if not credential.token:
            return False
        try:
            from .github_app_grant import classify

            # Not gated on App mode: a process without it (the MCP app) still serves App
            # grants. A classic stored value classifies as None, so this stays False.
            stored = classify(await self._oauth_grant(credential.owner_id))
        except Exception:
            return False
        return stored is not None and stored.access_token != credential.token

    @staticmethod
    async def _mark_oauth_binding_stale(credential, *, reason: Optional[str] = None) -> bool:
        """#2342: ``reason`` is the stored ``status_reason`` (``cutover`` or
        ``refresh_rejected``); None for GitHub's 401 and for an absent grant.

        #2029: write ``STALE`` to the user's GitHub binding after GitHub rejected the
        OAuth grant (401). Only the OAuth leg: a rejected personal token says nothing about
        the grant. Only over ``BOUND``: never resurrect an unbound (disconnected) row or
        overwrite another non-bound state. Best-effort: a failed write must never turn an
        honest degrade into an error. Returns True when the row was flipped."""
        if not isinstance(credential, GitHubCredential) or credential.leg != "oauth":
            return False
        try:
            async with AsyncSessionFactory.session_scope() as session:
                repo = ConnectorBindingRepository(session)
                row = await repo.get(credential.owner_id, _GITHUB)
                if row is None or row.status != ConnectorStatusState.BOUND.value:
                    return False
                await repo.set_status(
                    credential.owner_id, _GITHUB, ConnectorStatusState.STALE.value, reason=reason
                )
            _slog.info(
                "github_oauth_binding_marked_stale",
                owner_id=str(credential.owner_id),
                status_reason=reason,
            )
            return True
        except Exception:
            logger.warning("GitHub binding STALE write failed (best-effort)", exc_info=True)
            return False

    async def degrade(self, reason: DegradationReason) -> DegradationResponse:
        connect_offered = app_mode()  # issue 2261: no connect to send anyone to without it
        messages = {
            DegradationReason.CONNECT_REQUIRED: (
                "Connect GitHub to continue."
                if connect_offered
                else GITHUB_CONNECT_REQUIRED_NO_APP_LINE
            ),
            DegradationReason.RESOURCE_NOT_FOUND: "That GitHub resource wasn't found.",
            DegradationReason.UNREACHABLE: "GitHub's MCP server is unreachable right now.",
            # #1398/A4: generic-honest — the deployment is misconfigured, but we never
            # leak the missing env-var name to the user; the config detail lives in the
            # operator ERROR log (see _mcp_client_ctx). Distinct from UNREACHABLE so a
            # config problem never reads as a server outage (the 2026-07-12 Fly sting).
            DegradationReason.MISCONFIGURED: "GitHub isn't configured correctly on this deployment.",
            DegradationReason.STALE_TOKEN: stale_fact("GitHub"),
            DegradationReason.REPO_UNRESOLVED: (
                "Which repo? I couldn't tell which repository you mean — name one "
                "(e.g. `owner/name`), link a repo to your project, or set a default repo."
            ),
        }
        return DegradationResponse(
            reason=reason,
            user_message=messages.get(reason, "The GitHub connector is degraded."),
            action_hint=(
                (_CONNECT_URL if connect_offered else _GITHUB_SETTINGS_URL)
                if reason is DegradationReason.CONNECT_REQUIRED
                else None
            ),
        )

    # ── #1322 cutover: the user's open issues / PRs over the OAuth connector ──
    async def list_open_issues(
        self,
        user_id: str,
        *,
        limit: int = 50,
        repository: Optional[str] = None,
        milestone: Optional[str] = None,
        label: Optional[str] = None,
        state: Optional[str] = None,
    ) -> GitHubIssuesResult:
        """List open GitHub issues over the per-user OAuth connector (#1322).

        The RECONNECT chat-cutover read primitive — reads via the user's binding + grant
        (``search_issues``), NOT the native shared PAT. Default scope is user-wide
        ``assignee:@me`` across repos (no repo resolution, sidestepping the vestigial
        ``resolve_repo`` / #1230). #1388: an explicitly-named ``repository``
        ("owner/name") scopes the search to THAT repo's open issues instead —
        a named repo must always beat the default scope.

        #2186: ``milestone`` / ``label`` / ``state`` are the router's qualifiers,
        already checked by the handler. The search terms are built HERE, in code
        (ADR-080: the model never writes the query): ``state`` is honoured only as
        exactly ``closed`` (anything else reads open), and each value is
        double-quoted with any embedded double quote dropped.
        """
        query = f"repo:{repository} is:issue is:open" if repository else _MY_OPEN_ISSUES_QUERY
        query = _qualified_search_query(query, milestone=milestone, label=label, state=state)
        return await self._search_via_connector(
            user_id, tool=_ISSUES_TOOL, query=query, limit=limit, repository=repository
        )

    async def list_open_prs(self, user_id: str, *, limit: int = 50) -> GitHubIssuesResult:
        """List the user's open GitHub pull requests over the OAuth connector (#1322 P3).

        Same binding-aware rail as ``list_open_issues`` — ``search_pull_requests`` with the
        user-wide ``author:@me`` query (PRs you opened, across repos). The result's ``issues``
        field holds the PR item page (``GitHubIssuesResult`` serves both issue + PR searches —
        identical ``total_count`` + ``items`` payload shape, verified live).
        """
        return await self._search_via_connector(
            user_id, tool=_PRS_TOOL, query=_MY_OPEN_PRS_QUERY, limit=limit
        )

    # ── #1327 gap 3 cutover: the user's OWN repos over the OAuth connector (Settings dropdown) ──
    async def search_user_repositories(
        self, user_id: str, *, limit: int = 100
    ) -> GitHubReposResult:
        """List the user's own GitHub repos over the per-user OAuth connector (#1327 gap 3).

        The Settings repo-config dropdown read primitive — reads via the user's binding + grant
        (``search_repositories``, user-wide ``user:@me`` across the user's repos → no repo
        resolution, mirroring the #1322 ``list_open_issues`` rail), NOT the native shared PAT.
        Honest-degrade throughout (#1231, never a silent empty): no binding → CONNECT_REQUIRED
        (+ connect link); non-bound → its stored reason; bound-but-unreachable → UNREACHABLE.
        Each repo dict is normalized to the ``GitHubRepositoryInfo`` shape.
        """
        binding_or_degrade = await self._bound_binding_or_degrade(user_id)
        if isinstance(binding_or_degrade, DegradationResponse):
            return GitHubReposResult(degradation=binding_or_degrade)
        if binding_or_degrade.leg == "oauth" and binding_or_degrade.app_grant:
            # #2342 (Arch 2026-11-12 08:02): on a GitHub App grant this is the ONE source
            # for "the person's repositories" on every surface (Settings, the "my repos"
            # turn, the resolver, the "which repo?" choices): the repositories the App
            # is installed on. ``user:@me`` would also return public repositories the
            # App isn't installed on, splitting one fact across two sources.
            return await self._installed_repositories_result(binding_or_degrade)
        try:
            async with self._mcp_client_ctx(binding_or_degrade) as client:
                result = await client.call_tool(_REPOS_TOOL, {"query": _MY_REPOS_QUERY})
                repos = self._parse_repo_search(self._tool_text(result), limit=limit)
        except Exception as exc:
            logger.warning(
                "GitHub MCP search_repositories failed (server unreachable/unprovisioned)",
                exc_info=True,
            )
            return GitHubReposResult(
                degradation=await self._degrade_for_exc(binding_or_degrade, exc)
            )
        return GitHubReposResult(repositories=repos)

    async def _installed_repositories_result(self, credential) -> GitHubReposResult:
        """#2342 (Arch 08:02): the repository list for an App grant, from the
        installation read, paginated to the end (``limit`` is the search's cap and does
        not apply: never part of a list as if it were complete).

        Installed nowhere: the install-step degrade. A failed read: the honest failure
        (GitHub's 401 is the stale path, with the re-read rule; anything else is
        UNREACHABLE). Never an empty list, and never a fall-back to ``user:@me``."""
        installed = await self._installed_or_degrade(credential)
        if isinstance(installed, DegradationResponse):
            return GitHubReposResult(degradation=installed)
        return GitHubReposResult(repositories=installed.repositories, from_installation=True)

    async def _installed_or_degrade(self, credential):
        """The installation read for an App grant: the installed repositories (one or
        more), or the degrade a surface shows instead. Installed nowhere is the install
        step. A failed read is the honest failure: GitHub's 401 is the stale path, with
        the re-read rule; anything else is UNREACHABLE. One place, so the repository
        list (#2342) and the issue and pull-request searches (#2374) can't differ."""
        try:
            installed = await list_installed_repositories(credential.token)
        except InstallationReadFailed as exc:
            if exc.status == 401:
                if await self._rejected_token_was_replaced(credential):
                    return await self.degrade(DegradationReason.UNREACHABLE)
                await self._mark_oauth_binding_stale(credential)
                return await self.degrade(DegradationReason.STALE_TOKEN)
            return await self.degrade(DegradationReason.UNREACHABLE)
        if installed.installed_nowhere:
            return await self._install_step_response()
        return installed

    async def _installed_names_or_degrade(self, credential):
        """The ``owner/name`` of every repository the App is installed on, or the
        degrade to show instead. A name GitHub would not send fails the read: dropping
        the entry would undercount a search and wrongly refuse a repo-scoped read."""
        installed = await self._installed_or_degrade(credential)
        if isinstance(installed, DegradationResponse):
            return installed
        names = [str(r.get("full_name") or "") for r in installed.repositories]
        if not all(_is_repo_full_name(n) for n in names):
            logger.warning("GitHub installation listing held a malformed repository name")
            return await self.degrade(DegradationReason.UNREACHABLE)
        return names

    async def _app_repository_degrade(
        self, credential, full_name: str
    ) -> Optional[DegradationResponse]:
        """#2379 (Arch 2026-11-15 15:49): on a GitHub App grant, a read of one named
        repository goes ahead only when the App is installed on it. Returns None when
        it may, else the degrade to show: #2374's "not installed on that repository"
        answer, the install step when the App is installed nowhere, or the honest
        failure when the installation read didn't answer. Never the read itself: an App
        user token can read a public repository the person never gave the App.

        The personal-token leg and classic grants make no installation read."""
        if not (
            isinstance(credential, GitHubCredential)
            and credential.leg == "oauth"
            and credential.app_grant
        ):
            return None
        names = await self._installed_names_or_degrade(credential)
        if isinstance(names, DegradationResponse):
            return names
        if full_name.casefold() in {n.casefold() for n in names}:
            return None
        return await self._not_on_repository_response()

    async def app_write_refusal(self, user_id, full_name: str) -> Optional[DegradationResponse]:
        """#2379 (Arch 2026-11-15 15:49): on a GitHub App grant, why a write to
        ``full_name`` can't go ahead, or None when it can (or when this isn't an App
        grant: every other state has its own rail). Asked BEFORE a confirm is offered,
        so the person never confirms a write GitHub will refuse; ``_verified_write``
        asks again as the choke point. Read the line with ``github_write_refusal_reply``.

        A failed installation read is a refusal too (the honest failure): a write is
        never fired at a repository we couldn't check."""
        credential = await self.resolve_credential(user_id)
        if isinstance(credential, DegradationResponse):
            return None
        return await self._app_repository_degrade(credential, full_name)

    async def _installed_search_queries(self, credential, query: str, repository: Optional[str]):
        """#2374 (Arch 2026-11-15): on an App grant, the queries that cover ``query``
        over the installed repositories only, or the degrade to show instead. The
        installation read comes first, before any search.

        A named ``repository``: the query as it is when the App is installed on it, else
        the "not installed on that repository" answer (never a public read). Otherwise
        ``repo:`` qualifiers for every installed repository, split across as many
        queries as their length needs; the sets are disjoint, so the counts add up to
        GitHub's own. More queries than the bound is said plainly, never cut short."""
        names = await self._installed_names_or_degrade(credential)
        if isinstance(names, DegradationResponse):
            return names
        if repository:
            if repository.casefold() in {n.casefold() for n in names}:
                return [query]
            return await self._not_on_repository_response()
        chunks = _repo_qualifier_chunks(names)
        if len(chunks) > _INSTALLED_SEARCH_MAX_QUERIES:
            degraded = await self.degrade(DegradationReason.REPO_UNRESOLVED)
            return dataclasses.replace(
                degraded,
                user_message=GITHUB_APP_TOO_MANY_REPOSITORIES_REPLY,
                detail=DETAIL_APP_TOO_MANY_REPOSITORIES,
            )
        return [f"{query} {chunk}" for chunk in chunks]

    async def _not_on_repository_response(self) -> DegradationResponse:
        """#2374: the named repository is outside the installed set. With no install
        link to give, the existing "on our side" state (CXO 2026-11-12 07:30)."""
        degraded = await self.degrade(DegradationReason.REPO_UNRESOLVED)
        if app_install_url() is None:
            return dataclasses.replace(
                degraded,
                user_message=GITHUB_APP_INSTALL_LINK_MISSING_REPLY,
                detail=DETAIL_APP_INSTALL_LINK_MISSING,
            )
        return dataclasses.replace(
            degraded,
            user_message=GITHUB_APP_NOT_ON_REPOSITORY_REPLY,
            detail=DETAIL_APP_NOT_ON_REPOSITORY,
        )

    @staticmethod
    def _parse_repo_search(payload: Optional[str], *, limit: int) -> List[Dict[str, Any]]:
        """Parse a ``search_repositories`` JSON payload → normalized repo dicts (truncated to limit).

        github-mcp-server returns ``{total_count, incomplete_results, items[]}`` (verified live);
        tolerate a bare list too. Each item → ``{id, name, full_name, description, created_at,
        archived}`` (the ``GitHubRepositoryInfo`` shape + #1314's auto-default inputs), with a
        null/missing description normalized to ``""`` (mirroring the native dropdown).
        ``created_at``/``archived`` (standard GitHub repo fields) default to ``None``/``False``
        when absent so #1314's "first/oldest active" selection degrades to a stable, defined
        order rather than raising on an unexpected payload shape. Empty/unparseable payload →
        ``[]`` (the empty-list, not a degrade — the binding rail owns the honest-degrade
        decision)."""
        if not payload:
            return []
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return []
        if isinstance(data, dict):
            items = data.get("items")
            if items is None:
                items = data.get("repositories")
            items = items or []
        elif isinstance(data, list):
            items = data
        else:
            return []
        out = []
        for repo in items[:limit]:
            if not isinstance(repo, dict):
                continue
            out.append(
                {
                    "id": repo.get("id", 0),
                    "name": repo.get("name", ""),
                    "full_name": repo.get("full_name", ""),
                    "description": repo.get("description") or "",
                    "created_at": repo.get("created_at"),
                    "archived": bool(repo.get("archived", False)),
                }
            )
        return out

    # ── #1220 write-path cutover: writes over the per-user OAuth grant ──
    # Tool names are the github-mcp-server standard set; the PM-present first
    # REAL write (post-deploy, throwaway target) is the live validation of
    # these names — a wrong name degrades honestly to UNREACHABLE, never a
    # silent fake success (#1322 hard gate).
    # github-mcp-server v1.2.0 consolidated the issue write/read tools
    # (release notes: "Promote issue fields and deprecate legacy issue write
    # tool"): create_issue/update_issue -> issue_write + method, get_issue ->
    # issue_read + method. Found live 2026-07-09: the droplet's fresh `latest`
    # pull spoke the new dialect while this adapter spoke the deprecated one —
    # the PM-present first-real-write caught it exactly as intended. The
    # compose image is now PINNED (docker-compose.yml) so `latest` can't
    # silently shift this contract again; bump the pin + these constants +
    # the test fixture together, deliberately.
    _CREATE_ISSUE_TOOL = "issue_write"  # + {"method": "create"}
    _UPDATE_ISSUE_TOOL = "issue_write"  # + {"method": "update"}
    _ADD_COMMENT_TOOL = "add_issue_comment"  # unchanged by the consolidation
    _GET_ISSUE_TOOL = "issue_read"  # + {"method": "get"}

    @staticmethod
    def _is_not_found_text(payload: Optional[str]) -> bool:
        """#1858: positive not-found evidence in an in-band tool error payload.

        The GitHub MCP server surfaces API errors as content text, not
        exceptions, so a 404 reaches ``_parse_issue_payload`` as an
        unparseable string. Narrow on purpose: only the shapes GitHub's API
        actually emits for a missing artifact ("Not Found" message text or an
        explicit 404 status token) — any other error text stays
        honest-uncertain, never definitive.
        """
        if not payload:
            return False
        text = payload.lower()
        return "not found" in text or '"status": "404"' in text or "404" in text.split()

    @staticmethod
    def _is_unknown_tool_text(text: Optional[str]) -> bool:
        return "unknown tool" in (text or "").lower()

    @classmethod
    def _is_unknown_tool_exc(cls, exc: BaseException) -> bool:
        """#2106: the MCP server's 'unknown tool' refusal, at any depth of the task-group wrap."""
        return any(cls._is_unknown_tool_text(str(leaf)) for leaf in cls._leaf_exceptions(exc))

    @staticmethod
    def _unknown_tool_refusal(tool: str) -> "GitHubWriteResult":
        """#2106: refused=True lets the caller say nothing was created."""
        _slog.warning("github_write_tool_unknown", tool=tool)
        return GitHubWriteResult(
            verified=False,
            attempted=True,
            refused=True,
            degradation=DegradationResponse(
                reason=DegradationReason.MISCONFIGURED,
                user_message=(
                    "GitHub's server doesn't offer that write for this connection, "
                    "so nothing was created."
                ),
                action_hint=(
                    "Reconnect GitHub from Settings → Integrations (the GitHub sign-in "
                    "carries the write tools; a token may not)."
                ),
            ),
        )

    @classmethod
    def _leaf_exceptions(cls, exc: BaseException) -> List[BaseException]:
        """Flatten an ``ExceptionGroup`` to its leaves (recursively); a plain
        exception is its own single leaf. The MCP session runs under an anyio
        task group, so a tool-call ``McpError`` reaches callers wrapped —
        ``str(exc)`` is then "unhandled errors in a TaskGroup", and the 404
        text lives one level down (seen live, alpha v169, 2026-10-05)."""
        if isinstance(exc, BaseExceptionGroup):
            leaves: List[BaseException] = []
            for sub in exc.exceptions:
                leaves.extend(cls._leaf_exceptions(sub))
            return leaves
        return [exc]

    @staticmethod
    def _parse_issue_payload(payload: Optional[str]) -> Optional[Dict[str, Any]]:
        """A single issue JSON object (create/update/get responses); None if unparseable.

        #1386-B4' live find (2026-07-12): the sidecar HTML-entity-escapes text
        fields on reads (`Let's` → `Let&#39;s`). Unescape at THE parse boundary
        so every consumer — display, read-back verify, recall — sees clean
        text (the verify-side normalization stays as a harmless belt).
        """
        if not payload:
            return None
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return None
        if not isinstance(data, dict):
            return None
        # 2026-10-01 (PM's test card, Test 3): GitHub's API error body is VALID
        # JSON — {"message": "Not Found", "documentation_url": …, "status":
        # "404"} — so it parsed as an "issue" here, `written` came back
        # non-None, and the #1858 definitive-not-found branch (which requires
        # `written is None`) never fired: a close of #99999 fell through to
        # the "may or may not have landed" hedge. An issue payload has a
        # number; an error payload has a message/status and no number. Treat
        # the latter as unparseable so the not-found text check gets its turn.
        if "number" not in data and ("message" in data or "status" in data):
            return None
        import html as _html

        return {k: (_html.unescape(v) if isinstance(v, str) else v) for k, v in data.items()}

    # #2097: a create whose response or read-back cannot be tied to a number is
    # confirmed by the one read GitHub always answers — the repo's issues
    # searched by the exact title, newest first. The write landed on alpha
    # e801b1a309 (#10 then a duplicate #11) while the reply said "couldn't
    # verify"; the outcome was knowable.
    _CREATE_CONFIRM_WINDOW_SECONDS = 600
    # #2097 (Web's served rows on ef907b2cd7, 2026-10-20): GitHub's SEARCH index lags a fresh
    # create by seconds to a minute, so a search-based confirm missed a seconds-old issue and
    # later named a minute-old same-title issue for a newer one. The confirm now reads the
    # repo's issue LIST (a consistent REST read) and accepts only an exact-title match created
    # after the write started (minus a clock-skew allowance); search is the fallback when the
    # list tool is unavailable, filtered the same way.
    _LIST_ISSUES_TOOL = "list_issues"
    _CREATE_CONFIRM_SKEW_SECONDS = 5

    @staticmethod
    def _title_norm(value: Any) -> str:
        return " ".join(html.unescape(str(value or "")).split()).casefold()

    @staticmethod
    def _created_at(it: Dict[str, Any]) -> Optional["datetime"]:
        raw = it.get("created_at")
        if not isinstance(raw, str):
            return None
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None

    async def _list_recent_open_issues(
        self, client: Any, *, owner: str, repo: str, limit: int = 20
    ) -> Optional[List[Dict[str, Any]]]:
        """The repo's newest open issues through ``list_issues`` (consistent, unlike the
        search index). None when the tool is unavailable or the read fails."""
        try:
            result = await client.call_tool(
                self._LIST_ISSUES_TOOL,
                {
                    "owner": owner,
                    "repo": repo,
                    "state": "open",
                    "sort": "created",
                    "direction": "desc",
                    "perPage": limit,
                },
            )
            items, _total = self._parse_issue_search(self._tool_text(result), limit=limit)
            return [it for it in items if isinstance(it, dict)]
        except Exception as exc:  # silent-ok: #2097 — the list read is a belt; its failure falls back to the search read (logged), never a crash of the write turn
            _slog.warning(
                "github_list_issues_failed",
                error=utterance_preview(str(exc), 200),
                error_type=type(exc).__name__,
            )
            return None

    async def _search_issues_by_title(
        self, client: Any, *, owner: str, repo: str, title: str, open_only: bool
    ) -> List[Dict[str, Any]]:
        query = f'repo:{owner}/{repo} is:issue{" is:open" if open_only else ""} in:title "{title}"'
        try:
            result = await client.call_tool(
                _ISSUES_TOOL,
                {"query": query, "sort": "created", "order": "desc", "perPage": 10},
            )
            items, _total = self._parse_issue_search(self._tool_text(result), limit=10)
            return [it for it in items if isinstance(it, dict)]
        except Exception as exc:  # silent-ok: #2097 — the confirming read is a belt; its failure keeps the write unverified (logged), never a crash of the write turn
            _slog.warning(
                "github_create_confirm_search_failed",
                error=utterance_preview(str(exc), 200),
                error_type=type(exc).__name__,
            )
            return []

    async def _confirm_create_by_title(
        self,
        client: Any,
        *,
        owner: str,
        repo: str,
        title: str,
        started_at: Optional["datetime"] = None,
    ) -> Optional[Dict[str, Any]]:
        """The newest open issue in ``owner/repo`` whose title equals ``title``
        exactly (entity- and whitespace-normalized) and was created after
        ``started_at`` (the write's start; minus the skew allowance), else
        None. Without ``started_at`` the confirm window applies. A pre-existing
        same-title issue is therefore never taken for the new one. Never
        raises: a failed confirming read leaves the write honest-uncertain."""
        if not title:
            return None
        items = await self._list_recent_open_issues(client, owner=owner, repo=repo)
        source = "list"
        if items is None:
            items = await self._search_issues_by_title(
                client, owner=owner, repo=repo, title=title, open_only=False
            )
            source = "search"
        want = self._title_norm(title)
        matches = [
            it for it in items if it.get("number") and self._title_norm(it.get("title")) == want
        ]
        if not matches:
            return None
        now = datetime.now(timezone.utc)
        recent = []
        for it in matches:
            when = self._created_at(it)
            if started_at is not None:
                floor = started_at - timedelta(seconds=self._CREATE_CONFIRM_SKEW_SECONDS)
                if when is not None and when >= floor:
                    recent.append(it)
            elif (
                when is None or (now - when).total_seconds() <= self._CREATE_CONFIRM_WINDOW_SECONDS
            ):
                recent.append(it)
        if not recent:
            _slog.warning(
                "github_create_confirm_only_old_matches", count=len(matches), source=source
            )
            return None
        recent.sort(key=lambda it: int(it.get("number") or 0), reverse=True)
        _slog.info(
            "github_create_confirmed_by_title", number=recent[0].get("number"), source=source
        )
        return recent[0]

    async def _confirm_create_by_title_after(
        self,
        binding: Any,
        *,
        owner: str,
        repo: str,
        title: str,
        started_at: Optional["datetime"] = None,
    ) -> Optional[Dict[str, Any]]:
        """``_confirm_create_by_title`` on a fresh client (the write's client
        context is closed once the read-back leg returns)."""
        try:
            async with self._mcp_client_ctx(binding) as client:
                return await self._confirm_create_by_title(
                    client, owner=owner, repo=repo, title=title, started_at=started_at
                )
        except Exception as exc:  # silent-ok: #2097 — same belt as above; a failed confirming read leaves the write unverified, logged
            _slog.warning(
                "github_create_confirm_search_failed",
                error=utterance_preview(str(exc), 200),
                error_type=type(exc).__name__,
                leg="after",
            )
            return None

    async def find_open_issue_by_title_connector(
        self, user_id: str, *, owner: str, repo: str, title: str
    ) -> Optional[Dict[str, Any]]:
        """#2097: an OPEN issue in ``owner/repo`` titled exactly ``title`` (the
        duplicate check before a second create), else None. Reads the repo's
        issue list (consistent); search is the fallback. A degraded or failed
        read answers None: the check never blocks a create."""
        if not title:
            return None
        binding = await self.resolve_credential(user_id)  # #1965 (b): the one resolver
        if isinstance(binding, DegradationResponse):
            return None
        if await self._app_repository_degrade(binding, f"{owner}/{repo}") is not None:
            return None  # #2379: no read of a repository the App isn't on
        try:
            async with self._mcp_client_ctx(binding) as client:
                items = await self._list_recent_open_issues(
                    client, owner=owner, repo=repo, limit=50
                )
                if items is None:
                    items = await self._search_issues_by_title(
                        client, owner=owner, repo=repo, title=title, open_only=True
                    )
        except Exception as exc:  # silent-ok: #2097 — the duplicate check never blocks a create; a failed read answers None (logged)
            _slog.warning(
                "github_duplicate_title_check_failed",
                error=utterance_preview(str(exc), 200),
                error_type=type(exc).__name__,
            )
            return None
        want = self._title_norm(title)
        matches = [
            it for it in items if it.get("number") and self._title_norm(it.get("title")) == want
        ]
        if not matches:
            return None
        matches.sort(key=lambda it: int(it.get("number") or 0), reverse=True)
        return matches[0]

    async def _verified_write(
        self,
        user_id: str,
        *,
        tool: str,
        args: Dict[str, Any],
        expect: Dict[str, Any],
        require_written_id: bool = False,
    ) -> "GitHubWriteResult":
        """The #1322 deterministic action-success guard, applied to one write.

        Sequence: binding rail → write tool call → parse the artifact → READ
        BACK via get_issue in the SAME session → compare ``expect``ations.
        ``verified=True`` comes ONLY from the read-back matching — never from
        the write response alone. Any rail/tool failure → honest degrade;
        write-parsed-but-readback-failed → verified=False with raw preserved
        ("may have landed, unconfirmed" — the caller must not claim success).
        """
        binding_or_degrade = await self._bound_binding_or_degrade(user_id)
        if isinstance(binding_or_degrade, DegradationResponse):
            # Pre-call: the write was never fired — the ONLY safe-fallback state.
            return GitHubWriteResult(attempted=False, degradation=binding_or_degrade)
        outside = await self._app_repository_degrade(
            binding_or_degrade, f"{args.get('owner')}/{args.get('repo')}"
        )
        if outside is not None:
            # #2379: the choke point behind the handlers' own check. Nothing is fired.
            # ``refused`` with ``attempted`` left True, as #2106 does: "never fired"
            # would send the router to the native-token path with a different credential.
            _slog.warning("github_write_refused_app_not_on_repository", tool=tool)
            return GitHubWriteResult(
                verified=False,
                attempted=True,
                refused=True,
                degradation=dataclasses.replace(
                    outside, user_message=github_write_refusal_reply(outside), action_hint=None
                ),
            )
        raw_text: Optional[str] = None  # stays None if the WRITE call itself raises
        written: Optional[Dict[str, Any]] = None
        try:
            async with self._mcp_client_ctx(binding_or_degrade) as client:
                started_at = datetime.now(
                    timezone.utc
                )  # #2097: the confirm accepts only issues created after this
                result = await client.call_tool(tool, args)
                raw_text = self._first_text(result.content)
                written = self._parse_issue_payload(raw_text)
                if written is None and self._is_unknown_tool_text(raw_text):
                    # #2106: the server refused the tool BY NAME in-band (some servers
                    # answer "Unknown tool: …" as content, the live one raises; both
                    # mean the write never fired). Definite, never "may or may not".
                    return self._unknown_tool_refusal(tool)
                rejection = _github_rejection(raw_text) if written is None else None
                if rejection is not None:
                    # #2205 (A3 on alpha b9a8a43600): GitHub answered 410 "Issues are
                    # disabled for this repo"; the write fell to the title confirm and
                    # the hedge. A refusal body is GitHub's answer: nothing landed, and
                    # there is nothing to confirm or read back.
                    _slog.warning("github_write_rejected", tool=tool, status=rejection[0])
                    return GitHubWriteResult(
                        verified=False,
                        attempted=True,
                        rejected=True,
                        github_status=rejection[0],
                        github_message=rejection[1],
                    )
                if written is None:
                    # The response wasn't a parseable artifact — often an in-band
                    # tool ERROR (e.g. "unknown tool") that call_tool surfaces as
                    # content rather than an exception. Log the evidence: the
                    # 2026-07-09 live failure was invisible precisely because
                    # this text was never recorded anywhere.
                    _slog.warning(
                        "github_write_unparseable_response",
                        tool=tool,
                        response_head=utterance_preview(raw_text or "", 300),
                    )
                if (
                    written is None
                    and args.get("issue_number")
                    and args.get("method") != "create"
                    and self._is_not_found_text(raw_text)
                ):
                    # #1858's two-leg check for a TARGET-ADDRESSED write whose write
                    # leg answered 404 IN-BAND: the live server's shape for a comment
                    # on a missing issue (PA's F1 on alpha 3f7994e873, 2026-11-04 08:32,
                    # after the write-error branch below covered only the raising
                    # shape, and the comment path returned "no artifact id" before any
                    # not-found check could run). Same evidence as the update-only
                    # check further down: the write text says 404 and a read-back of
                    # the target on the same binding says 404. Arch's conditions
                    # (2026-11-03 18:53): (a) target-addressed, (b) GitHub's not-found,
                    # (c) a positive read-back, (d) nothing parsed.
                    state = await self._readback_tristate(
                        binding_or_degrade,
                        owner=args["owner"],
                        repo=args["repo"],
                        issue_number=int(args["issue_number"]),
                    )
                    if state == "not_found":
                        _slog.warning(
                            "github_write_target_not_found",
                            tool=tool,
                            number=args["issue_number"],
                            leg="write_content",
                        )
                        return GitHubWriteResult(
                            verified=False,
                            attempted=True,
                            not_found=True,
                            issue_number=int(args["issue_number"]),
                        )
                if require_written_id and not (written or {}).get("id"):
                    # For comment-writes the created artifact is the COMMENT —
                    # a GitHub-minted id in the creation response is the
                    # deterministic evidence (issue-existence alone would
                    # overclaim). Absent id → honest-uncertain, never a ✓.
                    logger.warning("github_write_unverifiable_no_artifact_id tool=%s", tool)
                    return GitHubWriteResult(verified=False, raw=written)
                number = (written or {}).get("number") or args.get("issue_number")
                if not number and args.get("method") == "create":
                    # #2097: the create's response carried no number — ask the
                    # repo for the newest issue with this exact title.
                    confirmed = await self._confirm_create_by_title(
                        client,
                        owner=args["owner"],
                        repo=args["repo"],
                        title=args.get("title") or "",
                        started_at=started_at,
                    )
                    if confirmed is not None:
                        number = confirmed.get("number")
                        written = confirmed
                if not number:
                    # Write response didn't yield an artifact to verify — honest-uncertain.
                    logger.warning("github_write_unverifiable_no_artifact tool=%s", tool)
                    return GitHubWriteResult(verified=False, raw=written)
                readback_result = await client.call_tool(
                    self._GET_ISSUE_TOOL,
                    {
                        "method": "get",
                        "owner": args["owner"],
                        "repo": args["repo"],
                        "issue_number": int(number),
                    },
                )
                readback_text = self._first_text(readback_result.content)
                readback = self._parse_issue_payload(readback_text)
                if (
                    args.get("method") == "update"
                    and written is None
                    and readback is None
                    and self._is_not_found_text(raw_text)
                    and self._is_not_found_text(readback_text)
                ):
                    # #1858: an UPDATE of an artifact that both legs say does
                    # not exist — the write provably never landed. Definitive.
                    _slog.warning("github_write_target_not_found", tool=tool, number=number)
                    return GitHubWriteResult(
                        verified=False,
                        attempted=True,
                        not_found=True,
                        issue_number=int(number),
                    )
        except Exception as exc:
            if (
                args.get("method") == "update"
                and written is None
                and args.get("issue_number")
                and self._is_not_found_text(raw_text)
                and any(self._is_not_found_text(str(leaf)) for leaf in self._leaf_exceptions(exc))
            ):
                # #1858, PM's Test A on alpha v169 (2026-10-05): the live
                # github-mcp-server answers the READ-BACK of a missing issue
                # with a JSON-RPC error ("McpError: failed to get issue: GET
                # …/99999: 404 Not Found"), not content text — so that leg
                # arrives here, never at the two-leg check above, and the
                # close fell to the "may or may not have landed" hedge. Same
                # evidence (write text says 404, read-back says 404), same
                # definitive answer. A WRITE-leg exception never takes this
                # branch (raw_text is still None); since 2026-11-03 it takes the
                # write_error branch below when the target was addressed and a
                # fresh read-back agrees (Arch's #1858 amendment, #2258 F1).
                _slog.warning(
                    "github_write_target_not_found",
                    tool=tool,
                    number=args["issue_number"],
                    leg="readback_error",
                )
                return GitHubWriteResult(
                    verified=False,
                    attempted=True,
                    not_found=True,
                    issue_number=int(args["issue_number"]),
                )
            if raw_text is None and self._is_unknown_tool_exc(exc):
                # #2106 (PA's PAT-leg read, 2026-10-20): the server refused the
                # tool by name ("unknown tool"), so the write provably never
                # fired. Definite, not "may or may not" (#1858's family).
                return self._unknown_tool_refusal(tool)
            if (
                raw_text is None
                and written is None
                and args.get("issue_number")
                and args.get("method") != "create"
                and any(self._is_not_found_text(str(leaf)) for leaf in self._leaf_exceptions(exc))
            ):
                # Arch 2026-11-03 18:53 (#1858 amended; #2258 F1, PA's comment on a
                # missing issue read "couldn't confirm"): a TARGET-ADDRESSED write (a
                # comment or an update carrying an issue_number, never a create)
                # whose write leg raised with a not-found leaf, confirmed by a
                # positive read-back of that issue on the SAME binding through a new
                # client (the failed call may have torn the context down; the
                # credential's view is what matters). A 404 is GitHub's answer to the
                # request itself: a comment on an issue the credential cannot see
                # cannot have landed, so the #1220 double-write caution does not
                # apply. The four conditions: (a) target-addressed, (b) a not-found
                # leaf, (c) the positive read-back below, (d) nothing parsed. A
                # read-back that finds the issue, or that is unknown, stays
                # honest-uncertain. Known edge, accepted as #1858 accepted it: a
                # repo the credential cannot see answers 404 on both legs.
                state = await self._readback_tristate(
                    binding_or_degrade,
                    owner=args["owner"],
                    repo=args["repo"],
                    issue_number=int(args["issue_number"]),
                )
                if state == "not_found":
                    _slog.warning(
                        "github_write_target_not_found",
                        tool=tool,
                        number=args["issue_number"],
                        leg="write_error",
                    )
                    return GitHubWriteResult(
                        verified=False,
                        attempted=True,
                        not_found=True,
                        issue_number=int(args["issue_number"]),
                    )
            # Mid-flight failure: the write MAY have landed before the error —
            # attempted=True forbids a native retry (double-write hazard).
            logger.warning("github_write_failed_unreachable tool=%s", tool, exc_info=True)
            _slog.warning("github_write_failed_unreachable", tool=tool)
            return GitHubWriteResult(
                attempted=True,
                degradation=await self._degrade_for_exc(binding_or_degrade, exc),
            )
        if not readback or readback.get("number") != int(number):
            if args.get("method") == "create":
                # #2097: the read-back could not find the number the write
                # returned — the exact-title search is the second read.
                confirmed = await self._confirm_create_by_title_after(
                    binding_or_degrade,
                    owner=args["owner"],
                    repo=args["repo"],
                    title=args.get("title") or "",
                    started_at=started_at,
                )
                if confirmed is not None and confirmed.get("number") == int(number):
                    return GitHubWriteResult(
                        verified=True,
                        issue_number=int(number),
                        url=confirmed.get("html_url"),
                        raw=confirmed,
                    )
            return GitHubWriteResult(verified=False, issue_number=int(number), raw=written)

        def _norm(v):
            # #1386-B2 live find (2026-07-12): the sidecar's read path
            # HTML-entity-escapes text fields (`Let's` reads back as
            # `Let&#39;s`) while the write stores raw — so any title with an
            # apostrophe/&/</> failed verification on a fully-successful
            # write. Compare entity-normalized on BOTH sides (a user's literal
            # entity normalizes identically in expect and readback, so the
            # comparison stays consistent).
            if isinstance(v, str):
                import html

                return html.unescape(v)
            return v

        for key, expected in expect.items():
            if _norm(readback.get(key)) != _norm(expected):
                logger.warning("github_write_readback_mismatch tool=%s field=%s", tool, key)
                return GitHubWriteResult(
                    verified=False,
                    issue_number=int(number),
                    url=readback.get("html_url"),
                    raw=readback,
                )
        return GitHubWriteResult(
            verified=True,
            issue_number=int(number),
            url=readback.get("html_url"),
            raw=readback,
        )

    async def create_issue_connector(
        self,
        user_id: str,
        *,
        owner: str,
        repo: str,
        title: str,
        body: str,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
    ) -> "GitHubWriteResult":
        """Create an issue over the user's OAuth grant, read-back verified (#1220)."""
        args: Dict[str, Any] = {
            "method": "create",
            "owner": owner,
            "repo": repo,
            "title": title,
            "body": body,
        }
        if labels:
            args["labels"] = labels
        if assignees:
            args["assignees"] = assignees
        return await self._verified_write(
            user_id, tool=self._CREATE_ISSUE_TOOL, args=args, expect={"title": title}
        )

    async def update_issue_connector(
        self,
        user_id: str,
        *,
        owner: str,
        repo: str,
        issue_number: int,
        title: Optional[str] = None,
        body: Optional[str] = None,
        state: Optional[str] = None,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
    ) -> "GitHubWriteResult":
        """Update an issue over the user's OAuth grant, read-back verified (#1220)."""
        args: Dict[str, Any] = {
            "method": "update",
            "owner": owner,
            "repo": repo,
            "issue_number": issue_number,
        }
        expect: Dict[str, Any] = {}
        if title is not None:
            args["title"] = title
            expect["title"] = title
        if body is not None:
            args["body"] = body
        if state is not None:
            args["state"] = state
            expect["state"] = state
        if labels is not None:
            args["labels"] = labels
        if assignees is not None:
            args["assignees"] = assignees
        return await self._verified_write(
            user_id, tool=self._UPDATE_ISSUE_TOOL, args=args, expect=expect
        )

    async def _readback_tristate(
        self, binding, *, owner: str, repo: str, issue_number: int
    ) -> Literal["found", "not_found", "unknown"]:
        """#1858 amended (Arch 2026-11-03 18:53, condition c): a positive read of a
        write's target after the WRITE leg raised, on a NEW client over the same
        binding, classified as ``probe_issue_connector`` classifies: a parsed issue
        carrying its number is ``found``; GitHub's own 404 shape (``_github_404``),
        in content text or in an exception leaf, is ``not_found``; anything else is
        ``unknown`` and the caller stays honest-uncertain."""
        try:
            async with self._mcp_client_ctx(binding) as client:
                result = await client.call_tool(
                    self._GET_ISSUE_TOOL,
                    {
                        "method": "get",
                        "owner": owner,
                        "repo": repo,
                        "issue_number": int(issue_number),
                    },
                )
                text = self._first_text(result.content)
        except Exception as exc:
            if _github_404(str(exc)) or any(
                _github_404(str(leaf)) for leaf in self._leaf_exceptions(exc)
            ):
                return "not_found"
            return "unknown"
        item = self._parse_issue_payload(text)
        if item is not None and item.get("number") is not None:
            return "found"
        if _github_404(text):
            return "not_found"
        return "unknown"

    async def add_comment_connector(
        self, user_id: str, *, owner: str, repo: str, issue_number: int, comment: str
    ) -> "GitHubWriteResult":
        """Comment on an issue over the user's OAuth grant (#1220).

        Guard: the creation response must carry a GitHub-minted comment ``id``
        (deterministic evidence the comment exists — ids only come from
        successful creation) AND the target issue must read back — issue
        existence alone would overclaim, a response-id alone wouldn't catch a
        wrong-session/echo pathology. Both, or honest-uncertain."""
        args = {"owner": owner, "repo": repo, "issue_number": issue_number, "body": comment}
        return await self._verified_write(
            user_id,
            tool=self._ADD_COMMENT_TOOL,
            args=args,
            expect={},
            require_written_id=True,
        )

    async def _search_via_connector(
        self,
        user_id: str,
        *,
        tool: str,
        query: str,
        limit: int,
        repository: Optional[str] = None,
    ) -> GitHubIssuesResult:
        """Binding-aware GitHub search over the OAuth connector → (item page + true total), or
        an honest degrade — the shared rail behind ``list_open_issues`` / ``list_open_prs``.

        Honest-degrade throughout (#1231, never a silent empty): no binding → CONNECT_REQUIRED
        (+ connect link); non-bound → its stored reason; bound-but-server-unreachable →
        UNREACHABLE. Mirrors ``resolve()``'s rail. (Rule-of-three dedup of the per-connector
        rail into a shared mixin is tracked as #1323.)

        #2374: on a GitHub App grant the search covers the installed repositories only,
        the same source as the repository list (Arch 2026-11-12 08:02). A user-wide
        search would also return public repositories the person never gave the App.
        ``repository`` is the one the caller named, if any. The personal-token leg and
        classic grants search as before.
        """
        binding = await self.resolve_credential(user_id)  # #1965 (b): the one resolver
        if isinstance(binding, DegradationResponse):
            return GitHubIssuesResult(degradation=binding)
        queries = [query]
        if isinstance(binding, GitHubCredential) and binding.leg == "oauth" and binding.app_grant:
            scoped = await self._installed_search_queries(binding, query, repository)
            if isinstance(scoped, DegradationResponse):
                return GitHubIssuesResult(degradation=scoped)
            queries = scoped
        items: List[Dict[str, Any]] = []
        total: Optional[int] = 0
        try:
            async with self._mcp_client_ctx(binding) as client:
                # #2005: github-mcp-server's search tools page at 30 by default; ask for the
                # page we will show (perPage, its pagination arg, max 100) so a 50-cap read
                # returns 50, not 30. total_count stays the authoritative count either way.
                # #2186: newest first, the form the module's two other search calls
                # use, so a page (and a count slice of it) is the most recent items.
                for one in queries:
                    result = await client.call_tool(
                        tool,
                        {
                            "query": one,
                            "perPage": max(1, min(limit, 100)),
                            "sort": _SEARCH_SORT,
                            "order": _SEARCH_ORDER,
                        },
                    )
                    page, count = self._parse_issue_search(self._tool_text(result), limit=limit)
                    items.extend(page)
                    total = None if total is None or count is None else total + count
        except Exception as exc:
            logger.warning(
                "GitHub MCP search failed (server unreachable/unprovisioned)", exc_info=True
            )
            return GitHubIssuesResult(degradation=await self._degrade_for_exc(binding, exc))
        if len(queries) > 1:
            # Each page is newest first; so is the merged page, cut to the same limit.
            items = _newest_first(items)[:limit]
        # #2374: an empty result here is true. On an App grant the installation read
        # already answered (installed nowhere never reaches a search); on the other legs
        # there is no install step.
        return GitHubIssuesResult(issues=items, total=total)

    @staticmethod
    def _parse_issue_search(
        payload: Optional[str], *, limit: int
    ) -> "tuple[List[Dict[str, Any]], Optional[int]]":
        """Parse a ``search_issues`` JSON payload → ``(issue dicts truncated, total match count)``.

        ``total_count`` is authoritative (the full match count); for a ``list_issues`` payload
        shape (no total_count) the count falls back to the number of items returned.
        """
        if not payload:
            return [], 0
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return [], None
        if isinstance(data, list):
            data = {"issues": data}  # list_issues answers a bare array on some server versions
        if not isinstance(data, dict):
            return [], None
        items = data.get("items")
        if items is None:
            items = data.get("issues")  # tolerate the list_issues payload shape too
        items = items or []
        total = data.get("total_count")
        if total is None:
            total = len(items)  # list_issues shape: count is what we got
        return items[:limit], total

    # ── #1327 gap 2: repo-scoped reads over the OAuth connector (branches/releases/issue) ──
    # Mirror the #1322 user-wide rail, but repo-scoped: resolve_repo() FIRST (a target repo is
    # REQUIRED), then call the github-mcp-server repo-scoped tool with {owner, repo, ...}. On
    # UnresolvedRepoError → honest REPO_UNRESOLVED ("which repo?"), never silent-empty / get-all.

    async def list_branches_connector(
        self, user_id: str, *, explicit_repo: Optional[str] = None, project_id=None
    ) -> GitHubRepoScopedResult:
        """List a repo's branches over the OAuth connector (#1327). Tool: ``list_branches``.

        The pattern-establishing repo-scoped read. Resolves the target repo via
        ``resolve_repo`` then reads via the user's binding + grant — NOT the native shared PAT.
        Branch dicts are normalized to ``{name, protected, commit_sha}`` (the shape the handler
        + the native ``list_branches`` already use).
        """
        return await self._repo_scoped_list_via_connector(
            user_id,
            tool=_BRANCHES_TOOL,
            parse=self._parse_branches,
            explicit_repo=explicit_repo,
            project_id=project_id,
        )

    # NOTE: there is intentionally NO list_labels_connector. github-mcp-server has no list-labels
    # tool (only get_label for ONE label by name), so labels stays native (#1040) — mirror
    # milestones. The gap-2 `list_label` connector cutover was reverted (live: `unknown tool`).

    async def list_releases_connector(
        self, user_id: str, *, explicit_repo: Optional[str] = None, project_id=None
    ) -> GitHubRepoScopedResult:
        """List a repo's releases over the OAuth connector (#1327). Tool: ``list_releases``.

        Release dicts normalized to ``{tag_name, name, published_at, prerelease, draft,
        html_url, body}`` (the native shape; body truncated to keep memory bounded).
        """
        return await self._repo_scoped_list_via_connector(
            user_id,
            tool=_RELEASES_TOOL,
            parse=self._parse_releases,
            explicit_repo=explicit_repo,
            project_id=project_id,
        )

    async def get_issue_connector(
        self,
        user_id: str,
        *,
        issue_number: int,
        explicit_repo: Optional[str] = None,
        project_id=None,
    ) -> GitHubIssueResult:
        """Read a single repo issue over the OAuth connector (#1327, "review issue #N").

        Tool: the consolidated ``issue_read`` with ``method="get"`` (github-mcp-server has no
        standalone ``get_issue``). Resolves the repo via ``resolve_repo`` (honoring an explicit
        ``owner/name`` from "issue #N in owner/name"). Issue dict normalized to the native
        ``get_github_issue_direct`` shape so the handler renders identically.
        """
        resolved = await self._resolve_or_degrade(
            user_id, explicit_repo=explicit_repo, project_id=project_id
        )
        if isinstance(resolved, DegradationResponse):
            return GitHubIssueResult(degradation=resolved)

        binding_or_degrade = await self._bound_binding_or_degrade(user_id)
        if isinstance(binding_or_degrade, DegradationResponse):
            return GitHubIssueResult(degradation=binding_or_degrade)
        outside = await self._app_repository_degrade(binding_or_degrade, resolved.full_name)
        if outside is not None:  # #2379: no read of a repository the App isn't on
            return GitHubIssueResult(degradation=outside, resolved_repo=resolved.full_name)

        try:
            async with self._mcp_client_ctx(binding_or_degrade) as client:
                result = await client.call_tool(
                    _ISSUE_READ_TOOL,
                    {
                        "owner": resolved.owner,
                        "repo": resolved.name,
                        "issue_number": issue_number,
                        "method": _ISSUE_READ_GET,
                    },
                )
                item = self._parse_issue_detail(self._tool_text(result))
        except Exception as exc:
            logger.warning(
                "GitHub MCP issue_read failed (server unreachable/unprovisioned)", exc_info=True
            )
            return GitHubIssueResult(
                degradation=await self._degrade_for_exc(binding_or_degrade, exc),
                resolved_repo=resolved.full_name,  # #2111: the repo the read looked in
            )
        return GitHubIssueResult(item=item, resolved_repo=resolved.full_name)

    async def probe_issue_connector(
        self,
        user_id: str,
        *,
        issue_number: int,
        explicit_repo: Optional[str] = None,
        project_id=None,
    ) -> Tuple[
        Literal["found", "not_found", "unknown", "degraded"],
        Optional[Dict[str, Any]],
        Union[str, DegradationResponse, None],
    ]:
        """#1959: a tri-state existence probe for the close/reopen resolve-first
        confirm gate — NEVER infers not-found from absence.

        ``get_issue_connector`` collapses every failure (repo unresolved, not
        bound, stale token, unreachable, an in-band tool error, an exception)
        to the SAME ``item=None`` — exactly the shape that let an unrelated
        read failure render as a confident "no such issue" (the #1858/#1941
        honesty class). This probe mirrors ``get_issue_connector``'s resolve
        → binding → ``issue_read`` (method=get) call shape, but classifies
        the outcome into three states instead of collapsing two of them:

        - ``("found", item, resolved_repo)``: the call returned a parseable
          issue payload.
        - ``("not_found", None, resolved_repo)``: POSITIVE not-found
          evidence — either the in-band content text or an exception's leaf
          text matches ``_is_not_found_text`` (the SAME check #1858's
          write-verification readback leg already uses, applied here to a
          plain read instead of a write's readback).
        - ``("degraded", None, degradation)``: issue 2437 (Arch, decisions.log
          2026-11-25 08:54 and 09:04). The connector could not serve: the resolver's
          or the binding's degrade, the App check's (2379), or ``_degrade_for_exc``'s
          for a non-404 exception (which keeps the 2029 stale mark and 2342's
          replaced-token check). The third element is that ``DegradationResponse``;
          the caller picks its line from it and never re-derives a reason.
        - ``("unknown", None, None)``: the connector served but gave no evidence
          either way (a degenerate or unparseable body). The caller must treat this
          as "could not confirm either way", never as not-found.
        """
        resolved = await self._resolve_or_degrade(
            user_id, explicit_repo=explicit_repo, project_id=project_id
        )
        if isinstance(resolved, DegradationResponse):
            return "degraded", None, resolved

        binding_or_degrade = await self._bound_binding_or_degrade(user_id)
        if isinstance(binding_or_degrade, DegradationResponse):
            return "degraded", None, binding_or_degrade
        app_degrade = await self._app_repository_degrade(binding_or_degrade, resolved.full_name)
        if app_degrade is not None:
            # #2379: the App isn't on that repository (or that couldn't be read). No
            # read; issue 2437: the degrade goes to the caller.
            return "degraded", None, app_degrade

        try:
            async with self._mcp_client_ctx(binding_or_degrade) as client:
                result = await client.call_tool(
                    _ISSUE_READ_TOOL,
                    {
                        "owner": resolved.owner,
                        "repo": resolved.name,
                        "issue_number": issue_number,
                        "method": _ISSUE_READ_GET,
                    },
                )
                text = self._tool_text(result)
                item = self._parse_issue_detail(text)
        except Exception as exc:
            # Lead review (1959): see _github_404 — GitHub's 404 shape, not any "not found".
            if _github_404(str(exc)) or any(
                _github_404(str(leaf)) for leaf in self._leaf_exceptions(exc)
            ):
                _slog.warning(
                    "github_read_target_not_found",
                    tool=_ISSUE_READ_TOOL,
                    number=issue_number,
                    leg="exception",
                )
                return "not_found", None, resolved.full_name
            logger.warning(
                "GitHub MCP issue_read probe failed (server unreachable/unprovisioned)",
                exc_info=True,
            )
            # Issue 2437 (Arch 09:04): the one place that decides, with 2029's stale mark
            # and 2342's replaced-token check. A RESOURCE_NOT_FOUND from here (the 404
            # check above did not match) is never a not-found claim; the caller's line
            # for it is the couldn't-check one.
            return "degraded", None, await self._degrade_for_exc(binding_or_degrade, exc)

        if item is not None and item.get("number") is not None:
            # A real parsed issue carries its own number — trust it
            # immediately, before any text-sniffing, so a genuine issue
            # whose title/body happens to mention "404" (e.g. "Fix 404
            # error page") is never misclassified by _is_not_found_text's
            # loose substring/token match below.
            return "found", item, resolved.full_name
        if _github_404(text):
            # Covers both the empty/unparseable 404 body AND the #1858-class
            # in-band error shape (a VALID JSON object with "message"/
            # "status" but no "number" — _parse_issue_detail has no guard
            # against parsing that as a degenerate "issue", unlike
            # _parse_issue_payload's write-side fix; checking the number
            # above before trusting item is this probe's equivalent guard).
            _slog.warning(
                "github_read_target_not_found",
                tool=_ISSUE_READ_TOOL,
                number=issue_number,
                leg="content",
            )
            return "not_found", None, resolved.full_name
        return "unknown", None, None

    async def _repo_scoped_list_via_connector(
        self, user_id: str, *, tool: str, parse, explicit_repo=None, project_id=None
    ) -> GitHubRepoScopedResult:
        """Shared repo-scoped LIST rail: resolve_repo → bound binding → call tool → parse, or
        an honest degrade — the rail behind ``list_branches/releases_connector``.

        Order mirrors the #1322 ``_search_via_connector`` rail with repo resolution prepended:
        UnresolvedRepoError → REPO_UNRESOLVED ("which repo?"); no binding → CONNECT_REQUIRED
        (+ link); non-bound → stored reason; bound-but-unreachable → UNREACHABLE. Never a silent
        empty (#1231). ``parse`` maps the tool's JSON payload → normalized item dicts.
        """
        resolved = await self._resolve_or_degrade(
            user_id, explicit_repo=explicit_repo, project_id=project_id
        )
        if isinstance(resolved, DegradationResponse):
            return GitHubRepoScopedResult(degradation=resolved)

        binding_or_degrade = await self._bound_binding_or_degrade(user_id)
        if isinstance(binding_or_degrade, DegradationResponse):
            return GitHubRepoScopedResult(degradation=binding_or_degrade)
        outside = await self._app_repository_degrade(binding_or_degrade, resolved.full_name)
        if outside is not None:  # #2379: no read of a repository the App isn't on
            return GitHubRepoScopedResult(degradation=outside)

        try:
            async with self._mcp_client_ctx(binding_or_degrade) as client:
                result = await client.call_tool(
                    tool, {"owner": resolved.owner, "repo": resolved.name}
                )
                items = parse(self._tool_text(result))
        except Exception as exc:
            logger.warning(
                "GitHub MCP repo-scoped read failed (server unreachable/unprovisioned)",
                exc_info=True,
            )
            return GitHubRepoScopedResult(
                degradation=await self._degrade_for_exc(binding_or_degrade, exc)
            )
        return GitHubRepoScopedResult(items=items, resolved_repo=resolved.full_name)

    async def _resolve_or_degrade(self, user_id, *, explicit_repo=None, project_id=None):
        """Resolve the target repo, or return a REPO_UNRESOLVED degrade ("which repo?").

        Repo-scoped reads REQUIRE a repo (#1327 doc-of-record): an ``UnresolvedRepoError`` must
        become an honest "which repo?" — NEVER a get-all or a silent empty (#1231). Returns a
        ``ResolvedRepo`` on success or a ``DegradationResponse`` the caller wraps in its result.
        """
        user_uuid = self._coerce_user_uuid(user_id)
        try:
            return await resolve_repo(
                user_id=user_uuid, project_id=project_id, explicit=explicit_repo
            )
        except UnresolvedRepoError:
            # #2342 (CXO): "Which repo?" is the wrong question for a person who has
            # authorized but installed the App on nothing. Say that instead.
            install_step = await self._install_step_degrade(user_id)
            if install_step is not None:
                return install_step
            return await self.degrade(DegradationReason.REPO_UNRESOLVED)

    async def _install_step_degrade(
        self, user_id, *, credential=None
    ) -> Optional[DegradationResponse]:
        """#2342 requirement 2: the named state for "authorized, App installed on no
        repository", or None when that isn't the case or can't be told. Rides
        REPO_UNRESOLVED with a ``detail`` (no new degradation reason). With no install
        link to give, the detail and words say the problem is on our side (CXO 07:30)."""
        if not await self._app_installed_nowhere(user_id, credential=credential):
            return None
        return await self._install_step_response()

    async def _install_step_response(self) -> DegradationResponse:
        """The install step's degrade itself, once the installation read has ANSWERED
        that the App is installed on no repository."""
        degraded = await self.degrade(DegradationReason.REPO_UNRESOLVED)
        if app_install_url() is None:
            return dataclasses.replace(
                degraded,
                user_message=GITHUB_APP_INSTALL_LINK_MISSING_REPLY,
                detail=DETAIL_APP_INSTALL_LINK_MISSING,
            )
        return dataclasses.replace(
            degraded,
            user_message=GITHUB_APP_NOT_INSTALLED_REPLY,
            detail=DETAIL_APP_NOT_INSTALLED,
        )

    async def app_install_state(self, user_id) -> str:
        """#2375 (Arch 2026-11-15): the one word the Integrations card needs to label
        its way to the repository page. ``none``: an App grant, installed on no
        repository. ``some``: installed on one or more. ``not_app``: the account isn't
        served by an App grant. ``unknown``: the read didn't answer (the store, GitHub,
        a rejected grant, anything raised). Never ``none`` on a read that didn't answer.

        One installation read, through ``_installed_or_degrade`` (the same read the
        repository list makes, with the same stale handling on GitHub's 401). No
        repository names and no counts leave this function."""
        try:
            credential = await self.resolve_credential(user_id)
            if isinstance(credential, DegradationResponse):
                if credential.reason is DegradationReason.CONNECT_REQUIRED:
                    return INSTALL_STATE_NOT_APP
                return INSTALL_STATE_UNKNOWN
            if credential.leg != "oauth" or not credential.app_grant:
                return INSTALL_STATE_NOT_APP
            installed = await self._installed_or_degrade(credential)
        except Exception:
            logger.warning("GitHub App install state check failed", exc_info=True)
            return INSTALL_STATE_UNKNOWN
        if isinstance(installed, DegradationResponse):
            if installed.detail in (DETAIL_APP_NOT_INSTALLED, DETAIL_APP_INSTALL_LINK_MISSING):
                return INSTALL_STATE_NONE
            return INSTALL_STATE_UNKNOWN
        return INSTALL_STATE_SOME

    async def app_installed_repositories(
        self, user_id, *, credential=None
    ) -> Optional[InstalledRepositories]:
        """#2342: the repositories the GitHub App is installed on for this account, or
        None when that question doesn't apply: the account is not served by a GitHub
        App grant (a classic grant, a personal token, a degrade, no binding).

        Keyed on the credential, not on this process's configuration: the MCP app holds
        no App client secret, and Arch ruled it runs this read (2026-11-12 07:35).

        Raises ``InstallationReadFailed`` when GitHub didn't answer. A failed read is
        never reported as "not installed"."""
        if credential is None:
            credential = await self.resolve_credential(user_id)
        if not isinstance(credential, GitHubCredential) or credential.leg != "oauth":
            return None
        if not credential.app_grant or not credential.token:
            return None
        return await list_installed_repositories(credential.token)

    async def _app_installed_nowhere(self, user_id, *, credential=None) -> bool:
        """True only when the installation read ANSWERED and found no repository. Any
        failure or doubt is False, so the ordinary "which repo?" stays."""
        try:
            installed = await self.app_installed_repositories(user_id, credential=credential)
        except InstallationReadFailed:
            return False
        except Exception:
            logger.warning("GitHub App installation check failed", exc_info=True)
            return False
        return installed is not None and installed.installed_nowhere

    async def _bound_binding_or_degrade(self, user_id):
        """The credential half of every connector read: the resolver's verdict
        (``GitHubCredential``) or the honest degrade. Name kept for its call sites.

        #1965 (b): delegates to ``resolve_credential`` so a PAT-only user is served
        on their own token instead of degrading to CONNECT_REQUIRED.
        """
        return await self.resolve_credential(user_id)

    @staticmethod
    async def _oauth_grant(owner_id) -> Optional[str]:
        """#2266: the account's stored OAuth grant, strictly: None ONLY when no grant row
        exists; raises when a row exists but cannot be read. The resolver's one read of
        the grant; tests patch this seam.

        #2342: in App mode the value comes from the encrypted row only. A keychain copy
        can hold a pair a refresh has already spent."""
        async with AsyncSessionFactory.session_scope() as session:
            store = ConnectorGrantStore()
            if app_mode():
                return await store.get_encrypted_strict(session, str(owner_id), _GITHUB)
            return await store.get_strict(session, str(owner_id), _GITHUB)

    @staticmethod
    async def _user_pat_at_rest(user_id) -> Optional[str]:
        """#1982: the user's own PAT from the encrypted-at-rest ``user_api_keys`` row
        (provider ``github``, context ``user_api_keys.secret.github``), read BEFORE the
        keychain path. Settings writes both; this is the one a scoped process (the MCP
        app) can read, because the hosted keychain table encrypts under a per-user
        context no fixed subkey list can name.

        #2151 (Arch 10-24 16:49): None only when no active row exists. A failed read (the
        database, or an active row whose secret can't be read) raises
        ``GitHubReadFailed(detail="store_failed")``; it never reads as absence."""
        uid = str(user_id or "").strip()
        if not uid or uid == "system":
            return None
        try:
            uuid.UUID(uid)
        except ValueError:
            return None  # the column is a UUID: no row can exist for this principal
        try:
            from services.security.user_api_key_service import UserAPIKeyService

            async with AsyncSessionFactory.session_scope() as session:
                return (
                    await UserAPIKeyService().retrieve_user_key_strict(session, uid, _GITHUB)
                    or None
                )
        except Exception as e:
            logger.warning("GitHub PAT at-rest lookup failed", exc_info=True)
            raise GitHubReadFailed(
                "the stored GitHub token couldn't be read", None, detail="store_failed"
            ) from e

    @staticmethod
    def _user_pat(user_id) -> Optional[str]:
        """The user's OWN personal access token, or None. Never the env/system
        token for a real user: ``GitHubConfigService`` returns the env token only
        for the literal "system" principal (#1461), which this refuses outright.

        #2151 (Arch 10-24 16:49): read with provenance; a keychain that failed to answer
        raises ``GitHubReadFailed(detail="store_failed")``."""
        uid = str(user_id or "").strip()
        if not uid or uid == "system":
            return None
        try:
            from services.integrations.github.config_service import GitHubConfigService

            return GitHubConfigService().read_user_token(uid) or None
        except Exception as e:
            logger.warning("GitHub PAT lookup failed", exc_info=True)
            raise GitHubReadFailed(
                "the stored GitHub token couldn't be read", None, detail="store_failed"
            ) from e

    @staticmethod
    async def account_pat(user_id) -> Optional[str]:
        """#1966 / ADR-081 D1: THE read of an account's own GitHub PAT, both legs in the
        resolver's order: the encrypted-at-rest row first, then the user-scoped keychain.
        Every caller that needs the account's raw token (the REST paths, Settings' validity
        check, repo validation, the status line) reads it here, so no surface can find a
        token the resolver doesn't, or miss one it finds.

        Either leg's token serves. None only when both legs ran and found nothing. With no
        token and a leg that failed, raises ``GitHubReadFailed(detail="store_failed")``:
        a failed read is never absence (#2151)."""
        store_failed = False
        pat = None
        try:
            pat = await GitHubMCPSpatialAdapter._user_pat_at_rest(user_id)
        except GitHubReadFailed:
            store_failed = True
        if not pat:
            # #2101: the keychain read is a store connect on the hosted path; off the loop.
            try:
                pat = await asyncio.to_thread(GitHubMCPSpatialAdapter._user_pat, user_id)
            except GitHubReadFailed:
                store_failed = True
        if pat:
            return pat
        if store_failed:
            raise GitHubReadFailed(
                "the stored GitHub token couldn't be read", None, detail="store_failed"
            )
        return None

    async def account_login(self, user_id) -> str:
        """#2173 (CXO 10-25): the account's signed-in GitHub login, read with its own
        credential (either leg, through ``_grant_headers_or_raise``) from ``GET /user``.
        It scopes "assigned to me" when no username is saved. Raises ``GitHubReadFailed``
        (``detail="login_unresolved"``) when the login can't be read: the caller must not
        fall back to showing every issue as the person's own."""
        from services.integrations.github.token_validator import verify_github_token

        headers = await self._grant_headers_or_raise(user_id)
        token = headers["Authorization"].split(" ", 1)[1]
        result = await verify_github_token(token)
        if result.get("status_code") == 401:
            # #2288 (Arch 2026-11-05 10:31): GitHub's 401 on the account's grant is the
            # stale state, whichever path sees it first. On the OAuth leg it goes through
            # the one function that marks the binding STALE (#2029/#2072), and the caller
            # gets STALE_TOKEN. A rejected personal token says nothing about the grant.
            # Arch 15:28: only when the re-resolved grant IS the token GitHub rejected, so a
            # binding that changed between the read and now is never marked by another's 401.
            credential = await self.resolve_credential(user_id)
            if (
                isinstance(credential, GitHubCredential)
                and credential.leg == "oauth"
                and credential.token == token
            ):
                await self._mark_oauth_binding_stale(credential)
                raise GitHubReadFailed(
                    "GitHub rejected the account's grant",
                    DegradationReason.STALE_TOKEN,
                    detail="token_rejected",
                )
        login = result.get("username") if result.get("authenticated") else None
        if not login:
            raise GitHubReadFailed(
                "the signed-in GitHub login couldn't be read", None, detail="login_unresolved"
            )
        return str(login)

    async def resolve_credential(self, user_id):
        """#1965 (b) — THE GitHub credential resolver (Arch's ruling, PA's order):

        1. a BOUND binding with a stored grant → the OAuth leg;
        2. else the user's OWN PAT → the PAT leg, against the binding's server ref
           or the managed logical key (no binding row is created — read-time leg);
        3. else the honest degrade: no binding → CONNECT_REQUIRED, a non-BOUND
           binding → its mapped reason.

        Edge (Arch): a stale OAuth binding plus a working PAT → the PAT leg serves
        and carries ``stale_oauth_reason`` for the status surface (#1966).
        Returns ``GitHubCredential`` or ``DegradationResponse``.
        """
        async with AsyncSessionFactory.session_scope() as session:
            binding = await ConnectorBindingRepository(session).get(user_id, _GITHUB)
        stale = None
        stale_detail = None  # #2342: the stored status_reason behind a STALE binding
        grant_failed = False
        refresh_unreachable = False
        if binding is not None and binding.status == ConnectorStatusState.BOUND.value:
            # OAuth leg. #2266 (2026-11-04): the grant is read HERE, with the strict
            # read, never lazily at connect time. Before this, a BOUND binding whose
            # grant was absent or unreadable reached ``_mcp_client_ctx`` with no token,
            # the client connected with no Authorization header, and the sidecar's
            # own token answered for the account: a beta tester reached xian's
            # repositories as mediajunkie. A grant that is there is the credential; a
            # grant that is absent marks the binding STALE and falls to the person's
            # own PAT or a re-authorize degrade; a grant that cannot be read degrades
            # UNREACHABLE (a failed read is never absence, #2151).
            grant = None
            try:
                grant = await self._oauth_grant(binding.owner_id)
            except Exception:
                logger.warning("GitHub OAuth grant read failed", exc_info=True)
                grant_failed = True
            mark_reason = None
            from_record = False
            if grant and (app_mode() or looks_like_record(grant)):
                # #2342 (ADR-081 D3): in App mode the stored value is a grant record. Only
                # a record carrying the App marker serves, after a refresh when it is due;
                # a markerless (classic) grant never serves and is recorded as ``cutover``.
                #
                # A value shaped like a record goes this way in EVERY mode, so the record
                # itself (which holds the refresh token) is never forwarded as a bearer.
                # That matters in a process without App mode: the MCP app holds no client
                # secret. There its access token serves while it lasts, and it is never
                # refreshed.
                verdict = await app_grant_verdict(binding.owner_id, grant)
                grant = verdict.token
                from_record = True
                grant_failed = verdict.read_failed
                refresh_unreachable = verdict.unreachable
                mark_reason = verdict.stale_reason
            if grant:
                return GitHubCredential(
                    owner_id=binding.owner_id,
                    mcp_server_ref=binding.mcp_server_ref,
                    token=grant,
                    leg="oauth",
                    app_grant=from_record,
                )
            if not grant_failed and not refresh_unreachable:
                await self._mark_oauth_binding_stale(
                    GitHubCredential(
                        owner_id=binding.owner_id,
                        mcp_server_ref=binding.mcp_server_ref,
                        token=None,
                        leg="oauth",
                    ),
                    reason=mark_reason,
                )
                stale = DegradationReason.STALE_TOKEN
                stale_detail = mark_reason
            elif not refresh_unreachable:
                stale = DegradationReason.STALE_TOKEN
        elif binding is not None:
            stale = _NONBOUND_REASON.get(binding.status, DegradationReason.CONNECT_REQUIRED)
            stale_detail = getattr(binding, "status_reason", None)
        # #2151 (Arch 10-24 16:49): a leg that failed is not absence. Either leg's token
        # still serves; with none, a failed leg degrades UNREACHABLE, never CONNECT_REQUIRED.
        store_failed = False
        pat = None
        try:
            pat = await self.account_pat(user_id)
        except GitHubReadFailed:
            store_failed = True
        if pat:
            return GitHubCredential(
                owner_id=getattr(binding, "owner_id", user_id),
                mcp_server_ref=(getattr(binding, "mcp_server_ref", None) or _GITHUB),
                token=pat,
                leg="pat",
                stale_oauth_reason=stale,
            )
        if grant_failed and not pat:
            return DegradationResponse(
                reason=DegradationReason.UNREACHABLE,
                user_message=CREDENTIAL_STORE_FAILED_MESSAGE,
            )
        if refresh_unreachable:
            # #2342 (Arch 2026-11-11 19:11): a refresh that could not complete is
            # UNREACHABLE, never stale. The stored pair is untouched; the next request
            # tries again.
            return await self.degrade(DegradationReason.UNREACHABLE)
        if stale is not None and stale is not DegradationReason.CONNECT_REQUIRED:
            degraded = await self.degrade(stale)
            if stale is DegradationReason.STALE_TOKEN and stale_detail == REASON_CUTOVER:
                degraded = dataclasses.replace(degraded, detail=REASON_CUTOVER)
            return degraded
        if store_failed:
            return DegradationResponse(
                reason=DegradationReason.UNREACHABLE,
                user_message=CREDENTIAL_STORE_FAILED_MESSAGE,
            )
        return await self.degrade(DegradationReason.CONNECT_REQUIRED)

    @staticmethod
    def _coerce_user_uuid(user_id):
        """Coerce a user_id to a UUID for resolve_repo's user-default lookup (None on non-UUID).

        resolve_repo's user-scoped paths take a UUID; a non-UUID / None principal simply skips
        those paths (the explicit/project/env paths still apply) — never an error."""
        from uuid import UUID

        if isinstance(user_id, UUID):
            return user_id
        if isinstance(user_id, str):
            try:
                return UUID(user_id)
            except (ValueError, TypeError):
                return None
        return None

    @staticmethod
    def _parse_branches(payload: Optional[str]) -> List[Dict[str, Any]]:
        """Parse a ``list_branches`` JSON array → normalized ``{name, protected, commit_sha}``."""
        out = []
        for b in GitHubMCPSpatialAdapter._json_array(payload):
            commit = b.get("commit") or {}
            out.append(
                {
                    "name": b.get("name", ""),
                    "protected": bool(b.get("protected")),
                    "commit_sha": commit.get("sha", "") if isinstance(commit, dict) else "",
                }
            )
        return out

    # NOTE: no _parse_labels — labels reverted to native (no github-mcp-server list-labels tool).

    @staticmethod
    def _parse_releases(payload: Optional[str]) -> List[Dict[str, Any]]:
        """Parse a ``list_releases`` JSON array → the native release dict shape (body truncated)."""
        out = []
        for r in GitHubMCPSpatialAdapter._json_array(payload):
            body = r.get("body") or ""
            if len(body) > 500:
                body = body[:500] + "..."
            out.append(
                {
                    "tag_name": r.get("tag_name", ""),
                    "name": r.get("name") or r.get("tag_name", ""),
                    "published_at": r.get("published_at"),
                    "prerelease": bool(r.get("prerelease")),
                    "draft": bool(r.get("draft")),
                    "html_url": r.get("html_url"),
                    "body": body,
                }
            )
        return out

    @staticmethod
    def _parse_issue_detail(payload: Optional[str]) -> Optional[Dict[str, Any]]:
        """Parse an ``issue_read`` (method=get) JSON object → the native get_issue_direct shape.

        Returns ``None`` for an empty/unparseable payload (handler renders "couldn't find #N").
        """
        if not payload:
            return None
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return None
        if not isinstance(data, dict) or not data:
            return None
        # #1386-B4' (2026-07-12): the sidecar HTML-entity-escapes text on reads
        # (Let's → Let&#39;s) — unescape at THIS parse boundary too, same as
        # _parse_issue_payload, so the issue-detail view displays clean text.
        import html as _html

        data = {k: (_html.unescape(v) if isinstance(v, str) else v) for k, v in data.items()}
        labels = data.get("labels") or []
        assignees = data.get("assignees") or []
        return {
            "number": data.get("number"),
            "title": data.get("title"),
            "description": data.get("body", ""),
            "body": data.get("body", ""),
            "state": data.get("state"),
            "uri": data.get("html_url"),
            "html_url": data.get("html_url"),
            "labels": [lbl.get("name", "") if isinstance(lbl, dict) else lbl for lbl in labels],
            "assignees": [a.get("login", "") if isinstance(a, dict) else a for a in assignees],
            "milestone": (
                data.get("milestone", {}).get("title")
                if isinstance(data.get("milestone"), dict)
                else None
            ),
            "user": (data.get("user") or {}).get("login")
            if isinstance(data.get("user"), dict)
            else None,
            "retrieved_via": "github_connector",
        }

    @staticmethod
    def _json_array(payload: Optional[str]) -> List[Dict[str, Any]]:
        """Parse a JSON payload to a list of dicts (tolerant): ``[]`` on empty/non-list/error.

        github-mcp-server repo-scoped list tools return a JSON array; some wrap it as
        ``{"items": [...]}`` — tolerate both shapes (mirrors ``_parse_issue_search``)."""
        if not payload:
            return []
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return []
        if isinstance(data, dict):
            data = data.get("items") or data.get("branches") or []
        if not isinstance(data, list):
            return []
        return [item for item in data if isinstance(item, dict)]

    # ── resolve() transport seam (the real MCP path; #1220) ──
    # Isolated so resolve()'s degrade rail is testable against a fixture-backed client,
    # and so the provisioning-gated bits below are confined to two small methods.

    async def _grant_headers_for(self, user_id) -> Optional[Dict[str, str]]:
        """#2121: the account's own Authorization for a raw REST read — the PAT leg's
        token, or the stored OAuth grant (#358 store) for a BOUND binding — resolved
        through ``resolve_credential`` like every connector read. None when the
        account has no usable credential (the caller reports a failed read). Callers
        that report WHY use ``_grant_headers_or_raise``."""
        try:
            return await self._grant_headers_or_raise(user_id)
        except GitHubReadFailed:
            return None

    async def _grant_headers_or_raise(
        self, user_id, *, repo: Optional[str] = None
    ) -> Dict[str, str]:
        """``_grant_headers_for``, raising ``GitHubReadFailed`` with the real reason.

        #2151 (Arch 10-24 07:55): ``detail="no_credential"`` (reason None, read as NOT
        PERFORMED) only when the resolver degrades CONNECT_REQUIRED: no binding, or an
        UNBOUND one, and no PAT. A connected account whose credential failed is a
        failed read: a non-BOUND binding carries its mapped reason (STALE_TOKEN,
        UNREACHABLE), and a BOUND binding whose grant is missing from the store is
        MISCONFIGURED, ``detail="grant_missing"``."""
        credential = await self.resolve_credential(user_id)
        if isinstance(credential, DegradationResponse):
            if credential.reason is DegradationReason.CONNECT_REQUIRED:
                raise GitHubReadFailed(
                    "no credential for this account", None, repo=repo, detail="no_credential"
                )
            # Issues 2681 and 2682: the one mapping, shared with the availability gate.
            raise from_degradation(credential, repo=repo)
        grant = credential.token
        if not grant and credential.leg != "pat":
            # The resolver carries the token on both legs since #2266; this re-read is
            # the older path, kept for a credential built without one. #2342: a stored
            # value shaped like a grant record is never a bearer (it holds the refresh
            # token). Its access token serves, or nothing does.
            async with AsyncSessionFactory.session_scope() as session:
                stored = await ConnectorGrantStore().get(session, str(credential.owner_id), _GITHUB)
            if looks_like_record(stored):
                from .github_app_grant import GrantRecordDamaged, classify

                try:
                    record = classify(stored)
                except GrantRecordDamaged:
                    record = None
                grant = record.access_token if record and not record.access_expired() else None
            else:
                grant = stored
        if not grant:
            raise GitHubReadFailed(
                "the connected account's grant is missing",
                DegradationReason.MISCONFIGURED,
                repo=repo,
                detail="grant_missing",
            )
        return {"Authorization": f"Bearer {grant}"}

    @asynccontextmanager
    async def _mcp_client_ctx(self, binding):
        """Yield a connected ``MCPClient`` for this binding — streamable-HTTP to the
        self-hosted ``github-mcp-server`` (ADR-070 C), forwarding the user's stored OAuth
        grant as the ``Authorization`` header. ``binding.mcp_server_ref`` is the server
        URL; the grant lives in the #358 store (the binding row holds no token — D3).

        Tests patch this method to yield a fixture-backed client (bypassing the live
        connect). A connect failure / missing grant surfaces as ``resolve()`` UNREACHABLE.
        """
        # #2266 (2026-11-04): the credential carries its own bearer on both legs (the
        # resolver reads the OAuth grant strictly); this method NEVER connects without
        # one. An unauthenticated request let the sidecar's own token answer for a beta
        # tester. Nothing is read here, so nothing can silently come back empty.
        grant = getattr(binding, "token", None) if isinstance(binding, GitHubCredential) else None
        if not grant:
            raise GitHubGrantMissing(
                "GitHub connector call without a per-user bearer; refusing to connect "
                f"(leg={getattr(binding, 'leg', None)!r})"
            )
        headers = {"Authorization": f"Bearer {grant}"}
        # ADR-070-A (A2): the ONE resolution authority — logical keys resolve
        # from deployment config; scheme-prefixed BYOC literals pass verbatim.
        # A ServerRefResolutionError names the missing config (A4) instead of
        # masquerading as a server outage (the 2026-07-12 Fly incident).
        from services.connectors.server_ref_resolver import (
            ServerRefResolutionError,
            resolve_server_ref,
        )

        try:
            _server_url = resolve_server_ref(binding.mcp_server_ref, connector=_GITHUB)
        except ServerRefResolutionError as exc:
            # #1398/A4 — the SINGLE-POINT operator diagnostic (Arch 2026-07-12): a
            # config problem must surface AS a config problem, at ERROR, naming the
            # missing var (exc carries "resolves via GITHUB_MCP_SERVER_URL, which is
            # unset…") — never buried under a "server unreachable" warning. The
            # per-site catches map this to DegradationReason.MISCONFIGURED (not
            # UNREACHABLE) via _degrade_reason_for_exc, so neither the operator nor
            # the user sees a phantom outage.
            logger.error(
                f"GitHub MCP server ref is misconfigured — deployment config problem, "
                f"NOT a server outage: {exc}",
                exc_info=True,
            )
            raise
        async with MCPClient.connect_http(_server_url, headers=headers) as client:
            yield client

    async def _resolve_via_mcp(self, client: MCPClient, resource: ResourceQuery) -> Optional[str]:
        """Resolve a resource to a handle via the GitHub MCP server (real round-trip).

        Returns the handle string, or ``None`` for a miss. PROVISIONAL (#1230 / #1220):
        the tool name + args + result parsing depend on the chosen github-mcp-server; the
        WIRING (binding → real ``MCPClient`` → result → handle) is proven against a FastMCP
        fixture, with the tool identifier (``_RESOLVE_TOOL``) the one provisional constant.
        """
        result = await client.call_tool(_RESOLVE_TOOL, {"kind": resource.kind, **resource.params})
        return self._tool_text(result) or None

    @classmethod
    def _tool_text(cls, result) -> str:
        """The text of a READ tool result, or ``GitHubToolError`` when the server flagged
        ``isError`` (#1965 OAuth leg). Read sites use this instead of ``_first_text`` so an
        error payload can never parse as an empty list."""
        if getattr(result, "isError", False):
            raise GitHubToolError(cls._first_text(getattr(result, "content", None)))
        return cls._first_text(result.content)

    @staticmethod
    def _first_text(content) -> str:
        """First non-empty ``.text`` off an SDK content list (TextContent items)."""
        for item in content or []:
            text = getattr(item, "text", None)
            if text:
                return text
        return ""

    async def configure_github_api(
        self, token: Optional[str] = None, api_base: Optional[str] = None
    ):
        """Configure GitHub API access"""
        try:
            self._github_token = token
            if api_base:
                self._github_api_base = api_base

            # #2102: configure stores the REST headers and opens NO session. A
            # session opened here leaked once per request (routers are built per
            # chat turn and nothing closed them: 40 "Unclosed client session"
            # warnings in six minutes on alpha, PA 2026-10-19). Each REST call
            # now opens a short-lived session in ``_rest_session()`` and closes
            # it; a session a caller or test assigns to ``_session`` is still
            # honoured and still closed by ``disconnect()``.
            headers = {}
            if self._github_token:
                headers["Authorization"] = f"token {self._github_token}"
            headers["Accept"] = "application/vnd.github.v3+json"
            self._rest_headers = headers
            logger.info("GitHub API REST headers configured")

            return True

        except Exception as e:
            logger.error(f"Error configuring GitHub API: {e}")
            return False

    def _rest_configured(self) -> bool:
        # getattr: the radar strict-read pins build the adapter with __new__
        # (no __init__), so the attribute may be absent; absent means unconfigured.
        return self._session is not None or getattr(self, "_rest_headers", None) is not None

    @contextlib.asynccontextmanager
    async def _rest_session(self) -> AsyncIterator[aiohttp.ClientSession]:
        """#2102: the session for ONE REST call. An assigned ``_session`` is used
        as is (never closed here); otherwise a short-lived session with the
        configured headers is opened and closed around the call."""
        if self._session is not None:
            yield self._session
            return
        async with aiohttp.ClientSession(
            headers=getattr(self, "_rest_headers", None) or {}
        ) as session:
            yield session

    async def _call_github_api(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        *,
        strict: bool = False,
        headers: Optional[Dict[str, str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Make GitHub API call.

        ``strict=True`` (#1965): raise ``GitHubReadFailed`` instead of returning
        ``None`` on no session, a non-200, or a transport error."""
        if strict:
            return await self._call_github_api_strict(endpoint, params)
        try:
            if headers is None and not self._rest_configured():
                logger.warning("GitHub API session not configured")
                return None

            url = f"{self._github_api_base}/{endpoint}"
            # #2121: a per-call Authorization (the account's OAuth grant) rides a
            # short-lived session instead of the native-PAT session.
            session_ctx = (
                aiohttp.ClientSession(headers=headers)
                if headers is not None
                else self._rest_session()
            )
            async with session_ctx as session, session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 401:
                    logger.error("GitHub API authentication failed")
                    return None
                elif response.status == 403:
                    logger.error("GitHub API rate limit exceeded")
                    return None
                else:
                    logger.error(f"GitHub API error: {response.status}")
                    return None

        except Exception as e:
            logger.error(f"Error calling GitHub API: {e}")
            return None

    async def _call_github_api_strict(
        self, endpoint: str, params: Optional[Dict[str, Any]] = None
    ) -> Any:
        """#1965: the honest read — every failure raises ``GitHubReadFailed``."""
        if not self._rest_configured():
            raise GitHubReadFailed("GitHub API session not configured (no usable token)")
        url = f"{self._github_api_base}/{endpoint}"
        try:
            async with self._rest_session() as session, session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                raise GitHubReadFailed(
                    f"GitHub API returned {response.status} for {endpoint}",
                    reason=_reason_for_status(response.status),
                )
        except GitHubReadFailed:
            raise
        except Exception as e:
            raise GitHubReadFailed(
                f"GitHub API call failed for {endpoint}: {e}",
                reason=DegradationReason.UNREACHABLE,
            ) from e

    async def _call_github_api_list(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        *,
        strict: bool = False,
        headers: Optional[Dict[str, str]] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """Call a GitHub *collection* endpoint, which returns a JSON array.

        ``_call_github_api`` is annotated ``Optional[Dict[str, Any]]`` for the
        single-resource endpoints. Calling it for a collection typed every loop
        variable as ``str`` -- iterating a dict yields its keys -- which is the
        root of this file's ``"str" has no attribute "get"`` cluster, and a real
        latent ``AttributeError`` on any response that is not the expected array.

        Returns ``None`` (the same signal the transport already uses for a failed
        call, which every caller here handles) when the payload is not an array.
        """
        # The lenient call is left byte-identical (callers and tests pin its args).
        result: Any = (
            await self._call_github_api(endpoint, params, strict=True)
            if strict
            else (
                await self._call_github_api(endpoint, params, headers=headers)
                if headers is not None
                else await self._call_github_api(endpoint, params)
            )
        )
        if result is None:
            return None
        if not isinstance(result, list):
            if strict:
                raise GitHubReadFailed(
                    f"Expected a JSON array from {endpoint}, got {type(result).__name__}"
                )
            logger.warning(f"Expected a JSON array from {endpoint}, got {type(result).__name__}")
            return None
        return result

    async def _post_github_api(
        self, endpoint: str, data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Make GitHub API POST call"""
        try:
            if not self._rest_configured():
                logger.warning("GitHub API session not configured")
                return None

            url = f"{self._github_api_base}/{endpoint}"
            async with self._rest_session() as session, session.post(url, json=data) as response:
                if response.status in (200, 201):
                    return await response.json()
                elif response.status == 401:
                    logger.error("GitHub API authentication failed")
                    return None
                elif response.status == 403:
                    logger.error("GitHub API rate limit exceeded")
                    return None
                else:
                    logger.error(f"GitHub API error: {response.status}")
                    return None

        except Exception as e:
            logger.error(f"Error calling GitHub API: {e}")
            return None

    async def _patch_github_api(
        self, endpoint: str, data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Make GitHub API PATCH call.

        Issue #902: Added for update operations (close/reopen issues, edit titles, etc.).
        Mirrors _post_github_api but uses PATCH method.
        """
        try:
            if not self._rest_configured():
                logger.warning("GitHub API session not configured")
                return None

            url = f"{self._github_api_base}/{endpoint}"
            async with self._rest_session() as session, session.patch(url, json=data) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 401:
                    logger.error("GitHub API authentication failed")
                    return None
                elif response.status == 403:
                    logger.error("GitHub API rate limit exceeded")
                    return None
                elif response.status == 404:
                    logger.error(f"GitHub resource not found: {endpoint}")
                    return None
                elif response.status == 422:
                    error_body = await response.text()
                    logger.error(f"GitHub API validation error: {response.status} — {error_body}")
                    return None
                else:
                    logger.error(f"GitHub API error: {response.status}")
                    return None

        except Exception as e:
            logger.error(f"Error calling GitHub API PATCH: {e}")
            return None

    async def create_issue(
        self,
        owner: str,
        repo_name: str,
        title: str,
        body: str,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Create a GitHub issue via the REST API.

        Issue #892: This method was missing from GitHubMCPSpatialAdapter,
        causing AttributeError when GitHubIntegrationRouter._get_integration()
        returned the MCP adapter for create_issue operations.

        Issue #1042: ``owner`` is now a required positional arg (was hardcoded
        to "mediajunkie"). Callers must resolve owner via ``repo_resolver``.
        """
        endpoint = f"repos/{owner}/{repo_name}/issues"
        data: Dict[str, Any] = {"title": title, "body": body}
        if labels:
            data["labels"] = labels
        if assignees:
            data["assignees"] = assignees
        result = await self._post_github_api(endpoint, data)
        if result is None:
            raise RuntimeError("Failed to create GitHub issue — API returned no response")
        return result

    async def update_issue(
        self,
        owner: str,
        repo_name: str,
        issue_number: int,
        title: Optional[str] = None,
        body: Optional[str] = None,
        state: Optional[str] = None,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Update a GitHub issue via the REST API.

        Issue #902: Completes the issue lifecycle — create, update, close, reopen.
        Previously missing, causing AttributeError when router delegated
        update_issue to MCP adapter.

        Issue #1042: ``owner`` is now a required positional arg (was hardcoded
        to "mediajunkie"). Callers must resolve owner via ``repo_resolver``.

        Args:
            owner: Repository owner (e.g., GitHub username/org)
            repo_name: Repository name (without owner prefix)
            issue_number: Issue number to update
            title: New title (optional)
            body: New body (optional)
            state: "open" or "closed" (optional)
            labels: New label list (optional, replaces existing)
            assignees: New assignee list (optional, replaces existing)
        """
        endpoint = f"repos/{owner}/{repo_name}/issues/{issue_number}"
        data: Dict[str, Any] = {}
        if title is not None:
            data["title"] = title
        if body is not None:
            data["body"] = body
        if state is not None:
            data["state"] = state
        if labels is not None:
            data["labels"] = labels
        if assignees is not None:
            data["assignees"] = assignees

        if not data:
            raise ValueError("update_issue called with no fields to update")

        result = await self._patch_github_api(endpoint, data)
        if result is None:
            raise RuntimeError(
                f"Failed to update GitHub issue #{issue_number} — API returned no response"
            )
        return result

    async def add_comment(
        self, owner: str, repo_name: str, issue_number: int, body: str
    ) -> Optional[Dict[str, Any]]:
        """Add comment to GitHub issue.

        Issue #1042: ``owner`` is now a required positional arg.
        """
        endpoint = f"repos/{owner}/{repo_name}/issues/{issue_number}/comments"
        return await self._post_github_api(endpoint, {"body": body})

    async def list_github_issues_direct(
        self,
        repo: str,
        owner: str,
        *,
        strict: bool = False,
        user_id: Optional[str] = None,
        state: str = "all",
    ) -> List[Dict[str, Any]]:
        """List GitHub issues directly via GitHub API.

        Issue #1042: ``repo`` and ``owner`` are now required positional args
        (were defaulted to "piper-morgan-product" / "mediajunkie"). Callers
        must resolve via ``repo_resolver``.

        ``strict=True`` (#1965): a failed read raises ``GitHubReadFailed`` instead
        of returning ``[]``, so "couldn't read" is distinguishable from "no issues".

        ``user_id`` (#2151, the #2121 rule): read with THAT principal's resolved
        credential (grant, then the user's own PAT), not the native PAT. No credential
        raises ``GitHubReadFailed(detail="no_credential")`` (not performed) under
        strict; a lenient call that answers None raises UNREACHABLE under strict.
        """
        try:

            async def _operation():
                endpoint = f"repos/{owner}/{repo}/issues"
                # #2151 (Arch 15:29 gap A): ``state`` lets a caller read only the rows it
                # asked for, so the one 100-item page is a window over those rows.
                params = {"state": state, "per_page": 100}

                if user_id:
                    try:
                        grant_headers = await self._grant_headers_or_raise(
                            user_id, repo=f"{owner}/{repo}"
                        )
                    except GitHubReadFailed:
                        if strict:
                            raise
                        return []
                    issues_data = await self._call_github_api_list(
                        endpoint, params, headers=grant_headers
                    )
                    if issues_data is None and strict:
                        raise GitHubReadFailed(
                            "no response from GitHub",
                            DegradationReason.UNREACHABLE,
                            repo=f"{owner}/{repo}",
                            detail="no_response",
                        )
                elif strict:
                    issues_data = await self._call_github_api_list(endpoint, params, strict=True)
                else:
                    issues_data = await self._call_github_api_list(endpoint, params)
                if not issues_data:
                    logger.warning("No GitHub issues data received")
                    return []

                # Transform GitHub API response to our format
                issues = []
                for issue in issues_data:
                    issue_info = {
                        "number": issue.get("number"),
                        "title": issue.get("title"),
                        "description": issue.get("body", ""),
                        "state": issue.get("state"),
                        "repository": repo,
                        "uri": issue.get("html_url"),
                        "mime_type": "text/markdown",
                        "created_at": issue.get("created_at"),
                        "updated_at": issue.get("updated_at"),
                        "labels": [label["name"] for label in issue.get("labels", [])],
                        "assignees": [assignee["login"] for assignee in issue.get("assignees", [])],
                        "milestone": (
                            issue.get("milestone", {}).get("title")
                            if issue.get("milestone")
                            else None
                        ),
                        "user": issue.get("user", {}).get("login"),
                        # #986: GitHub's /issues endpoint returns PRs as issues
                        # with a `pull_request` object; absent on plain issues.
                        # Preserved as a bool so callers can distinguish.
                        "is_pull_request": issue.get("pull_request") is not None,
                        "retrieved_via": "github_api",
                    }
                    issues.append(issue_info)

                    # Store context for spatial mapping
                    await self._store_github_context(issue_info)

                return issues

            result = await self.token_counter.wrap_mcp_call(
                "github_list_issues_direct",
                _operation(),
                input_data=f"repo={repo},owner={owner}",
            )
            logger.info(f"Retrieved {len(result)} issues from GitHub API for {owner}/{repo}")
            return result

        except Exception as e:
            if strict:
                raise
            logger.error(f"Error listing GitHub issues directly: {e}")
            return []

    async def get_closed_issues(
        self,
        repo: str,
        owner: str,
        project: str = None,
        limit: int = 50,
        *,
        user_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """#969: Get closed issues from GitHub API.

        Filters issues by state=closed. Used by _handle_shipped_this_week() and
        the productivity read.

        Issue #1042: ``repo`` and ``owner`` are now required positional args
        (were defaulted to "piper-morgan-product" / "mediajunkie").

        #2128: with a principal, the read carries the account's own grant (the
        #2121 shape); a read that did not happen raises ``GitHubReadFailed``
        (no credential, no response, an error), never returns ``[]``. An empty
        list means the repo answered and nothing is closed.
        """
        full_name = f"{owner}/{repo}"
        try:
            endpoint = f"repos/{owner}/{repo}/issues"
            params = {"state": "closed", "per_page": min(limit, 100)}
            grant_headers = None
            if user_id:
                grant_headers = await self._grant_headers_or_raise(user_id, repo=full_name)
            issues_data = await self._call_github_api_list(endpoint, params, headers=grant_headers)
            if issues_data is None:
                raise GitHubReadFailed(
                    "no response from GitHub",
                    DegradationReason.UNREACHABLE,
                    repo=full_name,
                    detail="no_response",
                )
            if not issues_data:
                return []

            issues = []
            for issue in issues_data:
                issues.append(
                    {
                        "number": issue.get("number"),
                        "title": issue.get("title"),
                        "state": issue.get("state"),
                        "closed_at": issue.get("closed_at"),
                        "repository": repo,
                        "labels": [label["name"] for label in issue.get("labels", [])],
                        "user": issue.get("user", {}).get("login"),
                        # 2129 follow-up (CXO's 2128 nit, served on fc183c41bc): GitHub's
                        # /issues endpoint returns PRs as issues carrying a `pull_request`
                        # object. Dropping it made "What did we ship?" label every PR
                        # "Issue #N". Same normalization as list_github_issues_direct (#986).
                        "is_pull_request": issue.get("pull_request") is not None,
                        "html_url": issue.get("html_url"),
                    }
                )
            return issues

        except GitHubReadFailed:
            raise
        except Exception as e:
            logger.error(f"Error getting closed issues: {type(e).__name__}")
            raise GitHubReadFailed(
                "GitHub read error", transport_reason(e), repo=full_name, detail=type(e).__name__
            ) from e

    async def get_recent_activity(
        self,
        days: int = 7,
        repository: Optional[str] = None,
        *,
        user_id: Optional[str] = None,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """#1709: recent repo activity — commits, PRs, issues — over the ``days`` window.

        The GitHubOperations member the router dispatched for years with nothing
        beneath it (every caller either caught broadly or mocked the seam). Backs:

        - the three ANALYSIS handlers (analyze_commits / generate_report /
          analyze_data) — #1646 threads their RESOLVED ``repository`` here
        - the temporal "when did we last work on X?" handler (#504), which
          passes no repository

        Args:
            days: lookback window in days (GitHub ``since`` filter).
            repository: ``owner/name`` full name scoping the fetch (#1646).
                ``None`` → resolve via ``resolve_repo`` (env-var
                ``PIPER_DEFAULT_REPO`` path — no user context at this seam);
                unresolvable → empty shape, logged (mirrors the router's
                #1042 graceful empty-state for general queries).

        Returns:
            ``{"commits": [...], "prs": [...], "issues_created": [...],
            "issues_closed": [...]}`` — the shape every live consumer already
            reads (and the #1646 test fixtures pin). Commits keep the nested
            REST ``commit.author.{name,date}`` / ``commit.message`` the ANALYSIS
            handlers navigate, plus flat ``author``/``message``/``created_at``
            conveniences (contributor stats + temporal sort). PR/issue items
            carry flat ``author`` (login) because contributor stats reads
            ``item["author"]`` as a string. Empty shape (never None) on any
            failure — house shape for this seam (#969/#1039 siblings).
        """
        empty: Dict[str, List[Dict[str, Any]]] = {
            "commits": [],
            "prs": [],
            "issues_created": [],
            "issues_closed": [],
        }
        try:
            if repository is not None:
                try:
                    owner, repo = parse_full_name(repository)
                except ValueError:
                    logger.warning(
                        f"get_recent_activity: repository {repository!r} is not an "
                        f"'owner/name' full name — returning empty activity (#1709)"
                    )
                    return empty
            else:
                try:
                    resolved = await resolve_repo(user_id=None, project_id=None)
                    owner, repo = resolved.owner, resolved.name
                except UnresolvedRepoError:
                    logger.warning(
                        "get_recent_activity: no repository named and none resolves "
                        "— returning empty activity (#1709)"
                    )
                    return empty

            from datetime import datetime, timedelta, timezone

            since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )

            # #2121: the REST path is configured only by a native PAT; an
            # OAuth-only account (Web, 71b4b15eed: "found 0 commits" with five
            # on GitHub) reads with its own stored grant instead, resolved the
            # way every connector read resolves it. No principal, or no grant,
            # is a read that did not happen (read_failed), never an empty window.
            # #2123 (Arch): with a principal present, the read uses THAT principal's
            # resolved credential even when a system REST session exists (an env
            # GITHUB_TOKEN would otherwise answer for every account, and could see
            # repos the account was never granted). The system session serves
            # only principal-less callers.
            grant_headers: Optional[Dict[str, str]] = None
            if user_id:
                try:
                    grant_headers = await self._grant_headers_or_raise(
                        user_id, repo=f"{owner}/{repo}"
                    )
                except GitHubReadFailed as exc:
                    # #2151 (Arch 10-24): "no_credential" only for a never-connected
                    # account; a connected account's failed credential names its reason.
                    empty["read_failed"] = [{"error": exc.detail or "no_credential"}]
                    return empty
            commits_data = await self._call_github_api_list(
                f"repos/{owner}/{repo}/commits",
                {"since": since, "per_page": 100},
                headers=grant_headers,
            )
            issues_data = await self._call_github_api_list(
                f"repos/{owner}/{repo}/issues",
                {"state": "all", "since": since, "per_page": 100},
                headers=grant_headers,
            )
            if commits_data is None or issues_data is None:
                # #2119 (Web, 71b4b15eed): the lenient REST call answers None
                # when no session is configured (an OAuth-only account has no
                # native PAT for this path), on 401/403/other statuses and on
                # transport errors. None is not an empty window: GitHub had
                # five commits and the reply said "found 0 commits".
                empty["read_failed"] = [{"error": "no_response"}]
                return empty

            commits = []
            for c in commits_data or []:
                nested = c.get("commit") or {}
                author_info = nested.get("author") or {}
                message = nested.get("message", "") or ""
                commits.append(
                    {
                        "sha": c.get("sha"),
                        "html_url": c.get("html_url"),
                        # Nested REST shape the ANALYSIS handlers navigate:
                        # commit.author.name / commit.author.date / commit.message
                        "commit": {
                            "message": message,
                            "author": {
                                "name": author_info.get("name", "Unknown"),
                                "date": author_info.get("date"),
                            },
                        },
                        # Flat conveniences: author login-or-name string
                        # (contributor stats), first message line + timestamp
                        # (temporal last-activity sort).
                        "author": (c.get("author") or {}).get("login")
                        or author_info.get("name", "Unknown"),
                        "message": message.split("\n")[0],
                        "created_at": author_info.get("date"),
                        "updated_at": author_info.get("date"),
                    }
                )

            prs, issues_created, issues_closed = [], [], []
            for item in issues_data or []:
                normalized = {
                    "number": item.get("number"),
                    "title": item.get("title"),
                    "state": item.get("state"),
                    "created_at": item.get("created_at"),
                    "updated_at": item.get("updated_at"),
                    "closed_at": item.get("closed_at"),
                    "html_url": item.get("html_url"),
                    # Flat login string — contributor stats reads item["author"]
                    "author": (item.get("user") or {}).get("login", "Unknown"),
                    "is_pull_request": item.get("pull_request") is not None,
                }
                if normalized["is_pull_request"]:
                    # "PRs updated" in the window (the trends copy's phrasing) —
                    # the since filter already scopes to updated-in-window.
                    prs.append(normalized)
                    continue
                # An issue both created and closed in the window appears in both
                # lists — both events happened; the metrics sum counts activities.
                if (normalized["created_at"] or "") >= since:
                    issues_created.append(normalized)
                if normalized["closed_at"] and normalized["closed_at"] >= since:
                    issues_closed.append(normalized)

            logger.info(
                f"Retrieved recent activity for {owner}/{repo} (last {days}d): "
                f"{len(commits)} commits, {len(prs)} PRs, "
                f"{len(issues_created)} issues created, {len(issues_closed)} closed"
            )
            return {
                "commits": commits,
                "prs": prs,
                "issues_created": issues_created,
                "issues_closed": issues_closed,
            }

        except Exception as e:
            logger.error(f"Error getting recent activity: {e}")
            # #2119: a read that did not happen is not an empty window. The house
            # shape stays (four lists, never None); this additive key lets a
            # consumer say "I couldn't read" instead of "found 0 commits".
            empty["read_failed"] = [{"error": type(e).__name__}]
            return empty

    async def list_milestones(
        self, repo: str, owner: str, state: str = "open", *, user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List GitHub milestones for a repo (Issue #1039).

        Args:
            repo: Repository name (required; per #1042 no defaults)
            owner: Repository owner (required; per #1042 no defaults)
            state: GitHub milestone state filter — "open" (default), "closed",
                or "all". State-filter user-facing UX is deferred to #1051;
                this kwarg is the underlying capability.

        Returns:
            List of normalized milestone dicts with keys: title, number,
            state, due_on, open_issues, closed_issues, html_url, description.
            Raises GitHubReadFailed when the read did not happen (#1524); [] means none.
        """
        try:
            endpoint = f"repos/{owner}/{repo}/milestones"
            params = {"state": state, "per_page": 100}
            grant_headers = None
            if user_id:
                grant_headers = await self._grant_headers_or_raise(user_id, repo=f"{owner}/{repo}")
            milestones_data = await self._call_github_api_list(
                endpoint, params, headers=grant_headers
            )
            if milestones_data is None:
                raise GitHubReadFailed(
                    "no response from GitHub",
                    DegradationReason.UNREACHABLE,
                    repo=f"{owner}/{repo}",
                    detail="no_response",
                )
            if not milestones_data:
                return []

            milestones = []
            for m in milestones_data:
                milestones.append(
                    {
                        "title": m.get("title", "Untitled"),
                        "number": m.get("number"),
                        "state": m.get("state"),
                        "due_on": m.get("due_on"),
                        "open_issues": m.get("open_issues", 0),
                        "closed_issues": m.get("closed_issues", 0),
                        "html_url": m.get("html_url"),
                        "description": m.get("description") or "",
                    }
                )
            logger.info(
                f"Retrieved {len(milestones)} milestones from {owner}/{repo} (state={state})"
            )
            return milestones

        except GitHubReadFailed:
            raise

        except Exception as e:
            logger.error(f"list_milestones read failed: {type(e).__name__}")
            raise GitHubReadFailed(
                "GitHub read error",
                transport_reason(e),
                repo=f"{owner}/{repo}",
                detail=type(e).__name__,
            ) from e

    async def list_releases(
        self, repo: str, owner: str, *, user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List GitHub releases for a repo (Issue #1039).

        Args:
            repo: Repository name (required; per #1042 no defaults)
            owner: Repository owner (required; per #1042 no defaults)

        Returns:
            List of normalized release dicts with keys: tag_name, name,
            published_at, prerelease, draft, html_url, body. Empty list
            on any failure.

        Note: prerelease-only / stable-only filter is deferred to #1051.
        Handler shows prerelease flag inline where useful.
        """
        try:
            endpoint = f"repos/{owner}/{repo}/releases"
            params = {"per_page": 100}
            grant_headers = None
            if user_id:
                grant_headers = await self._grant_headers_or_raise(user_id, repo=f"{owner}/{repo}")
            releases_data = await self._call_github_api_list(
                endpoint, params, headers=grant_headers
            )
            if releases_data is None:
                raise GitHubReadFailed(
                    "no response from GitHub",
                    DegradationReason.UNREACHABLE,
                    repo=f"{owner}/{repo}",
                    detail="no_response",
                )
            if not releases_data:
                return []

            releases = []
            for r in releases_data:
                body = r.get("body") or ""
                # Truncate body to keep memory bounded; full body via html_url
                if len(body) > 500:
                    body = body[:500] + "..."
                releases.append(
                    {
                        "tag_name": r.get("tag_name", ""),
                        "name": r.get("name") or r.get("tag_name", ""),
                        "published_at": r.get("published_at"),
                        "prerelease": bool(r.get("prerelease")),
                        "draft": bool(r.get("draft")),
                        "html_url": r.get("html_url"),
                        "body": body,
                    }
                )
            logger.info(f"Retrieved {len(releases)} releases from {owner}/{repo}")
            return releases

        except GitHubReadFailed:
            raise

        except Exception as e:
            logger.error(f"list_releases read failed: {type(e).__name__}")
            raise GitHubReadFailed(
                "GitHub read error",
                transport_reason(e),
                repo=f"{owner}/{repo}",
                detail=type(e).__name__,
            ) from e

    async def list_labels(
        self, repo: str, owner: str, *, user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List GitHub labels for a repo (Issue #1040).

        Args:
            repo: Repository name (required; per #1042 no defaults)
            owner: Repository owner (required; per #1042 no defaults)

        Returns:
            List of normalized label dicts with keys: name, color, description,
            html_url. Raises GitHubReadFailed when the read did not happen (#1524); [] means none.
        """
        try:
            endpoint = f"repos/{owner}/{repo}/labels"
            params = {"per_page": 100}
            grant_headers = None
            if user_id:
                grant_headers = await self._grant_headers_or_raise(user_id, repo=f"{owner}/{repo}")
            labels_data = await self._call_github_api_list(endpoint, params, headers=grant_headers)
            if labels_data is None:
                raise GitHubReadFailed(
                    "no response from GitHub",
                    DegradationReason.UNREACHABLE,
                    repo=f"{owner}/{repo}",
                    detail="no_response",
                )
            if not labels_data:
                return []

            labels = []
            for label in labels_data:
                labels.append(
                    {
                        "name": label.get("name", ""),
                        "color": label.get("color", ""),
                        "description": label.get("description") or "",
                        "html_url": label.get("url"),
                    }
                )
            logger.info(f"Retrieved {len(labels)} labels from {owner}/{repo}")
            return labels

        except GitHubReadFailed:
            raise

        except Exception as e:
            logger.error(f"list_labels read failed: {type(e).__name__}")
            raise GitHubReadFailed(
                "GitHub read error",
                transport_reason(e),
                repo=f"{owner}/{repo}",
                detail=type(e).__name__,
            ) from e

    async def list_branches(
        self, repo: str, owner: str, *, user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List GitHub branches for a repo (Issue #1040).

        Args:
            repo: Repository name (required; per #1042 no defaults)
            owner: Repository owner (required; per #1042 no defaults)

        Returns:
            List of normalized branch dicts with keys: name, protected,
            commit_sha. Default-branch identification happens at the
            handler layer (compares against repo's default_branch).
            Raises GitHubReadFailed when the read did not happen (#1524); [] means none.

        Note: per Q5 disposition, returns ALL branches; default-vs-non-default
        sorting + filtering for "feature branches" colloquial query happens
        at the handler layer. Filter syntax (e.g., claude/* patterns) deferred
        to post-MVP.
        """
        try:
            endpoint = f"repos/{owner}/{repo}/branches"
            params = {"per_page": 100}
            grant_headers = None
            if user_id:
                grant_headers = await self._grant_headers_or_raise(user_id, repo=f"{owner}/{repo}")
            branches_data = await self._call_github_api_list(
                endpoint, params, headers=grant_headers
            )
            if branches_data is None:
                raise GitHubReadFailed(
                    "no response from GitHub",
                    DegradationReason.UNREACHABLE,
                    repo=f"{owner}/{repo}",
                    detail="no_response",
                )
            if not branches_data:
                return []

            branches = []
            for b in branches_data:
                commit = b.get("commit", {}) or {}
                branches.append(
                    {
                        "name": b.get("name", ""),
                        "protected": bool(b.get("protected")),
                        "commit_sha": commit.get("sha", ""),
                    }
                )
            logger.info(f"Retrieved {len(branches)} branches from {owner}/{repo}")
            return branches

        except GitHubReadFailed:
            raise

        except Exception as e:
            logger.error(f"list_branches read failed: {type(e).__name__}")
            raise GitHubReadFailed(
                "GitHub read error",
                transport_reason(e),
                repo=f"{owner}/{repo}",
                detail=type(e).__name__,
            ) from e

    async def list_repositories(self) -> List[Dict[str, Any]]:
        """#1723: list the repositories accessible to the configured token.

        Backs the router's ``list_repositories`` dispatch — live caller is
        ``_get_project_metadata`` (canonical handlers, issue #18 project-status
        surfaces), which matches project names against ``name``/``full_name``.
        Native REST over the shared-PAT session (``GET /user/repos`` — the
        authenticated user's repos), the house shape at this seam. NOTE: async,
        unlike the pre-#1723 Protocol fossil — the sync signature dated from
        the PyGithub era; an aiohttp adapter cannot honor it without blocking
        the event loop, so the whole (four-hop) chain went async with it.

        Returns:
            Normalized repo dicts — ``{id, name, full_name, description,
            html_url, private, archived, updated_at}`` (the caller reads
            ``name`` + ``full_name``; the rest mirrors the
            ``GitHubRepositoryInfo`` shape). Raises GitHubReadFailed when the read did not happen (#1524); [] means none.
        """
        try:
            repos_data = await self._call_github_api_list(
                "user/repos", {"per_page": 100, "sort": "updated"}
            )
            if not repos_data:
                return []
            repos = []
            for repo in repos_data:
                repos.append(
                    {
                        "id": repo.get("id", 0),
                        "name": repo.get("name", ""),
                        "full_name": repo.get("full_name", ""),
                        "description": repo.get("description") or "",
                        "html_url": repo.get("html_url"),
                        "private": bool(repo.get("private", False)),
                        "archived": bool(repo.get("archived", False)),
                        "updated_at": repo.get("updated_at"),
                    }
                )
            logger.info(f"Retrieved {len(repos)} accessible repositories")
            return repos
        except Exception as e:
            logger.error(f"Error listing repositories: {e}")
            return []

    async def get_repository_info(
        self, repo: str, owner: str, *, user_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Fetch repository metadata (used to identify default_branch).

        Issue #1040: needed by branch handler to identify which branch is
        the default and surface it first.

        #1524 follow-up: reads with the acting user's own grant, like the
        ``list_branches`` call beside it, so an OAuth-only account can see its
        private repo's default branch. Best-effort by design: ``None`` (no
        grant, no response, any error) only loses the default-first ordering;
        it never stands in for the branch list itself.
        """
        try:
            endpoint = f"repos/{owner}/{repo}"
            grant_headers = None
            if user_id:
                grant_headers = await self._grant_headers_for(user_id)
                if grant_headers is None:
                    return None
            data = await self._call_github_api(endpoint, headers=grant_headers)
            if not data:
                return None
            return {
                "name": data.get("name", ""),
                "full_name": data.get("full_name", ""),
                "default_branch": data.get("default_branch", ""),
                "html_url": data.get("html_url"),
            }
        except Exception as e:
            logger.error(f"Error fetching repo info for {owner}/{repo}: {e}")
            return None

    async def get_github_issue_direct(
        self, issue_number: str, repo: str, owner: str
    ) -> Optional[Dict[str, Any]]:
        """Get specific GitHub issue directly via GitHub API.

        Issue #1042: ``repo`` and ``owner`` are now required positional args.
        """
        try:

            async def _operation():
                endpoint = f"repos/{owner}/{repo}/issues/{issue_number}"

                issue_data = await self._call_github_api(endpoint)
                if not issue_data:
                    return None

                # Transform to our format
                # #1736: carry the body under BOTH keys ("" when GitHub returns null —
                # a delivered verified-empty, distinct from the field being absent).
                # _parse_issue_detail (connector) already emits both; the composer's
                # honest-empty render depends on at least one being present whenever
                # the fetch actually delivered the field.
                _body = issue_data.get("body") or ""
                issue_info = {
                    "number": issue_data.get("number"),
                    "title": issue_data.get("title"),
                    "description": _body,
                    "body": _body,
                    "state": issue_data.get("state"),
                    "repository": repo,
                    "uri": issue_data.get("html_url"),
                    "mime_type": "text/markdown",
                    "created_at": issue_data.get("created_at"),
                    "updated_at": issue_data.get("updated_at"),
                    "labels": [label["name"] for label in issue_data.get("labels", [])],
                    "assignees": [
                        assignee["login"] for assignee in issue_data.get("assignees", [])
                    ],
                    "milestone": (
                        issue_data.get("milestone", {}).get("title")
                        if issue_data.get("milestone")
                        else None
                    ),
                    "user": issue_data.get("user", {}).get("login"),
                    "retrieved_via": "github_api",
                }

                # Store context for spatial mapping
                await self._store_github_context(issue_info)

                return issue_info

            result = await self.token_counter.wrap_mcp_call(
                "github_get_issue_direct",
                _operation(),
                input_data=f"issue_number={issue_number},repo={repo},owner={owner}",
            )
            logger.info(f"Retrieved GitHub issue #{issue_number} from API")
            return result

        except Exception as e:
            logger.error(f"Error getting GitHub issue {issue_number}: {e}")
            return None

    async def _store_github_context(self, issue_info: Dict[str, Any]) -> None:
        """Store GitHub issue context for spatial mapping"""
        try:
            issue_number = str(issue_info.get("number"))
            if issue_number:
                context = {
                    "repository": issue_info.get("repository"),
                    "labels": issue_info.get("labels", []),
                    "milestone": issue_info.get("milestone"),
                    "priority": (
                        "high"
                        if "urgent" in str(issue_info.get("labels", [])).lower()
                        else "medium"
                    ),
                    "sentiment": "positive" if issue_info.get("state") == "closed" else "neutral",
                    "intent": "monitor",
                    "timestamp": issue_info.get("updated_at"),
                    "user": issue_info.get("user"),
                    "assignees": issue_info.get("assignees", []),
                }

                async with self._lock:
                    self._context_storage[issue_number] = context

        except Exception as e:
            logger.error(f"Error storing GitHub context: {e}")

    async def map_to_position(self, external_id: str, context: Dict[str, Any]) -> SpatialPosition:
        """
        Map GitHub issue number to spatial position.

        Args:
            external_id: GitHub issue number (e.g., "123")
            context: Additional context including repository, labels, etc.

        Returns:
            SpatialPosition with integer position and context
        """
        async with self._lock:
            # Check if mapping already exists
            if external_id in self._mappings:
                return self._mappings[external_id]

            # Create new spatial position
            position = self._create_spatial_position(external_id, context)

            # Store bidirectional mapping
            self._issue_to_position[external_id] = position.position
            self._position_to_issue[position.position] = external_id

            # Store context for response routing
            self._store_context_for_routing(external_id, context)

            # Store mapping in parent class _mappings (no deadlock)
            self._mappings[external_id] = position

            logger.debug(f"Mapped GitHub issue {external_id} to position {position.position}")
            return position

    async def map_from_position(self, position: SpatialPosition) -> Optional[str]:
        """
        Map spatial position back to GitHub issue number.

        Args:
            position: Spatial position to reverse map

        Returns:
            GitHub issue number if mapping exists, None otherwise
        """
        async with self._lock:
            return self._position_to_issue.get(position.position)

    async def store_mapping(self, external_id: str, position: SpatialPosition) -> bool:
        """
        Store mapping between GitHub issue number and spatial position.

        Args:
            external_id: GitHub issue number
            position: Spatial position to map to

        Returns:
            True if mapping stored successfully, False otherwise
        """
        try:
            async with self._lock:
                self._mappings[external_id] = position
                self._issue_to_position[external_id] = position.position
                self._position_to_issue[position.position] = external_id

                logger.debug(
                    f"Stored mapping: GitHub issue {external_id} -> position {position.position}"
                )
                return True

        except Exception as e:
            logger.error(f"Error storing mapping for GitHub issue {external_id}: {e}")
            return False

    async def get_context(self, external_id: str) -> Optional[SpatialContext]:
        """
        Get spatial context for GitHub issue.

        Args:
            external_id: GitHub issue number

        Returns:
            SpatialContext if available, None otherwise
        """
        async with self._lock:
            if external_id in self._context_storage:
                context_data = self._context_storage[external_id]

                return SpatialContext(
                    territory_id=context_data.get("repository", "unknown"),
                    room_id=context_data.get("labels", "general"),
                    path_id=context_data.get("milestone", None),
                    object_position=self._issue_to_position.get(external_id),
                    attention_level=context_data.get("priority", "medium"),
                    emotional_valence=context_data.get("sentiment", "neutral"),
                    navigation_intent=context_data.get("intent", "monitor"),
                    external_system="github",
                    external_id=external_id,
                    external_context=context_data,
                )

            return None

    async def create_spatial_event_from_github(
        self, issue_number: str, event_type: str, context: Dict[str, Any]
    ) -> Any:
        """
        Create spatial event from GitHub issue event.

        Args:
            issue_number: GitHub issue number
            event_type: Type of event (created, updated, closed, etc.)
            context: Event context including changes, user, timestamp

        Returns:
            SpatialEvent representing the GitHub event
        """
        try:
            # Get spatial position for this issue
            position = await self.map_to_position(issue_number, context)

            # Create spatial event (placeholder - would integrate with existing event system)
            event_data = {
                "type": event_type,
                "issue_number": issue_number,
                "position": position.position,
                "context": context,
                "timestamp": context.get("timestamp"),
                "user": context.get("user"),
                "changes": context.get("changes", {}),
            }

            logger.info(f"Created spatial event for GitHub issue {issue_number}: {event_type}")
            return event_data

        except Exception as e:
            logger.error(f"Error creating spatial event for GitHub issue {issue_number}: {e}")
            return None

    async def create_spatial_object_from_github(
        self, issue_number: str, object_type: str, context: Dict[str, Any]
    ) -> Any:
        """
        Create spatial object from GitHub issue.

        Args:
            issue_number: GitHub issue number
            object_type: Type of object (issue, pull_request, etc.)
            context: Object context including metadata

        Returns:
            SpatialObject representing the GitHub object
        """
        try:
            # Get spatial position for this issue
            position = await self.map_to_position(issue_number, context)

            # Create spatial object (placeholder - would integrate with existing object system)
            object_data = {
                "type": object_type,
                "issue_number": issue_number,
                "position": position.position,
                "context": context,
                "repository": context.get("repository"),
                "labels": context.get("labels", []),
                "assignees": context.get("assignees", []),
                "milestone": context.get("milestone"),
                "state": context.get("state", "open"),
            }

            logger.info(f"Created spatial object for GitHub issue {issue_number}: {object_type}")
            return object_data

        except Exception as e:
            logger.error(f"Error creating spatial object for GitHub issue {issue_number}: {e}")
            return None

    async def get_response_context(self, issue_number: str) -> Optional[Dict[str, Any]]:
        """
        Get response context for GitHub issue.

        Args:
            issue_number: GitHub issue number

        Returns:
            Response context if available, None otherwise
        """
        async with self._lock:
            return self._context_storage.get(issue_number, {})

    def _store_context_for_routing(self, external_id: str, context: Dict[str, Any]) -> None:
        """Store context for response routing"""
        self._context_storage[external_id] = context.copy()

    async def get_mapping_stats(self) -> Dict[str, Any]:
        """Get mapping statistics"""
        async with self._lock:
            return {
                "total_mappings": len(self._mappings),
                "github_issues": len(self._issue_to_position),
                "spatial_positions": len(self._position_to_issue),
                "context_entries": len(self._context_storage),
            }

    async def cleanup_old_mappings(self, max_age_hours: int = 24) -> int:
        """
        Clean up old mappings.

        Args:
            max_age_hours: Maximum age in hours for mappings

        Returns:
            Number of mappings cleaned up
        """
        # This would implement cleanup logic based on age
        # For now, return 0 (placeholder)
        logger.debug(f"Cleanup requested for mappings older than {max_age_hours} hours")
        return 0

    async def disconnect(self):
        """Disconnect from MCP service and cleanup GitHub API session"""
        try:
            # Close GitHub API session
            if self._session:
                await self._session.close()
                self._session = None
                logger.info("GitHub API session closed")

            logger.info("GitHub MCP spatial adapter disconnected")
        except Exception as e:
            logger.error(f"Error disconnecting GitHub MCP spatial adapter: {e}")

    async def cleanup(self):
        """Cleanup all resources"""
        try:
            await self.disconnect()

            # Clear mappings and context
            async with self._lock:
                self._issue_to_position.clear()
                self._position_to_issue.clear()
                self._context_storage.clear()

            logger.info("GitHub MCP spatial adapter cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

    async def __aenter__(self):
        """Async context manager entry"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.disconnect()
