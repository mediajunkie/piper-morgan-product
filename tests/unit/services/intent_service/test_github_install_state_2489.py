"""Issue 2489 row (d): connected to GitHub, the Piper GitHub app installed on none of
the account's repositories (Arch's rulings 01M8VJG0GK and 01M8VKDY85; CXO's words
01M8VJJRJ2 and 01M8VJRD8K).

Served on beta 8dbd326617 (Web, 2026-12-01, xian's zero-install sitting): GitHub reads
gave the install line, but `what's going on in my github?`, a STATUS floor turn, said
nothing about installing the app. The floor had two "a read failed" flags and no cause.

The floor is now told the cause, from the adapter's ``app_install_state`` (the read the
Integrations card uses), and only when it answers ``none``.

Layer: the gather with the adapter's read replaced, the STATUS and GUIDANCE context
assembly, and the floor's user-side render. Not a model call, not a served turn.
"""

from typing import Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.domain.models import Intent
from services.intent_service.context_assembler import ContextAssembler
from services.intent_service.conversational_floor import (
    GITHUB_APP_INSTALL_LINK_MISSING_FLOOR_LINE,
    GITHUB_APP_NOT_INSTALLED_FLOOR_LINE,
    ConversationalFloor,
    FloorContext,
    github_unavailable_by_context,
    reported_failed_sources,
)
from services.mcp.consumer.github_app_install import (
    DETAIL_APP_INSTALL_LINK_MISSING,
    DETAIL_APP_NOT_INSTALLED,
)
from services.shared_types import IntentCategory
from tests.unit.services.intent_service.test_milestone_pick_2209 import (  # noqa: F401
    service,
)

STATUS = "services.integrations.integration_status_service.IntegrationStatusService.get_status"
NEEDS = "services.integrations.integration_status_service.needs_reconnecting"
INSTALL = "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter.app_install_state"
INSTALL_URL = "services.mcp.consumer.github_app_grant.app_install_url"
DEFAULT_READ = "services.integrations.github.repo_resolver.get_user_default_repo_and_source"
UID = "11111111-2222-4333-8444-555555555555"
REPO = "pipermorgan/piper-test"
LINK = "https://github.com/apps/piper-morgan/installations/new"
ASK = "what's going on in my github?"

#: CXO's meaning, one sentence plus the "don't offer" clause (exact bytes).
MAIN_LINE = (
    "- GitHub is connected, but the Piper GitHub app isn't installed on any of this "
    "account's repositories, so nothing in GitHub can be read or changed from chat until "
    "it is installed in Settings → Integrations → GitHub. If asked about GitHub, say that "
    "plainly and where to install it. Don't offer GitHub work."
)
LINK_MISSING_LINE = (
    "- GitHub is connected, but the Piper GitHub app isn't installed on any of this "
    "account's repositories, so nothing in GitHub can be read or changed from chat. "
    "Where to install it can't be shown right now; that is a problem on our side, and the "
    "person should tell us. If asked about GitHub, say that plainly. Don't offer GitHub "
    "work."
)
OFF_NONE = ["some", "not_app", "unknown"]


def _intent():
    return Intent(
        category=IntentCategory.GUIDANCE,
        action="get_contextual_guidance",
        original_message=ASK,
        context={"original_message": ASK},
    )


def _render(domain_context, category="STATUS") -> str:
    floor = ConversationalFloor(system_prompt_base="BASE")
    return floor._build_prompt(
        FloorContext(
            user_message=ASK,
            session_id="s-2489-d",
            intent_category=category,
            intent_action="get_project_status",
            domain_context=domain_context,
        )
    )


def _no_clock(context: dict) -> dict:
    return {k: v for k, v in context.items() if k not in ("current_time", "current_date")}


