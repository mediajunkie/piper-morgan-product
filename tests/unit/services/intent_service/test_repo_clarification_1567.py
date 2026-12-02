"""#1567 — repo clarification binds, and natural repo phrasing extracts.

PM's transcript (2026-08-10, the #1411 retest): after "Cannot update issue:
repository not specified. Please specify which repository." PM answered
"change the title of issue 108 in the test-Piper-Morgan repository" — and got
the SAME refusal. Only the compressed owner/name form worked. This file pins
the fixed transcript shape end-to-end plus the two mechanisms:

1. **The question BINDS**: the update/close repository dead-end now arms the
   #846/#1190 action-agnostic carrier (kind ``issue_repo_question``); the next
   turn's answer — bare ``owner/name``, bare repo name resolved against the
   user's actual repos, natural phrasing, or a same-operation re-statement —
   slot-fills the ORIGINAL intent and the operation proceeds. Unrelated
   commands mid-ask still route (off-intent abandons via the pop; the #1631
   prose/command discrimination is inherited at the generic seam).

2. **Natural phrasing extracts from the ORIGINAL ask**: "in the
   test-Piper-Morgan repository" (bare name, mixed case) resolves and
   short-circuits the question entirely; "in my default repository" stays the
   #1411 resolver's business (never read as a repo literally named
   "default"); a slot-filled title never swallows the routing clause.

Layer honesty (m-43): extraction/resolution units are pure; handler-level
tests drive the REAL ``_handle_update_issue`` / ``_handle_close_issue_query``
with the router, resolver, and repo-search patched at their seams; the
transcript classes drive the REAL ``process_intent`` with an EXPLOSIVE LLM
(PM's sentences resolve deterministically) and GitHub patched at the API
boundary only.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentService
from services.intent_service.classifier import IntentClassifier
from services.intent_service.repo_clarification import (
    REPO_QUESTION_KIND,
    RepoNameResolution,
    extract_natural_repo_name,
    extract_repo_answer,
    handle_repo_question_turn,
    resolve_repo_name,
    strip_trailing_repo_clause,
)
from services.shared_types import IntentCategory

ROUTER = "services.integrations.github.github_integration_router.GitHubIntegrationRouter"
RESOLVER = "services.integrations.github.repo_resolver"
REPO_CLAR = "services.intent_service.repo_clarification"
ADAPTER = "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter"

_USER = "3f7b8a52-1567-4b00-9e00-000000001567"  # valid UUID
_FULL = "mediajunkie/test-piper-morgan"

# PM's literal follow-up phrasing (the turn that used to re-refuse).
PM_NATURAL_ANSWER = "in the test-Piper-Morgan repository"
PM_RESTATEMENT = "change the title of issue 108 in the test-Piper-Morgan repository"
ASK_NO_REPO = "change the title of issue #108 to Testing"


class _ExplosiveLLM:
    def __getattr__(self, name):
        raise AssertionError(
            f"LLM boundary touched ({name}) — these turns resolve deterministically"
        )


@pytest.fixture
def service():
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            clf = IntentClassifier(llm_service=_ExplosiveLLM())
            return IntentService(intent_classifier=clf)


def _pending(service, sid):
    return service.workflow_offer_service._pending_offers.get(sid)


def _update_intent(message: str) -> Intent:
    return Intent(
        category=IntentCategory.EXECUTION,
        action="update_issue",
        original_message=message,
        confidence=1.0,
        context={"original_message": message, "user_id": _USER},
    )


def _resolver_unresolved():
    from services.integrations.github.repo_resolver import UnresolvedRepoError

    return patch(f"{RESOLVER}.resolve_repo", new=AsyncMock(side_effect=UnresolvedRepoError()))


def _repos_result(*full_names):
    return MagicMock(
        degradation=None,
        repositories=[{"name": fn.split("/", 1)[1], "full_name": fn} for fn in full_names],
    )


def _adapter_with(*full_names):
    instance = MagicMock()
    instance.search_user_repositories = AsyncMock(return_value=_repos_result(*full_names))
    # Issue 2492: the answer turn now runs the update's own write ask, which makes the
    # GitHub App write-target check (#2379) through this same adapter class. For these
    # tests the write may go ahead; the check is pinned in its own file.
    instance.app_write_refusal = AsyncMock(return_value=None)
    return patch(f"{ADAPTER}", return_value=instance)


def _no_default():
    return patch(f"{RESOLVER}.get_user_default_repo", new=AsyncMock(return_value=None))


# ---------------------------------------------------------------------------
# Extraction units — natural phrasing
# ---------------------------------------------------------------------------


class TestNaturalRepoNameExtraction:
    def test_pm_phrase_extracts_the_bare_name(self):
        assert extract_natural_repo_name(PM_RESTATEMENT) == "test-Piper-Morgan"

    def test_fragment_answer_extracts(self):
        assert extract_natural_repo_name(PM_NATURAL_ANSWER) == "test-Piper-Morgan"

    def test_default_repository_phrase_is_not_a_name(self):
        """'in my default repository' is the #1411 resolver's business."""
        assert (
            extract_natural_repo_name(
                "change the status of issue #108 to Done in my default repository"
            )
            is None
        )

    def test_repo_called_form(self):
        assert (
            extract_natural_repo_name("close issue #9 in the repo called piper-thing")
            == "piper-thing"
        )

    def test_quoted_name_in_natural_phrase(self):
        assert (
            extract_natural_repo_name('the issue lives in the "test-Piper-Morgan" repository')
            == "test-Piper-Morgan"
        )

    def test_no_phrasing_returns_none(self):
        assert extract_natural_repo_name(ASK_NO_REPO) is None
        assert extract_natural_repo_name("") is None


