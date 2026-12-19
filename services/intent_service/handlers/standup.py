"""Standup handlers for chat (issue 2580, step 2).

Moved out of ``services/intent/intent_service.py`` without a change to any body: each function here
was an ``IntentService`` method, and the method is now a one-line delegator that passes itself as
``svc``. A handler reads from ``svc`` only what the method read from ``self``.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, Dict, Optional

from services.domain.models import Intent
from services.intent.intent_service import (
    RESUME_ABANDON_REPLY,
    IntentProcessingResult,
)
from services.process import ProcessType
from services.process.standup_copy import STANDUP_RESUME_NOT_FOUND_REPLY
from services.standup.greeting import standup_greeting_for

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


async def _resume_suspended_standup(
    svc: "IntentService", user_id: str, session_id: str
) -> IntentProcessingResult:
    """
    Issue #889: Resume a suspended standup conversation.

    Transitions SUSPENDED → INITIATED so the ProcessRegistry will route
    subsequent messages to the standup handler.
    """
    from services.conversation.conversation_handler import _get_standup_components
    from services.shared_types import StandupConversationState
    from services.standup.conversation_handler import (
        _RESUME_PROMPTS,
        _format_capture_replay,
        _next_uncaptured_part_state,
    )

    manager, handler = _get_standup_components()

    # Find the suspended conversation for this user
    conv = await manager.get_conversation_by_user(user_id, include_suspended=True)

    if not conv or conv.state != StandupConversationState.SUSPENDED:
        return IntentProcessingResult(
            success=True,
            # CXO 2026-10-15 item 3: a statement plus an instruction,
            # nothing armed (was a "/standup" question).
            message=STANDUP_RESUME_NOT_FOUND_REPLY,
            intent_data={
                "category": "guidance",
                "action": "suspended_session_resume_failed",
                "confidence": 1.0,
                "context": {"user_id": user_id},
            },
            workflow_id=None,
            requires_clarification=False,
        )

    # #900 Phase 4: Resume protocol. Two paths:
    # - 3-part flow with partial capture → land directly at the next
    #   uncaptured part, replay what was captured, ask the next question.
    # - Legacy flow (no partial capture, has current_standup) →
    #   continue at INITIATED with the existing refinement message.
    partial = conv.partial_capture
    previous_state = conv.previous_state
    in_three_part_flow = previous_state in (
        StandupConversationState.GATHERING_YESTERDAY,
        StandupConversationState.GATHERING_TODAY,
        StandupConversationState.GATHERING_BLOCKERS,
    )

    if in_three_part_flow and partial is not None:
        next_state = _next_uncaptured_part_state(partial)
        await manager.transition_state(conv.id, next_state)
        conv = await manager.bind_session_id(conv.id, session_id)

        replay = _format_capture_replay(partial)
        prompt = _RESUME_PROMPTS[next_state]
        if replay:
            resume_msg = (
                f"Picking back up — here's what you'd already captured:\n\n" f"{replay}\n\n{prompt}"
            )
        else:
            resume_msg = f"Picking back up. {prompt}"

        return IntentProcessingResult(
            success=True,
            message=resume_msg,
            intent_data={
                "category": "execution",
                "action": "standup_conversation_resumed",
                "confidence": 1.0,
                "context": {
                    "conversation_id": conv.id,
                    "state": conv.state.value,
                    "resumed": True,
                    "resume_part": next_state.value,
                    "guided_process": ProcessType.STANDUP.value,
                },
            },
            workflow_id=None,
            requires_clarification=False,
        )

    # Legacy resume path (pre-#900 flow): SUSPENDED → INITIATED
    await manager.transition_state(conv.id, StandupConversationState.INITIATED)
    conv = await manager.bind_session_id(conv.id, session_id)

    resume_msg = "Great, let's pick up where we left off! "
    if conv.current_standup:
        resume_msg += (
            f"Here's what we had so far:\n\n{conv.current_standup}\n\n"
            "Would you like to continue refining this, or start fresh?"
        )
    else:
        resume_msg += "What would you like to include in your standup today?"

    # #1769 / #1766: the legacy either/or ask ARMS the one-turn
    # process-resume offer with its rendered copy (#1665). The now-active
    # conversation's guided rail claims the next turn in the normal case;
    # the arm covers the raced/re-suspended path and records what was
    # asked. The 3-part resume prompt above and the not-found copy are
    # deliberately NOT armed: the former is the standup machine's own ask
    # (consumed on its adopted state rail, #1739 table row 1), the latter
    # is a statement plus an instruction, not an offer (#1771 item 3).
    svc._arm_resume_offer(session_id, user_id, question=resume_msg)

    return IntentProcessingResult(
        success=True,
        message=resume_msg,
        intent_data={
            "category": "execution",
            "action": "standup_conversation_resumed",
            "confidence": 1.0,
            "context": {
                "conversation_id": conv.id,
                "state": conv.state.value,
                "resumed": True,
                "guided_process": ProcessType.STANDUP.value,
            },
        },
        workflow_id=None,
        requires_clarification=False,
    )


async def _abandon_suspended_standup(svc: "IntentService", user_id: str) -> IntentProcessingResult:
    """
    Issue #889: Abandon a suspended standup conversation.

    User declined to resume. Transition SUSPENDED → ABANDONED.
    """
    from services.conversation.conversation_handler import _get_standup_components
    from services.shared_types import StandupConversationState

    manager, _ = _get_standup_components()
    conv = await manager.get_conversation_by_user(user_id, include_suspended=True)

    if conv and conv.state == StandupConversationState.SUSPENDED:
        await manager.transition_state(conv.id, StandupConversationState.ABANDONED)

    return IntentProcessingResult(
        success=True,
        message=RESUME_ABANDON_REPLY,  # CXO 2026-10-14 21:50 (#1771)
        intent_data={
            "category": "guidance",
            "action": "suspended_session_declined",
            "confidence": 1.0,
            "context": {
                "user_id": user_id,
                "process_type": ProcessType.STANDUP.value,
            },
        },
        workflow_id=None,
        requires_clarification=False,
    )


async def _check_active_standup(
    svc: "IntentService", user_id: str, session_id: str, message: str
) -> Optional[IntentProcessingResult]:
    """
    Issue #585: Check for active standup conversation and route message directly.

    DEPRECATED (Issue #889): This method is superseded by the ProcessRegistry
    (ADR-049) which handles all guided process routing via
    _check_active_guided_process(). Retained for backward compatibility with
    tests in test_standup_routing_585.py that verify its existence.

    The ProcessRegistry + StandupProcessAdapter now handle:
    - Active session detection (check_active)
    - Message routing (handle_message)
    - Escape command interception (#888)
    - Timeout auto-suspend (#888)
    """
    try:
        from services.conversation.conversation_handler import _get_standup_components
        from services.shared_types import IntentCategory, StandupConversationState

        manager, handler = _get_standup_components()

        conversation = None
        if session_id:
            conversation = await manager.get_conversation_by_session(session_id)

        if not conversation:
            return None

        if conversation.state in (
            StandupConversationState.COMPLETE,
            StandupConversationState.ABANDONED,
            StandupConversationState.SUSPENDED,
        ):
            return None

        svc.logger.info(
            "Legacy _check_active_standup routing to active standup",
            user_id=user_id,
            conversation_id=conversation.id,
            state=conversation.state.value,
        )

        response = await handler.handle_turn(conversation, message)

        return IntentProcessingResult(
            success=True,
            message=response.message,
            intent_data={
                "category": IntentCategory.EXECUTION.value,
                "action": "standup_conversation_turn",
                "confidence": 1.0,
                "context": {
                    "conversation_id": conversation.id,
                    "state": response.state.value,
                    "bypassed_classification": True,
                },
            },
            workflow_id=None,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.warning(f"Could not check active standup: {e}")
        return None


async def _find_suspended_standup(svc: "IntentService", user_id: Optional[str]) -> Optional[Any]:
    """#1771 second seam: the user's SUSPENDED standup conversation, if
    any, from any chat (the same user-scoped lookup the registry's
    ``has_suspended_session`` uses). A lookup failure reads as "none":
    the caller then serves the turn it would have served before."""
    if not user_id:
        return None
    try:
        from services.conversation.conversation_handler import _get_standup_components
        from services.shared_types import StandupConversationState

        manager, _ = _get_standup_components()
        conv = await manager.get_suspended_for_user(user_id)
    except (
        Exception
    ) as e:  # silent-ok: logged; the standup ask is still answered, the paused one stays SUSPENDED
        svc.logger.warning("suspended_standup_lookup_failed", error=str(e), user_id=user_id)
        return None
    if conv is None or getattr(conv, "state", None) != StandupConversationState.SUSPENDED:
        return None
    return conv


async def _start_standup_conversation(
    svc: "IntentService", user_id: str, session_id: str, *, interview_accepted: bool = False
) -> IntentProcessingResult:
    """
    Issue #585: Start a new interactive standup conversation.

    This method is called when the user sends /standup command.
    It creates a new conversation via StandupConversationHandler.

    Args:
        user_id: Authenticated user ID
        session_id: Session identifier
        interview_accepted: #1837 — True ONLY from the offer-acceptance
            seam (run_standup_interview_workflow): the user already said
            yes to the interview, so the flow starts at the first
            question instead of re-greeting, and the mode-fork teaching
            line stays quiet (they just chose a mode).

    Returns:
        IntentProcessingResult with the initial conversation greeting
    """
    try:
        from services.conversation.conversation_handler import _get_standup_components
        from services.shared_types import IntentCategory, StandupConversationState

        manager, handler = _get_standup_components()

        # Check for existing active conversation
        existing = (
            await manager.get_conversation_by_session(session_id, include_suspended=True)
            if session_id
            else None
        )
        if not existing or existing.state in (
            StandupConversationState.COMPLETE,
            StandupConversationState.ABANDONED,
        ):
            # #1771 second seam: a standup paused in ANOTHER chat is the
            # user's, not the session's (has_suspended_session is
            # user-scoped too). Without this, a fresh ask in a new chat
            # started a second conversation and orphaned the paused one.
            existing = await svc._find_suspended_standup(user_id)
        if existing and existing.state not in (
            StandupConversationState.COMPLETE,
            StandupConversationState.ABANDONED,
        ):
            # Active session exists - offer to continue or restart
            response_msg = (
                "You have a standup conversation in progress. "
                "Would you like to continue where you left off, or start fresh?\n"
                "Reply 'continue' or 'restart'."
            )
            # #1769 / #1766: this ask ARMS the one-turn process-resume
            # offer with its rendered copy — a next-turn "yes"/"restart"
            # binds to what was actually asked (#1665). If the
            # conversation is ACTIVE the guided-process rail claims the
            # reply first and the arm expires unused; it is load-bearing
            # exactly when the conversation is SUSPENDED.
            svc._arm_resume_offer(session_id, user_id, question=response_msg)
            return IntentProcessingResult(
                success=True,
                message=response_msg,
                intent_data={
                    "category": IntentCategory.EXECUTION.value,
                    "action": "standup_session_exists",
                    "confidence": 1.0,
                    "context": {
                        "conversation_id": existing.id,
                        "state": existing.state.value,
                    },
                },
                workflow_id=None,
                requires_clarification=False,
            )

        # Start new standup conversation. #1837: an accepted invitation
        # arms the interview itself — the flag rides initial_context into
        # conversation.context so the handler skips the re-greeting and
        # the REFINING restate branch can see the offer it would otherwise
        # be structurally blind to.
        response = await handler.start_conversation(
            session_id=session_id,
            user_id=user_id,
            initial_context=({"interview_offer_accepted": True} if interview_accepted else None),
        )

        svc.logger.info(
            "Started interactive standup conversation",
            user_id=user_id,
            session_id=session_id,
            state=response.state.value,
        )

        return IntentProcessingResult(
            success=True,
            # #1511: one deterministic teaching line on the OPENING only —
            # the interview names the quick report so both modes are
            # discoverable from either. #1591 changed the taught phrase
            # from 'give me my standup' to 'my standup report': once a
            # verified standup_mode=interview preference exists, the
            # GENERIC phrasing redirects to the interview (stored — not
            # re-inferred), so the taught escape must carry the explicit
            # report token. Still deterministically claimed (the
            # _is_standup_query 'my standup' cue matches; \breport\b hits
            # the handler's report-token branch); bare 'standup' remains
            # conflated by the LLM classifier and is not taught.
            # #1837: when the user just ACCEPTED the interview offer, the
            # mode fork is settled — re-offering the quick report is the
            # exact turn-2 noise from PM's live transcript. The teaching
            # line stays on the /standup-command door only.
            message=(
                response.message
                if interview_accepted
                else (
                    f"{response.message}\n\n"
                    "Want the quick report instead? Say 'my standup report'."
                )
            ),
            intent_data={
                "category": IntentCategory.EXECUTION.value,
                "action": "standup_started",
                "confidence": 1.0,
                "context": {
                    "state": response.state.value,
                    "requires_input": response.requires_input,
                    "suggestions": response.suggestions,
                },
            },
            workflow_id=None,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Failed to start standup conversation: {e}")
        return IntentProcessingResult(
            success=False,
            message="Unable to start standup conversation. Please try again.",
            intent_data={
                "category": "EXECUTION",
                "action": "standup_error",
                "confidence": 1.0,
            },
            error=str(e),
            error_type="StandupConversationError",
        )


def _is_standup_query(message: str) -> bool:
    """#1269: detect a request for the on-demand DERIVED standup ("give me my standup",
    "what's my standup", "show my standup") so it routes to the StandupAssembler rather
    than the LLM classifier (which conflates standup with get_project_status — verified
    2026-06-18). Deterministic + unit-testable. Does NOT match the interactive `/standup`
    command (handled separately) or incidental mentions ("how do I run a standup meeting")."""
    m = " ".join(message.strip().lower().rstrip("?!.").split())
    if "standup" not in m or m.startswith("/"):
        return False
    cues = (
        "my standup",  # give me / show / what's / see / get … my standup
        "standup please",
        "today's standup",
        "todays standup",
        "standup for today",
        "give me the standup",
        "show me the standup",
        "me the standup",
    )
    return any(cue in m for cue in cues)


async def handle_standup_query(
    svc: "IntentService",
    intent: Intent,
    workflow_id: str,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
) -> IntentProcessingResult:
    """Handle show_standup/get_standup query actions — the on-demand standup DERIVED
    over the live entity catalog (#1269: StandupAssembler reading the same Radar
    EntitySources + calendar), replacing the hollow source:"fallback" path. This is the
    QUERY/on-demand surface; the interactive ``/standup`` capture flow
    (StandupConversationHandler, #585) is a separate path and is untouched.

    Scopes to the authenticated ``user_id`` (``current_user.sub`` — the SAME identity
    Radar uses), threaded via the dispatch rail's ``pass_user_id=True``. NOT the
    session_id — the standup is the user's, not the session's. Anonymous (``user_id``
    None) → the sources degrade to an honest empty summary.

    #1511 (MVP slice — pure disambiguation): ``session_id`` is threaded (claim site +
    dispatch rail) ONLY so the interview-token branch below can key the interactive
    flow to the session; the report itself still ignores it.

    #1591 (Production/PUB half — preference capture + invitation), a CONSUMER of the
    #1510 verified-inference rail (services/intent_service/verified_inference.py):

    - **Stored preference honored, never re-inferred**: a verified ``standup_mode``
      in the rail's store redirects a generic standup ask to the interview (or keeps
      the report, invitation-free). Read via ``get_verified_inference`` — the ONE
      preference persistence (PPM+CXO: no local standup store).
    - **CXO's three properties**: the report renders FIRST and COMPLETE; the
      invitation (or a low-confidence read-back) is appended AFTER; declining is one
      cheap turn and changes nothing — same report next time, no thinning.
    - **PPM's empty rule**: an empty read has nothing to demonstrate — fail honestly
      and lead with the invitation instead (discriminator: ``summary.is_empty()``).
    - **Preference inference**: repeated mode choices feed the rail's shared
      confidence gate; low-confidence signals arm the rail's read-back (acceptance
      stores source=user_verified via the verify_inference workflow); high-confidence
      follows the rail's auto-apply semantics.
    Both asks bind via the EXISTING #846 pending-offer carrier (#1529 ordering —
    offer beats resume-check — holds by construction; no second offer mechanism).

    #1651 (offer-context-loss fix): when the user has an OVERDUE todo, the
    non-empty report's closing copy offers to mark the single strongest
    (most overdue) one done, with the todo's id BOUND into the same #846
    carrier (``services/intent_service/standup_todo_offer.py``) — so
    acceptance ("yes" / "Yes mark the overdue todo done.") completes THAT
    todo by id, never by title-matching the user's phrasing. When it arms,
    the #1591 mode asks stay quiet for the turn (one-slot store, one ask).
    """
    from services.intent_service import standup_preferences as sp
    from services.intent_service import verified_inference as vi

    # #1511: "two standups wear one name." This handler claims all standup
    # phrasings, which left the EXISTING interactive interview (#585,
    # StandupConversationHandler) unaddressable from chat. #1431 pattern —
    # a token branch INSIDE the already-claiming handler, sanctioned under
    # the routing moratorium (no pre-classifier pattern or prompt changes):
    # an explicit interview token dispatches the existing interview flow
    # instead of the report. Neither mode's behavior changes. Without a
    # session_id there is no conversation to key the interview to, so we
    # fall through to the report (whose teaching line names the interview).
    message_text = (
        intent.original_message or intent.context.get("original_message", "") or ""
    ).lower()

    # ── #1591 declaration path (PM live 2026-08-13) — checked FIRST ──
    # "use the standup interview format by default from now on" contains
    # the interview token; without this ordering the token branch below
    # would START an interview instead of storing the declared default.
    # A declaration is the highest-confidence signal there is: stored
    # directly via the rail (source=user_declared, confidence 1.0) with
    # confirmation copy — never a read-back question, never a fabricated
    # floor promise. In-handler branch only (#1431 pattern): the turn is
    # here because a standup surface already claimed it; the tokenless
    # phrasing is a #1595 corpus row, not claimed.
    declared_standup_mode = sp.detect_standup_mode_declaration(message_text)
    if declared_standup_mode is not None:
        if not user_id:
            return IntentProcessingResult(
                success=True,
                message=sp.DECLARATION_NO_USER_MESSAGE,
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "standup_mode_declared": declared_standup_mode,
                    "persisted": False,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )
        _persisted = await vi.store_verified_inference(
            user_id,
            sp.STANDUP_MODE_KEY,
            declared_standup_mode,
            source=vi.SOURCE_USER_DECLARED,
            confidence=1.0,
        )
        svc.logger.info(
            "Standup-mode declaration stored (#1591)",
            user_id=user_id,
            standup_mode=declared_standup_mode,
            persisted=_persisted,
        )
        return IntentProcessingResult(
            success=True,
            message=sp.declaration_confirmation(declared_standup_mode, _persisted),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "standup_mode_declared": declared_standup_mode,
                "persisted": _persisted,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    # user_id required too: the interview is the USER's flow — an anonymous
    # interview would key state to nobody (#1532 class). Anonymous falls
    # through to the report, which degrades to the honest empty summary.
    if session_id and user_id and re.search(r"\binterview\b|\binteractive\b", message_text):
        # #1591: an explicit interview choice is mode-preference EVIDENCE
        # (the issue's own example signal) — recorded in the transient
        # tally, never stored directly (only verified values are stored).
        sp.record_mode_choice(user_id, sp.MODE_INTERVIEW)
        svc.logger.info(
            "Standup interview token detected — dispatching interactive flow (#1511)",
            user_id=user_id,
            session_id=session_id,
        )
        return await svc._start_standup_conversation(user_id, session_id)

    # #1591: symmetric explicit report token — the escape hatch that keeps
    # the report reachable for a user whose STORED preference is the
    # interview (without it, the interview's own teaching line would loop
    # them back into the interview forever). Same #1431 token-branch shape
    # as the interview token: handler-internal, no claim widening.
    explicit_report = bool(re.search(r"\breport\b|\bquick\b", message_text))

    # #1591: stored preference consumed FIRST (the rail's "stored — not
    # re-inferred each time"): a hit skips inference entirely. Fail-safe
    # direction is the rail's (a storage error reads as "nothing stored").
    stored_mode = None
    _stored: Optional[Dict[str, Any]] = None
    if user_id:
        _stored = await vi.get_verified_inference(user_id, sp.STANDUP_MODE_KEY)
        if _stored:
            stored_mode = _stored.get("value")
    if stored_mode == sp.MODE_INTERVIEW and session_id and user_id and not explicit_report:
        svc.logger.info(
            "Stored standup-mode preference honored — dispatching interview (#1591)",
            user_id=user_id,
            session_id=session_id,
            # stored_mode is set only from a truthy _stored; `or {}` is the
            # mypy-visible spelling of that fact.
            source=(_stored or {}).get("source"),
        )
        return await svc._start_standup_conversation(user_id, session_id)

    try:
        from services.standup.assembler import build_user_standup_summary

        summary = await build_user_standup_summary(user_id)

        if summary.is_empty():
            # #1771 second seam (Web's served run 2026-10-14 21:42): a
            # PAUSED standup outranks the empty-source reply. Before, an
            # account with no connected source answered "I don't have
            # anything to build your standup from yet" here and the
            # continue/restart offer was unreachable, so CXO's "Just ask
            # when you want to pick it back up" was not true. Empty branch
            # only: a non-empty report still renders as asked.
            # The ask itself is _start_standup_conversation's (one door,
            # one copy, armed there).
            if session_id and user_id and await svc._find_suspended_standup(user_id):
                svc.logger.info(
                    "standup_ask_offers_paused_standup",
                    user_id=user_id,
                    session_id=session_id,
                )
                return await svc._start_standup_conversation(user_id, session_id)
            # #1591 / PPM's rule: an empty report is "a null result wearing
            # a report's format" — nothing to demonstrate, so demonstrate-
            # then-ask yields to fail-honestly-and-offer: say so plainly
            # and the invitation IS the first move. No mode choice is
            # recorded (an empty render demonstrates nothing) and no
            # inference runs. A stored preference (either mode) or an
            # in-session decline suppresses the armed offer — the honest
            # empty statement stands alone with the teaching line.
            # Symmetric anti-nag (see the non-empty branch): a declined
            # mode read-back quiets the empty-lead invitation too.
            #
            # #2076 (CXO): when GitHub needs reconnecting, "no observed
            # activity in your connected tools" presents a source that
            # cannot be read as an empty one. Code names it instead. The
            # summary's own degraded record (the read failed STALE_TOKEN,
            # b1fbfa3da1) answers first with no second lookup; otherwise
            # the status service's needs_reconnecting is asked.
            github_stale = summary.github_needs_reconnecting() is True
            if not github_stale:
                from services.integrations.integration_status_service import (
                    github_needs_reconnecting,
                )

                github_stale = await github_needs_reconnecting(user_id)
            # #2182: a source whose read failed (calendar, documents, GitHub
            # unreachable) is said, never folded into "no observed activity".
            degraded_line = ""
            failed_sources = list(summary.degraded_sources or [])
            if not github_stale and failed_sources:
                from services.domain.models import degraded_head

                degraded_line = degraded_head(failed_sources, list(summary.degraded_details or []))
            empty_lead, empty_standalone = sp.empty_standup_copy(github_stale, degraded_line)
            invite = (
                # #1665: the empty branch renders the empty lead — the
                # builder stores that exact copy as the offer's question.
                # session_id required: an offer armed without a session
                # would key to nobody (#1532 class) — sessionless takes
                # the honest standalone empty statement below.
                sp.build_interview_invitation(user_id, session_id, question=empty_lead)
                if session_id
                and stored_mode is None
                and not vi.was_declined(session_id, sp.STANDUP_MODE_KEY)
                else None
            )
            _empty_invite_armed = False
            if invite is not None and session_id:
                svc.workflow_offer_service.set_pending_offer(session_id, invite, user_id=user_id)
                empty_message = empty_lead
                _empty_invite_armed = True
            else:
                empty_message = empty_standalone
            _empty_intent_data: Dict[str, Any] = {
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "context": {"standup_data": summary.to_dict(), "empty": True},
            }
            if _empty_invite_armed:
                # #1652: same one-slot store, same rail funnel — the
                # empty-lead invitation needs the no-clobber flag exactly
                # as #1651's bound offer does (this was the third
                # flag-less arm site; the issue filed two).
                _empty_intent_data["standup_interview_invitation_pending"] = True
            return IntentProcessingResult(
                success=True,
                message=empty_message,
                intent_data=_empty_intent_data,
                workflow_id=workflow_id,
                requires_clarification=False,
                clarification_type=None,
            )

        # #1591: a served, non-empty report the user asked for is a (weak)
        # report-mode choice — evidence for the inference below.
        sp.record_mode_choice(user_id, sp.MODE_REPORT)

        # #1511: one deterministic teaching line — the report names the
        # interview so the guided mode is discoverable. Copy teaches
        # 'my standup interview' because that phrasing is claimed by the
        # existing _is_standup_query cue ("my standup") and therefore
        # routes deterministically; bare "standup interview" is not a
        # claimed phrasing (widening the claim is off-limits under the
        # moratorium). #1591 layers at most ONE ask onto it per turn:
        # the read-back (low-confidence inferred preference) or the
        # invitation — never both, and never before the complete report.
        trailing = "Want the guided version instead? Say 'my standup interview'."

        # ── #1651: closing offer on a SPECIFIC referent binds its id ──
        # PM live 2026-08-18: the standup offered "mark that overdue todo
        # done?", PM accepted verbatim, and the acceptance fell to
        # complete_todo's title matching ('overdue' as a title → not
        # found). When the user has an overdue todo, the closing copy now
        # offers the action WITH the todo's id bound into the #846
        # pending-offer carrier (the reminder-clear/drafted-issue idiom):
        # acceptance dispatches STANDUP_COMPLETE_TODO_WORKFLOW on the
        # BOUND id; decline drops honestly; off-intent abandons via the
        # pop (#1631 prose discrimination inherited at the generic seam).
        # One-slot store discipline: when this arms, the #1591 mode asks
        # below stay quiet this turn (a bound action on the user's own
        # data outranks a mode nudge that honestly repeats later); the
        # single strongest referent is bound — never an unbound "that
        # one". Failure isolation: a todo-read hiccup never blanks the
        # standup (the assembler's per-source rule) and arms nothing.
        standup_todo_offer_armed = False
        if session_id and user_id:
            try:
                from services.intent_service import standup_todo_offer as sto

                _overdue, _overdue_zone = await sto.overdue_todos_and_zone(
                    svc.todo_handlers.todo_service, user_id
                )
                if _overdue:
                    _todo_offer = sto.build_overdue_todo_offer(
                        user_id,
                        session_id,
                        _overdue[0],
                        more_overdue=len(_overdue) - 1,
                        user_zone=_overdue_zone,
                    )
                    if _todo_offer is not None:
                        svc.workflow_offer_service.set_pending_offer(
                            session_id, _todo_offer.offer, user_id=user_id
                        )
                        trailing = _todo_offer.question
                        standup_todo_offer_armed = True
                        svc.logger.info(
                            "standup_todo_offer_armed",
                            todo_id=_todo_offer.offer["pending_action"]["todo_id"],
                            overdue_count=len(_overdue),
                            session_id=session_id,
                        )
            except Exception as e:  # silent-ok: logged; the standup renders complete without the offer — a todo hiccup must never blank or block the report (#1425 honesty owns the todo surfaces' own failure disclosure)
                svc.logger.warning("standup_todo_offer_failed", error=str(e), user_id=user_id)
        # #1591 anti-nag, symmetric: a "no" to EITHER standup ask (the
        # invitation or the mode read-back) quiets BOTH for the session —
        # a user who just declined does not get a different question on
        # the very next report (CXO: cheap to decline means the decline
        # buys quiet, not a rephrased ask). Session-scoped via the rail's
        # decline memory; nothing is stored, and a fresh session may ask
        # again (the honest interim: a repeated invitation that is cheap
        # to decline).
        declined_any_ask = vi.was_declined(session_id, sp.INVITE_DECLINE_KEY) or vi.was_declined(
            session_id, sp.STANDUP_MODE_KEY
        )
        # #1652: which of the two #1591 asks (if either) armed this turn —
        # the flag stamped below is what keeps _apply_soft_offer from
        # clobbering the just-armed ask on the rail-dispatched path
        # (#1651's fix carried the flag for its NEW offer only; these two
        # pre-existing arms rode the same one-slot store unprotected).
        standup_read_back_armed = False
        standup_invitation_armed = False
        if (
            session_id
            and user_id
            and stored_mode is None
            and not declined_any_ask
            # #1651: the one-slot #846 store already holds the bound
            # offer this turn — the mode asks return on a later
            # report (the invitation is recurring by design, CXO).
            and not standup_todo_offer_armed
        ):
            asked = False
            signal = sp.infer_mode_signal(user_id)
            if signal is not None:
                inferred_mode, confidence = signal
                meta_mode = await vi.get_meta_mode(user_id)
                decision = vi.decide(confidence, meta_mode)
                if decision is vi.VerificationDecision.READ_BACK:
                    offer = vi.build_read_back_offer(
                        user_id,
                        sp.STANDUP_MODE_KEY,
                        inferred_mode,
                        sp.MODE_DESCRIPTIONS[inferred_mode],
                        confidence=confidence,
                        session_id=session_id,
                    )
                    if offer is not None:  # None = declined this session (anti-nag)
                        svc.workflow_offer_service.set_pending_offer(
                            session_id, offer.offer, user_id=user_id
                        )
                        trailing = offer.question
                        asked = True
                        standup_read_back_armed = True
                elif decision is vi.VerificationDecision.AUTO_APPLY:
                    # Rail auto-apply semantics: apply without a read-back.
                    # Stored ONLY under a trust meta-preference (the rail's
                    # SOURCE_META_AUTO provenance); DEFAULT high-confidence
                    # applies without storing — PM's ruling stores VERIFIED
                    # values, and this one wasn't read back.
                    if meta_mode is vi.VerificationMetaMode.TRUST_INFERENCES:
                        await vi.store_verified_inference(
                            user_id,
                            sp.STANDUP_MODE_KEY,
                            inferred_mode,
                            source=vi.SOURCE_META_AUTO,
                            confidence=confidence,
                        )
                    if inferred_mode == sp.MODE_INTERVIEW:
                        svc.logger.info(
                            "Standup-mode inference auto-applied — dispatching interview (#1591)",
                            user_id=user_id,
                            confidence=confidence,
                        )
                        return await svc._start_standup_conversation(user_id, session_id)
                    # Confidently-report user: don't nag with the invitation.
                    asked = True
            if not asked:
                # #1665: this branch renders INVITE_AFTER_REPORT as the
                # trailing ask — store that exact copy on the record.
                invite = sp.build_interview_invitation(
                    user_id, session_id, question=sp.INVITE_AFTER_REPORT
                )
                if invite is not None:  # None = declined this session / unarmable
                    svc.workflow_offer_service.set_pending_offer(
                        session_id, invite, user_id=user_id
                    )
                    trailing = sp.INVITE_AFTER_REPORT
                    standup_invitation_armed = True

        _intent_data = {
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
            "context": {"standup_data": summary.to_dict()},
        }
        if standup_todo_offer_armed:
            # #1651: the rail path funnels through _apply_soft_offer,
            # which shares the one-slot #846 store — the flag tells it
            # not to clobber the just-armed bound offer.
            _intent_data["standup_todo_offer_pending"] = True
        # #1652: the same one-line treatment for the two older #1591
        # arms (the asks are mutually exclusive per turn — one-slot
        # store, at most one flag stamps).
        if standup_read_back_armed:
            _intent_data["verify_inference_read_back_pending"] = True
        if standup_invitation_armed:
            _intent_data["standup_interview_invitation_pending"] = True
        # #2079: the greeting follows the user's clock ("Hi!" when the
        # zone is unknown), never the server's.
        greeting = await standup_greeting_for(user_id)
        return IntentProcessingResult(
            success=True,
            # CXO property 1 pinned in the string shape itself: the
            # complete report prose renders first; the single trailing
            # ask (teaching line / invitation / read-back / the #1651
            # bound offer) comes after.
            message=f"{greeting} {summary.to_prose()}\n\n{trailing}",
            intent_data=_intent_data,
            workflow_id=workflow_id,
            requires_clarification=False,
            clarification_type=None,
        )
    except Exception as e:  # silent-ok: #1423 — top-level handler boundary; the failure is now an HONEST error result (success=False + error/error_type surfaced to the route) with traceback, not a success=True "degraded" lie
        svc.logger.error("Standup generation failed", error=str(e), user_id=user_id, exc_info=True)
        return IntentProcessingResult(
            success=False,
            message=(
                "I couldn't put your standup together just now — something went "
                "wrong on my end while assembling it. Please try again in a moment."
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "context": {},
            },
            workflow_id=workflow_id,
            requires_clarification=False,
            clarification_type=None,
            error=str(e),
            error_type="standup_generation_error",
        )
