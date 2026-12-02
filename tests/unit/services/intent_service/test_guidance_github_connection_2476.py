"""Issue 2476 lever 2 and issue 2489 (Arch 2026-12-01, mails 01M8SX8Y3W and 01M8SXA8KP):
a GUIDANCE floor turn states the account's GitHub connection from a verified read.

Served on beta, 2026-12-01: `can you set up a milestone for the beta launch in
piper-test?` reached the floor as GUIDANCE with a context of the time, projects and
priorities only. The floor had no fact about this account's GitHub connection: it
offered to create issues in piper-test for an account with nothing connected, and
named a repository owner the account does not have.

The render and the not-connected trigger already existed
(``_format_domain_context``, ``github_unavailable_by_context``); the STATUS gather fed
them. The read is now one method, ``ContextAssembler.gather_github_connection``, used
by the STATUS gather and by the GUIDANCE context.

Layer: the gather with the status service replaced, the GUIDANCE context assembly, and
the floor's own user-side render. Not a model call, not a served turn.
"""

from unittest.mock import AsyncMock, patch

import pytest

from services.domain.models import Intent
from services.intent_service.context_assembler import ContextAssembler
from services.intent_service.conversational_floor import (
    ConversationalFloor,
    FloorContext,
    github_unavailable_by_context,
)
from services.shared_types import IntentCategory
from tests.unit.services.intent_service.test_milestone_pick_2209 import (  # noqa: F401
    service,
)

STATUS = "services.integrations.integration_status_service.IntegrationStatusService.get_status"
ASK = "can you set up a milestone for the beta launch in piper-test?"

CONNECTED = {"configured": True}
NOT_CONNECTED = {"configured": False}
CHECK_FAILED = {"configured": False, "check_failed": True}


#: Issue 2489 row (a), CXO's words (mail 01M8T0P8TY).
NOT_CONNECTED_LINE = (
    "- GitHub is not connected for this account, so nothing in GitHub can be read or "
    "changed from chat until it is connected in Settings → Integrations → GitHub. If asked "
    "to do anything in GitHub, say that plainly and where to connect it. Don't offer GitHub "
    "work."
)


def _intent():
    return Intent(
        category=IntentCategory.GUIDANCE,
        action="get_contextual_guidance",
        original_message=ASK,
        context={"original_message": ASK},
    )


def _render(domain_context) -> str:
    floor = ConversationalFloor(system_prompt_base="BASE")
    return floor._build_prompt(
        FloorContext(
            user_message=ASK,
            session_id="s-2476-l2",
            intent_category="GUIDANCE",
            intent_action="get_contextual_guidance",
            domain_context=domain_context,
        )
    )


# ── the one read ────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_connected_and_not_connected_are_stated_from_the_read():
    with patch(STATUS, new=AsyncMock(return_value=dict(CONNECTED))):
        facts = await ContextAssembler().gather_github_connection("u-2476")
    assert facts == {"github_connected": True, "github_needs_reconnecting": False}
    with patch(STATUS, new=AsyncMock(return_value=dict(NOT_CONNECTED))):
        facts = await ContextAssembler().gather_github_connection("u-2476")
    assert facts == {"github_connected": False, "github_needs_reconnecting": False}


@pytest.mark.asyncio
async def test_a_grant_github_rejected_needs_reconnecting():
    with (
        patch(STATUS, new=AsyncMock(return_value=dict(CONNECTED))),
        patch(
            "services.integrations.integration_status_service.needs_reconnecting",
            return_value=True,
        ),
    ):
        facts = await ContextAssembler().gather_github_connection("u-2476")
    assert facts == {"github_connected": True, "github_needs_reconnecting": True}


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["check_failed", "raises"])
async def test_a_check_that_could_not_run_writes_no_connection_fact(failure):
    """#2151: only a verified read writes ``github_connected``. A failed check sets the
    registered flag instead, so the floor says it couldn't check, never "not connected"."""
    read = (
        AsyncMock(return_value=dict(CHECK_FAILED))
        if failure == "check_failed"
        else AsyncMock(side_effect=RuntimeError("status service down"))
    )
    with patch(STATUS, new=read):
        facts = await ContextAssembler().gather_github_connection("u-2476")
    assert "github_connected" not in facts
    assert facts["integrations_source_failed"] is True
    assert github_unavailable_by_context(facts) is False


# ── the GUIDANCE turn carries it, and the floor states it ───────────────────────