class TestRepoAnswerExtraction:
    @pytest.mark.parametrize(
        "answer,expected",
        [
            ("mediajunkie/test-piper-morgan", "mediajunkie/test-piper-morgan"),
            ("https://github.com/mediajunkie/test-piper-morgan", "mediajunkie/test-piper-morgan"),
            (PM_NATURAL_ANSWER, "test-Piper-Morgan"),
            ("test-piper-morgan", "test-piper-morgan"),
            ("use test-piper-morgan", "test-piper-morgan"),
            ("it's in test-piper-morgan", "test-piper-morgan"),
            ("the test-piper-morgan repo", "test-piper-morgan"),
            ('"test-piper-morgan"', "test-piper-morgan"),
        ],
    )
    def test_answer_shapes_extract(self, answer, expected):
        assert extract_repo_answer(answer) == expected

    @pytest.mark.parametrize("non_answer", ["yes", "no", "ok", "thanks", "cancel", "hmm"])
    def test_bare_non_answers_do_not_extract(self, non_answer):
        assert extract_repo_answer(non_answer) is None

    def test_bare_token_suppressed_when_disallowed(self):
        """With an accept/decline already detected, a bare token is never
        reinterpreted as a repo name."""
        assert extract_repo_answer("test-piper-morgan", allow_bare_token=False) is None
        # …but the explicit shapes still extract.
        assert extract_repo_answer(PM_NATURAL_ANSWER, allow_bare_token=False) == "test-Piper-Morgan"


class TestTitleNeverSwallowsRoutingClause:
    def test_natural_clause_stripped(self):
        assert (
            strip_trailing_repo_clause("Testing in the test-piper-morgan repository") == "Testing"
        )

    def test_owner_name_clause_stripped(self):
        assert strip_trailing_repo_clause("Testing in mediajunkie/test-piper-morgan") == "Testing"

    def test_plain_prose_tail_kept(self):
        """'in Chrome' is title content — no slash, no repository noun."""
        text = "fix the crash when logging in Chrome"
        assert strip_trailing_repo_clause(text) == text

    def test_slotfill_title_excludes_the_clause(self):
        slots = IntentService._slotfill_issue_request(
            "change the title of issue #108 to Testing in the test-Piper-Morgan repository"
        )
        assert slots.get("title") == "Testing"
        # the natural form carries no owner/name pair for the slot-fill
        assert slots.get("repository") is None


# ---------------------------------------------------------------------------
# Bare-name resolution against the user's actual repos
# ---------------------------------------------------------------------------


class TestResolveRepoName:
    pytestmark = pytest.mark.asyncio

    async def test_default_repo_name_match_wins_without_search(self):
        with (
            patch(f"{RESOLVER}.get_user_default_repo", new=AsyncMock(return_value=_FULL)),
            patch(f"{ADAPTER}") as adapter_cls,
        ):
            res = await resolve_repo_name(_USER, "Test-Piper-Morgan")
        assert res.status == "resolved"
        assert res.full_name == _FULL
        adapter_cls.assert_not_called()

    async def test_case_insensitive_match_among_user_repos(self):
        with _no_default(), _adapter_with(_FULL, "mediajunkie/other"):
            res = await resolve_repo_name(_USER, "test-Piper-Morgan")
        assert res.status == "resolved"
        assert res.full_name == _FULL

    async def test_ambiguous_when_two_owners_share_the_name(self):
        with (
            _no_default(),
            _adapter_with("mediajunkie/tools", "someoneelse/tools"),
        ):
            res = await resolve_repo_name(_USER, "tools")
        assert res.status == "ambiguous"
        assert set(res.candidates) == {"mediajunkie/tools", "someoneelse/tools"}

    async def test_not_found_when_searched_and_absent(self):
        with _no_default(), _adapter_with(_FULL):
            res = await resolve_repo_name(_USER, "banana")
        assert res.status == "not_found"

    async def test_unavailable_when_repos_unreadable(self):
        """m-43: a degrade is 'couldn't check', never 'not found'."""
        instance = MagicMock()
        instance.search_user_repositories = AsyncMock(
            return_value=MagicMock(degradation=object(), repositories=None)
        )
        with _no_default(), patch(f"{ADAPTER}", return_value=instance):
            res = await resolve_repo_name(_USER, "test-piper-morgan")
        assert res.status == "unavailable"

    async def test_unavailable_without_a_principal(self):
        res = await resolve_repo_name(None, "test-piper-morgan")
        assert res.status == "unavailable"

    async def test_owner_qualified_passes_through(self):
        res = await resolve_repo_name(_USER, _FULL)
        assert res.status == "resolved"
        assert res.full_name == _FULL


# ---------------------------------------------------------------------------
# Mechanism 2 — natural phrasing in the ORIGINAL ask short-circuits the ask
# ---------------------------------------------------------------------------


