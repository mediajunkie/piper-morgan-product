"""
Tests for #862: Conversational handler — "link repo to project".

Tests pre-classifier pattern detection and handler behavior for
repository management operations (link, unlink, list).
"""

from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.domain.models import Intent
from services.intent_service.canonical_handlers import CanonicalHandlers
from services.intent_service.pre_classifier import PreClassifier
from services.shared_types import IntentCategory

pytestmark = pytest.mark.unit

# Patch paths — imports are local inside _handle_repo_management,
# so we patch the source modules.
_PATCH_SESSION_FACTORY = "services.database.session_factory.AsyncSessionFactory"
_PATCH_PROJECT_REPO = "services.database.repositories.ProjectRepository"
_PATCH_REPO_REPO = "services.database.repositories.RepositoryRepository"


def _mock_session_factory():
    """Create an async context manager mock for AsyncSessionFactory.session_scope."""
    mock_session = AsyncMock()

    @asynccontextmanager
    async def _session_scope():
        yield mock_session

    mock_factory = MagicMock()
    mock_factory.session_scope = _session_scope
    return mock_factory, mock_session


# ---------------------------------------------------------------------------
# Pre-classifier pattern tests
# ---------------------------------------------------------------------------


class TestRepoManagementPatterns:
    """Test REPO_MANAGEMENT_PATTERNS matching in pre_classifier.

    #1595 Phase 3, rule-10-licensed deletion (2026-10-09): REPO_MANAGEMENT_
    PATTERNS is now PARTIAL -- 5 of 9 literals deleted, 4 SURVIVE (the
    bare "repo(sitory)" forms + both list forms). The owner/repo-form
    literals (link/connect/add "owner/repo" directly) and "connect ...
    repo(sitory) to" are gone."""

    @pytest.mark.parametrize(
        "message",
        [
            "link repo to Piper Morgan",
            "add my repo to Piper Morgan",
        ],
    )
    def test_link_patterns_detected(self, message: str):
        """Test that the surviving bare-repo(sitory) link/add literals still
        route to PORTFOLIO/manage_repos."""
        result = PreClassifier.pre_classify(message)

        assert result is not None, f"'{message}' should match a pattern"
        assert (
            result.category == IntentCategory.PORTFOLIO
        ), f"'{message}' should route to PORTFOLIO, got {result.category}"
        assert result.action == "manage_repos"

    @pytest.mark.parametrize(
        "message",
        [
            "link mediajunkie/piper-morgan to my project",
            "connect mediajunkie/piper-morgan to project",
            "add mediajunkie/piper-morgan to my project",
        ],
    )
    def test_owner_repo_form_now_unclaimed(self, message: str):
        """The owner/repo-form link/connect/add literals are deleted (3 of
        the 5 non-survivors) -- each phrase's own corpus-equivalent row
        (REPO_MANAGEMENT_PATTERNS' own ledger entry: "link mediajunkie/
        test-piper-morgan to the project" / "connect octocat/hello-world
        to the project" / "add octocat/hello-world to the project") passes
        via the mis-serve escape: the pattern's own claim (manage_repos)
        disagreed with the ruled destination (link_repo), and a frozen
        N=10 surface-2 probe shows no WRITE/DESTRUCTIVE op in any sample --
        link_repo has no flip_group/live token in the current flag, so
        there is no live Inversion route to assert here; declining cleanly
        (confirmed empirically, no reabsorption) is the whole proof."""
        result = PreClassifier.pre_classify(message)
        assert result is None, (
            "REPO_MANAGEMENT_PATTERNS' owner/repo-form literals are deleted — "
            f"surface 1 should decline (got {result!r})"
        )

    @pytest.mark.asyncio
    async def test_connect_repo_form_routes_via_inversion(self, monkeypatch):
        """ "connect my repository to Piper Morgan" matched the deleted
        `\\bconnect\\s+(?:(?:my|the|a)\\s+)?(?:repo(?:sitory)?)\\s+(?:to\\s+)\\b`
        literal. Cites REPO_MANAGEMENT_PATTERNS' own corpus row "connect my
        repository to the project" (MISMATCH, but the router's own route
        get_contextual_guidance is live via the read_canonical group — the
        consult owns this phrase). Converted to the decline+inversion-routes
        idiom."""
        from tests.unit.services.intent_service._inversion_pin_helper import (
            assert_inversion_routes,
        )

        message = "connect my repository to Piper Morgan"
        result = PreClassifier.pre_classify(message)
        # 2026-10-10 (#1973-shape restore, Lead): the literal is back
        # (WRITE row that fails (a) and cannot take (b) under rule 4), so
        # surface 1 claims manage_repos again; the Inversion routing below is
        # unchanged and still pinned.
        assert result is not None and result.action == "manage_repos", (
            "REPO_MANAGEMENT_PATTERNS' 'connect ... repo(sitory) to' literal is restored — "
            f"surface 1 should claim manage_repos (got {result!r})"
        )
        await assert_inversion_routes(
            monkeypatch,
            message,
            live_categories="read_canonical",
            expected_action="get_contextual_guidance",
        )

    @pytest.mark.parametrize(
        "message",
        [
            "unlink my repository",
            "remove the repo from my project",
            "disconnect my repository",
        ],
    )
    def test_unlink_patterns_detected(self, message: str):
        """Test that unlink/remove/disconnect patterns route to
        PORTFOLIO/unlink_repo (#1926 / Arch's 2026-10-04 re-point, §1):
        REPO_UNLINK_PATTERNS now claims these literals (moved out of
        REPO_MANAGEMENT_PATTERNS), so the turn reaches the DESTRUCTIVE
        rail's #1190 confirm instead of the unconfirmed manage_repos
        canonical branch. Was action == 'manage_repos' before the
        re-point."""
        result = PreClassifier.pre_classify(message)

        assert result is not None, f"'{message}' should match a pattern"
        assert (
            result.category == IntentCategory.PORTFOLIO
        ), f"'{message}' should route to PORTFOLIO, got {result.category}"
        assert result.action == "unlink_repo"

    @pytest.mark.parametrize(
        "message",
        [
            "which repos are linked",
        ],
    )
    def test_list_patterns_detected(self, message: str):
        """Test that the surviving "which repos are linked/connected"
        literal still routes to PORTFOLIO/manage_repos.

        #1595 Phase 3, rule-10-licensed deletion (2026-10-09, second
        pass): "show my linked repos" (the "show/list/view/which repos"
        form) is deleted — see test_show_my_linked_repos_routes_via_inversion
        below."""
        result = PreClassifier.pre_classify(message)

        assert result is not None, f"'{message}' should match a pattern"
        assert (
            result.category == IntentCategory.PORTFOLIO
        ), f"'{message}' should route to PORTFOLIO, got {result.category}"
        assert result.action == "manage_repos"

    @pytest.mark.asyncio
    async def test_show_my_linked_repos_routes_via_inversion(self, monkeypatch):
        """ "show my linked repos" matched the deleted
        `\\b(?:show|list|view|which)\\s+(?:(?:my|the)\\s+)?(?:linked\\s+)?
        repos\\b` literal (second pass, 2026-10-09). Cites
        REPO_MANAGEMENT_PATTERNS' own corpus row "list my repos on
        github" (MATCH, live via the read_portfolio group — list_repos'
        own rail entry). Converted to the decline+inversion-routes
        idiom."""
        from tests.unit.services.intent_service._inversion_pin_helper import (
            assert_inversion_routes,
        )

        message = "show my linked repos"
        result = PreClassifier.pre_classify(message)
        assert result is None, (
            "REPO_MANAGEMENT_PATTERNS' 'show/list/view/which repos' literal is "
            f"deleted — surface 1 should decline (got {result!r})"
        )
        await assert_inversion_routes(
            monkeypatch,
            message,
            live_categories="read_portfolio",
            expected_action="list_repos",
        )

    @pytest.mark.asyncio
    async def test_show_project_repositories_routes_via_inversion(self, monkeypatch):
        """ "show project repositories" matched the deleted
        `\\bshow\\s+(?:project\\s+)?repositories\\b` literal. Cites
        REPO_MANAGEMENT_PATTERNS' own corpus row "can you show project
        repositories for this account" (MATCH, expected action live via
        the read_portfolio group — list_repos' own rail entry). Converted
        to the decline+inversion-routes idiom."""
        from tests.unit.services.intent_service._inversion_pin_helper import (
            assert_inversion_routes,
        )

        message = "show project repositories"
        result = PreClassifier.pre_classify(message)
        assert result is None, (
            "REPO_MANAGEMENT_PATTERNS' 'show ... repositories' literal is deleted — "
            f"surface 1 should decline (got {result!r})"
        )
        await assert_inversion_routes(
            monkeypatch,
            message,
            live_categories="read_portfolio",
            expected_action="list_repos",
        )

    def test_not_false_positive_report(self):
        """'report on the repo' should NOT match repo management patterns."""
        result = PreClassifier.pre_classify("I need to report on the repo metrics")

        # Should either not match at all, or match something other than manage_repos
        if result is not None:
            assert (
                result.action != "manage_repos"
            ), "Generic 'repo' mention should not trigger repo management"

    def test_multi_intent_includes_manage_repos(self):
        """Multi-intent detection also picks up manage_repos.

        #1595 Phase 3, rule-10-licensed deletion (2026-10-09): the owner/
        repo-form literal ("link mediajunkie/piper-morgan to Piper
        Morgan") is deleted (same shape as
        test_owner_repo_form_now_unclaimed above — confirmed empirically,
        `detect_multiple_intents` now returns 0 intents for it). Swapped
        to "link repo to Piper Morgan" (the surviving bare-repo(sitory)
        literal), proving the same point: manage_repos is still reachable
        via the multi-intent surface."""
        result = PreClassifier.detect_multiple_intents("link repo to Piper Morgan")
        actions = [i.action for i in result.intents]
        assert "manage_repos" in actions


