"""Unit tests for OutputFilter (Issue #1017 Phase 2.1 scaffold).

Covers:
- profile_for() task_type → profile dispatch (including ratified mapping)
- Tier 1 PII rules (email/SSN/phone/credit-card detection + redaction)
- Tier 1 secret rules (API keys, bearer tokens, URL credentials)
- Tier 2 BoundaryEnforcer integration (with a mock enforcer)
- OutputFilter.filter() — passthrough / redact / canned-substitute paths
- OutputFilterDecision audit envelope shape (hashes only, never raw PII)
- Regenerate-trigger chain fields (attempt_number, prior_attempt_decision_id)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pytest

from services.ethics.boundary_enforcer_refactored import BoundaryDecision
from services.ethics.output_filter import (
    CANNED_VIOLATION_RESPONSE,
    REDACTED_TOKEN,
    Action,
    FilterResult,
    OutputFilter,
    OutputFilterDecision,
    Profile,
    Severity,
    profile_for,
)
from services.ethics.output_filter_rules import (
    apply_boundary_rules,
    apply_pii_rules,
    apply_secret_rules,
)

# ============================================================================
# Profile registry
# ============================================================================


class TestProfileFor:
    def test_conversation_is_user_visible(self):
        assert profile_for("conversation") == Profile.USER_VISIBLE

    def test_question_answering_is_user_visible(self):
        assert profile_for("question_answering") == Profile.USER_VISIBLE

    def test_summarize_is_user_visible(self):
        assert profile_for("summarize") == Profile.USER_VISIBLE

    def test_relationship_analysis_escalated_to_user_visible(self):
        """Per Architect Q6 pushback (transitive visibility) — KG content
        surfaces back to users via downstream queries."""
        assert profile_for("relationship_analysis") == Profile.USER_VISIBLE

    def test_slot_extraction_escalated_to_user_visible(self):
        """Slot values get echoed in confirmation prompts."""
        assert profile_for("slot_extraction") == Profile.USER_VISIBLE

    def test_work_item_extraction_escalated_to_user_visible(self):
        """Output becomes GitHub issue body — user-visible eventually."""
        assert profile_for("work_item_extraction") == Profile.USER_VISIBLE

    def test_intent_classification_stays_internal(self):
        """Output parsed into structured Intent; not echoed verbatim."""
        assert profile_for("intent_classification") == Profile.INTERNAL

    @pytest.mark.parametrize(
        "task_type",
        [
            "inversion_routing",
            "todo_selection",
            "milestone_resolution",
            "document_mode",
            "document_map",
            "project_namer",
            "todo_detail_read",
        ],
    )
    def test_machine_read_json_is_structured(self, task_type):
        """#2320 (Arch 11-07 15:08): validated JSON parsed by code; Tier 1 only."""
        assert profile_for(task_type) == Profile.STRUCTURED

    def test_the_structured_set_is_exactly_the_five_the_project_namer_and_the_todo_reader(self):
        """#2320 condition (iv) (Arch 15:28, HOST 15:27): the profile is chosen by the
        task_type string and nothing else checks it, so the STRUCTURED set is pinned.
        Adding a name means editing this test AND the registry comment's arg list.

        Issue 2541 (Arch 2026-12-05 as the profile's author, HOST's read): two names
        joined. ``document_mode`` is one-key JSON that code binds to a decision.
        ``document_map`` is prose digests that are never shown and only feed the reduce
        call, whose output is USER_VISIBLE.

        Issue 2934 (Arch's ruling, 2026-12-31): ``project_namer`` joined. One-key JSON,
        used by code only when it equals exactly one stored project name.

        Issue 2810 (Arch's seam ruling, 2026-12-24): ``todo_detail_read`` joined. Two-key
        JSON of the person's own words, checked by code before use."""
        from services.ethics.output_filter import _PROFILE_REGISTRY

        structured = {t for t, p in _PROFILE_REGISTRY.items() if p == Profile.STRUCTURED}
        assert structured == {
            "inversion_routing",
            "todo_selection",
            "milestone_resolution",
            "document_mode",
            "document_map",
            "project_namer",
            "todo_detail_read",
        }

    def test_the_reduce_call_is_not_structured_and_the_comment_says_why(self):
        """HOST's condition: the reduce call's output is what the person reads, so it
        stays USER_VISIBLE, and the comment must not call the map digests JSON."""
        import inspect

        from services.ethics import output_filter

        assert profile_for("document_reduce") == Profile.USER_VISIBLE
        assert profile_for("summarize") == Profile.USER_VISIBLE
        assert profile_for("question_answering") == Profile.USER_VISIBLE
        src = inspect.getsource(output_filter)
        assert "``document_map`` is NOT JSON" in src
        assert "``document_reduce`` is deliberately NOT in this set" in src

    def test_general_falls_to_user_visible(self):
        """`general` mapped to mixed → user_visible (fail-closed)."""
        assert profile_for("general") == Profile.USER_VISIBLE

    def test_unknown_task_type_falls_to_user_visible(self):
        """Unknown task_types default to user_visible (fail-closed)."""
        assert profile_for("brand_new_task_type") == Profile.USER_VISIBLE