class TestOriginalAskNaturalPhrasing:
    pytestmark = pytest.mark.asyncio

    async def test_named_repo_resolves_and_update_proceeds(self, service):
        updated = {"number": 108, "title": "Testing", "state": "open"}
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.update_issue", new=AsyncMock(return_value=updated)) as w,
            patch(
                f"{REPO_CLAR}.resolve_repo_name",
                new=AsyncMock(return_value=RepoNameResolution(status="resolved", full_name=_FULL)),
            ) as resolver,
        ):
            result = await service._handle_update_issue(
                _update_intent(
                    'change the title of issue #108 to "Testing" in the test-Piper-Morgan repository'
                ),
                "wf-1567",
                session_id="sess-natural",
                user_id=_USER,
            )
        assert result.success is True
        resolver.assert_awaited_once_with(_USER, "test-Piper-Morgan")
        assert w.await_args.kwargs["owner"] == "mediajunkie"
        assert w.await_args.kwargs["repo_name"] == "test-piper-morgan"
        assert w.await_args.kwargs["title"] == "Testing"
        assert _pending(service, "sess-natural") is None

    async def test_named_but_unfound_repo_asks_and_never_uses_default(self, service):
        """A user-NAMED repo that doesn't resolve asks — it must never fall
        through to the default silently (the wrong-repo write)."""
        explosive_default = patch(
            f"{RESOLVER}.resolve_repo",
            new=AsyncMock(side_effect=AssertionError("default must not be consulted")),
        )
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            explosive_default,
            _no_default(),
            patch(
                f"{REPO_CLAR}.resolve_repo_name",
                new=AsyncMock(return_value=RepoNameResolution(status="not_found")),
            ),
        ):
            result = await service._handle_update_issue(
                _update_intent(PM_RESTATEMENT),
                "wf-1567",
                session_id="sess-unfound",
                user_id=_USER,
            )
        assert result.success is True
        assert result.requires_clarification is True
        assert "couldn't find one called 'test-Piper-Morgan'" in result.message
        offer = _pending(service, "sess-unfound")
        assert offer is not None
        assert offer["pending_action"]["kind"] == REPO_QUESTION_KIND
        assert offer["pending_action"]["asked_name"] == "test-Piper-Morgan"

    async def test_unfound_name_with_default_offers_the_closed_question(self, service):
        """#1411 default-repo integration: when a default exists, the failed
        name lookup asks 'say yes to use your default, owner/name'."""
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(
                f"{RESOLVER}.get_user_default_repo",
                new=AsyncMock(return_value="mediajunkie/piper-thing"),
            ),
            patch(
                f"{REPO_CLAR}.resolve_repo_name",
                new=AsyncMock(return_value=RepoNameResolution(status="not_found")),
            ),
        ):
            result = await service._handle_update_issue(
                _update_intent(PM_RESTATEMENT),
                "wf-1567",
                session_id="sess-default-offer",
                user_id=_USER,
            )
        assert "say 'yes' to use your default, mediajunkie/piper-thing" in result.message
        offer = _pending(service, "sess-default-offer")
        assert offer["pending_action"]["default_repo"] == "mediajunkie/piper-thing"

    async def _arm_closed_default_question(self, service, sid):
        """Arm the closed default question ('say yes to use your default') —
        with an updatable field on the held intent so a bound 'yes' has a
        real write to fire."""
        ask = "change the title of issue 108 to Testing in the " "test-Piper-Morgan repository"
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(
                f"{RESOLVER}.get_user_default_repo",
                new=AsyncMock(return_value="mediajunkie/piper-thing"),
            ),
            patch(
                f"{REPO_CLAR}.resolve_repo_name",
                new=AsyncMock(return_value=RepoNameResolution(status="not_found")),
            ),
        ):
            await service._handle_update_issue(
                _update_intent(ask),
                "wf-1567",
                session_id=sid,
                user_id=_USER,
            )
        assert _pending(service, sid) is not None

    async def test_crisp_yes_binds_the_default_and_fires(self, service):
        """The closed question's 'yes' (a crisp full-message affirmative) binds the
        default repo — unchanged by #1650.

        RESTATED for issue 2492 (Arch 2026-12-02, mail 01M8W40WBZ): the property this
        guarded holds (the answer completes the pending operation), with the values
        question as the completion. A repository answer says WHERE; it is not consent
        to WHAT. The 'yes' to the offered default now shows the update's values
        question naming that default and writes nothing; the second 'yes' writes."""
        sid = "sess-default-yes"
        await self._arm_closed_default_question(service, sid)
        updated = {
            "number": 108,
            "title": "Testing",
            "state": "open",
            "html_url": "https://github.com/mediajunkie/piper-thing/issues/108",
        }
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.update_issue", new=AsyncMock(return_value=updated)) as w,
        ):
            asked = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
            assert asked.message == (
                'Change the title of issue #108 in mediajunkie/piper-thing to "Testing"? (yes/no)'
            )
            assert w.await_count == 0
            result = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
        assert w.await_count == 1
        assert w.await_args.kwargs["owner"] == "mediajunkie"
        assert w.await_args.kwargs["repo_name"] == "piper-thing"
        assert w.await_args.kwargs["title"] == "Testing"
        assert "Updated issue #108" in result.message

    async def test_pseudo_accept_aside_never_binds_the_default_1650(self, service):
        """#1650 — binding the default FIRES the held write, so it is a
        CONFIRM: a one-line ~95-char aside wearing the greedy '^please\\s'
        accept prefix (under the #1631 floor) must not bind it. The
        documented off-intent rule applies: the pop drops the question and
        the turn routes normally (here the explosive LLM boundary — proof
        no offer seam claimed it)."""
        from services.intent.intent_service import IntentProcessingError

        aside = (
            "please note that I'll need to figure out later why you "
            "thought I wanted you to delete a project."
        )
        assert len(aside) < 160 and "\n" not in aside
        sid = "sess-default-aside"
        await self._arm_closed_default_question(service, sid)
        explosive_write = patch(
            f"{ROUTER}.update_issue",
            new=AsyncMock(side_effect=AssertionError("aside bound the default and fired")),
        )
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            explosive_write,
        ):
            try:
                result = await service.process_intent(message=aside, session_id=sid, user_id=_USER)
                assert "Updated issue" not in result.message
            except IntentProcessingError as exc:
                assert "LLM boundary touched" in str(exc) or "INTENT_CLASSIFICATION_FAILED" in str(
                    exc
                ), str(exc)
        assert _pending(service, sid) is None  # dropped via the pop

    async def test_unavailable_copy_never_claims_a_search(self, service):
        """m-43: 'couldn't check your repositories' — not 'couldn't find'."""
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            _no_default(),
            patch(
                f"{REPO_CLAR}.resolve_repo_name",
                new=AsyncMock(return_value=RepoNameResolution(status="unavailable")),
            ),
        ):
            result = await service._handle_update_issue(
                _update_intent(PM_RESTATEMENT),
                "wf-1567",
                session_id="sess-degrade",
                user_id=_USER,
            )
        assert "couldn't check your repositories" in result.message
        assert "couldn't find" not in result.message


