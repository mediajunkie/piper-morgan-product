"""#2223 — an armed offer is acted on only under the principal that armed it.

Arch's ruling (decisions.log 2026-10-30 10:36 PT). The #846 store is
session-keyed and ``/api/v1/intent`` takes optional auth, so an anonymous turn
(or another user's) could pop an authenticated user's offer; the generic accept
then dispatched ``confirm_pending_action``, which re-dispatched the STORED
Intent carrying the arming user. Arch's probe on d59c5a2fc4: an anonymous "yes"
on the #1567 closed default question dispatched ``update_issue`` with the
arming user in its context.

These pins drive the REAL ``process_intent`` (model boundary explosive, GitHub
patched at the router) and spy on ``dispatch_workflow``:

- anonymous "yes" on an armed repo question → nothing dispatched, offer gone;
- anonymous "yes" on an armed destructive close confirm → nothing dispatched;
- a DIFFERENT authenticated user's "yes" → offer dropped silently, nothing
  dispatched, no handler of the offer's kind called (Arch 11:14 (1));
- the SAME user's "yes" → the existing accept path, unchanged;
- an anonymously armed record (names no principal) whose workflow declares a
  non-READ effect → acted on only by an anonymous turn; a signed-in turn drops
  it (Arch 11:14 (2)); a READ or undeclared one is unchanged. The shrink-only
  exception list is pinned by size.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingError, IntentService
from services.intent_service import offer_principal as op
from services.intent_service.classifier import IntentClassifier
from services.intent_service.destructive_confirm import (
    CONFIRM_PENDING_ACTION_WORKFLOW,
    build_confirmation_offer,
)
from services.intent_service.repo_clarification import RepoNameResolution
from services.shared_types import IntentCategory

ROUTER = "services.integrations.github.github_integration_router.GitHubIntegrationRouter"
RESOLVER = "services.integrations.github.repo_resolver"
REPO_CLAR = "services.intent_service.repo_clarification"
DISPATCH = "services.intent_service.workflow_dispatcher.dispatch_workflow"

_USER = "3f7b8a52-2223-4b00-9e00-000000002223"
_OTHER = "3f7b8a52-2223-4b00-9e00-0000000000bb"

# What an accepted offer of these kinds dispatches; none may run off a
# dropped offer.
_HELD = {CONFIRM_PENDING_ACTION_WORKFLOW, "update_issue", "close_issue"}


class _ExplosiveLLM:
    def __getattr__(self, name):
        raise AssertionError(f"LLM boundary touched ({name})")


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


async def _arm_repo_question(service, sid):
    """The #1567 closed default question ('say yes to use your default'),
    armed by the REAL update handler for _USER, with a held title update."""
    ask = "change the title of issue 108 to Testing in the test-Piper-Morgan repository"
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="update_issue",
        original_message=ask,
        confidence=1.0,
        context={"original_message": ask, "user_id": _USER},
    )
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
        await service._handle_update_issue(intent, "wf-2223", session_id=sid, user_id=_USER)
    offer = _pending(service, sid)
    assert offer is not None and offer["pending_action"]["kind"] == "issue_repo_question"


def _arm_close_confirm(service, sid, user_id=_USER):
    """The #1190 destructive close confirm, built by the REAL builder from a
    close intent stamped (as the host boundary stamps it) with ``user_id``."""
    ctx = {"original_message": "close issue #108"}
    if user_id:
        ctx["user_id"] = user_id
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="close_issue",
        original_message="close issue #108",
        confidence=1.0,
        context=ctx,
    )
    confirmation = build_confirmation_offer(intent)
    service.workflow_offer_service.set_pending_offer(sid, confirmation.offer, user_id=user_id)
    assert _pending(service, sid) is not None


async def _say(service, sid, message, user_id):
    """One turn through process_intent with dispatch spied and the GitHub
    write explosive unless ``write`` is given. A dropped offer routes the turn
    normally, which may reach the explosive model boundary: that is proof no
    offer seam claimed it, and is tolerated."""
    from services.intent_service import workflow_dispatcher as wd

    real = wd.dispatch_workflow
    spy = AsyncMock(side_effect=real)
    closed = {"number": 108, "title": "t", "state": "closed", "html_url": ""}
    write = AsyncMock(return_value=closed)
    result = None
    with (
        patch(DISPATCH, new=spy),
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=write),
    ):
        try:
            result = await service.process_intent(message=message, session_id=sid, user_id=user_id)
        except IntentProcessingError as exc:
            assert "LLM boundary touched" in str(exc) or "INTENT_CLASSIFICATION_FAILED" in str(
                exc
            ), str(exc)
    dispatched = [c.kwargs.get("workflow_type") for c in spy.await_args_list]
    return result, dispatched, write


class TestAnonymousYesDispatchesNothing:
    pytestmark = pytest.mark.asyncio

    async def test_anonymous_yes_on_repo_question(self, service):
        sid = "sess-2223-anon-repo"
        await _arm_repo_question(service, sid)
        with patch(f"{REPO_CLAR}.handle_repo_question_turn", new=AsyncMock()) as handler:
            result, dispatched, write = await _say(service, sid, "yes", None)
        handler.assert_not_awaited()
        assert not _HELD & set(dispatched), dispatched
        write.assert_not_awaited()
        assert _pending(service, sid) is None  # dropped, not re-armed
        if result is not None:
            assert "Updated issue" not in (result.message or "")

    async def test_anonymous_yes_on_close_confirm(self, service):
        sid = "sess-2223-anon-close"
        _arm_close_confirm(service, sid)
        result, dispatched, write = await _say(service, sid, "yes", None)
        assert not _HELD & set(dispatched), dispatched
        write.assert_not_awaited()
        assert _pending(service, sid) is None

    async def test_drop_is_logged_with_both_principals(self, service):
        from structlog.testing import capture_logs

        sid = "sess-2223-anon-log"
        _arm_close_confirm(service, sid)
        with capture_logs() as events:
            await _say(service, sid, "yes", None)
        drops = [e for e in events if e["event"] == "pending_offer_dropped_principal_mismatch"]
        assert len(drops) == 1
        assert drops[0]["reason"] == "recorded_principal_mismatch"
        assert drops[0]["offer_user"] == [_USER]
        assert drops[0]["turn_user"] is None
        assert drops[0]["workflow_type"] == CONFIRM_PENDING_ACTION_WORKFLOW


class TestDifferentUserYesDispatchesNothing:
    pytestmark = pytest.mark.asyncio

    async def test_other_user_yes_on_close_confirm(self, service):
        sid = "sess-2223-other-close"
        _arm_close_confirm(service, sid)
        result, dispatched, write = await _say(service, sid, "yes", _OTHER)
        assert not _HELD & set(dispatched), dispatched
        write.assert_not_awaited()
        assert _pending(service, sid) is None

    async def test_other_user_yes_on_repo_question_drops_silently(self, service):
        """Arch 11:14 (1): no handler of the offer's kind runs on a foreign
        principal's turn and nothing is rendered for the drop; the turn routes
        normally (here, toward the explosive model boundary)."""
        sid = "sess-2223-other-repo"
        await _arm_repo_question(service, sid)
        with patch(f"{REPO_CLAR}.handle_repo_question_turn", new=AsyncMock()) as handler:
            result, dispatched, write = await _say(service, sid, "yes", _OTHER)
        handler.assert_not_awaited()
        assert not _HELD & set(dispatched), dispatched
        write.assert_not_awaited()
        if result is not None:
            assert "hold off" not in (result.message or "")
            assert not (result.intent_data or {}).get("principal_mismatch")
        assert _pending(service, sid) is None


class TestSameUserYesUnchanged:
    pytestmark = pytest.mark.asyncio

    async def test_same_user_yes_on_close_confirm_runs_the_held_close(self, service):
        sid = "sess-2223-same-close"
        _arm_close_confirm(service, sid)
        result, dispatched, write = await _say(service, sid, "yes", _USER)
        # The existing accept path: the carrier re-dispatches the held close,
        # whose handler runs (here it reaches the #2205 repository ask, as the
        # unit environment has no default repository).
        assert dispatched[:2] == [CONFIRM_PENDING_ACTION_WORKFLOW, "close_issue"], dispatched
        assert result is not None and "#108" in result.message

    async def test_same_user_yes_on_repo_question_fires_the_held_update(self, service):
        sid = "sess-2223-same-repo"
        await _arm_repo_question(service, sid)
        # RESTATED for issue 2492 (Arch 2026-12-02, mail 01M8W40WBZ). The property this
        # guarded holds: the same user's "yes" is acted on (the principal check leaves it
        # alone). What it does changed: the kind handler binds the default and shows the
        # update's values question, writing nothing; the same user's second "yes" then
        # dispatches the held update, which writes.
        result, dispatched, write = await _say(service, sid, "yes", _USER)
        assert dispatched == [], dispatched
        write.assert_not_awaited()
        assert result is not None and result.message == (
            'Change the title of issue #108 in mediajunkie/piper-thing to "Testing"? (yes/no)'
        )
        result, dispatched, write = await _say(service, sid, "yes", _USER)
        assert "update_issue" in dispatched, dispatched
        assert write.await_count == 1
        assert write.await_args.kwargs["owner"] == "mediajunkie"


class TestUnrecordedPrincipalBehavesAsBefore:
    @pytest.mark.asyncio
    async def test_anonymous_armed_confirm_accepted_anonymously_as_today(self, service):
        """A record that names no principal (armed on an anonymous turn) is not
        touched by the check: the accept path runs exactly as before."""
        sid = "sess-2223-unrecorded"
        _arm_close_confirm(service, sid, user_id=None)
        assert op.recorded_offer_principals(_pending(service, sid)) == frozenset()
        result, dispatched, write = await _say(service, sid, "yes", None)
        assert dispatched[:2] == [CONFIRM_PENDING_ACTION_WORKFLOW, "close_issue"], dispatched

    @pytest.mark.asyncio
    async def test_anonymous_armed_write_offer_signed_in_yes_drops(self, service):
        """Arch 11:47 (B): an anonymously armed confirm (an unstamped
        ``pending_action``) is not acted on by a signed-in turn."""
        from structlog.testing import capture_logs

        sid = "sess-2223-anon-armed-signed-in"
        _arm_close_confirm(service, sid, user_id=None)
        with capture_logs() as events:
            result, dispatched, write = await _say(service, sid, "yes", _USER)
        assert not _HELD & set(dispatched), dispatched
        write.assert_not_awaited()
        assert _pending(service, sid) is None
        drops = [e for e in events if e["event"] == "pending_offer_dropped_principal_mismatch"]
        assert [d["reason"] for d in drops] == ["anonymous_pending_action_signed_in_turn"]
        assert drops[0]["offer_user"] == [] and drops[0]["turn_user"] == _USER

    @pytest.mark.asyncio
    async def test_anonymous_armed_read_offer_signed_in_yes_unchanged(self, service):
        """The soft ``meeting`` offer (declared READ) names no principal; a
        signed-in "yes" accepts it exactly as before."""
        from structlog.testing import capture_logs

        sid = "sess-2223-anon-meeting"
        service.workflow_offer_service.set_pending_offer(
            sid,
            {
                "workflow_type": "meeting",
                "offer_message": "Want me to help set up a meeting?",
                "question": "Want me to help set up a meeting?",
                "decline_message": "No worries.",
            },
            user_id=None,
        )
        with capture_logs() as events:
            result, dispatched, write = await _say(service, sid, "yes", _USER)
        assert dispatched[:1] == ["meeting"], dispatched
        assert not [e for e in events if e["event"] == "pending_offer_dropped_principal_mismatch"]

    @pytest.mark.asyncio
    async def test_anonymous_armed_read_pending_action_signed_in_yes_drops(self, service):
        """Arch 11:47 (B): the reminder time question (landing declared READ,
        handler saves) armed anonymously; a signed-in "yes" drops it and its
        handler never runs."""
        from structlog.testing import capture_logs

        from services.intent_service.todo_handlers import build_reminder_time_offer

        sid = "sess-2223-anon-reminder-time"
        service.workflow_offer_service.set_pending_offer(
            sid,
            build_reminder_time_offer("water the plants", None, question="When should I?"),
            user_id=None,
        )
        assert op.recorded_offer_principals(_pending(service, sid)) == frozenset()
        with (
            patch(
                "services.intent_service.todo_handlers.handle_reminder_time_turn", new=AsyncMock()
            ) as handler,
            capture_logs() as events,
        ):
            result, dispatched, write = await _say(service, sid, "yes", _USER)
        handler.assert_not_awaited()
        assert "clarify_reminder_time" not in dispatched, dispatched
        assert _pending(service, sid) is None
        drops = [e for e in events if e["event"] == "pending_offer_dropped_principal_mismatch"]
        assert [d["reason"] for d in drops] == ["anonymous_pending_action_signed_in_turn"]

    @pytest.mark.asyncio
    async def test_signed_in_action_required_offer_accepted_by_same_user_not_dropped(self, service):
        """Arch 11:47: the canonical ``action_required`` offer has no
        ``pending_action`` (never stamped) and an unregistered workflow; a
        signed-in user's own accept on the same session is NOT dropped and
        reaches the generic accept as today."""
        from structlog.testing import capture_logs

        sid = "sess-2223-own-action-required"
        service.workflow_offer_service.set_pending_offer(
            sid,
            {"workflow_type": "project_setup", "action_required": "configure_projects"},
            user_id=_USER,
        )
        # Today's accept for an unregistered workflow: dispatch returns None
        # and the turn goes to the floor door (stubbed here, no model).
        floor = AsyncMock(return_value=MagicMock(message="floor", intent_data={}))
        with patch.object(service, "_handle_unknown_intent", new=floor), capture_logs() as events:
            result, dispatched, write = await _say(service, sid, "yes", _USER)
        assert dispatched[:1] == ["project_setup"], dispatched
        floor.assert_awaited_once()
        assert floor.await_args.args[0].action == "project_setup"
        assert not [e for e in events if e["event"] == "pending_offer_dropped_principal_mismatch"]

    def test_action_required_offer_is_undeclared_and_unchanged(self):
        """The canonical ``action_required`` offers name no principal and their
        workflows are unregistered (no declared effect): never dropped."""
        for wf in ("priority_check", "project_setup", "setup"):
            rec = {"workflow_type": wf, "action_required": wf}
            assert op.principal_drop_reason(rec, _USER) is None
            assert op.principal_drop_reason(rec, None) is None

    def test_exception_list_is_shrink_only(self):
        """SHRINK-ONLY: the write-effect offer kinds that cannot record their
        principal. Lower this number when one leaves; never raise it."""
        assert len(op.UNRECORDED_PRINCIPAL_WRITE_OFFER_KINDS) <= 0


class TestRecordedPrincipal:
    def _intent(self, user_id=None):
        ctx = {"user_id": user_id} if user_id else {}
        return Intent(
            category=IntentCategory.EXECUTION,
            action="close_issue",
            original_message="close issue #1",
            confidence=1.0,
            context=ctx,
        )

    def test_payload_user_and_intent_user_both_count(self):
        rec = {"pending_action": {"user_id": "a", "intent": self._intent("a")}}
        assert op.recorded_offer_principals(rec) == {"a"}
        assert op.offer_principal_mismatch(rec, "a") is False
        assert op.offer_principal_mismatch(rec, None) is True
        assert op.offer_principal_mismatch(rec, "b") is True

    def test_disagreeing_records_never_match(self):
        rec = {"pending_action": {"user_id": "a", "intent": self._intent("b")}}
        assert op.offer_principal_mismatch(rec, "a") is True
        assert op.offer_principal_mismatch(rec, "b") is True

    def test_no_principal_without_pending_action_read_or_unregistered_never_drops(self):
        for rec in (
            {"workflow_type": "meeting"},
            {"workflow_type": "project_setup", "action_required": "configure_projects"},
            {"question": "no workflow at all"},
        ):
            assert op.principal_drop_reason(rec, None) is None
            assert op.principal_drop_reason(rec, "b") is None

    def test_no_principal_without_pending_action_registered_write_is_anonymous_only(self):
        rec = {"workflow_type": "standup_interview"}  # registered WRITE, no pending_action
        assert op.principal_drop_reason(rec, None) is None
        assert op.principal_drop_reason(rec, "b") == "anonymous_write_offer_signed_in_turn"

    def test_unstamped_pending_action_is_anonymous_only_whatever_its_effect(self):
        """Arch 11:47 (B): the store stamps every signed-in arm, so an
        unstamped ``pending_action`` came from an anonymous arm — READ landing
        (reminder time question), unregistered, or a held Intent alike."""
        from services.intent_service.todo_handlers import build_reminder_time_offer

        for rec in (
            build_reminder_time_offer("water the plants", None, question="When?"),
            {"pending_action": {"kind": "x", "user_id": None}},
            {
                "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
                "pending_action": {"intent": self._intent()},
            },
        ):
            assert op.principal_drop_reason(rec, None) is None
            assert op.principal_drop_reason(rec, "b") == "anonymous_pending_action_signed_in_turn"

    def test_floor_bound_offer_records_its_principal(self):
        from services.intent_service.unarmed_offer import build_floor_bound_offer_record

        rec = build_floor_bound_offer_record(
            command="add a project called X",
            question="Want me to?",
            action="add_project",
            user_id=_USER,
        )
        assert op.recorded_offer_principals(rec) == {_USER}
        anon = build_floor_bound_offer_record(
            command="add a project called X", question="Want me to?", action="add_project"
        )
        assert "user_id" not in anon["pending_action"]


class TestStoreStampsTheArmingPrincipal:
    """The store records the arming principal on any record carrying a
    ``pending_action`` that names none, whatever arm site built it, so a
    signed-in arm is never mistaken for an anonymous one at the pop seam."""

    def _svc(self):
        from services.intent_service.soft_invocation import WorkflowOfferService

        return WorkflowOfferService()

    def test_signed_in_arm_stamps_a_record_naming_no_principal(self):
        svc = self._svc()
        original = {
            "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
            "pending_action": {"kind": "k"},
        }
        svc.set_pending_offer("s-stamp", original, user_id=_USER)
        stored = svc._pending_offers["s-stamp"]
        assert stored is original  # stamped in place: the arm site's record
        assert stored["pending_action"]["user_id"] == _USER

    def test_existing_principal_and_anonymous_arms_are_untouched(self):
        svc = self._svc()
        named = {"workflow_type": "x", "pending_action": {"kind": "k", "user_id": _OTHER}}
        svc.set_pending_offer("s-named", named, user_id=_USER)
        assert svc._pending_offers["s-named"] is named
        anon = {"workflow_type": "x", "pending_action": {"kind": "k"}}
        svc.set_pending_offer("s-anon", anon, user_id=None)
        assert svc._pending_offers["s-anon"] is anon

    def test_records_without_pending_action_are_untouched(self):
        svc = self._svc()
        soft = {"workflow_type": "meeting", "question": "Want me to?"}
        svc.set_pending_offer("s-soft", soft, user_id=_USER)
        assert svc._pending_offers["s-soft"] is soft


class TestLastOfferIsPrincipalKeyed:
    """Arch 11:47 (C): the #852 ``last_offer`` hint can carry a value (the #1977
    hint is the user's own clause), and its store's principal key is the
    check. User A's hint is written through the real ``_track_offer_hint``;
    an anonymous turn and then a different signed-in turn on the SAME session
    run through the real ``process_intent`` read (intent_service ~2928) and
    see no hint (no ``contextual_offer_accepted`` / ``_expired`` event); A's
    own next turn then does (the positive control)."""

    pytestmark = pytest.mark.asyncio

    @staticmethod
    def _hint_events(events):
        return [
            e["event"]
            for e in events
            if e["event"] in ("contextual_offer_accepted", "contextual_offer_expired")
        ]

    async def test_anonymous_and_other_user_read_no_last_offer(self, service):
        import uuid

        from structlog.testing import capture_logs

        from services.intent_service.conversation_context import get_or_create_context

        sid = str(uuid.uuid4())
        service._track_offer_hint(
            {
                "offer_hint": {
                    "continuation_hint": "list the issues in acme/secret-repo",
                    "offer_text": "Want me to list the issues in acme/secret-repo?",
                }
            },
            sid,
            user_id=_USER,
        )
        assert get_or_create_context(sid, user_id=_USER).last_offer is not None

        for turn_user in (None, _OTHER):
            with capture_logs() as events:
                await _say(service, sid, "yes", turn_user)
            assert self._hint_events(events) == [], (turn_user, self._hint_events(events))
            assert get_or_create_context(sid, user_id=turn_user).last_offer is None
        # A's hint is untouched by the other principals' turns ...
        assert get_or_create_context(sid, user_id=_USER).last_offer is not None
        # ... and A's own turn reads it (positive control: the read is real).
        with capture_logs() as events:
            await _say(service, sid, "yes", _USER)
        assert self._hint_events(events) == ["contextual_offer_accepted"]


# --- Issue 2853: the same rule, pinned across every armed-answer kind ------------
#
# The reviews of issue 2808 asked whether a turn with NO principal could answer
# an offer a signed-in person armed. Arch's answer (mail
# 01MASVV2SY2981H8QCE2AX3KXF): it cannot, for any kind, because the pop seam
# drops such an offer before any kind handler runs. These pins hold that for
# every kind the chat module branches on, through ``process_intent``, and fail
# when a new kind is branched on without joining the list.


def _kinds_the_chat_module_branches_on():
    """Every pending-answer kind ``_process_intent_internal`` sends to a kind
    handler after the pop seam, read from its source, plus the grouped set."""
    import inspect
    import re

    from services.intent_service import grouped_confirm_ordinal as gco

    src = inspect.getsource(IntentService._process_intent_internal)
    after_seam = src[src.index("drop_offer_on_principal_mismatch(") :]
    found = set()
    for cond in re.findall(r'\.get\("kind"\)\s*(?:==|in)\s*(\([^)]*\)|"[a-z_]+")', after_seam):
        found.update(re.findall(r'"([a-z_]+)"', cond))
    return found | set(gco.GROUP_ANSWER_KINDS)


_ARMED_ANSWER_KINDS = sorted(
    {
        "add_project_confirm_question",
        "add_project_name_question",
        "add_project_offer_question",
        "complete_overdue_copy_confirm",
        "delete_todo_pick_question",
        "destructive_action_confirmation",
        "drafted_issue",
        "ftux_interview_question",
        "issue_repo_question",
        "link_repo_project_question",
        "link_repo_repository_question",
        "milestone_pick_question",
        "no_targets_statement_marker",
        "preference_forget_pick",
        "project_archive_pick_question",
        "project_todos_pick_question",
        "reminder_clear_correction",
        "reminder_clear_pick_target_question",
        "reminder_clear_verb_question",
        "reminder_task_question",
        "reminder_time_question",
        "standup_interview_invitation",
        "todo_group_line_question",
        "todo_overdue_line_offer",
        "todo_project_pick_question",
        "verify_inference",
    }
)


def test_the_kind_list_is_the_chat_modules_own_2853():
    """A kind handler added after the pop seam must join the parametrized pins."""
    assert _kinds_the_chat_module_branches_on() == set(_ARMED_ANSWER_KINDS)


class TestEveryArmedAnswerKindDropsOnANoPrincipalTurn2853:
    pytestmark = pytest.mark.asyncio

    @staticmethod
    def _arm(service, sid, kind):
        offer = {
            "workflow_type": "pin_2853_no_such_workflow",
            "pending_action": {"kind": kind, "todo_ids": ["pin-2853"], "ids": ["pin-2853"]},
        }
        service.workflow_offer_service.set_pending_offer(sid, offer, user_id=_USER)
        stored = _pending(service, sid)
        # The store stamps the arming principal on a record that names none.
        assert stored["pending_action"]["user_id"] == _USER
        return stored

    @pytest.mark.parametrize("kind", _ARMED_ANSWER_KINDS)
    @pytest.mark.parametrize("turn_user", [None, _OTHER], ids=["no-principal", "other-user"])
    async def test_the_offer_is_dropped_and_no_kind_handler_runs(self, service, kind, turn_user):
        from structlog.testing import capture_logs

        from services.intent_service import grouped_confirm_ordinal as gco

        sid = f"sess-2853-{kind}-{'anon' if turn_user is None else 'other'}"
        self._arm(service, sid, kind)
        with (
            capture_logs() as events,
            patch.object(gco, "handle_group_answer_turn", new=AsyncMock()) as grouped,
        ):
            result, dispatched, write = await _say(service, sid, "yes", turn_user)
        drops = [e for e in events if e["event"] == "pending_offer_dropped_principal_mismatch"]
        assert len(drops) == 1, drops
        assert drops[0]["reason"] == "recorded_principal_mismatch"
        assert drops[0]["kind"] == kind
        assert drops[0]["offer_user"] == [_USER]
        grouped.assert_not_awaited()
        write.assert_not_awaited()
        assert "pin_2853_no_such_workflow" not in dispatched
        assert not _HELD & set(dispatched), dispatched
        assert _pending(service, sid) is None  # dropped, not re-armed

    @pytest.mark.parametrize("kind", _ARMED_ANSWER_KINDS)
    async def test_the_arming_person_is_not_dropped(self, service, kind):
        """The other half: the same record met by its own principal is not
        dropped at the seam (what the kind handler then does is its own pin)."""
        from structlog.testing import capture_logs

        sid = f"sess-2853-{kind}-same"
        self._arm(service, sid, kind)
        with capture_logs() as events:
            try:
                await _say(service, sid, "yes", _USER)
            except Exception:  # noqa: BLE001 - a synthetic payload may not satisfy its handler
                pass
        assert not [e for e in events if e["event"] == "pending_offer_dropped_principal_mismatch"]