# ---------------------------------------------------------------------------
# Handler dispatch test
# ---------------------------------------------------------------------------


class TestRepoManagementHandlerRouting:
    """Test that portfolio handler delegates manage_repos to _handle_repo_management."""

    @pytest.fixture
    def handler(self):
        return CanonicalHandlers()

    @pytest.mark.asyncio
    async def test_portfolio_delegates_manage_repos(self, handler):
        """manage_repos action should dispatch to _handle_repo_management."""
        intent = Intent(
            category=IntentCategory.PORTFOLIO,
            action="manage_repos",
            confidence=1.0,
            context={"original_message": "link my repo"},
        )

        with patch.object(handler, "_handle_repo_management", new_callable=AsyncMock) as mock_rm:
            mock_rm.return_value = {
                "message": "ok",
                "intent": {"category": "portfolio"},
            }
            await handler.handle(intent, session_id="test-session", user_id="u1")
            mock_rm.assert_called_once()


# ---------------------------------------------------------------------------
# Handler logic tests
# ---------------------------------------------------------------------------


def _make_intent(message: str) -> Intent:
    """Helper to create a PORTFOLIO/manage_repos intent."""
    return Intent(
        category=IntentCategory.PORTFOLIO,
        action="manage_repos",
        confidence=1.0,
        context={"original_message": message},
    )