# ---------------------------------------------------------------------------
# The pinned transcript — through the REAL process_intent
# ---------------------------------------------------------------------------


class TestPinnedTranscript:
    pytestmark = pytest.mark.asyncio

    async def _ask_turn(self, service, sid):
        """Turn 1: PM's update ask with NO repo and NO resolvable default →
        the question (not the dead-end refusal)."""
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            _resolver_unresolved(),
        ):
            return await service.process_intent(message=ASK_NO_REPO, session_id=sid, user_id=_USER)

    def _answer_patches(self, updated=None):
        updated = updated or {
            "number": 108,
            "title": "Testing",
            "state": "open",
            "html_url": f"https://github.com/{_FULL}/issues/108",
        }
        return (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.update_issue", new=AsyncMock(return_value=updated)),
            _no_default(),
            _adapter_with(_FULL),
        )

    async def test_ask_without_repo_produces_the_question(self, service):
        result = await self._ask_turn(service, "t-ask")
        assert "Which repository is issue #108 in?" in result.message
        assert "repository not specified" not in result.message
        offer = _pending(service, "t-ask")
        assert offer is not None
        assert offer["pending_action"]["kind"] == REPO_QUESTION_KIND
        assert offer["pending_action"]["issue_number"] == 108

    VALUES_QUESTION = f'Change the title of issue #108 in {_FULL} to "Testing"? (yes/no)'

    async def _answer_then_yes(self, service, sid, answer):
        """Issue 2492 (Arch 2026-12-02, mail 01M8W40WBZ): the repository answer binds
        the repository and shows the update's values question, writing nothing; the
        'yes' to that question writes. Returns the yes turn's result and the write
        mock. The four pins below are RESTATED on this: the property each guarded
        (this answer form completes the pending update, against the repository
        resolved from it, with the ORIGINAL title) holds, with the values question as
        the completion."""
        p = self._answer_patches()
        with p[0], p[1], p[2] as w, p[3], p[4]:
            asked = await service.process_intent(message=answer, session_id=sid, user_id=_USER)
            assert asked.message == self.VALUES_QUESTION
            assert w.await_count == 0, "a repository answer is not consent to the change"
            offer = _pending(service, sid)
            assert offer is not None and offer["pending_action"]["kind"] != REPO_QUESTION_KIND
            result = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
        return result, w

    async def test_pm_natural_fragment_answer_binds_and_proceeds(self, service):
        """The AC transcript: question → 'in the test-Piper-Morgan
        repository' → the update proceeds with the ORIGINAL title, against
        the repo resolved case-insensitively from the user's own repos.
        Restated for issue 2492: through the values question."""
        sid = "t-natural"
        await self._ask_turn(service, sid)
        result, w = await self._answer_then_yes(service, sid, PM_NATURAL_ANSWER)
        assert w.await_count == 1
        assert w.await_args.kwargs["owner"] == "mediajunkie"
        assert w.await_args.kwargs["repo_name"] == "test-piper-morgan"
        assert w.await_args.kwargs["title"] == "Testing"  # the ORIGINAL ask's title
        assert "Updated issue #108" in result.message
        assert _pending(service, sid) is None

    async def test_bare_name_answer_binds(self, service):
        """Restated for issue 2492: through the values question."""
        sid = "t-bare"
        await self._ask_turn(service, sid)
        result, w = await self._answer_then_yes(service, sid, "test-piper-morgan")
        assert w.await_count == 1
        assert w.await_args.kwargs["owner"] == "mediajunkie"
        assert "Updated issue #108" in result.message

    async def test_owner_qualified_answer_binds(self, service):
        """Restated for issue 2492: through the values question."""
        sid = "t-owner"
        await self._ask_turn(service, sid)
        result, w = await self._answer_then_yes(service, sid, _FULL)
        assert w.await_count == 1
        assert w.await_args.kwargs["owner"] == "mediajunkie"
        assert "Updated issue #108" in result.message

    async def test_pm_full_restatement_binds(self, service):
        """PM's literal second turn — a re-statement of the SAME operation
        with the repo phrased naturally — is an answer, not a new dead-end.
        Restated for issue 2492: through the values question."""
        sid = "t-restate"
        await self._ask_turn(service, sid)
        result, w = await self._answer_then_yes(service, sid, PM_RESTATEMENT)
        assert w.await_count == 1
        assert w.await_args.kwargs["owner"] == "mediajunkie"
        assert "Updated issue #108" in result.message

    async def test_no_after_the_values_question_writes_nothing(self, service):
        """Issue 2492: the second answer can decline, and nothing is written."""
        sid = "t-decline-values"
        await self._ask_turn(service, sid)
        p = self._answer_patches()
        with p[0], p[1], p[2] as w, p[3], p[4]:
            asked = await service.process_intent(message=_FULL, session_id=sid, user_id=_USER)
            assert asked.message == self.VALUES_QUESTION
            result = await service.process_intent(message="no", session_id=sid, user_id=_USER)
        assert w.await_count == 0
        assert "Nothing has been changed" in result.message
        assert _pending(service, sid) is None

    async def test_unrelated_command_mid_ask_still_routes(self, service, monkeypatch):
        """An off-intent COMMAND abandons the question via the pop and routes
        normally through the chain — nothing writes, no repo ask repeats.
        (#1739, 2026-09-10: this pin's message changed from "what reminders
        do I have?" to an imperative — a question-form is no longer an
        abandonment; it gets the state-question turn pinned below.)

        #1595 Phase 3 (2026-09-27): "list my reminders" no longer claims at
        the pre-classifier (REMINDER_QUERY_PATTERNS deleted). This turn
        arrives while the repo-clarification offer is still armed, so
        ``consult_inversion_live``'s armed-turn guard stands the Inversion
        down unconditionally too (same discovered-gap mechanism as
        test_action_fabrication_1648.py's restatement test and
        test_reminder_question_acceptance_1654.py's state-question tests) —
        classification is stubbed directly to prove the pop-seam's
        off-intent-abandon logic itself is unaffected."""
        sid = "t-offintent"
        await self._ask_turn(service, sid)
        monkeypatch.setattr(
            service.intent_classifier,
            "classify",
            AsyncMock(
                return_value=Intent(
                    category=IntentCategory.QUERY,
                    action="list_reminders_query",
                    confidence=1.0,
                    original_message="list my reminders",
                    context={"original_message": "list my reminders"},
                )
            ),
        )
        explosive_write = patch(
            f"{ROUTER}.update_issue",
            new=AsyncMock(side_effect=AssertionError("off-intent turn must never write")),
        )
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            explosive_write,
        ):
            result = await service.process_intent(
                message="list my reminders", session_id=sid, user_id=_USER
            )
        assert "Which repository" not in result.message
        assert _pending(service, sid) is None  # abandoned via the pop

    async def test_state_question_mid_ask_answers_and_rerenders_the_ask(self, service, monkeypatch):
        """#1739 (contract §3 + CXO's arm-survival ruling §5a/§5b,
        2026-09-10): a question-form mid-ask is a STATE QUESTION — a
        different speech act, not an abandonment and never a write. The
        question is answered by normal processing, the repo ask is
        RE-RENDERED in one clause in the same reply, and the re-render ARMS
        (visible re-arm — a CONFIRM-tier arm never survives silently, and
        the next answer binds to an ask the user saw THIS turn).

        #1595 Phase 3 (2026-09-27): "what reminders do I have?" no longer
        claims at the pre-classifier (REMINDER_QUERY_PATTERNS deleted), and
        this armed turn is structurally out of the Inversion's reach too
        (see the discovered-gap note on the sibling test above) —
        classification is stubbed to prove the STATE_QUESTION answer +
        re-render mechanism itself is unaffected."""
        sid = "t-statequestion"
        await self._ask_turn(service, sid)
        monkeypatch.setattr(
            service.intent_classifier,
            "classify",
            AsyncMock(
                return_value=Intent(
                    category=IntentCategory.QUERY,
                    action="list_reminders_query",
                    confidence=1.0,
                    original_message="what reminders do I have?",
                    context={"original_message": "what reminders do I have?"},
                )
            ),
        )
        explosive_write = patch(
            f"{ROUTER}.update_issue",
            new=AsyncMock(side_effect=AssertionError("a state question must never write")),
        )
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            explosive_write,
        ):
            result = await service.process_intent(
                message="what reminders do I have?", session_id=sid, user_id=_USER
            )
        # The ask is restated AFTER the answer, in one clause — never a bare
        # re-prompt (the #1579 shape CXO banned).
        assert "Still pending: Which repository is issue #108 in?" in result.message
        # The re-render armed: the offer survives with its verbatim ask.
        pending = _pending(service, sid)
        assert pending is not None
        assert "Which repository is issue #108 in?" in pending["question"]

    async def test_question_naming_a_repo_never_binds_and_fires(self, service):
        """#1739: pre-adoption, a QUESTION that happened to name a repo
        ("should it go in mediajunkie/test-piper-morgan?") extracted the
        token and FIRED the held outward update — a question executing an
        act. Post-adoption it is a state question: nothing writes, the ask
        re-renders, the arm survives visibly."""
        from services.intent.intent_service import IntentProcessingError

        sid = "t-question-repo"
        await self._ask_turn(service, sid)
        explosive_write = patch(
            f"{ROUTER}.update_issue",
            new=AsyncMock(side_effect=AssertionError("a question-form must never fire the update")),
        )
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            explosive_write,
        ):
            try:
                result = await service.process_intent(
                    message="should it go in mediajunkie/test-piper-morgan?",
                    session_id=sid,
                    user_id=_USER,
                )
                assert "Updated issue #108" not in result.message
            except IntentProcessingError as exc:
                # The turn fell through to normal processing (the explosive
                # LLM boundary) — proving no seam bound-and-fired it.
                assert "LLM boundary touched" in str(exc) or "INTENT_CLASSIFICATION_FAILED" in str(
                    exc
                ), str(exc)
        assert _pending(service, sid) is not None  # re-armed, not consumed

    async def test_bare_yes_re_asks_and_re_arms(self, service):
        """'yes' answers nothing on the open question — the generic accept
        re-dispatches the original handler, which re-asks (self-re-arming)."""
        sid = "t-yes"
        await self._ask_turn(service, sid)
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            _resolver_unresolved(),
        ):
            result = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
        assert "Which repository is issue #108 in?" in result.message
        assert _pending(service, sid) is not None

    async def test_decline_drops_honestly_and_nothing_fires(self, service):
        sid = "t-no"
        await self._ask_turn(service, sid)
        explosive_write = patch(
            f"{ROUTER}.update_issue",
            new=AsyncMock(side_effect=AssertionError("declined ask must never write")),
        )
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            explosive_write,
        ):
            result = await service.process_intent(message="no", session_id=sid, user_id=_USER)
        assert "I haven't touched issue #108" in result.message
        assert _pending(service, sid) is None

    async def test_unfound_answer_re_arms_with_honest_copy(self, service):
        sid = "t-unfound"
        await self._ask_turn(service, sid)
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            _no_default(),
            _adapter_with(_FULL),
        ):
            result = await service.process_intent(
                message="in the banana repository", session_id=sid, user_id=_USER
            )
        assert "couldn't find one called 'banana'" in result.message
        assert _pending(service, sid) is not None  # re-armed; the next answer still binds