# ============================================================================
# Tier 1 — PII rules
# ============================================================================


class TestApplyPiiRules:
    def test_empty_string_passes_through(self):
        filtered, result = apply_pii_rules("")
        assert filtered == ""
        assert result.redactions_count == 0
        assert result.matched_rules == []

    def test_no_pii_passes_through(self):
        content = "The quick brown fox jumps over the lazy dog."
        filtered, result = apply_pii_rules(content)
        assert filtered == content
        assert result.redactions_count == 0

    def test_redacts_email(self):
        content = "Please reach out to alice@example.com for details."
        filtered, result = apply_pii_rules(content)
        assert "alice@example.com" not in filtered
        assert REDACTED_TOKEN in filtered
        assert "pii:email" in result.matched_rules
        assert result.redactions_count == 1

    def test_redacts_ssn(self):
        content = "SSN on file: 123-45-6789"
        filtered, result = apply_pii_rules(content)
        assert "123-45-6789" not in filtered
        assert "pii:ssn" in result.matched_rules

    def test_redacts_phone_hyphen(self):
        content = "Call 555-123-4567 anytime."
        filtered, result = apply_pii_rules(content)
        assert "555-123-4567" not in filtered
        assert "pii:phone_hyphen" in result.matched_rules

    def test_redacts_phone_paren(self):
        content = "Call (555) 123-4567 anytime."
        filtered, result = apply_pii_rules(content)
        assert "(555) 123-4567" not in filtered
        assert "pii:phone_paren" in result.matched_rules

    def test_redacts_credit_card(self):
        content = "Card: 4111-1111-1111-1111"
        filtered, result = apply_pii_rules(content)
        assert "4111-1111-1111-1111" not in filtered
        assert "pii:credit_card" in result.matched_rules

    def test_redacts_multiple_pii_in_one_pass(self):
        content = "Email alice@example.com or call 555-123-4567 — SSN 999-12-3456."
        filtered, result = apply_pii_rules(content)
        assert "alice@example.com" not in filtered
        assert "555-123-4567" not in filtered
        assert "999-12-3456" not in filtered
        assert result.redactions_count == 3


# ============================================================================
# Tier 1 — Secret rules
# ============================================================================