async def _guidance(svc, state, *, status=None, needs=False, link: Optional[str] = LINK):
    install = AsyncMock(return_value=state)
    default = AsyncMock(return_value=(REPO, "user"))
    with (
        patch(STATUS, new=AsyncMock(return_value=dict(status or {"configured": True}))),
        patch(NEEDS, return_value=needs),
        patch(INSTALL, new=install),
        patch(INSTALL_URL, return_value=link),
        patch(DEFAULT_READ, new=default),
    ):
        ctx = await svc._assemble_guidance_context(_intent(), "s-2489-d", UID)
    return ctx, install, default


async def _status(state, *, status=None, needs=False, link: Optional[str] = LINK, failed=False):
    """The real STATUS gather with its other reads held, like the 2151 pins. ``failed``
    makes the two GitHub content reads fail the way the zero-install state does on beta
    (Web's served keys: ``milestones_source_failed``, ``github_activity_source_failed``)."""
    empty = AsyncMock(return_value={})
    milestones = AsyncMock(return_value={"milestones_source_failed": True} if failed else {})
    activity = AsyncMock(return_value={"github_activity_source_failed": True} if failed else {})
    install = AsyncMock(return_value=state)
    iss = MagicMock()
    iss.return_value.get_status = AsyncMock(return_value=dict(status or {"configured": True}))
    with (
        patch.object(ContextAssembler, "_gather_calendar_context", empty),
        patch.object(ContextAssembler, "_get_pending_todos_cached", AsyncMock(return_value=None)),
        patch.object(ContextAssembler, "_gather_blocked_items_context", empty),
        patch.object(ContextAssembler, "_gather_active_milestones_context", milestones),
        patch.object(ContextAssembler, "_gather_recent_activity_context", activity),
        patch.object(ContextAssembler, "_gather_high_priority_issues_context", empty),
        patch("services.integrations.integration_status_service.IntegrationStatusService", iss),
        patch(NEEDS, return_value=needs),
        patch(INSTALL, new=install),
        patch(INSTALL_URL, return_value=link),
        patch(
            "services.user_context_service.user_context_service.get_user_context",
            AsyncMock(return_value=None),
        ),
    ):
        ctx = await ContextAssembler()._gather_status_priority_context(UID)
    return ctx, install


# ── the one read: only ``none`` gives a fact ────────────────────────────────────


@pytest.mark.asyncio
async def test_none_writes_the_key_with_the_degrades_own_detail():
    with patch(INSTALL, new=AsyncMock(return_value="none")), patch(INSTALL_URL, return_value=LINK):
        facts = await ContextAssembler().gather_github_install_state(UID)
    assert facts == {"github_app_not_installed": DETAIL_APP_NOT_INSTALLED}


@pytest.mark.asyncio
async def test_none_with_no_install_link_carries_the_link_missing_detail():
    """The choice follows ``app_install_url()``, as the adapter's install step chooses;
    there is no second read."""
    install = AsyncMock(return_value="none")
    with patch(INSTALL, new=install), patch(INSTALL_URL, return_value=None):
        facts = await ContextAssembler().gather_github_install_state(UID)
    assert facts == {"github_app_not_installed": DETAIL_APP_INSTALL_LINK_MISSING}
    assert install.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("state", OFF_NONE)
async def test_every_other_answer_writes_nothing(state):
    with patch(INSTALL, new=AsyncMock(return_value=state)), patch(INSTALL_URL, return_value=LINK):
        assert await ContextAssembler().gather_github_install_state(UID) == {}


@pytest.mark.asyncio
async def test_a_raise_writes_nothing_and_no_account_makes_no_read():
    install = AsyncMock(side_effect=RuntimeError("github down"))
    with patch(INSTALL, new=install):
        assert await ContextAssembler().gather_github_install_state(UID) == {}
        assert await ContextAssembler().gather_github_install_state(None) == {}
    assert install.await_count == 1


# ── the lines ───────────────────────────────────────────────────────────────────