# ---------------------------------------------------------------------------
# Close path — named repo honored; the dead-end asks
# ---------------------------------------------------------------------------


class TestClosePathRepoClarification:
    pytestmark = pytest.mark.asyncio

    def _close_intent(self, message, confirmed=True):
        ctx = {"original_message": message, "user_id": _USER}
        if confirmed:
            ctx["destructive_confirmed"] = True
        return Intent(
            category=IntentCategory.EXECUTION,
            action="close_issue",
            original_message=message,
            confidence=1.0,
            context=ctx,
        )

    async def test_named_repo_threads_into_the_close_write(self, service):
        closed = {"number": 108, "title": "t", "state": "closed", "html_url": ""}
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.update_issue", new=AsyncMock(return_value=closed)) as w,
            patch(
                f"{REPO_CLAR}.resolve_repo_name",
                new=AsyncMock(return_value=RepoNameResolution(status="resolved", full_name=_FULL)),
            ),
        ):
            result = await service._handle_close_issue_query(
                self._close_intent("close issue #108 in the test-Piper-Morgan repository"),
                "wf-close",
                session_id="sess-close-named",
            )
        assert result.success is True
        assert w.await_args.kwargs["owner"] == "mediajunkie"
        assert w.await_args.kwargs["repo_name"] == "test-piper-morgan"

    async def test_unnamed_close_keeps_the_router_resolution_call_shape(self, service):
        """No named repo → the router resolves internally, exactly as before
        (#1042) — no owner/repo kwargs appear."""
        closed = {"number": 108, "title": "t", "state": "closed", "html_url": ""}
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.update_issue", new=AsyncMock(return_value=closed)) as w,
        ):
            result = await service._handle_close_issue_query(
                self._close_intent("close issue #108"), "wf-close"
            )
        assert result.success is True
        w.assert_awaited_once_with(108, state="closed")

    async def test_close_repo_dead_end_becomes_the_bindable_question(self, service):
        """The router's 'no repo could be resolved' no longer dead-ends in a
        generic error — with a session it ARMS the repo question."""
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(
                f"{ROUTER}.update_issue",
                new=AsyncMock(
                    side_effect=RuntimeError(
                        "Cannot update GitHub issue #108: no repo could be resolved."
                    )
                ),
            ),
        ):
            result = await service._handle_close_issue_query(
                self._close_intent("close issue #108"),
                "wf-close",
                session_id="sess-close-ask",
            )
        assert result.success is True
        assert "Which repository is issue #108 in?" in result.message
        offer = _pending(service, "sess-close-ask")
        assert offer is not None
        assert offer["pending_action"]["kind"] == REPO_QUESTION_KIND
        assert offer["pending_action"]["action"] == "close_issue"

    async def test_close_repo_dead_end_without_session_refuses_honestly(self, service):
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(
                f"{ROUTER}.update_issue",
                new=AsyncMock(
                    side_effect=RuntimeError(
                        "Cannot update GitHub issue #108: no repo could be resolved."
                    )
                ),
            ),
        ):
            result = await service._handle_close_issue_query(
                self._close_intent("close issue #108"), "wf-close"
            )
        assert result.success is False
        assert result.clarification_type == "repository_required"
        assert "set my default repo to" in result.message