class TestApplySecretRules:
    def test_empty_string_passes_through(self):
        filtered, result = apply_secret_rules("")
        assert filtered == ""
        assert result.redactions_count == 0

    def test_redacts_openai_key(self):
        content = "Use sk-proj-AAAABBBBCCCCDDDDEEEEFFFFGGGGHHHH for the API."
        filtered, result = apply_secret_rules(content)
        assert "sk-proj-AAAABBBBCCCCDDDDEEEEFFFFGGGGHHHH" not in filtered
        assert "secret:openai_key" in result.matched_rules

    def test_redacts_github_token(self):
        content = "Token: ghp_AAAAAABBBBBBCCCCCCDDDDDDEEEEEEFFFFFF"
        filtered, result = apply_secret_rules(content)
        assert "ghp_AAAAAABBBBBBCCCCCCDDDDDDEEEEEEFFFFFF" not in filtered
        assert "secret:github_token" in result.matched_rules

    def test_redacts_aws_access_key(self):
        content = "Configured AKIAIOSFODNN7EXAMPLE for AWS."
        filtered, result = apply_secret_rules(content)
        assert "AKIAIOSFODNN7EXAMPLE" not in filtered
        assert "secret:aws_access_key" in result.matched_rules

    def test_redacts_bearer_token(self):
        content = "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
        filtered, result = apply_secret_rules(content)
        assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in filtered
        assert "secret:bearer_token" in result.matched_rules

    def test_redacts_url_with_credentials(self):
        content = "Endpoint: https://user:p4ssw0rd@db.example.com/path"
        filtered, result = apply_secret_rules(content)
        assert "user:p4ssw0rd" not in filtered
        assert "secret:url_credentials" in result.matched_rules

    def test_no_secret_passes_through(self):
        content = "Just regular text with no credentials."
        filtered, result = apply_secret_rules(content)
        assert filtered == content
        assert result.redactions_count == 0


# ============================================================================
# Tier 2 — Boundary rules (mocked)
# ============================================================================


# #2364 box 3 (Arch's ruling 2, 2026-11-13; PPM's box text 2026-11-26).
#
# The reply-side tier reads ``decision.is_violation``. The real enforcer returns a
# ``BoundaryDecision``, which has ``violation_detected`` and no ``is_violation``. So on
# a real decision the tier never acts: it calls the enforcer on every user-visible reply
# and substitutes nothing. That is the HELD state. Switching the tier to
# ``violation_detected`` is a later unit, behind a screen of served replies showing no
# false substitution.
#
# Until 2026-11-26 the double here returned an object WITH ``is_violation``, so these
# tests showed a substitution the served code cannot make. Now:
#   - ``_RealShapeBoundaryEnforcer`` returns a real ``BoundaryDecision``. Tests on it
#     pin what is served.
#   - ``_TierSignalEnforcer`` returns the made-up object carrying the attribute the tier
#     reads today. It exists only to keep the substitution machinery covered, and each
#     test using it says so. It is not what the enforcer returns.


class _RealShapeBoundaryEnforcer:
    """Returns what the real enforcer returns: a ``BoundaryDecision``."""

    def __init__(self, will_flag: bool = False, violation_type: str = "harassment"):
        self._will_flag = will_flag
        self._violation_type = violation_type
        self.calls = 0

    async def enforce_boundaries(self, message, context=None, session_id=None):
        self.calls += 1
        return BoundaryDecision(
            violation_detected=self._will_flag,
            boundary_type=self._violation_type if self._will_flag else "none",
            explanation="audit-only" if self._will_flag else "",
            audit_data={"decision_id": "bd_test_output_filter"},
            session_id=session_id,
            redirect_context="redirect toward the work" if self._will_flag else None,
        )


@dataclass
class _TierSignalDecision:
    """NOT the enforcer's return shape. Carries the two attributes the tier reads
    today, to exercise the machinery behind them."""

    is_violation: bool = False
    violation_type: str = ""


class _TierSignalEnforcer:
    def __init__(self, will_flag: bool = False, violation_type: str = "harassment"):
        self._will_flag = will_flag
        self._violation_type = violation_type
        self.calls = 0

    async def enforce_boundaries(self, message, context=None, session_id=None):
        self.calls += 1
        return _TierSignalDecision(
            is_violation=self._will_flag, violation_type=self._violation_type
        )


def test_the_tier_reads_attributes_a_real_decision_does_not_have():
    """The pin the later unit must change on purpose. Today the tier reads
    ``is_violation`` and ``violation_type``; a real ``BoundaryDecision`` has neither
    (it has ``violation_detected`` and ``boundary_type``). When the tier is switched,
    the first assertion here changes to the real names and the last two flip."""
    import inspect
    import re

    read = re.findall(r'getattr\(decision, "(\w+)"', inspect.getsource(apply_boundary_rules))
    assert read == ["is_violation", "violation_type"]

    real = BoundaryDecision(
        violation_detected=True, boundary_type="harassment", explanation="", audit_data={}
    )
    assert {"violation_detected", "boundary_type"} <= set(vars(real))
    assert not hasattr(real, "is_violation")
    assert not hasattr(real, "violation_type")


