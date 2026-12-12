"""#1630 — the UNARMED draft opening is still stealable (#1627's sibling,
found during #1627; agent lane B, 2026-08-15).

The #1627 hold covers the ARMED case only — a draft offer bound with a
subject. "help me write a ticket" with NO extractable subject armed nothing
(no subject = no draft yet, by design), so the user's answer to
"What's it about?" was a bare prose turn fully stealable by the #1527
pattern family — the exact theft shape PM hit live, one turn earlier in
the flow.

The fix (Lead's stated lean on the issue — small, reuses the #1627
discriminator): the collaborate turn arms a minimal SUBJECTLESS draft
carrier at the ask, so the existing #1627 hold covers the first answer
too. The FIRST bound prose answer NAMES the draft
(``derive_subject_from_prose`` → title, mirrored into
``intent.context["title"]`` so the create rail actually files it — the
subjectless original message slot-fills nothing) and seeds the body per
the existing append semantics. Explicit commands, declines, and bare
exits keep their exact prior routing — same discriminator, same seam,
same exits.

Layer honesty (m-43): the end-to-end classes drive the REAL
``IntentService.process_intent`` with an explosive LLM — the first-answer
turn must resolve deterministically at the offer seam, before
classification. The theft-shape proof pins that the #1527 pattern DOES
claim the fixture prose (a real thief, not a strawman): pre-fix, with no
offer armed, that turn fell straight through to surface 1.
"""

from unittest.mock import AsyncMock, patch

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentService
from services.intent_service.armed_turn_consult import ArmedReplyDecision, ArmedReplyOutcome
from services.intent_service.classifier import IntentClassifier
from services.intent_service.drafted_issue import (
    DRAFTED_ISSUE_KIND,
    build_drafted_issue_offer,
    derive_subject_from_prose,
)
from services.intent_service.workflow_entries import register_default_workflows
from services.shared_types import IntentCategory

GATE = "services.intent_service.collaboration_gate"
ROUTER = "services.integrations.github.github_integration_router.GitHubIntegrationRouter"
RESOLVER = "services.integrations.github.repo_resolver.get_user_default_repo"

# PM's shape, pinned: the subjectless opening…
SUBJECTLESS_ASK = "help me write a ticket"

# …and the first answer: long prose carrying 'delete … project' substrings —
# the pre-fix steal shape (the #1527 portfolio pattern's food). Fixture
# revisited 2026-09-12 (the 1527 audit narrowing requires a project noun
# after the delete verb): "delete the wrong one" → "delete the wrong
# project", so the theft-shape proof still pins a REAL thief.
FIRST_ANSWER_PROSE = (
    "Deleting a project is instant and unrecoverable — if you delete the "
    "wrong project there's no confirmation step, no undo, and no summary of "
    "what will be lost. The ticket should ask for a confirmation dialog "
    "before any deletion, and suggest archiving as the safer default."
)

_USER = "3f7b8a52-1630-4b00-9e00-000000001630"


class _ExplosiveLLM:
    """Any attribute access = the classifier consulted the LLM. The first
    answer must resolve deterministically at the offer seam, before
    classification — pre-fix, nothing held it there."""

    def __getattr__(self, name):
        raise AssertionError(
            f"LLM boundary touched ({name}) — #1630 first-answer turns must "
            "resolve deterministically at the offer seam"
        )


def _compose_intent(message=SUBJECTLESS_ASK, action="create_ticket"):
    return Intent(
        category=IntentCategory.EXECUTION,
        action=action,
        confidence=0.95,
        original_message=message,
        context={},
    )


@pytest.fixture
def svc():
    register_default_workflows()
    clf = IntentClassifier(llm_service=_ExplosiveLLM())
    return IntentService(intent_classifier=clf)


def _pending_offers(service):
    return service.workflow_offer_service._pending_offers


async def _arm_subjectless(svc, sid):
    """Turn 1 (the subjectless ask) at the handler seam — arms the minimal
    carrier and asks "What's it about?"."""
    intent = _compose_intent()
    with (
        patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.create_issue", new=AsyncMock()),
    ):
        return await svc._handle_create_issue(intent, "wf-1", sid, user_id=_USER)