def _mock_project(name="Piper Morgan", project_id="proj-1", owner_id="u1"):
    """Create a mock domain project."""
    p = MagicMock()
    p.id = project_id
    p.name = name
    p.owner_id = owner_id
    return p


def _mock_repo(
    full_name="mediajunkie/piper-morgan",
    repo_id="repo-1",
    provider="github",
    owner_id="u1",
):
    """Create a mock domain repository."""
    r = MagicMock()
    r.id = repo_id
    r.full_name = full_name
    r.provider = provider
    r.owner_id = owner_id
    r.display_name = full_name.split("/")[-1]
    r.url = f"https://github.com/{full_name}"
    return r


def _mock_project_link(project_id="proj-1"):
    """Create a mock project link."""
    link = MagicMock()
    link.project_id = project_id
    return link


class TestRepoManagementHandler:
    """Test _handle_repo_management for link, unlink, and list operations."""

    @pytest.fixture
    def handler(self):
        return CanonicalHandlers()

    # --- Authentication ---

    @pytest.mark.asyncio
    async def test_no_user_returns_sign_in_message(self, handler):
        """No user_id → sign-in prompt."""
        intent = _make_intent("link mediajunkie/piper-morgan to project")
        result = await handler._handle_repo_management(intent, "sess", user_id=None)

        assert "sign in" in result["message"].lower()
        assert result["requires_clarification"] is False

    # --- Link operation ---

    @pytest.mark.asyncio
    async def test_link_needs_clarification_no_repo(self, handler):
        """'link repo to project' without owner/repo → asks for repo name."""
        # #2057: the legacy manage_repos branch hands this to its rail op,
        # which calls the hoisted method directly; tested there.
        # Issue 2526 (2026-12-05; was: the handler's own "…in owner/repo format" line,
        # asked with no carrier, so the answer went nowhere). The branch now arms CXO's
        # which-repository question for the found project, as the held ask does.
        from types import SimpleNamespace
        from unittest.mock import MagicMock

        intent = _make_intent("link my repo to Piper Morgan")
        offers = MagicMock()

        async def _found(name, user_id):
            return SimpleNamespace(id="proj-pm", name="Piper Morgan")

        with patch("services.intent_service.link_repo_ask.find_link_project", new=_found):
            result = await handler._handle_link_repo(
                intent,
                "sess",
                user_id="u1",
                intent_service=SimpleNamespace(workflow_offer_service=offers),
            )

        assert result["requires_clarification"] is True
        assert result["message"] == (
            "Which repository should I link to Piper Morgan? Say it as owner/name."
        )
        offers.set_pending_offer.assert_called_once()
        assert offers.set_pending_offer.call_args.args[0] == "sess"

    @pytest.mark.asyncio
    async def test_link_without_project_falls_to_list(self, handler):
        """'link owner/repo' without 'to <project>' falls through to list."""
        intent = _make_intent("link mediajunkie/piper-morgan")

        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
            patch(_PATCH_PROJECT_REPO),
        ):
            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.list_by_owner.return_value = []

            result = await handler._handle_repo_management(intent, "sess", user_id="u1")

        # Falls through to list since "link X" without "to Y" doesn't match link patterns
        assert result["requires_clarification"] is False

    @pytest.mark.asyncio
    async def test_link_success(self, handler):
        """Full link flow: project found, repo created, link established."""
        # #2057: the legacy manage_repos branch hands this to its rail op,
        # which calls the hoisted method directly; tested there.
        intent = _make_intent("link mediajunkie/piper-morgan to Piper Morgan")

        mock_project = _mock_project()
        mock_repo = _mock_repo()
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = mock_project

            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.get_by_full_name.return_value = None  # new repo
            mock_repo_repo.create_repository.return_value = mock_repo
            mock_repo_repo.get_project_links.return_value = []  # not linked yet
            mock_repo_repo.link_to_project.return_value = MagicMock()

            result = await handler._handle_link_repo(intent, "sess", user_id="u1")

        assert (
            result["message"] == "Linked mediajunkie/piper-morgan to Piper Morgan."
        )  # CXO 11-06 17:52
        assert "linked" in result["message"].lower()
        assert result["requires_clarification"] is False
        assert result["intent"]["action"] == "link_repo"

    @pytest.mark.asyncio
    async def test_link_project_not_found(self, handler):
        """Link with nonexistent project → project not found message."""
        # #2057: the legacy manage_repos branch hands this to its rail op,
        # which calls the hoisted method directly; tested there.
        intent = _make_intent("link mediajunkie/piper-morgan to Nonexistent Project")

        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO),
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = None  # not found

            result = await handler._handle_link_repo(intent, "sess", user_id="u1")

        assert "couldn't find" in result["message"].lower()
        assert result["intent"]["context"]["error"] == "project_not_found"

    @pytest.mark.asyncio
    async def test_link_already_linked(self, handler):
        """Linking a repo that's already linked → informative message."""
        # #2057: the legacy manage_repos branch hands this to its rail op,
        # which calls the hoisted method directly; tested there.
        intent = _make_intent("link mediajunkie/piper-morgan to Piper Morgan")

        mock_project = _mock_project()
        mock_repo = _mock_repo()
        existing_link = _mock_project_link(project_id="proj-1")
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = mock_project

            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.get_by_full_name.return_value = mock_repo
            mock_repo_repo.get_project_links.return_value = [existing_link]

            result = await handler._handle_link_repo(intent, "sess", user_id="u1")

        assert "already linked" in result["message"].lower()
        assert result["intent"]["context"]["status"] == "already_linked"

    # --- Unlink operation ---

    @pytest.mark.asyncio
    async def test_unlink_success(self, handler):
        """Unlink operation removes repo-project link."""
        # #2057: the legacy manage_repos branch hands this to its rail op,
        # which calls the hoisted method directly; tested there.
        intent = _make_intent("unlink mediajunkie/piper-morgan from Piper Morgan")

        mock_project = _mock_project()
        mock_repo = _mock_repo()
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = mock_project

            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.get_by_full_name.return_value = mock_repo
            mock_repo_repo.unlink_from_project.return_value = True

            result = await handler._handle_unlink_repo(intent, "sess", user_id="u1")

        assert "unlinked" in result["message"].lower()
        assert result["intent"]["action"] == "unlink_repo"

    @pytest.mark.asyncio
    async def test_unlink_missing_entities(self, handler):
        """Unlink without specifying both repo and project → clarification."""
        # #2057: the legacy manage_repos branch hands this to its rail op,
        # which calls the hoisted method directly; tested there.
        intent = _make_intent("unlink the repo")

        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO),
            patch(_PATCH_REPO_REPO),
        ):
            result = await handler._handle_unlink_repo(intent, "sess", user_id="u1")

        assert result["requires_clarification"] is True
        assert "owner/repo" in result["message"]

    # --- List operation ---

    @pytest.mark.asyncio
    async def test_list_repos_for_project(self, handler):
        """List repos for a specific project returns formatted list."""
        intent = _make_intent("show repos for Piper Morgan")

        mock_project = _mock_project()
        repo1 = _mock_repo(full_name="mediajunkie/piper-morgan")
        repo2 = _mock_repo(full_name="mediajunkie/other-repo", repo_id="repo-2", provider="gitlab")
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = mock_project

            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.list_by_project.return_value = [repo1, repo2]

            result = await handler._handle_repo_management(intent, "sess", user_id="u1")

        assert "2 linked repositories" in result["message"]
        assert "mediajunkie/piper-morgan" in result["message"]
        assert "mediajunkie/other-repo" in result["message"]
        assert result["intent"]["context"]["repo_count"] == 2

    @pytest.mark.asyncio
    async def test_list_all_repos(self, handler):
        """List all user's repos when no project specified."""
        intent = _make_intent("show my repos")

        repo1 = _mock_repo()
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
            patch(_PATCH_PROJECT_REPO),
        ):
            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.list_by_owner.return_value = [repo1]

            result = await handler._handle_repo_management(intent, "sess", user_id="u1")

        assert "1 registered repository" in result["message"]
        assert result["intent"]["action"] == "list_repos"

    @pytest.mark.asyncio
    async def test_list_empty_repos(self, handler):
        """List repos when user has none → helpful suggestion."""
        intent = _make_intent("show my repos")

        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
            patch(_PATCH_PROJECT_REPO),
        ):
            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.list_by_owner.return_value = []

            result = await handler._handle_repo_management(intent, "sess", user_id="u1")

        assert "don't have any" in result["message"].lower()
        assert "link" in result["message"].lower()