class TestHandlerArmedCloseAndReopenConfirmWithTheRepository2501:
    """Issue 2501 (Arch's ruling, mail 01M8W73KFT). Driven 2026-12-02: "close issue #108
    in my test repo" → "Close issue #108? (yes/no)" → yes → the not-found question
    offering the default → yes → the issue was closed in the default, with no question
    ever naming the repository. Every held close or reopen now takes the confirm naming
    the repository (#2205's words) after a repository answer, and writes nothing before
    the "yes" to it.

    RESTATED for issue 2502 (Arch 2026-12-02, mail 01M8WHCS1Y): the first confirm, said
    before Piper knew where, is gone. The named repository is read before the confirm;
    it does not resolve, so the not-found question is the FIRST reply, and there is one
    confirm, after the answer, naming the repository. What these pins guard is
    unchanged: nothing is written on the repository answer, and the write follows the
    "yes" to a confirm that names the repository."""

    pytestmark = pytest.mark.asyncio
    DEFAULT = "mediajunkie/piper-thing"
    VERBS = [
        pytest.param("close", "close_issue", "closed", "Closed issue #108", id="close"),
        pytest.param("reopen", "reopen_issue", "open", "Reopened issue #108", id="reopen"),
    ]

    @pytest.fixture(autouse=True)
    def _connected(self, monkeypatch):
        from services.mcp.consumer.github_adapter import GitHubCredential, GitHubMCPSpatialAdapter

        async def _credential(self, user_id):
            return GitHubCredential(
                owner_id=user_id, mcp_server_ref="github", token="test-token", leg="oauth"
            )

        async def _may_write(self, user_id, full_name):
            return None

        async def _probe(self, *args, **kwargs):
            return ("unknown", None, None)

        monkeypatch.setattr(GitHubMCPSpatialAdapter, "resolve_credential", _credential)
        monkeypatch.setattr(GitHubMCPSpatialAdapter, "app_write_refusal", _may_write)
        monkeypatch.setattr(GitHubMCPSpatialAdapter, "probe_issue_connector", _probe)

    async def _to_the_repository_question(self, service, verb, action, sid, write):
        """The first turn: the rail's gate reads the named repository, which does not
        resolve, so it asks the repository first (issue 2502). No confirm yet."""
        message = f"{verb} issue #108 in my test repo"
        intent = Intent(
            category=IntentCategory.EXECUTION,
            action=action,
            original_message=message,
            confidence=1.0,
            context={"original_message": message, "user_id": _USER},
        )
        first = await service._dispatch_action_rail(
            intent,
            message=message,
            session_id=sid,
            user_id=_USER,
            workflow_id="wf-2501",
            all_suggestions=[],
            preferences=None,
        )
        asked = first.result
        assert asked.message != f"{verb.capitalize()} issue #108? (yes/no)"
        assert "couldn't find one called 'test'" in asked.message
        assert f"say 'yes' to use your default, {self.DEFAULT}" in asked.message
        assert write.await_count == 0
        held = _pending(service, sid)["pending_action"]
        assert held["kind"] == REPO_QUESTION_KIND
        # then_confirm, and NOT persist_default: the person named another repository,
        # so the answer is not a statement about their default (Arch, 2502 point 3).
        assert held["then_confirm"] is True and not held.get("persist_default")

    def _patches(self, write):
        return (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.update_issue", new=write),
            patch(f"{RESOLVER}.get_user_default_repo", new=AsyncMock(return_value=self.DEFAULT)),
            patch(f"{RESOLVER}.get_user_write_target", new=AsyncMock(return_value=self.DEFAULT)),
            patch(
                f"{REPO_CLAR}.resolve_repo_name",
                new=AsyncMock(return_value=RepoNameResolution(status="not_found")),
            ),
        )

    @pytest.mark.parametrize("verb,action,state,done", VERBS)
    async def test_yes_to_the_default_shows_the_confirm_naming_it_then_yes_writes(
        self, service, verb, action, state, done
    ):
        sid = f"sess-2501-{verb}-yes"
        write = AsyncMock(
            return_value={"number": 108, "title": "t", "state": state, "html_url": ""}
        )
        p = self._patches(write)
        with p[0], p[1], p[2], p[3], p[4], p[5]:
            await self._to_the_repository_question(service, verb, action, sid, write)
            shown = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
            # #2205's words: the operation, the issue and the repository, one question.
            assert shown.message == f"{verb.capitalize()} issue #108 in {self.DEFAULT}? (yes/no)"
            assert write.await_count == 0, "a repository answer is not consent to the write"
            assert _pending(service, sid)["pending_action"]["kind"] != REPO_QUESTION_KIND
            result = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
        assert write.await_count == 1
        kwargs = write.await_args.kwargs
        assert (kwargs["owner"], kwargs["repo_name"], kwargs["state"]) == (
            "mediajunkie",
            "piper-thing",
            state,
        )
        assert done in result.message
        assert _pending(service, sid) is None

    @pytest.mark.parametrize("verb,action,state,done", VERBS)
    async def test_no_to_the_confirm_writes_nothing(self, service, verb, action, state, done):
        sid = f"sess-2501-{verb}-no"
        write = AsyncMock()
        p = self._patches(write)
        with p[0], p[1], p[2], p[3], p[4], p[5]:
            await self._to_the_repository_question(service, verb, action, sid, write)
            await service.process_intent(message="yes", session_id=sid, user_id=_USER)
            result = await service.process_intent(message="no", session_id=sid, user_id=_USER)
        assert write.await_count == 0
        assert done not in result.message
        assert _pending(service, sid) is None

    @pytest.mark.parametrize("verb,action,state,done", VERBS)
    async def test_a_name_that_resolves_gets_one_confirm_naming_it(
        self, service, verb, action, state, done
    ):
        """Issue 2502: the named repository is read before the confirm, so the FIRST
        reply is the one confirm, naming it; the "yes" writes there."""
        sid = f"sess-2502-{verb}-resolves"
        message = f"{verb} issue #108 in the test-Piper-Morgan repository"
        intent = Intent(
            category=IntentCategory.EXECUTION,
            action=action,
            original_message=message,
            confidence=1.0,
            context={"original_message": message, "user_id": _USER},
        )
        write = AsyncMock(
            return_value={"number": 108, "title": "t", "state": state, "html_url": ""}
        )
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.update_issue", new=write),
            patch(
                f"{REPO_CLAR}.resolve_repo_name",
                new=AsyncMock(return_value=RepoNameResolution(status="resolved", full_name=_FULL)),
            ),
        ):
            first = await service._dispatch_action_rail(
                intent,
                message=message,
                session_id=sid,
                user_id=_USER,
                workflow_id="wf-2502",
                all_suggestions=[],
                preferences=None,
            )
            assert first.result.message == f"{verb.capitalize()} issue #108 in {_FULL}? (yes/no)"
            assert write.await_count == 0
            result = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
        assert write.await_count == 1
        kwargs = write.await_args.kwargs
        assert (kwargs["owner"], kwargs["repo_name"]) == ("mediajunkie", "test-piper-morgan")
        assert done in result.message

    @pytest.mark.parametrize("verb,action,state,done", VERBS)
    async def test_no_name_and_no_designated_default_still_asks_and_keeps_the_answer(
        self, service, verb, action, state, done
    ):
        """Unchanged (#2205): with no repository named and no designated default, the
        repository is asked first and the answer IS kept as the default
        (``persist_default``). Only the named-but-unresolved ask does not keep it."""
        sid = f"sess-2502-{verb}-noname"
        message = f"{verb} issue #108"
        intent = Intent(
            category=IntentCategory.EXECUTION,
            action=action,
            original_message=message,
            confidence=1.0,
            context={"original_message": message, "user_id": _USER},
        )
        with (
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{RESOLVER}.get_user_write_target", new=AsyncMock(return_value=None)),
        ):
            first = await service._dispatch_action_rail(
                intent,
                message=message,
                session_id=sid,
                user_id=_USER,
                workflow_id="wf-2502",
                all_suggestions=[],
                preferences=None,
            )
        held = _pending(service, sid)["pending_action"]
        assert held["kind"] == REPO_QUESTION_KIND
        assert held["then_confirm"] is True and held["persist_default"] is True
        assert "108" in first.result.message and "repositor" in first.result.message.lower()

    def test_the_gate_and_both_handlers_read_the_name_through_one_function(self):
        """Arch's pin: each calls ``named_repository_in``, and none calls the pair
        underneath it, so the gate and the handlers cannot disagree about which
        repository a sentence names."""
        import inspect

        from services.intent.intent_service import IntentService
        from services.intent_service import destructive_confirm as dc

        for source in (
            inspect.getsource(dc.build_close_reopen_confirmation),
            inspect.getsource(IntentService._handle_close_issue_query),
            inspect.getsource(IntentService._handle_reopen_issue_query),
        ):
            assert source.count("named_repository_in(") == 1
            assert "extract_natural_repo_name(" not in source
            assert "resolve_repo_name(" not in source

    def test_every_held_close_or_reopen_is_confirm_first(self):
        from services.intent_service import repo_clarification as rc
        from services.intent_service.destructive_confirm import _CLOSE_FAMILY, _REOPEN_FAMILY

        for action in sorted(_CLOSE_FAMILY | _REOPEN_FAMILY):
            intent = Intent(
                category=IntentCategory.EXECUTION,
                action=action,
                original_message="x",
                confidence=1.0,
                context={},
            )
            assert rc._is_close_or_reopen(intent), action
        other = Intent(
            category=IntentCategory.EXECUTION,
            action="update_issue",
            original_message="x",
            confidence=1.0,
            context={},
        )
        assert not rc._is_close_or_reopen(other)