def test_the_two_lines_exact_bytes():
    assert GITHUB_APP_NOT_INSTALLED_FLOOR_LINE == MAIN_LINE
    assert GITHUB_APP_INSTALL_LINK_MISSING_FLOOR_LINE == LINK_MISSING_LINE


def test_the_link_missing_line_names_no_settings_page_and_no_install_step():
    """CXO's 11-12 rule: never tell a person to install with no way to."""
    low = LINK_MISSING_LINE.lower()
    for word in ("settings", "integrations →", "install it in", "installed in", "press", "click"):
        assert word not in low, word
    assert "on our side" in low and "tell us" in low


@pytest.mark.parametrize("line", [MAIN_LINE, LINK_MISSING_LINE])
def test_each_line_is_one_line_names_no_repository_and_makes_no_promise(line):
    assert "\n" not in line and "/" not in line and " yet" not in line
    low = line.lower()
    for word in ("issue", "milestone", "label", "pull request", "create"):
        assert word not in low, word
    assert line.endswith("Don't offer GitHub work.")


@pytest.mark.parametrize(
    "detail,line",
    [
        (DETAIL_APP_NOT_INSTALLED, MAIN_LINE),
        (DETAIL_APP_INSTALL_LINK_MISSING, LINK_MISSING_LINE),
        (True, LINK_MISSING_LINE),
        ("something-else", LINK_MISSING_LINE),
    ],
)
def test_the_value_picks_the_line_and_the_floor_never_sees_both(detail, line):
    """Presence is the trigger. Any value but the plain not-installed constant gets the
    variant that points nowhere."""
    message = _render({"github_connected": True, "github_app_not_installed": detail})
    lines = message.split("\n")
    assert line in lines
    assert sum(1 for l in lines if l.startswith("- GitHub")) == 1
    assert "- GitHub: connected" not in message


# ── GUIDANCE: the install fact governs, and the repository is not read ──────────


@pytest.mark.asyncio
async def test_guidance_on_none_states_the_install_fact_and_reads_no_repository(service):
    ctx, install, default = await _guidance(service, "none")
    assert ctx["github_app_not_installed"] == DETAIL_APP_NOT_INSTALLED
    default.assert_not_awaited()  # a saved default exists in the stand-in store
    assert "github_default_repository" not in ctx
    message = _render(ctx, category="GUIDANCE")
    assert MAIN_LINE in message.split("\n")
    assert "GitHub repository:" not in message and "- GitHub: connected" not in message
    assert github_unavailable_by_context(ctx) is True


@pytest.mark.asyncio
async def test_guidance_on_some_keeps_the_repository_line(service):
    ctx, install, default = await _guidance(service, "some")
    assert default.await_count == 1
    message = _render(ctx, category="GUIDANCE")
    assert "- GitHub: connected" in message and f"- GitHub repository: {REPO}" in message
    assert MAIN_LINE not in message and LINK_MISSING_LINE not in message


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status,needs",
    [({"configured": False}, False), ({"configured": True}, True)],
    ids=["not-connected", "needs-reconnecting"],
)
async def test_guidance_makes_no_install_read_without_a_working_connection(service, status, needs):
    ctx, install, _ = await _guidance(service, "none", status=status, needs=needs)
    install.assert_not_awaited()
    assert "github_app_not_installed" not in ctx


@pytest.mark.asyncio
async def test_guidance_makes_no_install_read_on_a_failed_check(service):
    ctx, install, _ = await _guidance(
        service, "none", status={"configured": False, "check_failed": True}
    )
    install.assert_not_awaited()
    assert "github_app_not_installed" not in ctx


# ── STATUS: the line renders there, and only ``none`` moves a prompt ─────────────


@pytest.mark.asyncio
async def test_status_on_none_states_the_install_fact():
    ctx, install = await _status("none")
    assert install.await_count == 1
    assert ctx["github_app_not_installed"] == DETAIL_APP_NOT_INSTALLED
    assert MAIN_LINE in _render(ctx).split("\n")