# ---------------------------------------------------------------------------
# list_repos not-found fallback (CXO rule, 2026-10-05:
# mailboxes/lead/inbox/rule-cxo-to-lead-cc-arch-list-repos-not-found-keeps-
# the-lookup-answer-with-all-your-repos-corpus-rows-too-2026-10-05.md §2/§5)
# ---------------------------------------------------------------------------


class TestListReposNotFoundFallback:
    """Not-found for a named project must still answer the underlying list
    ask, never dead-end on a bare "couldn't find" — and must echo the
    project name back in the casing the user typed it in."""

    @pytest.fixture
    def handler(self):
        return CanonicalHandlers()

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "message",
        [
            "list my repos on github",
            "show all of my repos",
        ],
    )
    async def test_github_and_repos_phrasings_fall_back_to_full_list(self, handler, message):
        """'github'/'repos' get misread as a project name by the extraction
        regex; since no such project exists, the not-found must still
        answer the list ask with the user's actual repos."""
        intent = _make_intent(message)
        repo1 = _mock_repo()
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = None  # not found

            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.list_by_owner.return_value = [repo1]

            result = await handler._handle_repo_management(intent, "sess", user_id="u1")

        assert "couldn't find a project called" in result["message"].lower()
        assert "mediajunkie/piper-morgan" in result["message"]
        assert "?" not in result["message"]

    @pytest.mark.asyncio
    async def test_not_found_with_repos_answers_the_list_ask(self, handler):
        """'show repos for Atlas' with no Atlas project still returns the
        full repo list, prefaced with the honest not-found — and the
        preface says "all" so the list doesn't read as Atlas's repos."""
        intent = _make_intent("show repos for Atlas")
        repo1 = _mock_repo()
        repo2 = _mock_repo(full_name="mediajunkie/piper-morgan-product", repo_id="repo-2")
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = None  # no Atlas

            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.list_by_owner.return_value = [repo1, repo2]

            result = await handler._handle_repo_management(intent, "sess", user_id="u1")

        assert "couldn't find a project called 'atlas'" in result["message"].lower()
        assert "Here are all 2 of your registered repositories:" in result["message"]
        assert "mediajunkie/piper-morgan" in result["message"]
        assert "mediajunkie/piper-morgan-product" in result["message"]
        assert "?" not in result["message"]

    @pytest.mark.asyncio
    async def test_not_found_with_exactly_one_repo_says_only_not_all_1(self, handler):
        """CXO 2026-10-05: with a single registered repo the n>=2 copy read
        'Here are all 1 of your registered repository:' — ungrammatical and
        'all 1' looks like a bug. n=1 says 'only'; n>=2 is unchanged."""
        intent = _make_intent("show repos for Atlas")
        repo1 = _mock_repo()
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = None  # no Atlas

            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.list_by_owner.return_value = [repo1]

            result = await handler._handle_repo_management(intent, "sess", user_id="u1")

        assert "The only repository you have registered is:" in result["message"]
        assert "all 1" not in result["message"]
        assert "mediajunkie/piper-morgan" in result["message"]
        assert "?" not in result["message"]

    @pytest.mark.asyncio
    async def test_not_found_with_zero_repos_returns_the_zero_repos_string(self, handler):
        """Not-found AND zero registered repos → the exact zero-repos
        fallback string, not the list-shaped preface."""
        intent = _make_intent("show repos for Atlas")
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = None  # no Atlas

            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.list_by_owner.return_value = []

            result = await handler._handle_repo_management(intent, "sess", user_id="u1")

        assert result["message"] == (
            "I couldn't find a project called 'Atlas', and you don't have "
            "any registered repositories yet. You can register one by "
            "saying 'link owner/repo to [project]'."
        )
        assert "?" not in result["message"]

    @pytest.mark.asyncio
    async def test_not_found_echoes_original_casing(self, handler):
        """'show repos for Piper Morgan' (project not found) must echo back
        'Piper Morgan' as typed, not the lowercased lookup form."""
        intent = _make_intent("show repos for Piper Morgan")
        repo1 = _mock_repo()
        mock_factory, _ = _mock_session_factory()

        with (
            patch(_PATCH_SESSION_FACTORY, mock_factory),
            patch(_PATCH_PROJECT_REPO) as MockProjRepo,
            patch(_PATCH_REPO_REPO) as MockRepoRepo,
        ):
            mock_proj_repo = AsyncMock()
            MockProjRepo.return_value = mock_proj_repo
            mock_proj_repo.find_by_name.return_value = None  # not found

            mock_repo_repo = AsyncMock()
            MockRepoRepo.return_value = mock_repo_repo
            mock_repo_repo.list_by_owner.return_value = [repo1]

            result = await handler._handle_repo_management(intent, "sess", user_id="u1")

        assert "'Piper Morgan'" in result["message"]
        assert "'piper morgan'" not in result["message"]
        assert "?" not in result["message"]


