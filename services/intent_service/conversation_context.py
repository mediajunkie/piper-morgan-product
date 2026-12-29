"""
Discourse Working State (#427 MUX-IMPLEMENT-CONVERSE-MODEL)

Tracks conversational state to enable:
- Context-dependent phrase resolution
- Turn-by-turn memory within a session

(#1768, 2026-09-12: the rule-based follow-up detectors — FollowUpType,
FOLLOW_UP_PATTERNS, detect_follow_up, resolve_follow_up — and the
extract_temporal_reference/extract_topic annotators were deleted with their
sole caller, classify_conscious. The lens stack push/pop/reset trio went with
them.)

(#1863, 2026-09-23, Rule-0 rip, Arch GO: the writer-less lens surface —
ConversationTurn.lens, ConversationContext.current_lens, ConversationContext.
lens_stack (incl. its #953 persisted slice), and the small-fry
ConversationTurn.temporal_reference/topic/entity_references +
ConversationContext.last_temporal_reference — were deleted outright. No
writer ever existed for any of them post-#1768: the only producer was
classify_conscious's follow-up annotators, already gone. The #820
soft-invocation read and the #822 lens/workflow affinity boost (which failed
closed on the always-None value) were removed with their source. Design
record: docs/internal/architecture/design-records/
design-record-lens-surface-rip-1863-2026-09-23.md. Existing DB rows may still
carry the legacy lens_stack/current_lens keys inside the layer4_state JSONB
blob — apply_persisted_state's isinstance guard ignores unknown keys, pinned
by tests/unit/services/intent_service/
test_layer4_hydration_ignores_legacy_lens_keys_1863.py. No migration.)

Design principle: "Intent inherits from context when ambiguous"

The 10-turn context window (per PM-034) enables natural conversation
without surveillance-level tracking.

Architecture (#1207 unification, 2026-06-12 — where this module sits):
- This module's ``ConversationContext`` is the in-process **discourse
  working state** — a per-(user, session) PROJECTION the classifier/floor
  read and annotate (recent-turn window, last offer, floor flags,
  provenance sidecar). It is NOT the domain Conversation aggregate
  and is NOT a system of record.
- The system of record is the database, reached only through
  ``ConversationManager`` (services/conversation/conversation_manager.py):
  turns hydrate IN via ``hydrate_turns_from_db()`` (#1122) and the Layer-4
  slice via ``apply_persisted_state()`` (#953); completed turns + state
  persist OUT at the process_intent outer seam via
  ``save_conversation_turn``. This module performs no I/O of its own.
- ``hydrate_turns_from_db`` is the single domain→working-state turn
  mapping point; ``build_recent_history`` is the single prompt-shaped
  reader. Add consumers to those, not new copies.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

import structlog

from services.domain.models import Intent
from services.intent_service.list_remainder import ListComplete, ListRemainder

logger = structlog.get_logger()


@dataclass
class LastOffer:
    """Tracks the most recent contextual offer for continuation detection (#852).

    When Piper makes a contextual offer ("Would you like me to explain more?"),
    this stores the continuation hint so the next turn's classifier knows what
    "yes" refers to. One-turn memory — cleared on every new turn regardless.

    Bright-line rule (Chief Architect): If "yes" invokes a named workflow,
    it arms the #846 pending-offer store (``WorkflowOffer`` /
    ``set_pending_offer``). If "yes" means "continue/elaborate," use this.

    #1855 (Arch ruling, 2026-09-23): the reserved never-built ``offer_type``
    value was DELETED rather than built. It was never instantiated, never set and
    never checked — a reservation for a property the #846 store already owns
    cleanly. Building the adapter would have created a SECOND independently-
    truthful answer to "is anything armed this turn," and two such stores drift.
    One authority, not two. (Live values: ``"contextual"`` — the #852 default —
    and ``"process_resume"``, the #889/#1769 resume rail.)
    """

    offer_type: str
    continuation_hint: str  # What to continue with, e.g. "explain how project context works"
    offer_text: str = ""  # Original offer text for logging/debugging


@dataclass
class ConversationTurn:
    """
    A single turn in the conversation.

    Captures the message, intent, and key entities for reference resolution.
    """

    id: UUID = field(default_factory=uuid4)
    timestamp: datetime = field(default_factory=datetime.now)
    message: str = ""
    response: Optional[str] = None  # #922: Piper's response, added after processing
    intent: Optional[Intent] = None

    @property
    def age_seconds(self) -> float:
        """How old this turn is in seconds."""
        return (datetime.now() - self.timestamp).total_seconds()


@dataclass
class CreatedTodo:
    """The todo or reminder this session CREATED most recently (#1987) — the
    referent of a bare "delete that reminder" / "delete it" on a later turn.
    ``kind`` is "reminder" or "todo" (it names the row in copy)."""

    id: str
    text: str
    kind: str
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class RecordedRead:
    """#2270 (Arch 11-07 17:53): a read this session actually performed, recorded by
    the read's own handler on success, so a later turn can state it as a fact (the
    floor's honesty rule unchanged: this is code-held state, not a prior reply
    vouching for itself). ``covered`` names what the read covered, in copy words."""

    op: str
    target: str
    covered: str
    at: datetime = field(default_factory=datetime.now)


@dataclass
class ShownIssue:
    """2459 (Arch's rule 1): what the session's last issue READ handed the person.

    Written by the read's own code from the read's DATA (the status gather's open-issue
    set, the issue listing), never parsed from reply text. ``repository`` ("owner/name")
    and ``number`` are both set only when that read showed exactly ONE issue whose
    repository the data carried; otherwise both are None, which says "the last read was
    not a single issue", so an earlier single is never reused after it. ``shown_at`` is
    timezone-aware UTC, so it orders against the creation ledger's ``created_at``.
    """

    repository: Optional[str] = None
    number: Optional[int] = None
    shown_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def single(self) -> bool:
        return self.repository is not None and self.number is not None


@dataclass
class NumberedList:
    """The last NUMBERED list this session rendered — the only thing an
    ordinal target may index (1943, CXO's rule). ``kind`` names the list in
    copy ("reminders", "due reminders", "active to-dos"); ``ids``/``texts``
    are in the order shown, 1-based for the user."""

    kind: str
    ids: list[str]
    texts: list[str]
    shown_at: datetime = field(default_factory=datetime.now)
    # #2219 Gap A (CXO 11-06 07:35): a grouped line ("review prs (×3)") is ONE
    # number but several rows. ``groups[i]`` holds every copy's id on line i+1, in
    # list order (``ids[i]`` is its first). Empty for every list that shows one
    # row per line, so those writers and readers are unchanged.
    groups: list[list[str]] = field(default_factory=list)


@dataclass
class ConversationContext:
    """
    Tracks the conversational context for a session.

    Maintains a sliding window of recent turns to enable:
    - Reference resolution
    - Intent inheritance
    """

    session_id: UUID = field(default_factory=uuid4)
    user_id: Optional[UUID] = None
    turns: list[ConversationTurn] = field(default_factory=list)
    max_turns: int = 10  # PM-034: 10-turn context window
    max_age_minutes: int = 30  # Conversations older than 30 min are stale

    # Issue #852: Track last contextual offer for continuation detection
    last_offer: Optional[LastOffer] = None

    # Issue #913: Track whether last response was a floor hit (continuation rate)
    last_response_was_floor: bool = False
    last_floor_category: Optional[str] = None

    # Issue #953: one-shot guard so the async floor path hydrates persisted
    # Layer-4 state (last_offer + floor flags) from the DB exactly
    # once per in-memory context lifetime (on resume / restart). Not persisted,
    # not part of equality (compare=False).
    _hydrated: bool = field(default=False, compare=False, repr=False)

    # #1688: the FTUX empty-state interview's bound answer -- session-scoped
    # working state, set at the offer seam (first_contact.handle_ftux_
    # interview_turn) and surfaced to the floor via the context assembler.
    # WITHIN-SESSION use only: cross-session recall is #1705 (Leg D
    # increment 6) and does not exist; no surface may claim otherwise.
    ftux_interview_answer: Optional[str] = None

    # 1943 (CXO's rule, 2026-10-06): an ORDINAL ("the first three", "#2")
    # resolves only against a list the user was last shown NUMBERED — never
    # against a fresh query that may have shifted, never guessed. The render
    # that numbers a list records exactly what it showed, in order.
    # In-memory, within-session (not serialized; a restart forgets it, and an
    # ordinal then reads as unresolved — the honest ask — not as a guess).
    last_numbered_list: Optional["NumberedList"] = None

    # #2270: reads this session performed (most recent last, capped at 5). In-memory,
    # within-session, like last_numbered_list.
    recorded_reads: list["RecordedRead"] = field(default_factory=list)

    # #1987: the row this session just CREATED ("Reminder saved: …"), so the
    # next turn's "delete that reminder" / "delete it" has a referent the
    # #1666 gate can bind BY ID into its title-bound confirm — never a guess
    # against a list the user did not point at. Same lifetime rules as
    # last_numbered_list: in-memory, within-session, forgotten on restart
    # (the gate then falls to the honest which-todo ask).
    last_created_todo: Optional["CreatedTodo"] = None
    # #2233: todo ids whose due-reminder line this principal's session has been
    # shown (once per reminder per session). In-memory, like the fields above; keyed by
    # _context_key(session, principal), so another principal starts empty.
    surfaced_reminder_ids: set[str] = field(default_factory=set)
    # #2095 (ADR-078 D1 amendment): a create that the handler could not declare in
    # its result (the todo handlers answer with a plain string) is parked here for
    # the central observer, which pops it after the turn. Owner-scoped by the
    # context's user_id; never read across sessions.
    pending_created_activity: Optional[Any] = None  # one dict, or a list of dicts (#2094)
    # #2205 (CXO's A4 words, 2026-10-29): the repository of this session's LAST issue
    # create when GitHub refused it, so a bare "Show me that issue." says the create
    # didn't go through instead of asking for a number. Set by the create handler where
    # it renders a definite refusal; cleared by the next create that lands. Owner-scoped
    # by the context key (user, session); in-memory, never persisted (a restart forgets
    # it and the read falls back to the plain ask, never a false claim).
    last_create_refused_repo: Optional[str] = None
    # 2459 (Arch's rule 1): the issue the session's last issue read showed, when it
    # showed exactly one (else a not-single marker). Kept OUT of the session activity
    # ledger: showing an issue is not something done. Owner-scoped by the context key
    # (user, session); in-memory, never persisted (a restart forgets it, and the read
    # falls back to the ledger head or the plain ask, never a guess).
    last_shown_issue: Optional["ShownIssue"] = None

    # #1762 (epic 6): the unrendered tail of the most recent capped list, so
    # "…and N more" is a claim we can CASH (GatherOutcome §5b). DELIBERATELY
    # NOT the ``last_offer`` rail above: that rail is always-cleared at turn
    # start (the #852 one-turn invariant), which is exactly the property the
    # #1770 no-clobber peek's soundness rests on — and a capped-list offer is
    # the kind users answer LATE (CXO 2026-09-13), so it needs a lifetime the
    # rail must not grow. Own store, own lifetime, rail untouched.
    #
    # Survival form, stated (CXO's per-tier ruling, READ × PRIVATE →
    # LOW_CEREMONY): PERSISTING — it survives arbitrary intervening turns
    # until cashed, declined, replaced by a newer capped list, or stale past
    # REMAINDER_MAX_AGE_MINUTES. Admissible because cashing FIRES NOTHING: it
    # prints lines already gathered. Not persisted across process restart
    # (#953 hydration untouched); a lost remainder degrades to the honest
    # "that list has moved" turn, never a silent re-fetch.
    pending_list_remainder: Optional[ListRemainder] = None

    # #2040 (Arch): "the last list rendered whole", a SEPARATE record from the
    # remainder (never an armed offer; nothing binds to it). Session-scoped like
    # the remainder, but ONE turn: popped at the top of every turn by
    # ``IntentService._pop_last_list_complete``, because the line it licenses
    # ("that was the full list") is about the reply just before. In-process
    # only; a lost fact degrades to the hold-only line, never a false claim.
    last_list_complete: Optional[ListComplete] = None

    # #2189 row 1 (Arch's direction, 2026-10-28): the #846 pending offer rides
    # this slice. ``WorkflowOfferService`` keeps its session-keyed dict as a
    # CACHE; this is the record, written through on every set/pop and
    # round-tripped by to_persistable_state / apply_persisted_state, so a
    # restart re-arms the offer instead of letting "yes" land on nothing.
    # ``pending_offer_id`` (uuid4, minted at arm time) is the idempotency key:
    # a pop records it as ``last_consumed_offer_id`` and a hydrated offer
    # carrying a consumed id is dropped, never run twice. A hydrated offer
    # older than REMAINDER_MAX_AGE_MINUTES is dropped and leaves
    # ``pending_offer_lapsed`` for one turn (CXO's lapsed-offer word).
    pending_offer: Optional[Dict[str, Any]] = None
    pending_offer_armed_at: Optional[datetime] = None
    pending_offer_id: Optional[str] = None
    last_consumed_offer_id: Optional[str] = None
    pending_offer_lapsed: bool = field(default=False, compare=False)

    # #2189 row 11 (CXO: Harmful; Arch: same carrier): the session mute of
    # proactive pushes ("stop suggesting things"), set by the floor at the
    # mute utterance. Persisted with the slice so a restart does not quietly
    # undo what the user asked for. No expiry: the mute is for the session.
    push_session_muted_at: Optional[datetime] = None

    # Issue #1030 R4: per-turn provenance sidecar for "why did you suggest that?"
    # citations. Keyed by ConversationTurn.id. Values are dicts of
    # {domain_context_key: {source, identifier, fetch_timestamp, ...}} representing
    # what context the floor had available when composing that turn's response.
    # Pruned in lockstep with self.turns via _prune_old_turns() so size is bounded
    # by max_turns + max_age_minutes (per PM R2 disposition + Survey 3 recommendation).
    turn_provenance: dict = field(default_factory=dict)

    def add_turn(
        self,
        message: str,
        intent: Optional[Intent] = None,
    ) -> ConversationTurn:
        """
        Add a new turn to the conversation.

        Automatically prunes old turns to maintain the context window.
        """
        turn = ConversationTurn(
            message=message,
            intent=intent,
        )
        self.turns.append(turn)
        self._prune_old_turns()
        return turn

    def _prune_old_turns(self) -> None:
        """Remove turns outside the context window."""
        # Remove by age
        cutoff = datetime.now() - timedelta(minutes=self.max_age_minutes)
        self.turns = [t for t in self.turns if t.timestamp > cutoff]

        # Remove by count (keep most recent)
        if len(self.turns) > self.max_turns:
            self.turns = self.turns[-self.max_turns :]

        # #1030 R4: prune turn_provenance entries in lockstep with turns.
        # Without this, the sidecar would grow unbounded over long sessions
        # (R2 risk from R4 design). Keep only entries for turns still present.
        if self.turn_provenance:
            kept_ids = {t.id for t in self.turns}
            self.turn_provenance = {k: v for k, v in self.turn_provenance.items() if k in kept_ids}

    def get_turn_provenance(self, turn_id: UUID) -> Optional[dict]:
        """Issue #1030 R4: lookup provenance for a specific turn id.

        Returns None if the turn id isn't in the sidecar (either turn never had
        provenance attached, or it was pruned out of the 10-turn / 30-min window).
        """
        return self.turn_provenance.get(turn_id)

    def get_last_turn_provenance(self) -> Optional[dict]:
        """Issue #1030 R4: lookup provenance for the most recent turn that has any.

        Walks self.turns in reverse to find the newest turn with a provenance
        entry. Skips turns without provenance (user-only turns, errors, etc.).

        Bug-fix 2026-06-02: also handle the case where turn_provenance was
        written (Step 6) but conv_ctx.turns is empty — happens because
        IntentClassifier.classify() (the basic path used by intent_service)
        doesn't run conv_ctx.add_turn(). In that case fall back to the
        most-recently-inserted entry in turn_provenance (Python dicts preserve
        insertion order since 3.7), which represents the prior turn's
        provenance even when no turn-tracking happened.

        Returns the provenance dict or None.
        """
        for turn in reversed(self.turns):
            if turn.id in self.turn_provenance:
                return self.turn_provenance[turn.id]
        # Fallback: turn tracking didn't happen but a write did
        if self.turn_provenance:
            return next(reversed(list(self.turn_provenance.values())), None)
        return None

    def get_previous_assistant_turn(self) -> Optional[ConversationTurn]:
        """Issue #1030 R4: return the most recent turn that has an assistant
        response AND provenance available.

        Used by ProvenanceHandler to ground the citation in a specific prior
        turn ('when I mentioned X...'). Returns None if no eligible turn exists.
        """
        for turn in reversed(self.turns):
            if turn.response and turn.id in self.turn_provenance:
                return turn
        return None

    # ---- #2189: the pending offer on the slice ----

    def arm_pending_offer(self, record: Dict[str, Any]) -> str:
        """Arm ``record`` as this session's pending offer; returns its new
        ``offer_id``. Every arm is a new offer, so a re-armed record (the
        same dict re-set after a pop) gets a fresh id and is never mistaken
        for the one already consumed."""
        offer_id = str(uuid4())
        self.pending_offer = record
        self.pending_offer_armed_at = datetime.now()
        self.pending_offer_id = offer_id
        self.pending_offer_lapsed = False
        return offer_id

    def pop_pending_offer(self) -> Optional[Dict[str, Any]]:
        """Clear and return the pending offer. A popped offer is spent: its id
        becomes ``last_consumed_offer_id`` (persisted) and joins the
        process-level consumed set, the two halves of the idempotency
        backstop."""
        from services.intent_service.pending_offer_slice import note_consumed

        record = self.pending_offer
        if record is not None and self.pending_offer_id:
            self.last_consumed_offer_id = self.pending_offer_id
            note_consumed(self.pending_offer_id)
        self.pending_offer = None
        self.pending_offer_armed_at = None
        self.pending_offer_id = None
        return record

    def _hydrate_pending_offer(self, persisted: Any) -> None:
        """Re-arm a persisted offer after a restart (#2189), fail-safe.

        A live in-memory offer always wins (it is newer than the DB). Dropped
        silently: a malformed record, a consumed id, an offer older than
        REMAINDER_MAX_AGE_MINUTES (that one leaves ``pending_offer_lapsed``
        for the next turn's accept-shaped check)."""
        from services.intent_service.list_remainder import REMAINDER_MAX_AGE_MINUTES
        from services.intent_service.pending_offer_slice import (
            decode_offer_record,
            was_consumed,
        )

        if self.pending_offer is not None or not isinstance(persisted, dict):
            return
        offer_id = persisted.get("offer_id")
        if not isinstance(offer_id, str) or not offer_id:
            return
        if offer_id == self.last_consumed_offer_id or was_consumed(offer_id):
            logger.info("pending_offer_hydrate_dropped_consumed", offer_id=offer_id)
            return
        try:
            armed_at = datetime.fromisoformat(persisted["armed_at"])
        except (KeyError, TypeError, ValueError):
            armed_at = datetime.min  # fail toward STALE, as the tombstone does
        age_seconds = (datetime.now() - armed_at).total_seconds()
        if age_seconds > REMAINDER_MAX_AGE_MINUTES * 60:
            self.pending_offer_lapsed = True
            logger.info("pending_offer_hydrate_dropped_stale", offer_id=offer_id)
            return
        record = decode_offer_record(persisted.get("record"))
        if record is None:
            return
        self.pending_offer = record
        self.pending_offer_armed_at = armed_at
        self.pending_offer_id = offer_id
        logger.info("pending_offer_rehydrated", offer_id=offer_id)

    def _persistable_pending_offer(self) -> Optional[Dict[str, Any]]:
        from services.intent_service.pending_offer_slice import encode_offer_record

        if self.pending_offer is None or not self.pending_offer_id:
            return None
        encoded = encode_offer_record(self.pending_offer)
        if encoded is None:
            return None
        return {
            "record": encoded,
            "armed_at": (self.pending_offer_armed_at or datetime.now()).isoformat(),
            "offer_id": self.pending_offer_id,
        }

    # ---- Layer-4 persistence (#953 CONTEXT-PERSIST) ----
    # The persistable slice of context = the in-memory-only state that dies on
    # restart/refresh: last_offer + the floor-continuation flags. NOT turns
    # (persisted via ConversationRepository/ConversationTurnDB) and NOT
    # turn_provenance (persisted to ConversationTurnDB.metadata, #1030 R4). These
    # (de)serialize the slice for the ConversationDB.context JSONB column; the
    # async persist/hydrate wiring at the floor seam is the companion increment.
    #
    # #1863 (2026-09-23): lens_stack was dropped from this slice — it had no
    # writer anywhere in production (see module docstring). Existing DB rows
    # may still carry a legacy "lens_stack" key inside layer4_state;
    # apply_persisted_state below simply no longer reads it (isinstance-guard
    # pattern below already treats unknown/legacy keys as no-ops — pinned in
    # test_layer4_hydration_ignores_legacy_lens_keys_1863.py). No migration.

    def to_persistable_state(self) -> dict[str, Any]:
        """Serialize the restart-fragile context slice to a JSON-safe dict.

        Round-trips with ``apply_persisted_state``. Excludes turns + provenance
        (persisted elsewhere). #953.
        """
        return {
            "last_offer": (
                {
                    "offer_type": self.last_offer.offer_type,
                    "continuation_hint": self.last_offer.continuation_hint,
                    "offer_text": self.last_offer.offer_text,
                }
                if self.last_offer is not None
                else None
            ),
            "last_response_was_floor": self.last_response_was_floor,
            "last_floor_category": self.last_floor_category,
            # #1688: session-scoped (the persisted slice is keyed by THIS
            # session) -- surviving a mid-session restart is not
            # cross-session recall, which stays #1705's.
            "ftux_interview_answer": self.ftux_interview_answer,
            # #1784 (Lead ruling, 2026-09-24, option 1 — the cheap tombstone):
            # ``pending_list_remainder`` is in-process only (list_remainder.py
            # module docstring), so a restart/eviction makes it ABSENT, not
            # stale, and the #1762 consume seam silently falls through instead
            # of giving the §5b-i honest "that list has moved" turn. Persist
            # ONLY the tombstone fields — kind/shown/held_total/
            # source_total_display/armed_at — NEVER the item ``lines``. A
            # hydrated tombstone always carries an empty ``lines`` tuple, which
            # is exactly what makes ``_check_pending_list_remainder``'s
            # existing ``not remainder.lines`` guard take the render_moved
            # branch on its own — no new branching logic, and no path that
            # could ever cash a tombstone.
            "pending_list_remainder": (
                {
                    "kind": self.pending_list_remainder.kind,
                    "shown": self.pending_list_remainder.shown,
                    "held_total": self.pending_list_remainder.held_total,
                    "source_total_display": self.pending_list_remainder.source_total_display,
                    "armed_at": self.pending_list_remainder.armed_at.isoformat(),
                }
                if self.pending_list_remainder is not None
                else None
            ),
            # #2189 row 1: the #846 pending offer + its idempotency record.
            # An unpersistable record writes None (logged), never a raise.
            "pending_offer": self._persistable_pending_offer(),
            "last_consumed_offer_id": self.last_consumed_offer_id,
            # #2189 row 11: the session mute of proactive pushes.
            "push_session_muted_at": (
                self.push_session_muted_at.isoformat()
                if self.push_session_muted_at is not None
                else None
            ),
        }

    def apply_persisted_state(self, state: Optional[dict[str, Any]]) -> None:
        """Hydrate the context slice from a persisted dict (inverse of
        ``to_persistable_state``). Fail-safe + backward-compatible: ``None`` or a
        missing/legacy key leaves the corresponding field at its default, so a
        context with no persisted state behaves exactly as before. #953.
        """
        if not state:
            return
        offer = state.get("last_offer")
        if isinstance(offer, dict) and offer.get("continuation_hint") is not None:
            self.last_offer = LastOffer(
                offer_type=offer.get("offer_type", "contextual"),
                continuation_hint=offer.get("continuation_hint", ""),
                offer_text=offer.get("offer_text", ""),
            )
        elif offer is None and "last_offer" in state:
            self.last_offer = None
        if "last_response_was_floor" in state:
            self.last_response_was_floor = bool(state.get("last_response_was_floor"))
        if "last_floor_category" in state:
            self.last_floor_category = state.get("last_floor_category")
        if "ftux_interview_answer" in state:  # #1688; legacy states lack the key
            answer = state.get("ftux_interview_answer")
            self.ftux_interview_answer = str(answer) if answer is not None else None
        # #1784: hydrate the tombstone. ``lines=()`` and ``offer_text=""`` are
        # deliberate, not omissions — the persisted dict never carried item
        # lines to restore, and ``offer_text`` is unused at the LOW_CEREMONY
        # tier every #1762 arm site declares (``evaluate_acceptance`` only
        # consults ``armed_question`` at NAMED_OBJECT), so there is nothing
        # honest to reconstruct it from. A hydrated tombstone therefore can
        # only ever reach ``render_moved`` at the consume seam, never
        # ``render_cash`` — see ``_check_pending_list_remainder``'s
        # ``not remainder.lines`` guard.
        if "pending_list_remainder" in state:
            remainder_state = state.get("pending_list_remainder")
            if isinstance(remainder_state, dict) and remainder_state.get("kind"):
                try:
                    armed_at = datetime.fromisoformat(remainder_state["armed_at"])
                except (KeyError, TypeError, ValueError):
                    # Malformed/missing timestamp: fail toward STALE, never
                    # toward an arm that looks freshly made this turn.
                    armed_at = datetime.min
                self.pending_list_remainder = ListRemainder(
                    kind=str(remainder_state.get("kind", "")),
                    shown=int(remainder_state.get("shown") or 0),
                    held_total=int(remainder_state.get("held_total") or 0),
                    source_total_display=str(remainder_state.get("source_total_display", "")),
                    lines=(),
                    offer_text="",
                    armed_at=armed_at,
                    accepts_request_questions=True,
                )
            else:
                self.pending_list_remainder = None
        # #2189 row 1: the consumed id first, so a hydrated offer that was
        # already spent is recognised and dropped.
        consumed = state.get("last_consumed_offer_id")
        if isinstance(consumed, str) and consumed and self.last_consumed_offer_id is None:
            self.last_consumed_offer_id = consumed
        if "pending_offer" in state:
            self._hydrate_pending_offer(state.get("pending_offer"))
        # #2189 row 11: the push mute. A live mute is never un-set by hydration.
        muted_at = state.get("push_session_muted_at")
        if isinstance(muted_at, str) and self.push_session_muted_at is None:
            try:
                self.push_session_muted_at = datetime.fromisoformat(muted_at)
            except ValueError:
                pass  # silent-ok: malformed timestamp leaves the mute unset (today's behaviour)

    @property
    def last_turn(self) -> Optional[ConversationTurn]:
        """Get the most recent turn."""
        return self.turns[-1] if self.turns else None

    @property
    def last_intent(self) -> Optional[Intent]:
        """Get the intent from the most recent turn."""
        return self.last_turn.intent if self.last_turn else None

    @property
    def is_active(self) -> bool:
        """Check if there's an active conversation."""
        if not self.turns:
            return False
        return self.last_turn.age_seconds < (self.max_age_minutes * 60)


# #1768 (2026-09-12): FOLLOW_UP_PATTERNS, detect_follow_up, resolve_follow_up,
# extract_temporal_reference, and extract_topic were deleted here — their sole
# production caller was classify_conscious (deleted in the same commit).
#
# #1863 (2026-09-23): the fields those annotators would have populated —
# ConversationTurn.temporal_reference/topic/entity_references and
# ConversationContext.last_temporal_reference/last_topic — were deleted too:
# stored-never-populated since the annotators went, zero readers outside this
# module. Same cut as the lens surface above.


# Session storage (in-memory for now, can be backed by Redis/DB later)
_conversation_contexts: dict[str, ConversationContext] = {}


def _context_key(session_id: str, user_id: Optional[str] = None) -> str:
    """Build composite key for user-scoped context storage (#817)."""
    return f"{user_id or 'anonymous'}:{session_id}"


def get_or_create_context(
    session_id: str,
    user_id: Optional[str] = None,
) -> ConversationContext:
    """
    Get or create a conversation context for a session.

    Args:
        session_id: The session identifier
        user_id: Optional user identifier (#817: used for scoped storage key)

    Returns:
        The conversation context
    """
    key = _context_key(session_id, user_id)
    if key not in _conversation_contexts:
        # Defensive UUID parsing — session_id may not be a valid UUID
        # (a Slack session id, for one; issue 2725 removed the old shared literal)
        try:
            parsed_session = UUID(session_id) if session_id else uuid4()
        except (ValueError, AttributeError):
            parsed_session = uuid4()

        try:
            parsed_user = UUID(user_id) if user_id else None
        except (ValueError, AttributeError):
            parsed_user = None

        _conversation_contexts[key] = ConversationContext(
            session_id=parsed_session,
            user_id=parsed_user,
        )
    return _conversation_contexts[key]


def clear_context(session_id: str, user_id: Optional[str] = None) -> None:
    """Clear the conversation context for a session.

    NOTE: Not yet called in production. Reserved for explicit session cleanup
    (e.g., logout, session timeout). (Audit: #827, 2026-02-18)
    """
    key = _context_key(session_id, user_id)
    if key in _conversation_contexts:
        del _conversation_contexts[key]


def contexts_for_session(session_id: str) -> list[ConversationContext]:
    """Every registered context for ``session_id``, whatever principal key it
    sits under (#2189). The #846 offer is keyed by session alone (an auth
    change between turns must not lose it), while the registry is keyed
    principal:session, so the slice write-through looks across both."""
    suffix = f":{session_id}"
    return [ctx for key, ctx in list(_conversation_contexts.items()) if key.endswith(suffix)]


def snapshot_session_slice(session_id: str, user_id: Optional[str] = None) -> dict[str, Any]:
    """The persistable slice of this session's context, now (#2189). Both
    persist seams call it: the end-of-turn write beside the turn save, and the
    early write at the #846 pop seam for a write-effect offer."""
    return get_or_create_context(session_id, user_id=user_id).to_persistable_state()


def build_recent_history(
    session_id: Optional[str],
    user_id: Optional[str] = None,
    *,
    max_turns: int = 6,
    exclude_in_flight: bool = True,
) -> list[dict[str, str]]:
    """Build role/content conversation history for LLM prompts (#1122).

    The single shared history source for the floor's "Recent conversation"
    block and slot-filling antecedent resolution — replaces 7 hand-copied
    builder blocks that had drifted (two carried a positional `turns[:-1]`
    exclusion that silently dropped the latest prior turn whenever the
    current turn hadn't been recorded yet).

    The in-flight turn (the message currently being processed) is identified
    by `response is None` — every completed turn gets its response set in
    process_intent's outer flow — NOT by list position. A failed turn (never
    got a response) is therefore also excluded; acceptable, since its
    response-less record can't ground an antecedent the user saw.
    """
    from services.intent_service.reminder_copy import plain_text

    if not session_id:
        return []
    history: list[dict[str, str]] = []
    try:
        conv_ctx = get_or_create_context(str(session_id), user_id=str(user_id) if user_id else None)
        turns = list(conv_ctx.turns)
        if exclude_in_flight and turns and turns[-1].response is None:
            turns = turns[:-1]
        for turn in turns[-max_turns:]:
            if turn.message:
                history.append({"role": "user", "content": turn.message})
            if turn.response:
                # Issue 2896: the stored reply holds the page's Markdown escapes; a
                # prompt gets each title as the person typed it.
                history.append({"role": "assistant", "content": plain_text(turn.response)})
    except Exception as e:  # silent-ok: degrades to no-history, but LOGGED — silently empty history is the floor-amnesia shape (#1596); the LLM loses the whole conversation with no trace (#1423 3b)
        logger.warning("conversation_history_assembly_failed", error=str(e))
        return []
    return history


# #1532 F3: local sentinel mirroring conversation_manager.UNSCOPED_PRINCIPAL
# (not imported — the manager is handed in as an argument precisely so this
# module never imports it). Distinguishes "principal not threaded" (legacy
# 3-arg callers → manager's unscoped shim) from user_id=None (anonymous,
# enforced against owned rows).
_UNSCOPED_PRINCIPAL = object()


async def count_delivered_turns(session_id: Optional[str], user_id: Optional[str]) -> int:
    """#1986 condition 2, tightened (Arch 2026-10-12 09:2x): POSITIVE proof of
    "no prior assistant turn in this session", read from the DURABLE
    ``conversation_turns`` table — not the in-memory window, which
    ``_prune_old_turns`` empties after 30 minutes (a user Piper helped 35
    minutes ago must still hear "You're welcome.").

    Raises on anything that is not a successful, owner-checked read: no
    session id, a DB failure, or an owner mismatch (#1532 F3 — another
    principal's turns are never counted as yours). The caller treats a raise
    as UNKNOWN and serves the generous form; only a verified zero licenses
    the honest-empty form. A missing conversation row reads as zero delivered
    turns (the table was read and holds nothing for this session).
    """
    if not session_id:
        raise ValueError("count_delivered_turns: no session id")
    from sqlalchemy import func, select

    from services.conversation.conversation_manager import _owner_matches
    from services.database.models import ConversationDB, ConversationTurnDB
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        row = await session.get(ConversationDB, str(session_id))
        if row is not None and not _owner_matches(row.user_id, user_id):
            raise PermissionError("count_delivered_turns: conversation owner mismatch")
        result = await session.execute(
            select(func.count(ConversationTurnDB.id)).where(
                ConversationTurnDB.conversation_id == str(session_id),
                ConversationTurnDB.assistant_response.isnot(None),
                ConversationTurnDB.assistant_response != "",
            )
        )
        return int(result.scalar() or 0)


async def hydrate_turns_from_db(
    conv_ctx: ConversationContext,
    conversation_manager,
    session_id: str,
    user_id=_UNSCOPED_PRINCIPAL,
) -> bool:
    """Backfill the in-memory turn window from persisted turns (#1122).

    The in-memory registry is process-local: it starts empty on server
    restart and after the 30-minute prune, while `conversation_turns` (the
    DB, written via ConversationManager #563) durably holds every completed
    turn. Without this backfill the floor and slot-filling see an empty
    history for any resumed conversation — the root cause behind the
    "the doc"/"that one" antecedent failures.

    Companion to the #953 Layer-4 hydration (last_offer/floor flags), which
    restores conversation *state*; this restores the *turns*.
    Called when the in-memory window is empty; cheap no-op when the DB has
    nothing. Returns True if any turns were backfilled.

    This is THE single mapping point between the domain ConversationTurn
    (user_message/assistant_response, system of record) and the
    working-state turn (message/response) — #1207. Don't add others.

    #1532 F3: ``user_id`` is the requesting principal, threaded through to the
    manager's ownership-checked read — hydrating another principal's session id
    backfills NOTHING (the manager treats an owner mismatch as not-found).
    """
    if conv_ctx.turns or conversation_manager is None:
        return False
    try:
        if user_id is _UNSCOPED_PRINCIPAL:
            persisted_turns = await conversation_manager.get_recent_turns(
                session_id, limit=conv_ctx.max_turns
            )
        else:
            persisted_turns = await conversation_manager.get_recent_turns(
                session_id, limit=conv_ctx.max_turns, user_id=user_id
            )
        for t in persisted_turns or []:
            msg = getattr(t, "user_message", None)
            if not msg:
                continue
            turn = conv_ctx.add_turn(message=msg)
            turn.response = getattr(t, "assistant_response", None)
        return bool(conv_ctx.turns)
    except Exception as e:  # silent-ok: #1423 — hydration stays best-effort (never block the turn), but the failure is now logged: this was a ZERO-telemetry swallow, and a hydration failure is exactly the "the doc"/"that one" antecedent-loss failure this function exists to prevent
        logger.warning(
            "turn_hydration_from_db_failed — resumed conversation will see an EMPTY "
            "history this turn (antecedents like 'the doc' will not resolve)",
            session_id=session_id,
            error=str(e),
            exc_info=True,
        )
        return False


def record_read(
    session_id: Optional[str], user_id: Any, op: str, target: str, covered: str
) -> None:
    """#2270: record a read that just succeeded (best-effort; never breaks a reply)."""
    if not session_id or not target:
        return
    try:
        ctx = get_or_create_context(session_id, user_id=user_id)
        ctx.recorded_reads = (
            ctx.recorded_reads + [RecordedRead(op=op, target=target, covered=covered)]
        )[-5:]
    except Exception as e:  # silent-ok: logged; a missing fact only costs the later line
        logger.warning("record_read_failed", error=str(e), session_id=session_id)