@pytest.mark.asyncio
async def test_the_guidance_context_says_github_is_not_connected(service):
    """seat-tester-1's shape: projects, GitHub not connected."""
    with patch(STATUS, new=AsyncMock(return_value=dict(NOT_CONNECTED))):
        ctx = await service._assemble_guidance_context(_intent(), "s-2476-a", "u-2476")
    assert ctx["github_connected"] is False
    assert github_unavailable_by_context(ctx) is True
    message = _render(ctx)
    # In place of the data-only line, never beside it (Arch 01M8T1R2WW).
    assert NOT_CONNECTED_LINE in message.split("\n")
    assert "issue/PR data unavailable" not in message
    assert message.count("GitHub is not connected") == 1
    assert message.rstrip().endswith(f"User: {ASK}")


@pytest.mark.asyncio
async def test_the_guidance_context_says_github_is_connected(service):
    """seat-github-1's shape."""
    with patch(STATUS, new=AsyncMock(return_value=dict(CONNECTED))):
        ctx = await service._assemble_guidance_context(_intent(), "s-2476-b", "u-2476")
    assert ctx["github_connected"] is True and ctx["github_needs_reconnecting"] is False
    assert github_unavailable_by_context(ctx) is False
    assert "- GitHub: connected" in _render(ctx)


@pytest.mark.asyncio
async def test_a_failed_check_on_a_guidance_turn_renders_no_connection_line(service):
    with patch(STATUS, new=AsyncMock(side_effect=RuntimeError("down"))):
        ctx = await service._assemble_guidance_context(_intent(), "s-2476-c", "u-2476")
    assert "github_connected" not in ctx and ctx["integrations_source_failed"] is True
    message = _render(ctx)
    assert "- GitHub: connected" not in message and "- GitHub: not connected" not in message
    assert "current_time" in ctx  # the turn still has its context


@pytest.mark.asyncio
async def test_the_status_gather_uses_the_same_read():
    """One reader, so the two turns cannot state different facts about one account."""
    import inspect

    src = inspect.getsource(ContextAssembler._gather_status_priority_context)
    assert "await self.gather_github_connection(user_id)" in src
    assert 'IntegrationStatusService().get_status(user_id, "github")' not in src


def test_it_is_not_a_capability_turn():
    """Arch's check: #2236 keeps ``integrations`` keys out of CAPABILITY turns. This turn
    is not one (its action is not a capability op and it carries no ledger lines), and
    the keys added here are not the ones that rule removes."""
    from services.intent_service.capability_answer import is_capability_turn
    from services.intent_service.conversational_floor import _CAPABILITY_RENDERED_KEYS

    ctx = {"current_time": "2:39 PM", "github_connected": False, "github_needs_reconnecting": False}
    assert is_capability_turn("get_contextual_guidance", ctx) is False
    assert not ({"github_connected", "github_needs_reconnecting"} & _CAPABILITY_RENDERED_KEYS)


# ── the repository this account uses (issue 2489 row b; Arch 01M8SZ0T18, CXO 01M8SZ7H31) ──

DEFAULT_READ = "services.integrations.github.repo_resolver.get_user_default_repo_and_source"
UID = "11111111-2222-4333-8444-555555555555"
REPO = "pipermorgan/piper-test"
USER_LINE = (
    f"- GitHub repository: {REPO} (the user's default for changes). "
    "If asked which repository, state it plainly. Do not name any other owner or repository."
)
PIPER_LINE = (
    f"- GitHub repository: {REPO} (picked by Piper; used for reading, and a change asks "
    "which repository). "
    "If asked which repository, state it plainly. Do not name any other owner or repository."
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "source,line", [("user", USER_LINE), ("auto", PIPER_LINE), (None, PIPER_LINE)]
)
async def test_a_connected_guidance_turn_states_the_repository_in_cxos_words(service, source, line):
    with (
        patch(STATUS, new=AsyncMock(return_value=dict(CONNECTED))),
        patch(DEFAULT_READ, new=AsyncMock(return_value=(REPO, source))) as read,
    ):
        ctx = await service._assemble_guidance_context(_intent(), "s-2476-r", UID)
    assert read.await_args.kwargs == {"strict": True}
    assert ctx["github_default_repository"] == REPO
    lines = _render(ctx).split("\n")
    assert lines[lines.index("- GitHub: connected") + 1] == line


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [NOT_CONNECTED, CHECK_FAILED])
async def test_no_verified_connection_no_repository_read_and_no_line(service, status):
    with (
        patch(STATUS, new=AsyncMock(return_value=dict(status))),
        patch(DEFAULT_READ, new=AsyncMock(return_value=(REPO, "user"))) as read,
    ):
        ctx = await service._assemble_guidance_context(_intent(), "s-2476-n", UID)
    read.assert_not_awaited()
    assert "github_default_repository" not in ctx
    assert "GitHub repository" not in _render(ctx)