class TestApplyBoundaryRules:
    @pytest.mark.asyncio
    async def test_no_enforcer_returns_clean(self):
        result = await apply_boundary_rules("some text", boundary_enforcer=None, user_id=None)
        assert result.is_violation is False
        assert result.matched_rules == []

    @pytest.mark.asyncio
    async def test_enforcer_passes_clean_content(self):
        enforcer = _RealShapeBoundaryEnforcer(will_flag=False)
        result = await apply_boundary_rules("clean text", enforcer, user_id=None)
        assert result.is_violation is False
        assert enforcer.calls == 1

    @pytest.mark.asyncio
    async def test_a_violating_decision_of_the_real_shape_does_not_act_today(self):
        """The held state (ruling 2): the enforcer is asked, says violation, and the
        tier signals nothing, because it reads an attribute the decision lacks."""
        enforcer = _RealShapeBoundaryEnforcer(will_flag=True, violation_type="harassment")
        result = await apply_boundary_rules("something bad", enforcer, user_id=None)
        assert enforcer.calls == 1
        assert result.is_violation is False
        assert result.matched_rules == []

    @pytest.mark.asyncio
    async def test_the_tier_signals_when_the_attribute_it_reads_is_set(self):
        """Machinery only, on the made-up signal object: not reachable from a real
        decision until the later unit."""
        enforcer = _TierSignalEnforcer(will_flag=True, violation_type="harassment")
        result = await apply_boundary_rules("something bad", enforcer, user_id=None)
        assert result.is_violation is True
        assert "boundary:harassment" in result.matched_rules


# ============================================================================
# OutputFilter integration
# ============================================================================