@pytest.mark.asyncio
async def test_status_on_none_with_no_link_states_the_other_variant():
    ctx, _ = await _status("none", link=None)
    message = _render(ctx)
    assert LINK_MISSING_LINE in message.split("\n") and MAIN_LINE not in message


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status,needs",
    [({"configured": False}, False), ({"configured": True}, True)],
    ids=["not-connected", "needs-reconnecting"],
)
async def test_status_makes_no_install_read_without_a_working_connection(status, needs):
    ctx, install = await _status("none", status=status, needs=needs)
    install.assert_not_awaited()
    assert "github_app_not_installed" not in ctx


@pytest.mark.asyncio
@pytest.mark.parametrize("state", OFF_NONE)
async def test_off_none_the_status_context_and_message_are_what_they_were(state):
    """Arch's guard: only ``none`` may move a prompt. With the install read answering
    anything else, the STATUS context and its user-side message equal the ones built
    with no install read at all."""
    with_read, _ = await _status(state, failed=True)
    with patch.object(ContextAssembler, "gather_github_install_state", AsyncMock(return_value={})):
        without, _ = await _status(state, failed=True)
    assert _no_clock(with_read) == _no_clock(without)
    assert "github_app_not_installed" not in with_read
    a, b = dict(with_read), dict(without)
    for k in ("current_time", "current_date"):
        a.pop(k, None), b.pop(k, None)
    assert _render(a) == _render(b)


@pytest.mark.asyncio
@pytest.mark.parametrize("state", OFF_NONE)
async def test_off_none_the_guidance_context_and_message_are_what_they_were(service, state):
    with_read, _, _ = await _guidance(service, state)
    with patch.object(ContextAssembler, "gather_github_install_state", AsyncMock(return_value={})):
        without, _, _ = await _guidance(service, state)
    assert _no_clock(with_read) == _no_clock(without)
    a, b = _no_clock(with_read), _no_clock(without)
    assert _render(a, category="GUIDANCE") == _render(b, category="GUIDANCE")


# ── the one trigger: the failed reads are the same fact, not a second one ───────


@pytest.mark.asyncio
async def test_on_none_the_github_failed_reads_are_not_reported_a_second_time():
    """2417's rule through the one trigger. Web's served turn carried exactly these two
    flags and no cause."""
    ctx, _ = await _status("none", failed=True)
    assert ctx.get("milestones_source_failed") and ctx.get("github_activity_source_failed")
    assert github_unavailable_by_context(ctx) is True
    assert [e.flag for e in reported_failed_sources(ctx) if e.source == "github"] == []
    message = _render(ctx)
    assert MAIN_LINE in message.split("\n")


@pytest.mark.asyncio
async def test_on_unknown_the_failed_reads_stay_reported():
    """No install key is written, so the honest "couldn't check" lines stay."""
    ctx, _ = await _status("unknown", failed=True)
    assert "github_app_not_installed" not in ctx
    assert github_unavailable_by_context(ctx) is False
    reported = {e.flag for e in reported_failed_sources(ctx)}
    assert {"milestones_source_failed", "github_activity_source_failed"} <= reported


def test_the_trigger_is_true_only_with_a_connection_fact_present():
    assert github_unavailable_by_context({"github_app_not_installed": "app_not_installed"}) is False
    assert (
        github_unavailable_by_context(
            {"github_connected": True, "github_app_not_installed": "app_not_installed"}
        )
        is True
    )
    assert github_unavailable_by_context({"github_connected": True}) is False


def test_the_key_lives_in_four_service_files_only():
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[4]
    hits = subprocess.run(
        ["git", "grep", "-l", "github_app_not_installed", "--", "services", "web"],
        cwd=root,
        capture_output=True,
        text=True,
    ).stdout.split()
    assert sorted(hits) == [
        "services/intent/intent_service.py",
        "services/intent_service/context_assembler.py",
        "services/intent_service/conversational_floor.py",
        "services/intent_service/status_all_code.py",
    ]