# ---------------------------------------------------------------------------
# 0. Theft-shape proof: the thief is real
# ---------------------------------------------------------------------------


class TestTheftShapeIsReal:
    def test_first_answer_prose_is_claimed_by_the_1527_portfolio_pattern(self):
        """The fixture DOES match the greedy portfolio delete pattern — the
        regression below is pinned against a real thief. Pre-fix, with no
        offer armed, this turn reached surface 1 and was stolen. If this
        ever fails, #1527 was narrowed; the subjectless arm is still
        correct (any surface in the chain could claim a bare prose turn),
        but revisit the fixture."""
        from services.intent_service.pre_classifier import PreClassifier

        assert PreClassifier._matches_patterns(
            FIRST_ANSWER_PROSE.lower(), PreClassifier.PORTFOLIO_PATTERNS
        )


# ---------------------------------------------------------------------------
# 1. The subject derivation and the subjectless carrier (deterministic, pure)
# ---------------------------------------------------------------------------


class TestDeriveSubjectFromProse:
    def test_short_single_sentence_becomes_the_title(self):
        assert (
            derive_subject_from_prose("The login page crashes on Safari.")
            == "The login page crashes on Safari"
        )

    def test_first_sentence_of_long_prose_capped_at_word_boundary(self):
        title = derive_subject_from_prose(FIRST_ANSWER_PROSE)
        assert title.startswith("Deleting a project is instant and unrecoverable")
        assert len(title) <= 81  # cap + ellipsis
        assert title.endswith("…")

    def test_multiline_prose_titles_from_first_nonempty_line(self):
        prose = "\n\nSafari SSO loop\nSteps:\n1. Log in\n2. Watch it loop"
        assert derive_subject_from_prose(prose) == "Safari SSO loop"

    def test_quotes_and_terminal_punctuation_are_stripped(self):
        assert derive_subject_from_prose('"Flaky deploy checks!" ') == ("Flaky deploy checks")


class TestSubjectlessOffer:
    def test_subject_none_builds_the_minimal_carrier(self):
        intent = _compose_intent()
        offer = build_drafted_issue_offer(intent, subject=None)
        pa = offer["pending_action"]
        assert pa["kind"] == DRAFTED_ISSUE_KIND
        assert pa["draft"] == {"title": None, "repository": None}
        assert pa["summary"] == "file the drafted issue"
        assert "Nothing was filed" in offer["decline_message"]


# ---------------------------------------------------------------------------
# 2. End-to-end: PM's shape, through the REAL process_intent
# ---------------------------------------------------------------------------