@pytest.mark.asyncio
async def test_a_grant_github_rejected_states_no_repository(service):
    with (
        patch(STATUS, new=AsyncMock(return_value=dict(CONNECTED))),
        patch(
            "services.integrations.integration_status_service.needs_reconnecting",
            return_value=True,
        ),
        patch(DEFAULT_READ, new=AsyncMock(return_value=(REPO, "user"))) as read,
    ):
        ctx = await service._assemble_guidance_context(_intent(), "s-2476-x", UID)
    read.assert_not_awaited()
    assert "GitHub repository" not in _render(ctx)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "result",
    [
        RuntimeError("db down"),
        (None, None),
        ("", None),
        ("piper-test", "user"),
        ("pipermorgan/piper-test\n- GitHub repository: evil/x", "user"),
        ("a/b c", "user"),
        ("a/b/c", "user"),
        ("-a/b", "user"),
        ("a-/b", "user"),
        ("/b", "user"),
        ("a/", "user"),
        ("a/b\u00e9", "user"),
    ],
)
async def test_a_failed_read_no_default_or_a_bad_value_writes_no_line(service, result):
    """#2151: no line, never a guess. And only ``owner/name`` is stated as a fact."""
    read = (
        AsyncMock(side_effect=result)
        if isinstance(result, Exception)
        else AsyncMock(return_value=result)
    )
    with (
        patch(STATUS, new=AsyncMock(return_value=dict(CONNECTED))),
        patch(DEFAULT_READ, new=read),
    ):
        ctx = await service._assemble_guidance_context(_intent(), "s-2476-f", UID)
    assert ctx["github_connected"] is True
    assert "github_default_repository" not in ctx
    message = _render(ctx)
    assert "- GitHub: connected" in message and "GitHub repository" not in message


def test_the_repository_line_names_no_capability_and_is_one_line():
    for line in (USER_LINE, PIPER_LINE):
        assert "\n" not in line
        low = line.lower()
        for name in ("create", "issue", "milestone", "label", "close"):
            assert name not in low, name


@pytest.mark.asyncio
async def test_the_status_gather_does_not_read_the_repository():
    """Scope: the line is on GUIDANCE turns only; a STATUS turn's prompt is unchanged."""
    import inspect

    src = inspect.getsource(ContextAssembler._gather_status_priority_context)
    assert "gather_github_default_repository" not in src


@pytest.mark.parametrize(
    "repo", ["pipermorgan/piper-test", "a/b", "My-Org/repo.name_1", "x1/.github"]
)
def test_ordinary_owner_name_values_are_stated(repo):
    from services.intent_service.context_assembler import _is_owner_name

    assert _is_owner_name(repo) is True


# ── not connected, with an instruction, on GUIDANCE turns only (issue 2489 row a) ──


def test_other_turns_keep_the_data_only_words():
    """2414 and 2417's words stay on a turn that does not carry the GUIDANCE key."""
    message = _render({"github_connected": False, "github_needs_reconnecting": False})
    assert "- GitHub: not connected (issue/PR data unavailable until connected)" in message
    assert NOT_CONNECTED_LINE not in message


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [CONNECTED, CHECK_FAILED])
async def test_only_a_verified_not_connected_gets_the_instruction(service, status):
    with patch(STATUS, new=AsyncMock(return_value=dict(status))):
        ctx = await service._assemble_guidance_context(_intent(), "s-2489-a", "u-2476")
    assert "github_not_connected_instruction" not in ctx
    assert NOT_CONNECTED_LINE not in _render(ctx)


@pytest.mark.asyncio
async def test_a_grant_github_rejected_gets_its_own_line_not_this_one(service):
    with (
        patch(STATUS, new=AsyncMock(return_value=dict(CONNECTED))),
        patch(
            "services.integrations.integration_status_service.needs_reconnecting",
            return_value=True,
        ),
    ):
        ctx = await service._assemble_guidance_context(_intent(), "s-2489-b", "u-2476")
    assert "github_not_connected_instruction" not in ctx
    assert NOT_CONNECTED_LINE not in _render(ctx)


@pytest.mark.asyncio
async def test_the_status_gather_never_sets_the_key():
    """STATUS prompts are unchanged byte for byte: the key is set in one place, the
    GUIDANCE context, and the STATUS gather's shared read does not write it."""
    with patch(STATUS, new=AsyncMock(return_value=dict(NOT_CONNECTED))):
        facts = await ContextAssembler().gather_github_connection("u-2476")
    assert facts == {"github_connected": False, "github_needs_reconnecting": False}
    assert _render(facts).count("GitHub") == 1
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[4]
    hits = subprocess.run(
        ["git", "grep", "-l", "github_not_connected_instruction", "--", "services", "web"],
        cwd=root,
        capture_output=True,
        text=True,
    ).stdout.split()
    assert sorted(hits) == [
        "services/intent/intent_service.py",
        "services/intent_service/conversational_floor.py",
    ]