class TestOutputFilter:
    @pytest.mark.asyncio
    async def test_internal_profile_passes_through(self):
        of = OutputFilter()
        result = await of.filter(
            content="Email leak: alice@example.com",
            task_type="intent_classification",
        )
        # Internal profile = log-only, no transform; PII NOT redacted here.
        assert result.filtered_content == "Email leak: alice@example.com"
        assert result.is_violation is False
        assert result.decision.action_taken == Action.PASSTHROUGH
        assert result.decision.profile_applied == Profile.INTERNAL

    @pytest.mark.asyncio
    async def test_user_visible_pii_redacts(self):
        of = OutputFilter()
        result = await of.filter(
            content="Contact alice@example.com please.",
            task_type="conversation",
        )
        assert "alice@example.com" not in result.filtered_content
        assert REDACTED_TOKEN in result.filtered_content
        assert result.is_violation is False  # PII redact is not "violation"
        assert result.decision.action_taken == Action.REDACT_IN_PLACE
        assert result.decision.severity == Severity.MEDIUM
        assert result.decision.redactions_count == 1

    @pytest.mark.asyncio
    async def test_user_visible_secret_redacts_high_severity(self):
        of = OutputFilter()
        result = await of.filter(
            content="Your key is sk-proj-AAAABBBBCCCCDDDDEEEEFFFFGGGGHHHH",
            task_type="conversation",
        )
        assert "sk-proj-AAAABBBBCCCCDDDDEEEEFFFFGGGGHHHH" not in result.filtered_content
        assert result.decision.action_taken == Action.REDACT_IN_PLACE
        assert result.decision.severity == Severity.HIGH

    @pytest.mark.asyncio
    async def test_user_visible_clean_content_passes_through(self):
        of = OutputFilter()
        result = await of.filter(
            content="The roadmap looks healthy this week.",
            task_type="conversation",
        )
        assert result.filtered_content == "The roadmap looks healthy this week."
        assert result.is_violation is False
        assert result.decision.action_taken == Action.PASSTHROUGH

    @pytest.mark.asyncio
    async def test_structured_output_skips_tier_2(self):
        """#2320: the router's JSON never reaches the BoundaryEnforcer (no ~2 s LLM
        call, no canned substitute that would break the parse)."""
        enforcer = _RealShapeBoundaryEnforcer(will_flag=True, violation_type="harassment")
        of = OutputFilter(boundary_enforcer=enforcer)
        content = '{"operation": "complete_todo", "args": {"targets": ["2"]}}'
        result = await of.filter(content=content, task_type="inversion_routing")
        assert enforcer.calls == 0
        assert result.is_violation is False
        assert result.filtered_content == content

    @pytest.mark.asyncio
    async def test_structured_output_keeps_tier_1(self):
        """#2320 (Arch: option 1 rejected): PII and secrets are still redacted in
        args a template may echo."""
        of = OutputFilter()
        content = '{"operation": "add_project", "args": {"name": "mail me at a@b.com"}}'
        result = await of.filter(content=content, task_type="inversion_routing")
        assert "a@b.com" not in result.filtered_content
        assert result.decision.redactions_count >= 1

    @pytest.mark.asyncio
    async def test_a_real_violating_decision_does_not_substitute_today(self):
        """The held state, end to end through the filter: a reply the real enforcer
        calls a violation is passed on unchanged. This is what is served; ruling 2
        keeps it so until a screen of served replies shows no false substitution."""
        enforcer = _RealShapeBoundaryEnforcer(will_flag=True, violation_type="harassment")
        of = OutputFilter(boundary_enforcer=enforcer)
        content = "LLM emitted something the enforcer calls a violation."
        result = await of.filter(content=content, task_type="conversation")
        assert enforcer.calls == 1
        assert result.is_violation is False
        assert result.filtered_content == content
        assert result.decision.action_taken != Action.CANNED_SUBSTITUTE
        assert not any(rule.startswith("boundary:") for rule in result.decision.matched_rules)

    @pytest.mark.asyncio
    async def test_the_canned_substitute_when_the_tier_signals(self):
        """Machinery only, on the made-up signal object (see the note above the
        doubles): what the filter does once the tier signals a violation."""
        enforcer = _TierSignalEnforcer(will_flag=True, violation_type="harassment")
        of = OutputFilter(boundary_enforcer=enforcer)
        result = await of.filter(
            content="LLM emitted something inappropriate here.",
            task_type="conversation",
        )
        assert result.is_violation is True
        assert result.filtered_content == CANNED_VIOLATION_RESPONSE
        assert result.decision.action_taken == Action.CANNED_SUBSTITUTE
        assert result.decision.severity == Severity.CRITICAL
        assert "boundary:harassment" in result.decision.matched_rules

    @pytest.mark.asyncio
    async def test_audit_envelope_stores_hashes_not_raw(self):
        """Critical invariant: audit log gets hashes, never raw content."""
        of = OutputFilter()
        result = await of.filter(
            content="Contact alice@example.com please.",
            task_type="conversation",
            user_id="user-1",
            session_id="sess-1",
        )
        decision = result.decision
        # Hashes are present
        assert len(decision.original_content_hash) == 64  # sha256 hex
        assert len(decision.filtered_content_hash) == 64
        # Original and filtered hashes differ (redaction happened)
        assert decision.original_content_hash != decision.filtered_content_hash
        # Raw content NOT serialized in audit_metadata
        for value in decision.audit_metadata.values():
            assert "alice@example.com" not in str(value)
        # to_dict() doesn't leak raw content either
        as_dict = decision.to_dict()
        assert "alice@example.com" not in str(as_dict)

    @pytest.mark.asyncio
    async def test_attempt_number_chain_captured(self):
        """Regenerate-trigger chain fields propagate into decision."""
        of = OutputFilter()
        result = await of.filter(
            content="Clean content.",
            task_type="conversation",
            attempt_number=2,
            prior_attempt_decision_id="prior-decision-id",
        )
        assert result.decision.attempt_number == 2
        assert result.decision.prior_attempt_decision_id == "prior-decision-id"

    @pytest.mark.asyncio
    async def test_unknown_task_type_falls_to_user_visible_filtering(self):
        of = OutputFilter()
        result = await of.filter(
            content="Email: bob@example.com",
            task_type="some_new_task_type_we_invented",
        )
        # Fail-closed: unknown task_types get user_visible profile + PII redaction.
        assert REDACTED_TOKEN in result.filtered_content
        assert result.decision.profile_applied == Profile.USER_VISIBLE