class TestSubjectlessOpeningEndToEnd:
    pytestmark = pytest.mark.asyncio

    async def test_first_answer_binds_nothing_stolen_nothing_filed(self, svc):
        """PM's shape, pinned: 'help me write a ticket' (no subject) → the
        next long prose turn (with 'delete …' substrings — the pre-fix
        steal shape) binds as the draft's subject/body. No project lookup,
        no filing, no LLM (explosive), and the draft — now named — is
        still armed."""
        sid = "e2e-1630-steal"
        r0 = await _arm_subjectless(svc, sid)
        assert "What's it about?" in r0.message

        with (
            patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.create_issue", new=AsyncMock()) as w,
        ):
            r = await svc.process_intent(message=FIRST_ANSWER_PROSE, session_id=sid, user_id=_USER)

        # Nothing filed, nothing looked up (the pre-fix theft reply):
        w.assert_not_awaited()
        assert "couldn't find a project" not in r.message
        assert r.intent_data.get("action") != "manage_portfolio"
        # The turn STARTED the draft and says so honestly:
        assert "started the draft" in r.message.lower()
        assert "nothing is filed yet" in r.message.lower()
        assert r.intent_data.get("drafted_issue_pending") is True
        assert r.intent_data.get("drafted_issue_body_bound") is True
        # The draft is STILL armed, named from the answer, body verbatim:
        stored = next(iter(_pending_offers(svc).values()))
        pa = stored["pending_action"]
        assert pa["kind"] == DRAFTED_ISSUE_KIND
        assert pa["draft"]["title"].startswith("Deleting a project is instant")
        assert pa["draft"]["body"] == FIRST_ANSWER_PROSE
        # The naming is real, not cosmetic — it rides the filing intent:
        assert pa["intent"].context["title"] == pa["draft"]["title"]
        assert pa["intent"].context["description"] == FIRST_ANSWER_PROSE
        # …and the reply now teaches the file phrase (content exists):
        assert "file it as is" in r.message

    async def test_file_it_as_is_files_with_one_confirmation(self, svc):
        """'file it as is' after the first answer files in ONE confirmation:
        the created issue's title is the derived subject and its body is
        the bound prose — never the #1490 'What should the issue be about?'
        re-ask (the subjectless original message slot-fills nothing)."""
        sid = "e2e-1630-file"
        await _arm_subjectless(svc, sid)

        with (
            patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.create_issue", new=AsyncMock()),
        ):
            await svc.process_intent(message=FIRST_ANSWER_PROSE, session_id=sid, user_id=_USER)

        created = {"number": 630, "html_url": "https://x/630", "title": "t"}
        with (
            patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.create_issue", new=AsyncMock(return_value=created)) as w,
            patch(RESOLVER, new=AsyncMock(return_value="acme/widgets")),
        ):
            r = await svc.process_intent(message="file it as is", session_id=sid, user_id=_USER)

        w.assert_awaited_once()
        _, kwargs = w.await_args
        assert kwargs.get("title").startswith("Deleting a project is instant")
        assert kwargs.get("body") == FIRST_ANSWER_PROSE
        assert "#630" in r.message
        assert "What should the issue be about" not in r.message
        assert "(yes/no)" not in r.message
        assert _pending_offers(svc) == {}

    async def test_second_prose_turn_appends_and_keeps_the_first_title(self, svc):
        """The first answer names the draft; later prose only appends — the
        title never silently re-derives out from under the user."""
        sid = "e2e-1630-append"
        await _arm_subjectless(svc, sid)
        second = (
            "Impact: PM nearly lost a real project to this last week — one "
            "stray click and the whole thing was gone with no recovery path, "
            "which is exactly the loss a confirmation dialog exists to prevent."
        )
        with (
            patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.create_issue", new=AsyncMock()),
        ):
            await svc.process_intent(message=FIRST_ANSWER_PROSE, session_id=sid, user_id=_USER)
            r2 = await svc.process_intent(message=second, session_id=sid, user_id=_USER)

        assert "added to the draft" in r2.message.lower()
        stored = next(iter(_pending_offers(svc).values()))
        pa = stored["pending_action"]
        assert pa["draft"]["title"].startswith("Deleting a project is instant")
        assert pa["draft"]["body"] == f"{FIRST_ANSWER_PROSE}\n\n{second}"
        assert pa["intent"].context["description"] == pa["draft"]["body"]

    async def test_short_first_answer_also_binds(self, svc):
        """'A sentence on the problem is plenty' — the copy's own promise.
        A short single-sentence answer binds and names the draft (the
        discriminator's bind-default, inherited from #1627 unchanged)."""
        sid = "e2e-1630-short"
        await _arm_subjectless(svc, sid)
        answer = "The login page crashes on Safari when SSO is enabled."
        with (
            patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.create_issue", new=AsyncMock()) as w,
        ):
            r = await svc.process_intent(message=answer, session_id=sid, user_id=_USER)
        w.assert_not_awaited()
        assert r.intent_data.get("drafted_issue_body_bound") is True
        stored = next(iter(_pending_offers(svc).values()))
        assert stored["pending_action"]["draft"]["title"] == (
            "The login page crashes on Safari when SSO is enabled"
        )

    async def test_cancel_after_the_ask_drops_the_draft_honestly(self, svc):
        """Bare exits keep their exact prior routing — 'cancel' right after
        'What's it about?' drops the empty carrier, nothing filed."""
        sid = "e2e-1630-cancel"
        await _arm_subjectless(svc, sid)
        with (
            patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
            patch(f"{ROUTER}.create_issue", new=AsyncMock()) as w,
        ):
            r = await svc.process_intent(message="cancel", session_id=sid, user_id=_USER)
        w.assert_not_awaited()
        assert "Nothing was filed" in r.message
        assert _pending_offers(svc) == {}

    async def test_explicit_command_after_the_ask_still_routes_normally(self, svc, monkeypatch):
        """The hold is not a turn lock, on the subjectless face too: an
        explicit command mid-compose abandons the empty carrier (the
        carrier's documented off-intent rule) and routes to its own
        deterministic surface — the #1190 close confirmation claims it.

        #1595 Phase 3 fifth deletion (2026-10-02): "close issue #108" no
        longer claims at the pre-classifier (GITHUB_QUERY_PATTERNS deleted —
        close_issue_query has no registered flip_group either). Classification
        stubbed deterministically for this one message (same idiom other
        #1595 fifth-deletion conversions use this session)."""

        async def _classify(message, *args, **kwargs):
            if "close issue" in message.lower():
                return Intent(
                    category=IntentCategory.QUERY,
                    action="close_issue_query",
                    confidence=1.0,
                    original_message=message,
                    context={"original_message": message},
                )
            raise AssertionError(
                "LLM boundary touched (classify) — #1630 turns must resolve " "deterministically"
            )

        monkeypatch.setattr(svc.intent_classifier, "classify", _classify)
        # Issue 2437: a working GitHub connection at the probe (an open issue to close).
        monkeypatch.setattr(
            "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter.probe_issue_connector",
            AsyncMock(return_value=("found", {"title": "Test issue", "state": "open"}, None)),
        )

        sid = "e2e-1630-offintent"
        await _arm_subjectless(svc, sid)
        with (
            patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
            patch(f"{ROUTER}.initialize", new=AsyncMock()),
            patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
            patch(f"{ROUTER}.create_issue", new=AsyncMock()) as w,
            # #2098 (Arch's remedy ruling 2026-11-02): a CONFIRM from the held
            # draft's title consult now ASKS instead of falling through, and the
            # explosive LLM makes the real consult CONFIRM (consult_exception).
            # A working router RELEASEs "close issue #108" (a competing command
            # at the bar), and RELEASE is the path this pin is about.
            patch(
                "services.intent_service.armed_turn_consult.classify_armed_reply",
                new=AsyncMock(
                    return_value=ArmedReplyDecision(
                        outcome=ArmedReplyOutcome.RELEASE,
                        operation="close_issue",
                        confidence=0.95,
                    )
                ),
            ),
        ):
            r = await svc.process_intent(message="close issue #108", session_id=sid, user_id=_USER)
        w.assert_not_awaited()
        assert "(yes/no)" in r.message
        stored = next(iter(_pending_offers(svc).values()))
        assert stored["pending_action"].get("kind") != DRAFTED_ISSUE_KIND