# ---------------------------------------------------------------------------
# Helper tests
# ---------------------------------------------------------------------------


class TestCleanTrailingWords:
    """Test _clean_trailing_words static method."""

    def test_removes_please(self):
        assert CanonicalHandlers._clean_trailing_words("Piper Morgan please") == "Piper Morgan"

    def test_removes_now(self):
        assert CanonicalHandlers._clean_trailing_words("Piper Morgan now") == "Piper Morgan"

    def test_leaves_clean_name(self):
        assert CanonicalHandlers._clean_trailing_words("Piper Morgan") == "Piper Morgan"

    def test_handles_empty(self):
        assert CanonicalHandlers._clean_trailing_words("") == ""

    def test_handles_none(self):
        assert CanonicalHandlers._clean_trailing_words(None) is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,rail",
    [
        ("link mediajunkie/piper-morgan to Piper Morgan", "link_repo"),
        ("unlink mediajunkie/piper-morgan from Piper Morgan", "unlink_repo"),
    ],
)
async def test_legacy_link_unlink_hand_off_to_the_rail_2057(message, rail):
    """#2057: the legacy branch writes nothing; it names the rail op (the
    #1509 consent gate / #1190 confirm decide there)."""
    from services.intent_service.adopted_category_reads_only import RAIL_DISPATCH_KEY

    handler = CanonicalHandlers()
    with (
        patch.object(handler, "_handle_link_repo", AsyncMock(side_effect=AssertionError)),
        patch.object(handler, "_handle_unlink_repo", AsyncMock(side_effect=AssertionError)),
    ):
        result = await handler._handle_repo_management(_make_intent(message), "sess", user_id="u1")
    assert result[RAIL_DISPATCH_KEY] == rail