class TestNoTurnPrincipal2222:
    """#2222 (Arch 2026-10-30 08:21): with NO turn principal, the other three
    answers to the repo question — ``owner/name``, a bare "yes" on the default
    question, "use the default" — bind nothing and dispatch nothing either.
    The stored offer carries user A; the decline sits above
    ``_principal_mismatch`` (which is False for a None principal) and above
    the acceptance evaluation, so nothing is even evaluated."""

    pytestmark = pytest.mark.asyncio

    @staticmethod
    def _offer():
        return {
            "pending_action": {
                "kind": REPO_QUESTION_KIND,
                "user_id": _USER,
                "issue_number": 108,
                "workflow_type": "update_issue",
                "original_message": ASK_NO_REPO,
                "default_repo": "acme/widgets",
            },
            "question": "Should I update it in acme/widgets?",
        }

    @pytest.mark.parametrize(
        "answer",
        ["acme/widgets", "yes", "use the default", "test-piper-morgan"],
        ids=["owner-name", "yes-on-default", "use-the-default", "bare-name"],
    )
    async def test_no_turn_principal_binds_nothing(self, service, answer):
        with (
            patch(
                "services.intent_service.repo_clarification.resolve_repo_name",
                new=AsyncMock(),
            ) as resolve,
            patch(
                "services.intent_service.repo_clarification._bind_and_dispatch",
                new=AsyncMock(),
            ) as bind,
            patch(
                "services.intent_service.repo_clarification._persist_user_default",
                new=AsyncMock(),
            ) as persist,
            patch(
                "services.intent_service.acceptance.evaluate_acceptance",
            ) as evaluate,
        ):
            result = await handle_repo_question_turn(
                self._offer(),
                answer,
                session_id="t-2222",
                user_id=None,
                intent_service=service,
            )
        assert result is None  # declined before anything is evaluated
        evaluate.assert_not_called()
        resolve.assert_not_awaited()
        bind.assert_not_awaited()
        persist.assert_not_awaited()

    async def test_owner_name_with_turn_principal_binds_under_it(self, service):
        """The positive side: with a principal, ``owner/name`` reaches the bind
        with THAT id, never the offer's stored user."""
        offer = self._offer()
        offer["pending_action"]["user_id"] = "user-B"
        with patch(
            "services.intent_service.repo_clarification._bind_and_dispatch",
            new=AsyncMock(return_value={"message": "bound"}),
        ) as bind:
            result = await handle_repo_question_turn(
                offer,
                "acme/widgets",
                session_id="t-2222b",
                user_id="user-B",
                intent_service=service,
            )
        assert result == {"message": "bound"}
        bind.assert_awaited_once()
        assert bind.await_args.kwargs["user_id"] == "user-B"
        assert bind.await_args.args[2] == "acme/widgets"