# ---------------------------------------------------------------------------
# Issue 2500: a topic after the ask's first colon starts the draft
# ---------------------------------------------------------------------------

# Served on beta 0cc784d2b4, 2026-12-02 (Web, session 2c2f2e4a): answered "What's it
# about?" though the person had just said.
SERVED_COLON_ASK = "draft an issue: login page fails to load on Safari"
SERVED_TOPIC = "login page fails to load on Safari"
STARTED_LEAD = "Got it — I've started the draft from that. Nothing is filed yet. "
THE_QUESTION = "What's it about?"


async def _ask(svc, sid, message):
    """One ask at the handler seam, the way ``_arm_subjectless`` drives it. Returns the
    result and the create mock, so a test can show nothing was filed."""
    intent = _compose_intent(message)
    create = AsyncMock()
    with (
        patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.create_issue", new=create),
    ):
        result = await svc._handle_create_issue(intent, "wf-2500", sid, user_id=_USER)
    return result, create, intent


def _draft(svc, sid):
    return _pending_offers(svc)[sid]["pending_action"]["draft"]


class TestATopicAfterTheColonStartsTheDraft2500:
    """Arch's ruling (mail 01M8W234ET), each bound pinned. The step runs only in the
    gate's branch that is about to arm the subjectless carrier; it splits on the first
    colon; its output goes only to the carrier's own first-answer bind."""

    # -- the string step itself ------------------------------------------------

    @pytest.mark.parametrize(
        "message,expected",
        [
            (SERVED_COLON_ASK, SERVED_TOPIC),
            ("draft a ticket: export button does nothing", "export button does nothing"),
            # First colon only: a colon inside the topic stays in the topic.
            ("draft an issue: Safari 17: blank login page", "Safari 17: blank login page"),
            ("draft an issue:   padded topic  ", "padded topic"),
            # Nothing after the colon is no answer.
            ("draft an issue:", None),
            ("draft an issue:    ", None),
            ("draft an issue:\n\t", None),
            # No colon is no answer.
            ("draft an issue", None),
            ("help me write a ticket", None),
            ("", None),
            (None, None),
        ],
    )
    def test_the_text_after_the_first_colon_or_none(self, message, expected):
        from services.intent_service.drafted_issue import first_answer_in_ask

        assert first_answer_in_ask(message) == expected

    # -- the served sentence ---------------------------------------------------

    @pytest.mark.asyncio
    async def test_the_served_sentence_starts_a_draft_from_its_topic(self, svc):
        sid = "s-2500-served"
        result, create, intent = await _ask(svc, sid, SERVED_COLON_ASK)

        # The reply the person gets today on their SECOND message.
        assert result.message.startswith(STARTED_LEAD + "Here's where it stands:\n\n")
        assert f"**Title**: {SERVED_TOPIC}\n\n" in result.message
        assert f"**Body**:\n{SERVED_TOPIC}\n\n" in result.message
        assert THE_QUESTION not in result.message
        assert result.requires_clarification is True
        # Nothing is filed.
        create.assert_not_called()
        assert result.intent_data["drafted_issue_pending"] is True
        assert result.intent_data["collaboration_gate"] is True
        assert result.intent_data["action"] == "create_ticket"

    @pytest.mark.asyncio
    async def test_the_armed_record_holds_what_the_reply_shows(self, svc):
        from services.intent_service.drafted_issue import _POST_BIND_ASK, _draft_summary

        sid = "s-2500-record"
        result, _create, intent = await _ask(svc, sid, SERVED_COLON_ASK)
        offer = _pending_offers(svc)[sid]
        action = offer["pending_action"]

        assert action["kind"] == DRAFTED_ISSUE_KIND
        assert action["draft"]["title"] == SERVED_TOPIC
        assert action["draft"]["body"] == SERVED_TOPIC
        assert action["summary"] == _draft_summary(SERVED_TOPIC, action["draft"]["repository"])
        # The stored ask is the one the reply ends with (what is stored is what was said).
        assert offer["question"] == _POST_BIND_ASK
        assert result.message.endswith(_POST_BIND_ASK)
        # "file it as is" files THIS title and body: they ride the held intent.
        assert action["intent"] is intent
        assert intent.context["title"] == SERVED_TOPIC
        assert intent.context["description"] == SERVED_TOPIC

    @pytest.mark.asyncio
    async def test_the_step_sets_no_repository(self, svc):
        """The record's repository is whatever the gate resolved for a no-topic ask on
        the same account; the step adds none."""
        _r, _c, _i = await _ask(svc, "s-2500-plain", "draft an issue")
        _r, _c, _i = await _ask(svc, "s-2500-topic", SERVED_COLON_ASK)
        assert (
            _draft(svc, "s-2500-topic")["repository"] == _draft(svc, "s-2500-plain")["repository"]
        )

    # -- what must stay as it was ----------------------------------------------

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "message", ["draft an issue", "draft an issue:", "draft an issue:   ", SUBJECTLESS_ASK]
    )
    async def test_no_topic_still_gets_the_question(self, svc, message):
        sid = "s-2500-none"
        result, create, _intent = await _ask(svc, sid, message)
        assert THE_QUESTION in result.message
        assert STARTED_LEAD not in result.message
        create.assert_not_called()
        draft = _draft(svc, sid)
        assert draft["title"] is None and "body" not in draft

    @pytest.mark.asyncio
    async def test_the_about_form_is_unchanged(self, svc):
        sid = "s-2500-about"
        result, create, _intent = await _ask(
            svc, sid, "draft an issue about the login page failing to load on Safari"
        )
        assert "**Title**: the login page failing to load on Safari" in result.message
        assert "What should the body say" in result.message
        assert STARTED_LEAD not in result.message
        create.assert_not_called()
        draft = _draft(svc, sid)
        assert draft["title"] == "the login page failing to load on Safari"
        assert "body" not in draft

    @pytest.mark.asyncio
    async def test_the_quoted_colon_form_is_unchanged(self, svc):
        """The slot-fill reads a quoted span after a colon as the title, so the gate
        has a subject and the new step does not run: the title is the quoted words, and
        the body is still asked for (the remainder is NOT copied into the body)."""
        sid = "s-2500-quoted"
        result, create, _intent = await _ask(svc, sid, 'draft an issue: "Login page blank"')
        assert "**Title**: Login page blank" in result.message
        assert "What should the body say" in result.message
        assert STARTED_LEAD not in result.message
        create.assert_not_called()
        draft = _draft(svc, sid)
        assert draft["title"] == "Login page blank" and "body" not in draft

    # -- the chosen behaviour on a colon that is not the topic's ----------------

    @pytest.mark.asyncio
    async def test_a_colon_in_a_note_starts_a_draft_from_the_remainder(self, svc):
        """Arch: accepted, and pinned so the behaviour is chosen, not found. The draft
        is shown and correctable, and nothing is filed."""
        sid = "s-2500-note"
        result, create, _intent = await _ask(svc, sid, "draft an issue, note: do not file yet")
        assert result.message.startswith(STARTED_LEAD)
        assert "**Title**: do not file yet\n\n" in result.message
        create.assert_not_called()
        assert _draft(svc, sid)["title"] == "do not file yet"

    @pytest.mark.asyncio
    async def test_a_colon_in_a_url_starts_a_draft_from_what_follows_it(self, svc):
        """Arch (mail 01M8W3CCHE): a colon that is not a topic separator, pinned as
        chosen with the note case. The draft is shown and correctable; nothing is
        filed. The slot-fill reads no title from this ask, so the step runs."""
        sid = "s-2500-url"
        result, create, _intent = await _ask(
            svc, sid, "draft an issue for http://example.com/login"
        )
        assert result.message.startswith(STARTED_LEAD)
        assert "**Title**: //example.com/login\n\n" in result.message
        create.assert_not_called()
        assert _draft(svc, sid)["title"] == "//example.com/login"

    # -- bound 1 and bound 3, by source ----------------------------------------

    def test_one_caller_and_only_in_the_subjectless_branch(self):
        """No other path calls the step. Counted over every Python file in
        ``services``: the definition and one call each."""
        from pathlib import Path

        root = Path(__file__).resolve().parents[4] / "services"
        text = {p: p.read_text(encoding="utf-8") for p in root.rglob("*.py")}
        for name in ("first_answer_in_ask(", "start_draft_from_first_answer("):
            hits = {p.name: t.count(name) for p, t in text.items() if name in t}
            # Issue 2580 step 1: the create handler, and this one call with it, moved to the
            # GitHub issues handlers module. The count per file moved with the code.
            assert hits == {"drafted_issue.py": 1, "github_issues.py": 1}, (name, hits)

        gate = next(
            t
            for p, t in text.items()
            if p.name == "github_issues.py" and "handlers" in p.parts[-2:]
        )
        guard = gate[gate.index("_first_answer = (") : gate.index("if _first_answer:")]
        assert "if (_gate_subject or _gate_body)" in guard
        assert "else _di.first_answer_in_ask(_gate_message)" in guard

    def test_the_output_goes_only_to_the_carriers_own_bind(self):
        import inspect

        from services.intent_service import drafted_issue as di

        src = inspect.getsource(di.start_draft_from_first_answer)
        body = src[src.index('"""', src.index('"""') + 3) + 3 :]
        assert "build_drafted_issue_offer(intent, subject=None, repository=repository)" in body
        assert "return _bind_body_prose(" in body
        for forbidden in ("route(", "classify", "create_issue", "llm", "router"):
            assert forbidden not in body, forbidden
        step = inspect.getsource(di.first_answer_in_ask)
        step_body = step[step.index('"""', step.index('"""') + 3) + 3 :]
        assert 'partition(":")' in step_body
        assert "re." not in step_body and "import" not in step_body