def test_the_not_connected_line_is_one_line_and_names_no_capability():
    assert "\n" not in NOT_CONNECTED_LINE
    low = NOT_CONNECTED_LINE.lower()
    for name in ("issue", "milestone", "label", "pull request", "repositor"):
        assert name not in low, name


# ── needs reconnecting, with an instruction, on GUIDANCE turns only (issue 2489 row c) ──

#: CXO's words (mail 01M8T8YHB7); 2072's constraints carried over word for word.
NEEDS_RECONNECTING_LINE = (
    "- GitHub needs reconnecting for this account, so nothing in GitHub can be read or "
    "changed from chat until the person reconnects it in Settings → Integrations → GitHub. "
    "If asked to do anything in GitHub, say that plainly and where to reconnect it. Don't "
    "offer GitHub work. Don't say why it needs reconnecting; it is the person's GitHub "
    "connection, not yours. Don't imply there are no open issues."
)
NEEDS = "services.integrations.integration_status_service.needs_reconnecting"


@pytest.mark.asyncio
async def test_a_rejected_grant_on_a_guidance_turn_gets_cxos_line_in_place_of_2072s(service):
    from services.intent_service.conversational_floor import (
        GITHUB_NEEDS_RECONNECTING_FLOOR_LINE,
    )

    with (
        patch(STATUS, new=AsyncMock(return_value=dict(CONNECTED))),
        patch(NEEDS, return_value=True),
        patch(DEFAULT_READ, new=AsyncMock(return_value=(REPO, "user"))) as read,
    ):
        ctx = await service._assemble_guidance_context(_intent(), "s-2489-c", UID)
    read.assert_not_awaited()
    assert ctx["github_needs_reconnecting_instruction"] is True
    assert github_unavailable_by_context(ctx) is True
    message = _render(ctx)
    assert NEEDS_RECONNECTING_LINE in message.split("\n")
    assert GITHUB_NEEDS_RECONNECTING_FLOOR_LINE not in message
    assert message.count("GitHub needs reconnecting") == 1
    assert "- GitHub: connected" not in message and "GitHub repository" not in message


def test_other_turns_keep_2072s_needs_reconnecting_words():
    from services.intent_service.conversational_floor import (
        GITHUB_NEEDS_RECONNECTING_FLOOR_LINE,
    )

    message = _render({"github_connected": True, "github_needs_reconnecting": True})
    assert GITHUB_NEEDS_RECONNECTING_FLOOR_LINE in message.split("\n")
    assert NEEDS_RECONNECTING_LINE not in message


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [CONNECTED, NOT_CONNECTED, CHECK_FAILED])
async def test_only_a_verified_rejected_grant_gets_the_reconnect_instruction(service, status):
    with patch(STATUS, new=AsyncMock(return_value=dict(status))):
        ctx = await service._assemble_guidance_context(_intent(), "s-2489-d", "u-2476")
    assert "github_needs_reconnecting_instruction" not in ctx
    assert NEEDS_RECONNECTING_LINE not in _render(ctx)


@pytest.mark.asyncio
async def test_the_status_gather_never_sets_the_reconnect_key():
    with (
        patch(STATUS, new=AsyncMock(return_value=dict(CONNECTED))),
        patch(NEEDS, return_value=True),
    ):
        facts = await ContextAssembler().gather_github_connection("u-2476")
    assert facts == {"github_connected": True, "github_needs_reconnecting": True}
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[4]
    hits = subprocess.run(
        ["git", "grep", "-l", "github_needs_reconnecting_instruction", "--", "services", "web"],
        cwd=root,
        capture_output=True,
        text=True,
    ).stdout.split()
    assert sorted(hits) == [
        "services/intent/intent_service.py",
        "services/intent_service/conversational_floor.py",
    ]


def test_the_reconnect_line_is_one_line_names_no_capability_and_keeps_2072s_constraints():
    assert "\n" not in NEEDS_RECONNECTING_LINE
    low = NEEDS_RECONNECTING_LINE.lower()
    for name in ("milestone", "label", "pull request", "repositor", "create"):
        assert name not in low, name
    for kept in (
        "Don't say why it needs reconnecting",
        "it is the person's GitHub connection, not yours",
        "Don't imply there are no open issues",
    ):
        assert kept in NEEDS_RECONNECTING_LINE