class TestNoTurnPrincipal2207:
    """#2207: a bare repo name answered on a turn with NO principal resolves
    nothing and writes nothing, even though the offer stores user A (Arch's
    13:04 10-29 rule: the turn's principal is the only one a read runs under)."""

    pytestmark = pytest.mark.asyncio

    async def test_bare_name_without_turn_principal_resolves_nothing(self, service):
        offer = {
            "pending_action": {
                "kind": REPO_QUESTION_KIND,
                "user_id": _USER,
                "issue_number": 108,
                "workflow_type": "update_issue",
                "original_message": ASK_NO_REPO,
            }
        }
        with (
            patch(
                "services.intent_service.repo_clarification.resolve_repo_name",
                new=AsyncMock(),
            ) as resolve,
            patch(
                "services.intent_service.repo_clarification._bind_and_dispatch",
                new=AsyncMock(),
            ) as bind,
            patch(
                "services.intent_service.repo_clarification._persist_user_default",
                new=AsyncMock(),
            ) as persist,
        ):
            result = await handle_repo_question_turn(
                offer,
                "test-piper-morgan",
                session_id="t-2207",
                user_id=None,
                intent_service=service,
            )
        assert result is None  # declined: the message routes normally
        resolve.assert_not_awaited()
        bind.assert_not_awaited()
        persist.assert_not_awaited()

    async def test_bare_name_with_turn_principal_resolves_under_it(self, service):
        """The positive side: with a principal, resolution runs under THAT id."""
        offer = {
            "pending_action": {
                "kind": REPO_QUESTION_KIND,
                "user_id": _USER,
                "issue_number": 108,
                "workflow_type": "update_issue",
                "original_message": ASK_NO_REPO,
            }
        }
        unresolved = RepoNameResolution(status="not_found", full_name=None)
        with (
            patch(
                "services.intent_service.repo_clarification.resolve_repo_name",
                new=AsyncMock(return_value=unresolved),
            ) as resolve,
            patch("services.intent_service.repo_clarification._rearm", return_value=True),
        ):
            result = await handle_repo_question_turn(
                offer,
                "test-piper-morgan",
                session_id="t-2207b",
                user_id=_USER,
                intent_service=service,
            )
        resolve.assert_awaited_once()
        assert resolve.await_args.args[0] == _USER
        assert result is not None and result.get("requires_clarification") is True
