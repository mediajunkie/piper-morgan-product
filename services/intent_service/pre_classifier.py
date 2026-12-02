import re
import string
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from services.domain.models import Intent
from services.shared_types import IntentCategory
from services.utils.utterance_log import utterance_preview


@dataclass
class MultiIntentResult:
    """
    Result of multi-intent detection (Issue #595).

    Contains all detected intents from a single message, enabling
    "handle all" strategy for messages like "Hi Piper! What's on my agenda?"

    This detection logic is designed to be reusable for #427
    (Unified Conversation Model) where more sophisticated strategy
    selection (handle all, chain, or clarify) will be implemented.
    """

    intents: List[Intent] = field(default_factory=list)
    original_message: str = ""  # stored for logging/debug, not consumed downstream (audit #827)
    is_multi_intent: bool = False
    # Pre-claim shadow probe (2026-09-02): the name of the *PATTERNS list that
    # produced each intent, ALIGNED with ``intents`` (post-subsumption).
    # Measurement-only telemetry — nothing routes on it; default [] keeps every
    # existing constructor call byte-identical.
    pattern_lists: List[str] = field(default_factory=list)
    # #1595 unit 4 (2026-09-26): the (start, end) span of the match that
    # CLAIMED each intent, over the same lower-cased/punctuation-stripped
    # string the loop matched against, ALIGNED with ``intents`` (post-
    # subsumption, by the same object-identity realignment ``pattern_lists``
    # uses). Carried so the multi-intent inversion path can hand each sibling
    # its OWN text segment instead of the whole message; no second regex pass
    # and no new pattern literal (``TestExtractionPatternRatchet`` untouched).
    # ``None`` for an intent whose claiming match was not retained. Default []
    # keeps every existing constructor call byte-identical.
    spans: List[Optional[Tuple[int, int]]] = field(default_factory=list)
    # #1977 step 2: set ONLY on a residue decline (``intents`` is then empty).
    # ``unclaimed_residue`` is the ask-shaped clause no claim covered;
    # ``declined_claims`` is ``(category_value, action, clause_text)`` per
    # declined claim. Carried so the legacy branch can acknowledge the half
    # the single served intent did not answer. Defaults keep every existing
    # constructor call byte-identical.
    unclaimed_residue: Optional[str] = None
    declined_claims: List[Tuple[str, str, Optional[str]]] = field(default_factory=list)

    @property
    def primary_intent(self) -> Optional[Intent]:
        """Get the primary (most important) intent.

        Priority order for determining primary intent:
        1. Non-conversational intents (QUERY, EXECUTION, etc.) take precedence
        2. Among conversational intents, return the first one
        """
        if not self.intents:
            return None

        # Find first non-conversational intent
        for intent in self.intents:
            if intent.category != IntentCategory.CONVERSATION:
                return intent

        # Fall back to first intent if all are conversational
        return self.intents[0]

    @property
    def secondary_intents(self) -> List[Intent]:
        """Get all intents except the primary one."""
        primary = self.primary_intent
        if not primary:
            return []
        return [i for i in self.intents if i.id != primary.id]

    @property
    def has_greeting(self) -> bool:
        """Check if any intent is a greeting."""
        return any(
            i.category == IntentCategory.CONVERSATION and i.action == "greeting"
            for i in self.intents
        )

    @property
    def has_substantive_intent(self) -> bool:
        """Check if there's a non-conversational intent."""
        return any(i.category != IntentCategory.CONVERSATION for i in self.intents)


class PreClassifier:
    """Rule-based pre-classification for common patterns"""

    # Greeting patterns - using regex with word boundaries for precision
    GREETING_PATTERNS = [
        r"\bhello\b",
        r"\bhi\b",
        r"\bhey\b",
        r"\bgood morning\b",
        r"\bgood afternoon\b",
        r"\bgood evening\b",
        r"\bgreetings\b",
        r"\bhowdy\b",
        r"\bhi there\b",
    ]

    # Farewell patterns - using regex with word boundaries for precision
    FAREWELL_PATTERNS = [
        r"\bbye\b",
        r"\bgoodbye\b",
        r"\bsee you\b",
        r"\blater\b",
        r"\bfarewell\b",
    ]

    # #1416: filler that may accompany a pure pleasantry without making the
    # message substantive ("hi there!", "hey, how are you?"). Used by
    # _is_pleasantry_only to decide whether the greeting/farewell/thanks
    # short-circuits may claim the message at all.
    _PLEASANTRY_FILLER_PATTERNS = [
        r"\bhow\s+are\s+you(\s+doing)?\b",
        r"\bhow'?s\s+it\s+going\b",
        r"\bwhat'?s\s+up\b",
        r"\bnice\s+to\s+meet\s+you\b",
        r"\bgood\s+(morning|afternoon|evening|night|day)\b",
        r"\bthanks?\s+(so\s+much|a\s+lot|again)\b",
        r"\bthank\s+you(\s+(so\s+much|again))?\b",
        # standalone intensifiers left behind once the pleasantry itself is
        # stripped ("thank you | so much", "thanks | a lot")
        r"\b(so|very)\s+much\b",
        r"\ba\s+lot\b",
        r"\b(there|everyone|all|piper|team|again|folks)\b",
    ]

    @staticmethod
    def _clean_for_matching(message: str) -> str:
        """The form every pattern list here is matched against: trimmed, lowercased,
        trailing punctuation and the three greeting emoji removed."""
        return message.strip().lower().rstrip(string.punctuation + "!?.,;:😊🙂👋")

    @staticmethod
    def is_pleasantry_only_message(message: str) -> bool:
        """#2454: True iff the WHOLE raw message is only a greeting, farewell or
        thanks plus fixed filler, by the same cleaning and the same predicate the
        canned pleasantry path uses, so the two cannot disagree.

        This is the one rule for what may skip the ethics check (Arch and CXO,
        2026-11-26): a message code fully understands and that carries no content.
        "thanks, and now help me …" leaves words and is not one. Widening any list
        ``_is_pleasantry_only`` strips widens what skips that check, and
        ``test_pleasantry_skips_ethics_gate_2454.py`` fails until Arch and CXO have
        read the change.
        """
        return PreClassifier._is_pleasantry_only(PreClassifier._clean_for_matching(message))

    @staticmethod
    def _is_pleasantry_only(clean_for_matching: str) -> bool:
        """#1416: True iff the message is ONLY a greeting/farewell/thanks
        pleasantry (plus filler) — the precondition for the canned
        short-circuits below.

        The bug (PM, Scenario A turn 1): "Hi, I just got access to this and am
        excited to try it. How do I address you?" matched ``\\bhi\\b`` and the
        greeting short-circuit swallowed the actual question. Same conservative
        over-resolution discipline as B3-N2/#1417: a deterministic fast-path
        may only claim what it fully understands; anything with substantive
        residue falls through to full classification (where the floor greets
        AND answers).
        """
        residue = clean_for_matching
        for pattern_set in (
            PreClassifier.GREETING_PATTERNS,
            PreClassifier.FAREWELL_PATTERNS,
            PreClassifier.THANKS_PATTERNS,
            PreClassifier._PLEASANTRY_FILLER_PATTERNS,
        ):
            for pattern in pattern_set:
                residue = re.sub(pattern, " ", residue, flags=re.IGNORECASE)
        # Strip punctuation/whitespace; whatever words remain are substance.
        residue_words = re.findall(r"[a-z0-9']+", residue, flags=re.IGNORECASE)
        return len(residue_words) == 0

    # #1977 (ADR-080 D6, surface 1 only declines MORE): coordination markers
    # that open a possible second clause in the UNCLAIMED residue. No comma
    # (Arch 2026-10-11: commas are list separators inside one object).
    _RESIDUE_MARKER_RE = re.compile(r"\b(?:and|also|then|plus)\b|;", re.IGNORECASE)
    _RESIDUE_STOPWORDS = frozenset(
        {
            "a", "an", "the", "my", "to", "of", "for", "me", "please",
            "it", "that", "this", "i", "you", "we", "us", "your", "our",
        }
    )  # fmt: skip
    _RESIDUE_MIN_CONTENT_WORDS = 2
    # #1977 (Lead's review, 2026-10-11): an unclaimed clause counts only when it
    # is ASK-shaped — verb-first, a wh-word, "can/could/would you", or "please".
    # A statement or aside ("we're going in circles now and no that is not the
    # name of the new project", PM's #1856 turn 2) stays with the claim it sits
    # beside; declining it would pull a mid-flow correction away from the
    # handler that owns the flow. Used only to NARROW the decline (D6-shaped).
    _RESIDUE_ASK_CUE_RE = re.compile(
        r"^\s*(?:please\s+)?(?:"
        r"what|when|where|who|which|how|why|whose|"
        r"can|could|would|will|should|do|does|did|is|are|am|"
        r"list|show|tell|give|get|find|check|summarize|summarise|connect|link|add|create|"
        r"delete|remove|clear|mark|complete|finish|schedule|remind|set|open|close|reopen|"
        r"update|edit|archive|restore|search|look|pull|fetch|send|write|draft|explain|"
        r"help|let|make|run|start|stop|cancel|move|rename|describe|analyze|analyse|review|"
        # Request-statements (CXO 2026-10-11, Arch-ruled): "I need X too" is a
        # request in polite grammar, not an aside. This cue may GROW, but only
        # in the direction that makes surface 1 decline more (ADR-080 D6).
        r"i\s+need|i\s+want|i'?d\s+like|i\s+would\s+like|i'?d\s+love|let\s+me\s+see|give\s+me|"
        r"can\s+i\s+(?:get|see|have)"
        r")\b",
        re.IGNORECASE,
    )

    @staticmethod
    def _substantive_residue(clean_for_matching: str, spans) -> Optional[str]:
        """#1977: the substantive second clause no claim covers, or None.

        Thin wrapper over ``_substantive_residue_detail`` (the one clause cut).
        """
        detail = PreClassifier._substantive_residue_detail(clean_for_matching, spans)
        return detail[0] if detail else None

    @staticmethod
    def _substantive_residue_detail(
        clean_for_matching: str, spans
    ) -> Optional[Tuple[str, List[Optional[str]]]]:
        """#1977: ``(residue_clause, claim_clauses)`` or None.

        ``claim_clauses`` is ALIGNED with ``spans``: the text of the clause
        each claim's span sits in (the user's words, from the unblanked
        message), or None for a span-less claim. Step 2 carries both so the
        reply can name the half it did not answer.

        Blank every claimed span out of the message, strip the #1416
        pleasantry/filler patterns (what ``_is_pleasantry_only`` strips), then
        cut the message into clauses at the coordination markers (the leading
        clause included) and look for one with >= 2 content words that NO
        claim span touches (a span is
        the matched keyword only, so "... and what branch are we on" is a
        claimed clause even though "are we on" lies outside the span; the
        plain blank-the-spans reading over-declined 26 real two-claim splits
        in tests/unit). Returns that clause (text after the marker),
        else None. Pure measurement: callers only ever DECLINE on a hit.
        """
        real_spans = [sp for sp in spans if sp]
        chars = list(clean_for_matching)
        for start, end in real_spans:
            for i in range(max(start, 0), min(end, len(chars))):
                chars[i] = " "
        residue = "".join(chars)
        # Same-length blanking so clause offsets stay aligned with the spans.
        for pattern_set in (
            PreClassifier.GREETING_PATTERNS,
            PreClassifier.FAREWELL_PATTERNS,
            PreClassifier.THANKS_PATTERNS,
            PreClassifier._PLEASANTRY_FILLER_PATTERNS,
        ):
            for pattern in pattern_set:
                residue = re.sub(
                    pattern, lambda m: " " * len(m.group(0)), residue, flags=re.IGNORECASE
                )
        markers = list(PreClassifier._RESIDUE_MARKER_RE.finditer(residue))
        if not markers:
            return None
        # Every clause the markers cut the message into — INCLUDING the one
        # before the first marker ("list my archived projects and summarize my
        # current work": with only the STATUS half claimed, the dropped half is
        # the LEADING clause; Lead's review of the first cut, 2026-10-11).
        bounds = [(0, markers[0].start())] + [
            (m.end(), markers[i + 1].start() if i + 1 < len(markers) else len(residue))
            for i, m in enumerate(markers)
        ]

        def _claim_clauses() -> List[Optional[str]]:
            out: List[Optional[str]] = []
            for sp in spans:
                text = None
                if sp:
                    for b_start, b_end in bounds:
                        if sp[0] < b_end and sp[1] > b_start:
                            text = " ".join(clean_for_matching[b_start:b_end].split()).strip(
                                " ,;:.!?"
                            )
                            break
                out.append(text or None)
            return out

        for c_start, c_end in bounds:
            # A claim anywhere inside the clause means the clause IS claimed
            # (a span is only the matched keyword, not the whole clause).
            if any(start < c_end and end > c_start for start, end in real_spans):
                continue
            clause = residue[c_start:c_end]
            if not PreClassifier._RESIDUE_ASK_CUE_RE.match(clause.strip(" ,;:.!?")):
                continue  # a statement/aside, not a second ask (#1856 PM turn 2)
            words = [
                w
                for w in re.findall(r"[a-z0-9']+", clause, flags=re.IGNORECASE)
                if w.lower() not in PreClassifier._RESIDUE_STOPWORDS
            ]
            if len(words) >= PreClassifier._RESIDUE_MIN_CONTENT_WORDS:
                text = " ".join(clause.split()).strip(" ,;:.!?")
                return (text, _claim_clauses()) if text else None
        return None

    # Thanks patterns - using regex with word boundaries for precision
    THANKS_PATTERNS = [
        r"\bthanks\b",
        r"\bthank you\b",
        r"\bthx\b",
        r"\bty\b",
        r"\bmuch appreciated\b",
    ]

    # Issue #488: DISCOVERY patterns for capability queries - "What can you do?"
    # These return dynamic capabilities from PluginRegistry
    # Must be checked BEFORE IDENTITY_PATTERNS to ensure proper routing
    #
    # #1595 Phase 3, ninth deletion (2026-10-03): PARTIAL — 19 of 20
    # literals tombstoned, 1 SURVIVES. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list DISCOVERY_PATTERNS
    # --live create_reminder,create_todo,delete_todo,read_floor,
    # read_referent,read_status,read_strategic,read_synthesis,read_temporal`)
    # read: "corpus denominator: 447 rows total = 121 claimed + 326
    # unclaimed" / "literals: 20 | rows claimed: 20/447" / "verdict: GO
    # (partial) — 1 load-bearing literal(s) SURVIVE, deleting the other 19:
    # ceiling 259 -> 240" — 19/20 claimed rows [OK], 1 [FAIL] (the survivor
    # below, a MISMATCH where the router declines with CLARIFY@0.6 and a
    # frozen N=10 surface-2 probe shows the LLM classifier landing
    # get_capabilities 0/10 samples — the pattern is this row's only live
    # path). This is the third PARTIAL deletion in the epic (after
    # STATUS_PATTERNS's seventh and GUIDANCE_PATTERNS's eighth).
    #
    # Unexercised-literal audit: all 20 literals are exercised by >=1
    # claimed corpus row (confirmed via the gate's own
    # `unexercised_literals("DISCOVERY_PATTERNS", lv.rows)` — 0 unexercised)
    # — no shadowed_literals, no corpus deposits needed, no STOP.
    #
    # Reabsorption check: all 19 deleted-literal rows verified UNCLAIMED
    # post-deletion via `claim_for_phrase` (both entry surfaces) — zero
    # reabsorptions.
    #
    # Literals gone; the class attribute, the claim branch (`pre_classify`'s
    # DISCOVERY_PATTERNS if-block, ~line 1210) survive as a NON-empty,
    # still-live check (1 literal remains) — this is NOT structurally-inert
    # dead code like a full-deletion tombstone. Ledger: `scripts/
    # inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 259 -> 240.
    DISCOVERY_PATTERNS = [
        # survivor of the ninth deletion, 2026-10-03 — carries "I need help
        # understanding something"; router declines (CLARIFY@0.6) and
        # surface 2 reads this row as get_capabilities 0/10 probe samples —
        # the pattern is the only live path for this phrase
        r"\bneed\s*help\b",
    ]

    # #1595 Phase 3, rule-10-licensed deletion (2026-10-09): tombstoned. The
    # gate (`scripts/inversion_phase3_deletion_gate.py --list IDENTITY_PATTERNS
    # --live read_status,read_referent,read_synthesis,create_todo,
    # create_reminder,read_strategic,read_temporal,delete_todo,read_floor,
    # read_floor_2,read_canonical,read_portfolio,complete_todo`) read GO: 6/6
    # corpus rows claimed by this list score MATCH, agreeing-REVIEW, or a
    # live-group MISMATCH (the router's own route — get_capabilities for
    # "what do you do" — is live via group; the consult owns that phrase).
    # Every literal exercised by >=1 corpus row (0 unexercised, rule 10
    # satisfied). Ledger: scripts/inversion_phase3_deleted_patterns.json.
    # Ceiling: TestExtractionPatternRatchet.CEILINGS["pre-classifier"]
    # 155 -> 149.
    IDENTITY_PATTERNS = []  # type: List[str]

    # #1595 Phase 3, fourth deletion (2026-10-01): tombstoned. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list TEMPORAL_PATTERNS
    # --live read_status,read_referent,read_synthesis,create_todo,
    # create_reminder,read_strategic,read_temporal`) read GO: 69/69 corpus
    # rows claimed by this list score MATCH, agreeing-REVIEW, or a live-group
    # MISMATCH against the served-model (Haiku) baseline
    # (`inversion-phase1-shadow-score-2026-10-01-haiku-baseline.md`) and the
    # 10-01 TEMPORAL re-score after the per-row sort
    # (`inversion-phase3-temporal-rescore-2026-10-01.md`), per Arch's 2026-10-01
    # ruling (`mailboxes/lead/read/rule-arch-to-lead-cc-ppm-cxo-temporal-give-
    # get-current-time-a-rail-entry-and-the-gate-has-a-false-live-path-
    # 2026-10-01.md`): a READ WorkflowEntry (`get_current_time_entry`,
    # flip_group `read_temporal`) now exists so the live Inversion consult can
    # actually dispatch `get_current_time`, and the 48 deposit rows' `expected`
    # values were per-row sorted (not left as the pattern's own ALL-temporal
    # over-claim) BEFORE this deletion — see `scripts/
    # build_inversion_corpus_phase0.py`'s `# SORTED 2026-10-01` rows and
    # `dev/2026/10/01/2026-10-01-0830-prog-code-log-1595-temporal-sort-and-
    # rail.md`. 19 of the 69 claimed rows are CALENDAR_QUERY_PATTERNS's own
    # ledgered rows, reabsorbed by this list (all disagreeing — claimed
    # get_current_time, never the ruled destination — documented, not
    # silenced, in both ledger entries). 5 rows pass via "the pattern
    # mis-serves this row": the router declined (CLARIFY) AND this list's
    # claim disagreed with the ruled destination, so deleting the pattern can
    # only improve the fallback, never worsen it. Literals gone; the class
    # attribute, `pre_classify`'s inline TEMPORAL branch, the
    # `detect_multiple_intents` pattern-groups entry, `_READ_LANE_GROUPS`'s
    # membership of this list, and `_temporal_disjoint_from_connect` (which
    # iterates this now-empty list and so always returns False) all survive
    # as documented, structurally-inert dead code (an empty pattern list can
    # never claim, so none of these can run). Ledger: `scripts/
    # inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 496 -> 440.
    TEMPORAL_PATTERNS = []  # type: List[str]

    # Issue #1117 INTENT-TEMPORAL-OVERGREEDY: completion-history queries
    # ("when did I complete X") are history-lookup intents, NOT current-time
    # intents. Without these patterns they fall through to the LLM classifier,
    # which misroutes 4/5 phrasings to temporal/provide_current_time_with_calendar
    # (returns today's date + a calendar-setup prompt). These patterns catch the
    # history-lookup shape deterministically and route to STATUS, which is
    # floor-routed (since #925) and answers completion-history honestly
    # (the "Did I ever complete X" variant already reaches the floor this way).
    #
    # Phase-4-alignment instance of #1016 LLM-touch-boundary principle
    # (temporal-vs-history classifier surface), implemented as a deterministic
    # pre-classifier dispatch per Architect disposition (Option C, 2026-05-28).
    # Must be checked BEFORE TEMPORAL in the pattern_groups table.
    # 2026-10-09: the #1117 phrasings this list's first literal claims were deposited
    # as corpus rows (rule 10) and scored on the served router; "When did we launch
    # the beta?" scored check_completion_status @0.72, under the 0.8 dispatch
    # threshold, so it would stand down to surface 2, which is the #1117 misroute to
    # temporal. That literal is load-bearing; nothing in this list is deleted.
    # 2026-10-11: rule-10 rows for the other held literals scored MATCH, so 3 of the
    # 5 are tombstoned below (partial); the 2 survivors stay (surface 2 misses them).
    COMPLETION_HISTORY_PATTERNS = [
        # "when did I/we complete/finish/ship/deliver/launch/close X"
        r"\bwhen did (i|we) (complete|finish|ship|deliver|launch|close|wrap up|finalize)\b",
        # 2026-10-11 (#1595): "what date did I/we ..." tombstoned (rule-10 row MATCH).
        # "show me when I/we shipped/completed/finished X"
        r"\bshow me when (i|we) (completed|finished|shipped|delivered|launched|closed)\b",
        # 2026-10-11 (#1595): "when was X completed ..." (passive) tombstoned.
        # 2026-10-11 (#1595): "how long ago did I/we ..." tombstoned.
    ]

    # #1595 Phase 3, seventh deletion (2026-10-02): PARTIAL — 52 of 56
    # literals tombstoned, 4 SURVIVE. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list STATUS_PATTERNS
    # --live read_status,read_referent,read_synthesis,create_todo,
    # create_reminder,read_strategic,read_temporal,delete_todo`) read:
    # "corpus denominator: 385 rows total = 125 claimed + 260 unclaimed" /
    # "literals: 56 | rows claimed: 52/385" / "verdict: GO (partial) — 4
    # load-bearing literal(s) SURVIVE, deleting the other 52: ceiling
    # 329 -> 277" — 52/56 claimed rows [OK], 4 [FAIL] (the 4 survivors
    # below, each a MATCH on a NON-LIVE op where the consult stands down
    # and a frozen N=5 surface-2 probe does NOT show the LLM classifier
    # landing in STATUS on every sample — see the ledger's
    # `surface2_verified_at_deletion` is NOT claimed for these; they are
    # the first FIRST-CLASS deletion-blocking surface-2 shortfalls this
    # epic has found, hence PARTIAL rather than full GO). This is the
    # first PARTIAL deletion in the epic: a list whose FAILING rows are
    # NOT uniformly covered by surface 2 keeps exactly the literals those
    # rows depend on; every other literal goes.
    #
    # 4 of the 56 literals were flagged "needs a corpus row before
    # deletion" (unexercised by any STATUS-claimed row) — see the
    # ledger's `shadowed_literals` for the per-literal account. All 4
    # are PROVABLY UNREACHABLE, not merely untested:
    #   `\bmy current work\b` — shadowed WITHIN this list by its own
    #     earlier, shorter sibling `\bcurrent work\b` (a SURVIVOR,
    #     checked first in list-iteration order; "current work" is a
    #     guaranteed substring of "my current work" preceded by a space,
    #     so a `\b` boundary always precedes it — the shorter pattern
    #     provably claims first for every possible phrase).
    #   `\bwhat'?s the (?:next|upcoming) milestone\b`, `\bmilestone
    #     status\b`, `\bmilestone progress\b` — byte-identical to the
    #     INLINE (non-class-attribute) `MILESTONE_STATUS_INLINE_PATTERNS`
    #     list (this file, Issue #1068, checked BEFORE STATUS_PATTERNS in
    #     `pre_classify`'s if-chain) — confirmed via
    #     `pre_classify_with_pattern_list`: "milestone status", "milestone
    #     progress", and "what's the upcoming milestone" all return
    #     MILESTONE_STATUS_INLINE_PATTERNS as the claiming list, never
    #     reaching STATUS_PATTERNS's own copies. Same destination either
    #     way (STATUS/get_project_status) — behaviorally inert, but these
    #     3 STATUS_PATTERNS literals are dead code regardless of this
    #     deletion.
    # `\bnext milestone\b` is NOT in this unreachable set — it is reachable
    # (e.g. "any update on the next milestone", which does not match
    # MILESTONE_STATUS_INLINE_PATTERNS' "what's the next/upcoming
    # milestone" shape) and is one of the 4 load-bearing SURVIVORS below.
    # See scripts/build_inversion_corpus_phase0.py's corrected block
    # comment (seventh-deletion correction) for the full account of why an
    # earlier deposit-time note about this literal's reachability went
    # stale once the fifth deletion (GITHUB_QUERY_PATTERNS) landed.
    #
    # Literals gone; the class attribute, the claim branch (`pre_classify`'s
    # STATUS_PATTERNS if-block, ~line 1741, which still has 4 live
    # literals to match) survive as a NON-empty, still-live check — this
    # is NOT structurally-inert dead code like a full-deletion tombstone.
    # Ledger: `scripts/inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 329 -> 277.
    STATUS_PATTERNS = [
        r"\bcurrent work\b",
        r"\bproject overview\b",
        # 2026-10-11 (#1595): "project landscape" tombstoned (router list_projects
        # @0.92 live via group; PARTIAL STATUS deletion, 2 more literals gone).
        # Issue #898 Q25: Milestone queries are project status, not priority
        r"\bnext milestone\b",
        # 2026-10-11 (#1595): "upcoming milestones?" re-deleted under
        # misserved_at_deletion (Arch 2026-10-11: the 10-10 restore claimed
        # get_project_status for a list_milestones row and restored nothing; the
        # row stays list_milestones as a known miss).
        # #1973-shape restore (2026-10-10, Lead): "I need a status report" —
        # candidate-attributed move (generate_report); deleted literal
        # restored from 73a40f7cbe^; re-delete only with its row scoring
        # under rules 1/10/11 (PPM re-judge: see the corpus re-point).
        r"\bstatus report\b",
    ]

    # Issue #521: Contextual Intelligence query patterns
    # MUST be checked BEFORE PRIORITY to avoid pattern collision
    # Issue #901: Feature/integration info queries - Query #27
    # "Tell me more about the GitHub integration" should be QUERY, not IDENTITY
    # These MUST be checked before IDENTITY to prevent "about" keyword collision
    # #1595 Phase 3, rule-10-licensed deletion (2026-10-09): tombstoned. The
    # gate (`scripts/inversion_phase3_deletion_gate.py --list
    # FEATURE_INFO_PATTERNS --live read_status,read_referent,read_synthesis,
    # create_todo,create_reminder,read_strategic,read_temporal,delete_todo,
    # read_floor,read_floor_2,read_canonical,read_portfolio,complete_todo`)
    # read GO: 6/6 corpus rows claimed by this list score MATCH or an
    # agreeing REVIEW — expected action live via the same `read_floor_2`
    # group IDENTITY_PATTERNS' own deletion this session relies on
    # (`get_feature_info`'s rail entry). Every literal exercised by >=1
    # corpus row (0 unexercised, rule 10 satisfied). Ledger: scripts/
    # inversion_phase3_deleted_patterns.json. Ceiling:
    # TestExtractionPatternRatchet.CEILINGS["pre-classifier"] 149 -> 143.
    FEATURE_INFO_PATTERNS = []  # type: List[str]

    # #1595 Phase 3, thirteenth deletion (2026-10-03): tombstoned. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list CONTEXTUAL_QUERY_PATTERNS
    # --live create_reminder,create_todo,delete_todo,read_floor,read_referent,
    # read_status,read_strategic,read_synthesis,read_temporal`) read GO: 13/13
    # corpus rows claimed by this list score MATCH (expected action live via
    # group — `changes_query`/`attention_query` are both WORKFLOW-disposition
    # rail ops, live under `read_referent`/`read_status`). 0 "needs a corpus
    # row" literals — every one of the 13 literals is exercised by >=1 claimed
    # row (gate's own pattern->corpus conversion check; the 2026-10-03 six-list
    # deposits lane put a row under each literal that had none before). No
    # shadowed_literals for this list. Literals gone; the class attribute, the
    # claim branch (`pre_classify`'s CONTEXTUAL_QUERY_PATTERNS if-block with its
    # changes_query/attention_query action split), and the pattern-groups table
    # entry in `detect_multiple_intents` all survive as documented,
    # structurally-inert dead code (an empty pattern list can never claim, so
    # none of these can run). Ledger: `scripts/inversion_phase3_deleted_
    # patterns.json`. Ceiling: `TestExtractionPatternRatchet.CEILINGS
    # ["pre-classifier"]` 201 -> 188.
    # #1973-shape restore (2026-10-10, Lead): "this project needs my attention
    # today" — surface-2 lands the wrong category / router swaps the
    # destination; deleted literal restored from 85130832d2^. The list is now
    # PARTIAL with 1 survivor (12 of 13 literals remain deleted); re-delete
    # only with its row scoring under rules 1/10/11. Report:
    # inversion-week-calendar-description-full-score-2026-10-10-anthropic.md.
    CONTEXTUAL_QUERY_PATTERNS = [
        r"\bneeds my attention\b",
    ]

    # Issue #523: Phase A Canonical Query patterns
    # Issue #589: Added today's calendar/meeting patterns to route to QUERY instead of TEMPORAL
    # Calendar queries - Queries #34, #35, #61
    # #1595 Phase 3, third deletion (2026-10-01): tombstoned. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list CALENDAR_QUERY_PATTERNS
    # --live read_status,read_referent,read_synthesis,create_todo,create_reminder,
    # read_strategic,read_temporal`) read GO: 49/49 corpus rows claimed by this
    # list score MATCH, agreeing-REVIEW, or a live-group MISMATCH (the router's
    # OWN route is itself a live op) against the served-model (Haiku) baseline
    # (`inversion-phase1-shadow-score-2026-10-01-haiku-baseline.md`), the
    # CALENDAR-specific rescores (`inversion-phase3-calendar-score-2026-09-30.md`,
    # `inversion-phase3-calendar-rescore-2026-09-30.md`,
    # `inversion-phase3-calendar-query-rescore-2026-10-01.md`), and CXO's 10-01
    # ruling on the 5 capability-gap rows (no-feature asks — conflict checks,
    # find-time, booking — honestly floor rather than claim a week dump as an
    # answer; `corpus(inversion): CXO's 10-01 rulings applied`, commit
    # `850be5b476`). 3 literals are structurally shadowed by earlier patterns in
    # this same list and were never corpus-exercised (documented in the ledger's
    # `shadowed_literals`, not a blocker): `\bon my agenda\b` (shadowed by
    # `\bmy agenda\b`), `\bwhat'?s on my calendar.*tomorrow\b` (shadowed by
    # `\bwhat'?s on my calendar\b`), `\bmy calendar tomorrow\b` (shadowed by
    # `\bcalendar.*tomorrow\b`). Literals gone; the class attribute, the
    # consumer code paths (`pre_classify`'s inline meeting_time/recurring_
    # meetings/week_calendar sub-lists below, and `_get_calendar_action` used by
    # `detect_multiple_intents`), and `_READ_LANE_GROUPS`'s membership of this
    # list all survive — they are now structurally INERT (an empty pattern list
    # can never claim, so the sub-list disambiguation they perform never runs).
    # Ledger: `scripts/inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 548 -> 496.
    CALENDAR_QUERY_PATTERNS = []  # type: List[str]

    # GitHub queries - Queries #41, #42, #45, #59, #60
    # #1595 Phase 3, fifth deletion (2026-10-02): tombstoned. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list GITHUB_QUERY_PATTERNS
    # --live read_status,read_referent,read_synthesis,create_todo,
    # create_reminder,read_strategic,read_temporal,delete_todo`) read GO:
    # 66/66 corpus rows claimed by this list score MATCH, agreeing-REVIEW, or
    # a live-group MISMATCH against the served-model (Haiku) baseline
    # (`inversion-phase1-shadow-score-2026-10-01-haiku-baseline.md`), the
    # GitHub-specific rescore (`inversion-phase3-github-rescore-02-2026-10-
    # 01.md`), five individually-ruled rows (CXO/PPM day-bundle rulings,
    # `inversion-phase3-ruled-rows-rescore-2026-10-01-{19,20,43,44,52}.md`),
    # and the original full-corpus review table
    # (`inversion-phase1-shadow-score-2026-09-25.md`, 7 REVIEW-agrees rows).
    # 0 "needs a corpus row" literals — every one of the 64 literals is
    # exercised by >=1 claimed row (gate's own pattern->corpus conversion
    # check). All 66 claimed rows are this list's OWN corpus rows — unlike
    # CALENDAR/TEMPORAL there was no sibling-list reabsorption to resolve at
    # deletion time. The post-deletion empirical `claim_for_phrase` probe
    # (against the live, now-tombstoned `PreClassifier`) found exactly ONE
    # reabsorption: "any update on the next milestone" is now reclaimed by
    # STATUS_PATTERNS's own `\bnext milestone\b` literal (a pre-existing
    # duplicate, previously shadowed because GITHUB_QUERY_PATTERNS was
    # checked first in the if-chain) — AGREEING (STATUS_PATTERNS claims
    # get_project_status, the same ruled destination this row already had).
    # The other 65 phrases are genuinely unclaimed by any surviving list.
    # See the ledger's `known_reabsorptions` for the full account. Literals
    # gone; the class attribute, the claim branch (`pre_classify`'s
    # GITHUB_QUERY_PATTERNS if-block with its action sub-cases and the
    # `_github_read_claim_blocked` destructive-ask guard), the mirrored
    # branch in `detect_multiple_intents` (`_get_github_action`,
    # `_GITHUB_GATED_RAIL_ACTIONS`), `detect_multiple_intents`'s
    # pattern-groups table entry, and the GITHUB-subsumes-STATUS
    # subsumption filter (`_apply_subsumption_filter`'s
    # `github_specific_query_actions` branch, ~line 2481 — its action names
    # are produced ONLY by this list's own now-dead claim paths) all survive
    # as documented, structurally-inert dead code (an empty pattern list can
    # never claim, so none of these can run). Ledger: `scripts/
    # inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 440 -> 376.
    GITHUB_QUERY_PATTERNS = []  # type: List[str]

    # Issue #1044: Local-git status queries — distinct from GitHub-remote
    # branches above. These patterns target the SERVER'S working-tree state
    # (current branch singular, dirty/clean, ahead/behind from upstream).
    #
    # #1595 Phase 3, eighteenth deletion (2026-10-03): LOCAL_GIT_STATUS_
    # PATTERNS PARTIALLY emptied — 11 of 12 literals deleted, 1 load-bearing
    # literal SURVIVES. BEFORE gate (--list LOCAL_GIT_STATUS_PATTERNS --live
    # create_reminder,create_todo,delete_todo,read_floor,read_referent,
    # read_status,read_strategic,read_synthesis,read_temporal): GO (partial)
    # — 12 literals, 12/496 corpus rows claimed, 11 [OK] + 1 [FAIL]. The 1
    # [FAIL] row is the survivor: "are we behind upstream at all"
    # (router=analyze_blockers@0.72, below the 0.8 dispatch threshold — the
    # consult stands down, no surface-2 probe for this phrase) — this
    # pattern is the only live path for it. Of the 11 [OK] rows: 10 pass via
    # a plain live MATCH, 1 ("what branch are we on?") via an agreeing
    # REVIEW. 0 of the 12 literals were UNEXERCISED by any claimed corpus
    # row — confirmed via unexercised_literals("LOCAL_GIT_STATUS_PATTERNS",
    # lv.rows) — so no shadowing audit was needed. Post-deletion: all 11
    # deleted-literal rows verified via claim_for_phrase (both entry
    # surfaces) — all 11 are genuinely UNCLAIMED (no reabsorption). Ceiling:
    # 166 -> 155. See scripts/inversion_phase3_deleted_patterns.json's 19th
    # DELETED_PATTERN_LISTS entry and docs/internal/architecture/current/
    # intent-routing-stack.md's "Eighteenth deletion" section for full
    # detail.
    LOCAL_GIT_STATUS_PATTERNS = [
        # Load-bearing survivor: carries "are we behind upstream at all"
        # (router names analyze_blockers@0.72, below the 0.8 dispatch
        # threshold — the consult stands down; this pattern is the only
        # live path).
        r"\bbehind (?:main|origin|upstream|master)\b",
    ]

    # Productivity query - Query #51
    # #1595 Phase 3, seventeenth deletion (2026-10-03): tombstoned. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list PRODUCTIVITY_QUERY_
    # PATTERNS --live create_reminder,create_todo,delete_todo,read_floor,
    # read_referent,read_status,read_strategic,read_synthesis,read_temporal`)
    # read GO: 5/5 corpus rows claimed by this list score MATCH or an
    # agreeing REVIEW (expected action live via group — `productivity_query`
    # is a WORKFLOW-disposition rail op, live under this epic's flag). One of
    # the 5 rows, "what insights do you have about my productivity", is the
    # SAME phrase the fifteenth deletion's (INSIGHT_PULL_PATTERNS) ledger
    # flagged as a TEMPORARY disagreeing reabsorption onto THIS list
    # (claim=productivity_query, ruled action:pull_insights) — credited here
    # via the ordinary live-MATCH branch (the router independently matches
    # pull_insights@0.95 live, so this list's own disagreeing claim was never
    # load-bearing for it). Deleting this list resolves that reabsorption:
    # the phrase reverts to genuinely unclaimed, confirmed empirically below.
    # 0 "needs a corpus row" literals — every one of the 4 literals is
    # exercised by >=1 claimed row. No shadowed_literals. Literals gone; the
    # class attribute, the claim branch (`pre_classify`'s PRODUCTIVITY_QUERY_
    # PATTERNS if-block), and the pattern-groups table entry in
    # `detect_multiple_intents` all survive as documented, structurally-inert
    # dead code. Ledger: `scripts/inversion_phase3_deleted_patterns.json`.
    # Ceiling: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]`
    # 170 -> 166.
    PRODUCTIVITY_QUERY_PATTERNS = []  # type: List[str]

    # Session-activity recall (#1394 / ADR-078 B4) — "what did we create this
    # session". Distinct from GITHUB_QUERY's "what did we ship" (a repo-wide live
    # query); this reads the owner-scoped session_activity ledger for THIS session.
    # #1595 Phase 3, fourteenth deletion (2026-10-03): tombstoned. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list SESSION_ACTIVITY_QUERY_
    # PATTERNS --live create_reminder,create_todo,delete_todo,read_floor,
    # read_referent,read_status,read_strategic,read_synthesis,read_temporal`)
    # read GO: 6/6 corpus rows claimed by this list score MATCH or an
    # agreeing REVIEW (expected action live via group — `session_activity_
    # query` is a WORKFLOW-disposition rail op, live under read_status). 0
    # "needs a corpus row" literals — every one of the 6 literals is
    # exercised by >=1 claimed row (the 2026-10-03 six-list deposits lane put
    # a row under the one literal, `\bwhat did (?:we|i) create this
    # session\b`, that had none — specifically its "i" branch, since its "we"
    # branch is shadowed by the earlier sibling `\bwhat did we create\b`; see
    # that lane's own dev-log for the shadowing proof). No shadowed_literals
    # on the ledger (the shadowed "we" branch still shares its literal with
    # the reachable "i" branch, so nothing here is UNEXERCISED). Literals
    # gone; the class attribute, the claim branch (`pre_classify`'s SESSION_
    # ACTIVITY_QUERY_PATTERNS if-block), and the pattern-groups table entry in
    # `detect_multiple_intents` all survive as documented, structurally-inert
    # dead code. Ledger: `scripts/inversion_phase3_deleted_patterns.json`.
    # Ceiling: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]`
    # 188 -> 182.
    SESSION_ACTIVITY_QUERY_PATTERNS = []  # type: List[str]

    # Todo queries - Queries #56, #57
    # DELETED 2026-09-28, #1595 Phase 3 (second deletion) — see
    # scripts/inversion_phase3_deleted_patterns.json; the inversion routes
    # these (list_todos_query; "what should I do next" ruled get_top_priority,
    # CXO/PPM concurring) — do not re-add a literal here — deposit a corpus
    # row. Deletion gate: GO (10/10 literals exercised, 11/11 claimed rows
    # MATCH/agreeing-REVIEW; docs/internal/architecture/current/
    # inversion-phase3-deposits-score-2026-09-27.md +
    # inversion-phase1-shadow-score-2026-09-25.md +
    # inversion-phase3-todo-query-rescore-2026-09-27.md).
    TODO_QUERY_PATTERNS = []  # type: List[str]

    # Issue #904: Todo completion patterns - Query #55
    # #1595 Phase 3, rule-10-licensed deletion (2026-10-09, second pass):
    # PARTIALLY emptied further -- 4 of the remaining 5 literals deleted,
    # 1 load-bearing literal SURVIVES (mark done). Lead's same-day score
    # of the 12 previously-UNSCORED claimed rows (12/12 MATCH, served
    # model, per-row) converted this list's prior 5-survivor partial state
    # into a near-full one: the gate (same --live set as the first pass)
    # now reads GO (partial), 14/15 claimed rows OK, 1 FAIL ("Can we just
    # mark done here?" -- MISMATCH, router declines CLARIFY, no surface-2
    # probe -- the only remaining load-bearing row). All 14 newly-licensed
    # rows MATCH or agreeing-REVIEW, live via the complete_todo operation
    # directly. 0 unexercised literals. Ledger: scripts/
    # inversion_phase3_deleted_patterns.json. Ceiling: TestExtractionPatternRatchet
    # .CEILINGS["pre-classifier"] 129 -> 125.
    TODO_COMPLETE_PATTERNS = [
        # "mark done" -- the one SURVIVOR (router declines CLARIFY; the
        # pattern is the live path for this phrase).
        r"\bmark\s+done\b",
    ]

    # #1521: Reminder-QUERY patterns — "what reminders do I have?" is a READ of
    # the stored reminders (todo_items.reminder_date, the #1491 fetch path),
    # NOT a temporal/calendar question and NOT a reminder creation. Before
    # this lane existed no surface claimed the shape: pre_classify returned
    # None and the LLM classifier misrouted it to the temporal lane ("Today is
    # Saturday… No meetings – great day for deep work!" — PM live, 2026-08-08).
    # Deliberately narrow (the OBVIOUS query shapes only): every pattern needs
    # a read verb / question form + the plural-or-possessed "reminders" noun,
    # so creation phrasings ("remind me to…", "set a reminder…") are disjoint
    # by construction — and the blockers below re-assert that disjointness
    # (same belt-and-suspenders discipline as INTEGRATION_CONNECT, #1417/#1471).
    # DELETED 2026-09-27, #1595 Phase 3 — see scripts/inversion_phase3_deleted_patterns.json;
    # the inversion routes these (list_reminders_query); do not re-add a literal
    # here — deposit a corpus row. Deletion gate: GO (4/4 literals exercised,
    # all MATCH/agreeing-REVIEW; docs/internal/architecture/current/
    # inversion-phase3-deposits-score-2026-09-27.md +
    # inversion-phase1-shadow-score-2026-09-25.md).
    REMINDER_QUERY_PATTERNS = []  # type: List[str]
    # #1521 blockers (mirror of INTEGRATION_CONNECT_BLOCKERS): a creation verb
    # or a destructive verb means a WRITE ask — never the listing lane. The
    # creation shapes keep their #903 create_reminder routing; the destructive
    # shapes fall through (deletion of reminders is not this lane's claim).
    # INERT since 2026-09-27 (#1595 Phase 3): REMINDER_QUERY_PATTERNS above is
    # now empty, so _reminder_query_match's `_matches_patterns(...,
    # REMINDER_QUERY_PATTERNS)` always returns False and these blockers never
    # get a turn (an empty pattern list matches nothing to block). Left in
    # place — the consumer code path (`_reminder_query_match`) is intact per
    # the deletion procedure; only the literals were deleted. Not part of the
    # extraction ratchet's count reduction (name doesn't end in "PATTERNS").
    REMINDER_QUERY_BLOCKERS = [
        r"\bremind\s+me\b",
        r"\bset\s+(?:a\s+)?reminders?\b",
        r"\bcreate\s+(?:a\s+)?reminders?\b",
        r"\bdon'?t\s+let\s+me\s+forget\b",
        r"\bneed\s+to\s+remember\b",
        # "get rid of" joined 1527: with the portfolio delete-claims narrowed,
        # "get rid of my reminders" reached this lane and the destructive-verb
        # blocker missed the phrasal form (reminder_clear's own delete-answer
        # detector already reads "get rid" as delete-family).
        r"\b(?:delete|remove|cancel|clear|dismiss)\b|\bget\s+rid\s+of\b",
        # #1795: restorative WRITE verbs. "restore my reminders" used to be
        # swallowed by the greedy portfolio restore claim; when #1757 narrowed
        # that, it fell through to this READ lane and was answered with a
        # listing. There is no reminder-restore rail action at HEAD (verified
        # 2026-09-24: workflow_entries carries only the portfolio restore), so
        # the honest outcome is fall-through to the LLM lane — never a listing
        # dressed up as the restore the user asked for. Blocker, not a pattern:
        # TestExtractionPatternRatchet's count is unchanged.
        r"\b(?:restore|unarchive|reinstate|reactivate|undo)\b|\bbring\s+back\b",
    ]

    # #1756: the #1521 failure class, generalized to the OTHER read lanes.
    # A 2026-09-13 census (100 destructive shapes, real pre-classifier, both
    # entry paths) found the read lanes claiming destructive asks at surface 1:
    # STATUS 30/30 ("get rid of my tasks" -> status/get_project_status),
    # TEMPORAL 24/24 ("delete the meeting tomorrow" -> temporal/
    # get_current_time), MEMORY 15/15 ("delete our conversation history" ->
    # memory/get_memory), CALENDAR_QUERY 5/6 ("delete my meetings this week"
    # -> query/week_calendar). The user asks for a deletion and is handed a
    # status report / the current time / their own memory contents back.
    #
    # Worse than a wrong answer: a surface-1 claim SHORT-CIRCUITS the LLM lane
    # (classifier.py returns on the pre_classify branch before the LLM call),
    # so the destructive ask never becomes a DESTRUCTIVE rail action and the
    # #1190 confirm gate — which only ever sees rail actions — never gets a
    # turn on it. A read lane silently swallowing a destructive ask is the one
    # miss the consent architecture cannot compensate for downstream.
    #
    # Positive evidence (#1527's PROJECT_NOUN_REQUIRED) has no analogue here:
    # a read lane's legitimate claim space is not marked by any single noun.
    # So this is the blocker idiom (REMINDER_QUERY_BLOCKERS /
    # INTEGRATION_CONNECT_BLOCKERS), narrowed by POSITION rather than by
    # vocabulary: the destructive verb must be in ASK position — heading the
    # turn, or under an explicit request frame. A bare mention anywhere else
    # is a read about deletion, not a deletion ("what did I delete yesterday",
    # "what's the status of the delete feature", "show me my cancelled
    # meetings") and those keep their claim; the census pins all three shapes.
    #
    # NARROWING ONLY — a blocked lane FALLS THROUGH to the surfaces that can
    # route the ask honestly (later pattern lanes, then the LLM lane, whose
    # destructive emissions dispatch the rail the #1190 gate guards). Nothing
    # is rerouted, no new claim is created anywhere. Not an extraction
    # surface: like its two sibling *_BLOCKERS lists this narrows an existing
    # claim rather than adding one, and TestExtractionPatternRatchet's
    # pre-classifier count (which sums the `*PATTERNS` lists) is unchanged.
    DESTRUCTIVE_ASK_BLOCKERS = [
        # Imperative head of the turn: "delete the meeting tomorrow",
        # "please clear my calendar", "just wipe my history".
        r"^(?:please\s+|pls\s+|just\s+|now\s+|go\s+ahead\s+and\s+)*"
        r"(?:delete|remove|erase|wipe|purge|cancel|clear|discard|trash|drop)\b",
        # Request frame: "can you delete …", "could you please cancel …".
        r"\b(?:can|could|will|would)\s+you\s+(?:please\s+)?"
        r"(?:delete|remove|erase|wipe|purge|cancel|clear|discard|trash|drop)\b",
        # Intent frame: "I want to delete …", "let's clear …", "help me wipe …".
        r"\b(?:i\s+(?:want|need)\s+(?:you\s+)?to|i'?d\s+like\s+(?:you\s+)?to"
        r"|let'?s|help\s+me|please)\s+"
        r"(?:delete|remove|erase|wipe|purge|cancel|clear|discard|trash|drop)\b",
        # Phrasal — "get rid of" is never a read in any position (the same
        # phrasal-form miss #1527 found in REMINDER_QUERY_BLOCKERS).
        r"\bget\s+rid\s+of\b",
    ]

    # #1881: the RESTORATIVE write asks, position-narrowed exactly like
    # DESTRUCTIVE_ASK_BLOCKERS above — "restore my todos", "can you unarchive
    # my todos", "let's bring back my todos" are writes; "what did I restore
    # yesterday" is a read and keeps its claim. Found closing #1795: the TODO
    # listing lane had NO guard at all, so "delete my todos" and "restore my
    # todos" both came back as a listing. Applied with _is_destructive_ask on
    # the TODO_QUERY lane at both entry surfaces; blocker, not a pattern.
    # INERT since 2026-09-28 (#1595 Phase 3, second deletion): its only
    # consumer, _todo_query_match, ends with `_matches_patterns(...,
    # TODO_QUERY_PATTERNS)` against the now-empty list, so the function
    # returns False regardless of what this blocker decides. Left in place —
    # the consumer code path is intact per the deletion procedure; only the
    # TODO_QUERY_PATTERNS literals were deleted. Not part of the extraction
    # ratchet's count reduction (name doesn't end in "PATTERNS").
    RESTORATIVE_ASK_BLOCKERS = [
        r"^(?:please\s+|pls\s+|just\s+|now\s+|go\s+ahead\s+and\s+)*"
        r"(?:restore|unarchive|reinstate|reactivate|undo)\b",
        r"\b(?:can|could|will|would)\s+you\s+(?:please\s+)?"
        r"(?:restore|unarchive|reinstate|reactivate|undo)\b",
        r"\b(?:i\s+(?:want|need)\s+(?:you\s+)?to|i'?d\s+like\s+(?:you\s+)?to"
        r"|let'?s|help\s+me|please)\s+"
        r"(?:restore|unarchive|reinstate|reactivate|undo)\b",
        # Phrasal — "bring back" is a write in any position.
        r"\bbring\s+back\b",
    ]

    # Issue #903: Reminder patterns - Query #32
    # DELETED 2026-09-27, #1595 Phase 3 — see scripts/inversion_phase3_deleted_patterns.json;
    # the inversion routes these (create_reminder); do not re-add a literal
    # here — deposit a corpus row. Deletion gate: GO (5/5 literals exercised,
    # all MATCH/agreeing-REVIEW; docs/internal/architecture/current/
    # inversion-phase3-deposits-score-2026-09-27.md +
    # inversion-phase1-shadow-score-2026-09-25.md).
    # #1973-shape restore (2026-10-10, Lead): "set a reminder for the dentist
    # appointment" — WRITE row (create_reminder) that fails (a) and can't take
    # (b) under rule 4; deleted literal restored from eb9f85f119^. The list is
    # now PARTIAL with 1 survivor (4 of 5 literals remain deleted); re-delete
    # only with its row scoring under rules 1/10/11. Report:
    # inversion-week-calendar-description-full-score-2026-10-10-anthropic.md.
    REMINDER_PATTERNS = [
        r"\bset\s+(?:a\s+)?reminder\b",
    ]

    # #1256: stakeholder-update composition — checked BEFORE the document
    # patterns, because "write a short update for the CEO on where we are
    # with X" otherwise matches DOCUMENT_QUERY_PATTERNS' loose
    # `update ... with` shape (the pattern greedily bridges "update for the
    # CEO ... where we are WITH") and routes to update_document_query at
    # confidence 1.0 — the handler then asks "which document?" instead of
    # drafting the memo. Deliberately EXCLUDED here: the bare
    # "update [person] on [topic]" shape from the issue — too collision-prone
    # with document/platform phrasings ("update the readme on GitHub");
    # revisit when the stakeholder-update skill (Wave 2) gives this action a
    # real procedure.
    # #1595 Phase 3, rule-10-licensed deletion (2026-10-09): PARTIALLY
    # emptied -- 3 of 4 literals deleted, 1 load-bearing literal SURVIVES.
    # The gate (`scripts/inversion_phase3_deletion_gate.py --list
    # STAKEHOLDER_UPDATE_PATTERNS --live read_status,read_referent,
    # read_synthesis,create_todo,create_reminder,read_strategic,
    # read_temporal,delete_todo,read_floor,read_floor_2,read_canonical,
    # read_portfolio,complete_todo`) read GO (full, all 5 corpus rows
    # [OK]) -- but `tests/unit/services/intent_service/
    # test_pre_classifier_stakeholder_update_1256.py::
    # test_judge_experiment_query_routes_to_stakeholder_update` (a
    # non-corpus, end-to-end regression pin for the ORIGINAL #1256 bug)
    # FAILED when this list's "write ... update for" literal was emptied:
    # "Write a short update for the client CEO on where we
    # are with the Piper Morgan alpha testing." mis-routes to
    # `update_document_query` (DOCUMENT_QUERY_PATTERNS' loose "update ...
    # with" regex re-claims it) -- a real production regression, not a
    # mere decline. The 5 corpus rows' own evidence never exercised this
    # exact collision shape (the shorter corpus-1283 row "write a short
    # update for the CEO on where we are" has no "with" to trigger the
    # DOCUMENT_QUERY collision). Per rule 10(B): literal #1 restored (and
    # only it); the other 3 literals ("draft a status update for",
    # "write something to send to", "stakeholder update") are deleted --
    # their own corpus rows are all exact-phrase matches with NO
    # end-to-end test depending on the pattern directly, and surface 1
    # declining them correctly hands off to the live Inversion consult
    # (read_floor_2 group). Ledger: scripts/inversion_phase3_deleted_
    # patterns.json. Ceiling: TestExtractionPatternRatchet.CEILINGS
    # ["pre-classifier"] 143 -> 140.
    # #1595 Phase 3, rule-10-licensed deletion (2026-10-09, SECOND rule-10(B)
    # restore attempt on this same literal): the gate (now with the #1256
    # phrase itself deposited as its own corpus row, inversion-phase3-
    # rule10b-1256-row-score-2026-10-09-anthropic.md, 1/1 MATCH@0.95) reads
    # GO (deletable, full) -- but a direct empirical re-check of the exact
    # #1256 phrase ("Write a short update for the client CEO
    # on where we are with the Piper Morgan alpha testing.")
    # STILL reopens the collision: `PreClassifier.pre_classify(msg)`
    # returns `update_document_query`, not None. The gate's MATCH@0.95
    # verdict describes what the LIVE INVERSION ROUTER would say IF this
    # phrase ever reached it -- it does not, and cannot, model a
    # DIFFERENT pre-classifier list (DOCUMENT_QUERY_PATTERNS) intercepting
    # the phrase deterministically at surface 1 BEFORE the live consult is
    # ever reached. This is the same root cause as the first rule-10(B)
    # restore, now with its own corpus row and still provably live-
    # bearing: scoring a phrase does not change what surface 1 does with
    # it. Literal RESTORED (unchanged, the ORIGINAL regex), not deleted.
    # No ceiling change from this attempt (stays at whatever the prior
    # passes left it). See test_pre_classifier_stakeholder_update_1256.py
    # ::test_judge_experiment_query_routes_to_stakeholder_update, which
    # remains UNCHANGED (never converted) across both restore attempts.
    STAKEHOLDER_UPDATE_PATTERNS = [
        # "write a short update for X" / "write an update for the board" --
        # SURVIVOR: load-bearing for the #1256 DOCUMENT_QUERY collision
        # (restored a second time, 2026-10-09 -- see comment above).
        r"\bwrite\s+(?:me\s+)?(?:a|an)?\s*(?:\w+\s+){0,3}update\s+for\b",
    ]

    # Issue #522: Document update query patterns - Query #40
    DOCUMENT_QUERY_PATTERNS = [
        # Update document patterns
        r"\bupdate\s+(?:the\s+)?[\w\s]+\s+doc(?:ument)?\b",
        r"\bedit\s+(?:the\s+)?[\w\s]+\s+doc(?:ument)?\b",
        r"\bmodify\s+(?:the\s+)?[\w\s]+\s+doc(?:ument)?\b",
        r"\bchange\s+(?:the\s+)?[\w\s]+\s+doc(?:ument)?\b",
        # Add to document patterns
        r"\badd\s+(?:to\s+)?(?:the\s+)?[\w\s]+\s+doc(?:ument)?\b",
        r"\bappend\s+(?:to\s+)?(?:the\s+)?[\w\s]+\s+doc(?:ument)?\b",
        # Update with content patterns (e.g., "update X with Y", "edit X with Y")
        r"\bupdate\s+(?:the\s+)?[\w\s]+\s+with\b",
        r"\bedit\s+(?:the\s+)?[\w\s]+\s+with\b",
        r"\bmodify\s+(?:the\s+)?[\w\s]+\s+with\b",
        # Issue 2195 (Arch 2026-12-01, mail 01M8T14J6P; condition 5 of the update_issue
        # flip): the ``change … to`` literal is DELETED. It claimed three title phrasings
        # as a document update; their ruled destination is update_issue, which is live
        # on the router. The armed "Actually, change the title to …" turn is served by
        # the drafted-issue carrier before this surface. Ceiling 88 -> 87.
    ]

    # Issue #901: Analysis patterns — blockers, risks, impact assessment
    # "What's blocking the milestone?" should be ANALYSIS, not STATUS
    # Issue #898 Q23: Risk/threat awareness queries should be ANALYSIS, not GUIDANCE
    #
    # #1595 Phase 3, twelfth deletion (2026-10-03): ANALYSIS_PATTERNS PARTIALLY
    # emptied -- 12 of 16 literals deleted, 4 load-bearing literals SURVIVE.
    # BEFORE gate (--list ANALYSIS_PATTERNS --live create_reminder,create_todo,
    # delete_todo,read_floor,read_referent,read_status,read_strategic,
    # read_synthesis,read_temporal): GO (partial) -- 16 literals, 16/447
    # corpus rows claimed, 12 [OK] + 4 [FAIL]. The 4 [FAIL] rows are the
    # survivors: "what's the main obstacle here" (router=CLARIFY@0.4),
    # "what's in the way of finishing this" (router=CLARIFY@0.4), "let's
    # analyze the risk here" (router=CLARIFY@0.4), and "can you run an impact
    # analysis on this change" (router=CLARIFY@0.4) -- each pattern is the
    # only live path for its phrase (the router declines every one). Of the
    # 12 [OK]/[REVIEW] rows: 11 pass via a plain live MATCH/REVIEW-agrees
    # (expected action live via group), and 1 ("is there a bottleneck
    # analysis available") passes via the same live-group MATCH even though
    # its own claim (analyze_blockers) disagrees with the ruled expected
    # action (action:get_capabilities) -- the pattern already mis-serves this
    # row today; the router independently MATCHes get_capabilities@0.92
    # live, so deleting the pattern cannot regress it. 0 of the 16 literals
    # were UNEXERCISED by any claimed corpus row -- confirmed via
    # unexercised_literals("ANALYSIS_PATTERNS", lv.rows) -- so no shadowing
    # audit was needed. Post-deletion: all 12 deleted-row phrases verified
    # via claim_for_phrase (both entry surfaces) -- all 12 are genuinely
    # UNCLAIMED (no reabsorption by the 4 survivors or any other list).
    # Ceiling: 213 -> 201. See scripts/inversion_phase3_deleted_patterns.
    # json's 13th DELETED_PATTERN_LISTS entry and docs/internal/architecture/
    # current/intent-routing-stack.md's "Twelfth deletion" section for full
    # detail.
    ANALYSIS_PATTERNS = [
        # Load-bearing survivor: carries "what's the main obstacle here"
        # (router declines with CLARIFY@0.4; this pattern is the only live
        # path).
        r"\bwhat.*obstacle\b",
        # Load-bearing survivor: carries "what's in the way of finishing
        # this" (router declines with CLARIFY@0.4; this pattern is the only
        # live path).
        r"\bwhat'?s in the way\b",
        # Load-bearing survivor: carries "let's analyze the risk here"
        # (router declines with CLARIFY@0.4; this pattern is the only live
        # path).
        r"\banalyze.*(?:risk|impact|blocker|bottleneck)\b",
        # Load-bearing survivor: carries "can you run an impact analysis on
        # this change" (router declines with CLARIFY@0.4; this pattern is
        # the only live path).
        r"\bimpact analysis\b",
    ]

    # #1595 Phase 3, sixth deletion (2026-10-02): tombstoned. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list PRIORITY_PATTERNS
    # --live read_status,read_referent,read_synthesis,create_todo,
    # create_reminder,read_strategic,read_temporal,delete_todo`) read GO:
    # "corpus denominator: 382 rows total = 167 claimed + 215 unclaimed" /
    # "literals: 47 | rows claimed: 42/382" / "verdict: GO (deletable) —
    # deleting removes 47 literals: ceiling 376 -> 329" — 42/42 claimed rows
    # [OK], 0 [FAIL]. 5 literals were flagged "needs a corpus row before
    # deletion" (unexercised) — see the ledger's `shadowed_literals` for the
    # per-literal account (two shadowed by an earlier, broader sibling
    # literal in this same list; three genuinely never exercised by any
    # corpus row). Two rows pass under Arch's 2026-10-02 condition (d): the
    # destination (`get_top_priority`, a FLOOR-disposition action) is
    # reached BY CATEGORY once surface 1 is gone, and a frozen N=5 surface-2
    # probe (served model recorded per call, both provider legs testers
    # hold probed — gpt-4o 45/45, claude-sonnet-4-6 45/45) shows the LLM
    # classifier landing both phrases in the PRIORITY category on every
    # sample — see the ledger's `surface2_verified_at_deletion`. Literals
    # gone; the class attribute and the claim branch (`pre_classify`'s
    # PRIORITY_PATTERNS if-block) and `detect_multiple_intents`'s
    # pattern-groups table entry all survive as documented, structurally
    # -inert dead code (an empty pattern list can never claim). Ledger:
    # `scripts/inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 376 -> 329.
    # #1973-shape restore (2026-10-10, Lead): "where should my focus be today"
    # — candidate-attributed read->read move (router swaps the destination
    # attention_query -> get_top_priority); deleted literal restored from
    # d1e954f08b^. The list is now PARTIAL with 1 survivor (46 of 47 literals
    # remain deleted). CXO ruled the today-focus family stays together, so this
    # restore is permanent; re-delete only with its row scoring under rules
    # 1/10/11. Report:
    # inversion-week-calendar-description-full-score-2026-10-10-anthropic.md.
    #
    # 2026-10-11 (#1595): re-deleted under misserved_at_deletion — CXO withdrew
    # the survivor status and Arch ruled the restore restored nothing (the router
    # serves get_top_priority @0.95 with or without it; the row is ruled
    # attention_query and stays a known miss). `\bwhere.*focus\b` tombstoned;
    # the list is empty again.
    PRIORITY_PATTERNS = []  # type: List[str]

    # #1595 Phase 3, eighth deletion (2026-10-02): PARTIAL — 18 of 21
    # literals tombstoned, 3 SURVIVE. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list GUIDANCE_PATTERNS
    # --live read_status,read_referent,read_synthesis,create_todo,
    # create_reminder,read_strategic,read_temporal,delete_todo`) read:
    # "corpus denominator: 385 rows total = 77 claimed + 308 unclaimed" /
    # "literals: 21 | rows claimed: 21/385" / "verdict: GO (partial) — 3
    # load-bearing literal(s) SURVIVE, deleting the other 18: ceiling
    # 277 -> 259" — 18/21 claimed rows [OK], 3 [FAIL] (the 3 survivors
    # below, each a MATCH on a NON-LIVE op where the consult stands down
    # and a frozen N=5 surface-2 probe does NOT show the LLM classifier
    # landing in GUIDANCE on any sample — it lands EXECUTION 10/10 instead,
    # see the per-literal comments below). This is the second PARTIAL
    # deletion in the epic (after STATUS_PATTERNS's seventh): a list whose
    # FAILING rows are not covered by surface 2 keeps exactly the literals
    # those rows depend on; every other literal goes.
    #
    # Reachability audit (1595's cross-list rule): all 21 literals are
    # exercised by exactly one claimed corpus row each (1:1 mapping,
    # confirmed via `PreClassifier._first_pattern_match` against each
    # claimed phrase); `claim_for_phrase`'s own by-list grouping in the
    # gate output (which threads the REAL if-chain, not a within-list
    # check) placed all 21 rows under GUIDANCE_PATTERNS itself — no
    # cross-list shadowing found for any of the 18 deleted literals, and no
    # corpus deposit was needed.
    #
    # One deleted literal mis-serves its row: `\bgetting started\b` claims
    # "just getting started here" as get_contextual_guidance, but the ruled
    # destination is action:greeting — deleting cannot make that fallback
    # worse (see the ledger's `misserved_at_deletion`).
    #
    # A prior attempt at this deletion (earlier 2026-10-02 session) tried a
    # FULL tombstone of this list and STOPPED: with GUIDANCE_PATTERNS fully
    # gone, STATUS_PATTERNS's then-live `\bmy projects\b`/`\bmy portfolio\b`
    # literals (checked AFTER GUIDANCE in the if-chain) reabsorbed 4 of
    # these phrases into a disagreeing deterministic wrong answer
    # (get_project_status). STATUS_PATTERNS's own seventh deletion has
    # since removed both of those literals, and this partial keeps the
    # setup/portfolio literals alive here regardless — so that collision
    # cannot recur for 3 of the 4 original phrases; the 4th
    # ("how do I configure my projects", literal `\bconfigure.*projects?\b`)
    # is deleted here and verified unclaimed post-deletion (STATUS's
    # `\bmy projects\b` is gone; nothing else reabsorbs it).
    #
    # Literals gone; the class attribute, the claim branch (`pre_classify`'s
    # GUIDANCE_PATTERNS if-block), and the INTEGRATION_CONNECT_PATTERNS
    # skip-guard (`patterns is PreClassifier.GUIDANCE_PATTERNS and
    # connect_claimed`) survive as a NON-empty, still-live check — this is
    # NOT structurally-inert dead code like a full-deletion tombstone.
    # "set up / configure / connect integrations" phrasings: the deleted
    # `\bhelp.*setup\b` / `\bhelp.*configure\b` / `\bhelp.*set up\b` /
    # `\bhow do i.*setup\b` / `\bhow do i.*configure\b` /
    # `\bhow do i.*set up\b` literals all claimed CONNECTOR rows ("help me
    # setup/configure the integration/connector", "how do I setup/
    # configure/set up the connector") — post-deletion these are
    # surface-2-verified into GUIDANCE by category (10/10 probe samples
    # each), same as the pure-guidance rows; INTEGRATION_CONNECT_PATTERNS
    # (connect/link/hook-up/integrate/add/enable × github/slack/notion/
    # calendar) is a narrower, disjoint noun-gated pattern and does not
    # claim any of these "help"/"how do I" phrasings, so nothing besides
    # surface 2 was reabsorbing them before this deletion either. Ledger:
    # `scripts/inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 277 -> 259.
    # #1595 Phase 3, rule-10-licensed FULL deletion (2026-10-09): tombstoned.
    # These are the 3 eighth-deletion (2026-10-02) survivors — `\bsetup.*
    # projects?\b`, `\bset up.*projects?\b`, `\bset up.*portfolio\b` — held
    # under rule 10 since 2026-10-02 because deleting them broke 15 CI-tier
    # pins (the #1460/#814 setup phrasings) with no corpus row of their own.
    # Evidence for the hold's release: the 3 rows for these phrases plus 6
    # rule-10 pin-phrasing rows (source prefix phase3-rule10-guidance/) were
    # deposited and scored — all 9 MATCH get_contextual_guidance on the served
    # model, 0.85-0.95 (inversion-phase3-guidance-pin-rows-score-2026-10-09-
    # anthropic.md, inversion-phase3-rule11-sweep-rows-score-2026-10-09-
    # anthropic.md). Rule 10 (every literal exercised by >=1 corpus row) and
    # rule 11 (no cross-list reabsorption) both read clean. The 15 CI-tier
    # pins this unblocks are converted in the same commit (decline + route via
    # read_canonical/get_contextual_guidance, or marked `@pytest.mark.llm`
    # where the phrase now resolves only through the live LLM classifier).
    # Ledger: scripts/inversion_phase3_deleted_patterns.json. Ceiling:
    # TestExtractionPatternRatchet.CEILINGS["pre-classifier"] 124 -> 121.
    GUIDANCE_PATTERNS = []  # type: List[str]

    # #1417 (Arch-ratified 2026-07-16): integration-connect = connect-verb ×
    # integration-noun, routed deterministically to the EXISTING guidance lane
    # (GUIDANCE/get_contextual_guidance -> _format_integration_setup_guidance).
    # Before this, "can we connect my github?" was mode-4 category-luck: the LLM
    # usually emitted EXECUTION + a free-form action -> the generic unwired-write
    # decline — a false "still on the way" while the OAuth flow, settings page,
    # and a purpose-built chat answer all exist. Noun set is one-line-extensible
    # per integration (Arch ruling).
    #
    # #1595 Phase 3, thirty-first deletion (2026-10-29, issue 2195): tombstoned.
    # The gate (`scripts/inversion_phase3_deletion_gate.py --list
    # INTEGRATION_CONNECT_PATTERNS --live read_status,...,complete_todo`) read
    # "literals: 1 | rows claimed: 8/616" / "verdict: GO (deletable) — deleting
    # removes 1 literals: ceiling 90 -> 89" — 8/8 claimed rows [OK], every one
    # routed by the router to get_contextual_guidance (live via group): 3 MATCH
    # @0.95, 5 REVIEW-agrees @0.8-0.9. The router now answers connect asks;
    # this surface-1 lane was its fallback. Literal gone; the class attribute,
    # `_integration_connect_match` (which now always returns None), the
    # `_pre_classify_claim` branch, the `detect_multiple_intents` group entry
    # and its identity-checked guard, and the pre-claim shadow probe's
    # list-name threading all survive as structurally-inert code (an empty
    # list can never claim), same as PRIORITY_PATTERNS / GUIDANCE_PATTERNS.
    # INTEGRATION_CONNECT_BLOCKERS stays: `_integration_connect_match` still
    # reads it before the (empty) loop. Ledger:
    # `scripts/inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 90 -> 89.
    INTEGRATION_CONNECT_PATTERNS = []  # type: List[str]
    # Collision guard (Arch ruling (a), the load-bearing one): an owner/name
    # slug or the word repo(sitory) means the repo-link lane (#862 handles it
    # earlier in the pass) — never integration setup. Same conservative
    # over-resolution discipline as B3's N2 guard.
    INTEGRATION_CONNECT_BLOCKERS = [
        r"[\w.-]+/[\w.-]+",
        r"\brepo(?:sitor(?:y|ies))?s?\b",
        # #1471: an event-write noun means a calendar-WRITE ask ("add a
        # meeting to my calendar"), never integration setup. Without this
        # guard, giving connect-verbs precedence over the temporal calendar
        # patterns (#1471) would also flip event-write phrasings into setup
        # guidance; with it they keep their pre-#1471 routing (temporal).
        # Same conservative over-blocking discipline as the repo guard.
        r"\b(?:meeting|event|appointment|invite|reminder)s?\b",
    ]

    # Issue #673: TRUST patterns for trust explanation queries
    # Routes to ExplanationHandler from services.trust
    # Patterns derived from ExplanationDetector but simplified for pre-classification
    # Issue #1030 R4: PROVENANCE patterns for "why did you suggest that?" queries.
    # MUST be checked BEFORE TRUST_PATTERNS — TRUST has `\bwhy did you (do|just|go ahead)\b`
    # which would otherwise win on "why did you mention..." phrases. The verb-list
    # here is intentionally narrow (mention/bring/suggest/recommend/surface/raise/flag),
    # NOT generic ("do" stays with TRUST = "why did you do that"). See R1 risk in
    # dev/active/r4-suggestion-provenance-design-2026-06-01.md.
    # #1595 Phase 3, rule-10-licensed deletion (2026-10-09): PARTIALLY
    # emptied -- 3 of 8 literals deleted, 5 load-bearing literals SURVIVE.
    # The gate (`scripts/inversion_phase3_deletion_gate.py --list
    # PROVENANCE_PATTERNS --live read_status,read_referent,read_synthesis,
    # create_todo,create_reminder,read_strategic,read_temporal,delete_todo,
    # read_floor,read_floor_2,read_canonical,read_portfolio,complete_todo`)
    # read GO (partial): 4 claimed rows FAIL (each a MISMATCH where the
    # router declines with CLARIFY -- the pattern is the live path for the
    # phrase, no surface-2 probe), so those 4 literals' own rows stay
    # load-bearing and survive (note: only 5 literals map to those 4 FAIL
    # rows -- "why.*on list/radar/mind" and "based on what"/"what's that
    # based on" are 3 of the 5 survivors but only "Why is that on your
    # list?"/"Based on what?"/"What's that based on?" are FAIL rows; "where
    # did..." and "how did you know..." are the other 2 FAIL-backed
    # survivors). The other 3 (deleted here) pass via a MIX of a plain live
    # MATCH ("why did you suggest that?" -- REVIEW-agrees, live via group)
    # and a live-group MISMATCH ("What made you mention the priority?" --
    # MATCH live via group; "How do you know about my schedule?" -- router
    # names explain_trust, live via group, the consult owns this phrase). 0
    # unexercised literals (rule 10 satisfied). Ledger: scripts/
    # inversion_phase3_deleted_patterns.json. Ceiling:
    # TestExtractionPatternRatchet.CEILINGS["pre-classifier"] 135 -> 132.
    PROVENANCE_PATTERNS = [
        # "where did you get that / where did that come from / where did you find it"
        # -- SURVIVOR (router declines CLARIFY; the pattern is the live path).
        r"\bwhere did (you get|that come from|you find)\b",
        # "how did you know (about/that)?" -- SURVIVOR.
        r"\bhow did you know( about| that)?\b",
        # "why is X on (my|your|the) list/radar/mind?" -- SURVIVOR.
        r"\bwhy.* on (my|your|the) (list|radar|mind)\b",
        # "what's that based on / based on what" -- both SURVIVORS.
        r"\bbased on what\b",
        r"\bwhat'?s that based on\b",
    ]

    # #1595 Phase 3, tenth deletion (2026-10-03): TRUST_PATTERNS PARTIALLY
    # emptied -- 15 of 16 literals deleted, 1 load-bearing literal SURVIVES.
    # BEFORE gate (--list TRUST_PATTERNS --live create_reminder,create_todo,
    # delete_todo,read_floor,read_referent,read_status,read_strategic,
    # read_synthesis,read_temporal): GO (partial) -- 16 literals, 16/447
    # corpus rows claimed, 15 [OK] + 1 [FAIL]. The [FAIL] row is the
    # survivor: "why can't you create issues?" is a REVIEW-disagrees row
    # (router names get_capabilities@0.9, a live op, but the expected
    # destination is REVIEW/not-action-shaped) -- the pattern is the only
    # live path for this phrase. All 15 deleted literals were exercised 1:1
    # by a claimed corpus row (0 unexercised -- confirmed via
    # unexercised_literals("TRUST_PATTERNS", lv.rows)), no shadowed_literals,
    # no corpus deposits needed. 14 of the 15 deleted rows pass via a plain
    # live MATCH (expected action live via group); 1 ("why are you always
    # cautious about this suggestion") passes via the mis-serve escape --
    # TRUST_PATTERNS claims it as explain_trust, disagreeing with the ruled
    # action:explain_suggestion, and a frozen N=10 surface-2 probe does NOT
    # show the LLM classifier landing PROVENANCE on every sample (0/10) --
    # but the router independently reaches explain_suggestion@0.95 live, so
    # deleting a deterministically-wrong fallback cannot regress the row.
    # Post-deletion: all 15 deleted-literal phrases verified UNCLAIMED via
    # claim_for_phrase (both entry surfaces) -- zero reabsorptions. Ceiling:
    # 240 -> 225. See scripts/inversion_phase3_deleted_patterns.json's 11th
    # DELETED_PATTERN_LISTS entry and docs/internal/architecture/current/
    # intent-routing-stack.md's "Tenth deletion" section for full detail.
    TRUST_PATTERNS = [
        # Capability boundary questions - "Why can't you...?"
        # Load-bearing survivor: carries "why can't you create issues?"
        # (REVIEW-disagrees row; router names a live op but the destination
        # is REVIEW/not-action-shaped, so this pattern is the only live path).
        r"\bwhy can'?t you\b",
    ]

    # Issue #674: MEMORY patterns for history/memory queries
    # Routes to UserHistoryService from services.memory
    # Issue #1030 INSIGHT-PULL: route "what have you learned about X" queries
    # to MEMORY/pull_insights so context_assembler fetches insights from the
    # InsightRepository and the floor weaves them into its response.
    # Distinct from MEMORY_PATTERNS (conversation-history queries) — these are
    # about Piper's *learned insights*, not conversation transcripts.
    # MUST be checked BEFORE MEMORY_PATTERNS so "what have you learned" wins over
    # "what do you remember" (semantic adjacency).
    # #1595 Phase 3, fifteenth deletion (2026-10-03): tombstoned. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list INSIGHT_PULL_PATTERNS
    # --live create_reminder,create_todo,delete_todo,read_floor,read_referent,
    # read_status,read_strategic,read_synthesis,read_temporal`) read GO: 8/8
    # corpus rows claimed by this list score MATCH or an agreeing REVIEW
    # (expected action live via group — `pull_insights` is a FLOOR-disposition
    # action, category MEMORY, with NO WorkflowEntry; it is live here ONLY
    # because READ_FLOOR itself is now a member of CURRENT_LIVE_CATEGORIES,
    # flipped 2026-10-03 — before that flip this list would have needed
    # surface-2 probe evidence, per the six-list deposits lane's own note).
    # 0 "needs a corpus row" literals — every one of the 7 literals is
    # exercised by >=1 claimed row (gate's own pattern->corpus conversion
    # check). No shadowed_literals for this list. Literals gone; the class
    # attribute, the claim branch (`pre_classify`'s INSIGHT_PULL_PATTERNS
    # if-block, checked before MEMORY_PATTERNS), and the pattern-groups table
    # entry in `detect_multiple_intents` all survive as documented,
    # structurally-inert dead code. Ledger: `scripts/
    # inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 182 -> 175.
    INSIGHT_PULL_PATTERNS = []  # type: List[str]

    # #1595 Phase 3, eleventh deletion (2026-10-03): MEMORY_PATTERNS PARTIALLY
    # emptied -- 12 of 15 literals deleted, 3 load-bearing literals SURVIVE.
    # BEFORE gate (--list MEMORY_PATTERNS --live create_reminder,create_todo,
    # delete_todo,read_floor,read_referent,read_status,read_strategic,
    # read_synthesis,read_temporal): GO (partial) -- 15 literals, 14/447
    # corpus rows claimed, 11 [OK] + 3 [FAIL]. The 3 [FAIL] rows are the
    # survivors: "our history together has been good" (router=NONE, no live
    # fallback names an op), "search history for that conversation topic"
    # (router=CLARIFY@0.4), and "what we discussed yesterday was helpful"
    # (router=NONE) -- each pattern is the only live path for its phrase. Of
    # the 11 [OK] rows: 10 pass via a plain live MATCH (expected action live
    # via group), and 1 ("remember when we shipped the last release?") passes
    # via the mis-serve escape -- MEMORY_PATTERNS claims it as get_memory,
    # disagreeing with the ruled action:check_completion_status; the router
    # independently MATCHes check_completion_status@0.85 on a non-live op, and
    # a frozen N=10 surface-2 probe does NOT show the LLM classifier landing
    # STATUS on every sample (0/10), but the pattern's claim is
    # deterministically wrong regardless, so deleting cannot regress the row.
    # 1 of the 15 literals (\bhow (much|far back) do you remember\b) was
    # UNEXERCISED by any claimed corpus row -- confirmed via
    # unexercised_literals("MEMORY_PATTERNS", lv.rows) -- and is PROVABLY
    # SHADOWED within this same list by its own earlier sibling
    # \bdo you remember\b (list index 2, ahead of this literal's former index
    # 13): "do you remember" is a guaranteed substring of "how much do you
    # remember" / "how far back do you remember" preceded by a word
    # boundary, so the earlier pattern always claims first. Confirmed via
    # PreClassifier.pre_classify_with_pattern_list and
    # PreClassifier._first_pattern_match against MEMORY_PATTERNS alone for
    # "how much do you remember", "how much do you remember about me",
    # "how far back do you remember", and "how far back do you remember our
    # conversations" -- all claimed by \bdo you remember\b first, never this
    # literal. \bdo you remember\b is ALSO deleted in this same commit (not a
    # survivor), so this shadowing changes nothing about the deletion's
    # safety -- no corpus deposit was needed. Post-deletion: all 11 deleted
    # OK-row phrases plus the unexercised literal's candidate phrasings
    # verified via claim_for_phrase (both entry surfaces) -- 3 are AGREEING
    # reabsorptions by the surviving \b(my|our) (conversation )?history\b and
    # \bsearch (my |our )?(conversation )?history\b literals ("show my
    # history" and "view my conversation history" -> reabsorbed by the
    # \b(my|our) history\b survivor; "search my history for budget" was
    # already claimed by the surviving \bsearch ... history\b literal, never
    # the deleted one), documented in known_reabsorptions; the rest are
    # genuinely UNCLAIMED. Ceiling: 225 -> 213. See
    # scripts/inversion_phase3_deleted_patterns.json's 12th
    # DELETED_PATTERN_LISTS entry and docs/internal/architecture/current/
    # intent-routing-stack.md's "Eleventh deletion" section for full detail.
    MEMORY_PATTERNS = [
        # History access patterns - "Show my history"
        # Load-bearing survivor: carries "our history together has been
        # good" (router names no op; this pattern is the only live path).
        r"\b(my|our) (conversation )?history\b",
        # Search patterns - "Find when I mentioned..."
        # Load-bearing survivor: carries "search history for that
        # conversation topic" (router declines with CLARIFY@0.4; this
        # pattern is the only live path).
        r"\bsearch (my |our )?(conversation )?history\b",
        # Load-bearing survivor: carries "what we discussed yesterday was
        # helpful" (router names no op; this pattern is the only live path).
        r"\bwhat (i|we) (said|talked|discussed)\b",
    ]

    # Issue #675: PORTFOLIO patterns for project management operations
    # Routes to PortfolioService from services.onboarding
    # Note: Imports patterns from portfolio_service.py at module level for reuse
    #
    # 1527: the DELETE-family patterns below are guarded by a negative
    # lookahead — when the delete-target noun phrase carries reminder/todo
    # vocabulary ("delete the reminder to hydrate", "delete my hydrate
    # reminder", "delete my reminders", "remove the todo about X"), the
    # portfolio lane must NOT claim the turn. The greedy `(.+)` capture had
    # claimed every such delete into "I couldn't find a project called
    # 'the reminder to hydrate'" (PM live 2026-08-29, three misroutes in one
    # exchange, including a phrase Piper itself taught). The guard makes the
    # pattern DECLINE so the turn falls through this surface to the LLM lane,
    # whose delete_todo emission dispatches the 1666 DESTRUCTIVE rail family
    # (delete_todo/remove_todo/cancel_todo). NARROWING ONLY: no new claim is
    # added anywhere — a guarded miss is a fall-through, never a reroute.
    REMINDER_TODO_NOUN_GUARD = r"(?!.*\b(?:reminders?|to-?dos?|tasks?)\b)"

    # 1527 audit round (2026-09-12): the reminder guard fixed exactly the
    # reminder/todo vocabulary and nothing else — a 57-shape probe found the
    # delete family still claiming 45 non-project deletes (issues, files,
    # drafts, notes, meetings, credentials, messages, repos, lists, emails,
    # accounts, and every free-text name: "delete the flayrod"). The claim
    # space is OPEN (free text), so no blocklist can contain it; the
    # discipline flips to POSITIVE EVIDENCE — the delete-family patterns
    # claim only when the text after the verb carries the project noun
    # ("delete the alpha project", "delete project X", "delete my project").
    # Everything else falls through to later surfaces / the LLM lane, same
    # fall-through-never-reroute contract as the reminder guard above (which
    # stays: a reminder ABOUT a project is still a reminder delete). Guard on
    # the EXISTING patterns — no new pattern, no new capture; the
    # TestExtractionPatternRatchet pre-classifier count is unchanged.
    # 1757 (2026-09-13): the same lookahead, extended to the sibling verbs the
    # 1527 round explicitly left alone. A 42-shape census found the
    # archive/hide/put-away/restore/unarchive/bring-back patterns claiming
    # 28/28 non-project targets ("archive my notes", "hide my email", "put my
    # files away", "restore my reminders", "bring back the draft") — the same
    # unguarded greedy `(.+)` the delete family carried, minus the destructive
    # blast radius. Same open claim space, same answer: require the project
    # noun. All 14 legitimate project phrasings (every shape the existing
    # test_portfolio_patterns / test_archived_list_1431 pins carry) already
    # contain it, so the keep set is untouched. Note `unarchive` has no
    # `(?:project\s+)?` group of its own; the lookahead reads the whole
    # message, so it guards that shape cleanly too.
    PROJECT_NOUN_REQUIRED = r"(?=.*\bprojects?\b)"

    # #1738: the portfolio LIST claim was a named constant here
    # (PORTFOLIO_LIST_PATTERN = the show/list/view-projects literal). 2026-10-11
    # (#1595): the constant and its PORTFOLIO_PATTERNS entry are deleted (gate GO
    # partial; its 8 rule-10 rows route list_projects / list_archived_projects live
    # via the read_status / read_portfolio groups). Only comments referenced the
    # name (verified: git grep PORTFOLIO_LIST_PATTERN).

    PORTFOLIO_PATTERNS = [
        # Archive operations - "Archive my project X" (non-project targets
        # decline via the positive project-noun requirement, #1757)
        rf"\barchive\s+{PROJECT_NOUN_REQUIRED}(?:my\s+)?(?:the\s+)?(?:project\s+)?(.+)",
        # #2271 (Arch 2026-11-06 14:09, decisions.log): the hide literal is DELETED.
        # Its row "hide the project Beta" falls to surface 2, which names
        # hide_project 10/10 (an alias of archive_project's entry since 510fc2aa66,
        # the row's ruled destination). Ceiling 89 -> 88.
        rf"\bput\s+{PROJECT_NOUN_REQUIRED}(.+)\s+(?:away|aside)",
        # Delete operations - "Delete my project X" (reminder/todo-noun
        # deletes decline via the negative guard; non-project deletes decline
        # via the positive project-noun requirement, #1527 — see comments above)
        rf"\bdelete\s+{REMINDER_TODO_NOUN_GUARD}{PROJECT_NOUN_REQUIRED}(?:my\s+)?(?:the\s+)?(?:project\s+)?(.+)",
        rf"\bremove\s+{REMINDER_TODO_NOUN_GUARD}{PROJECT_NOUN_REQUIRED}(?:my\s+)?(?:the\s+)?(?:project\s+)?(.+)",
        rf"\bget rid of\s+{REMINDER_TODO_NOUN_GUARD}{PROJECT_NOUN_REQUIRED}(?:my\s+)?(?:the\s+)?(?:project\s+)?(.+)",
        # Restore operations - "Restore project X" (same #1757 requirement)
        rf"\brestore\s+{PROJECT_NOUN_REQUIRED}(?:my\s+)?(?:the\s+)?(?:project\s+)?(.+)",
        rf"\bunarchive\s+{PROJECT_NOUN_REQUIRED}(?:my\s+)?(?:the\s+)?(.+)",
        rf"\bbring back\s+{PROJECT_NOUN_REQUIRED}(?:my\s+)?(?:the\s+)?(?:project\s+)?(.+)",
        # #1595 Phase 3, rule-10-licensed deletion (2026-10-09): "Search
        # operations - 'Search projects for Y'" literal
        # (r"\bsearch\s+(?:my\s+)?projects?\s+(?:for\s+)?(.+)") DELETED --
        # the gate (--list PORTFOLIO_PATTERNS --live read_status,
        # read_referent,read_synthesis,create_todo,create_reminder,
        # read_strategic,read_temporal,delete_todo,read_floor,
        # read_floor_2,read_canonical,read_portfolio,complete_todo) read
        # GO (partial) -- its own corpus row "search projects for budget"
        # is a plain live MATCH (search_projects, live via the
        # read_portfolio group). Every OTHER literal in this list SURVIVES
        # (named per PM/PPM ruling: delete/remove/get-rid-of are survivors
        # until #1935; hide/put-away/add/new-project are held or survivors
        # per the gate's own read -- "new project" gained a claiming row
        # via today's rule-10 deposit and is now a genuine FAIL/survivor,
        # not HELD). Ceiling: TestExtractionPatternRatchet.CEILINGS
        # ["pre-classifier"] 130 -> 129.
        r"\bfind\s+(?:my\s+)?project\s+(.+)",
        # Add new project - "Add a new project"
        r"\b(?:add|create)\s+(?:a\s+)?(?:new\s+)?project\b",
        r"\bnew project\b",
        # Update project - "Update project X"
        r"\bupdate\s+(?:my\s+)?(?:the\s+)?project\b",
        r"\bedit\s+(?:my\s+)?(?:the\s+)?project\b",
        # List operations - "Show my projects": tombstoned 2026-10-11 (#1595); see the
        # PORTFOLIO_LIST_PATTERN note above.
    ]

    # Set-default-repo patterns (RECONNECT #1327 gap 1) — conversational counterpart
    # to the GUI default-repo setting. MUST be checked BEFORE REPO_MANAGEMENT_PATTERNS
    # (which captures "add owner/repo to ..." / link/connect) because these phrasings
    # are more specific: they all carry the word "default" alongside repo/repository.
    # The owner/name token is parsed out of original_message by the handler (mirrors
    # the issue-number parse in the close/reopen handlers), so these patterns only
    # need to RECOGNIZE the intent, not capture the repo.
    SET_DEFAULT_REPO_PATTERNS = [
        # "set/change/make my default repo to owner/name" (+ repository, + "my", + "to")
        r"\b(?:set|change|update|make)\s+(?:my\s+)?default\s+repo(?:sitory)?\b",
        # "use owner/name as my default repo[sitory]"
        r"\buse\s+[\w.-]+/[\w.-]+\s+as\s+(?:my\s+)?default\s+repo(?:sitory)?\b",
        # "make owner/name my default repo[sitory]"
        r"\bmake\s+[\w.-]+/[\w.-]+\s+(?:my\s+)?default\s+repo(?:sitory)?\b",
        # "my default repo[sitory] is owner/name" / "... should be owner/name"
        r"\b(?:my\s+)?default\s+repo(?:sitory)?\s+(?:is|should be|=)\s+[\w.-]+/[\w.-]+",
    ]

    # Get-default-repo patterns (RECONNECT #1327 build #2) — the INVERSE of
    # SET_DEFAULT_REPO_PATTERNS: read the per-user default-repo preference so Piper
    # can answer "what is my default repo again?" instead of flooring (PM UAT
    # 2026-06-30). DISJOINT from the set patterns by construction: these require a
    # read verb ("what/which/show") + the literal "default repo[sitory]", whereas
    # the set patterns require a write verb ("set/change/update/make/use"). No
    # owner/name token is involved (it's a read), so these only RECOGNIZE the intent.
    # #1595 Phase 3, sixteenth deletion (2026-10-03): tombstoned. The gate
    # (`scripts/inversion_phase3_deletion_gate.py --list GET_DEFAULT_REPO_
    # PATTERNS --live create_reminder,create_todo,delete_todo,read_floor,
    # read_referent,read_status,read_strategic,read_synthesis,read_temporal`)
    # read GO: 5/5 corpus rows claimed by this list score MATCH or an
    # agreeing REVIEW (expected action live via group — `get_default_repo`
    # is a WORKFLOW-disposition rail op, live under this epic's flag). 1 of
    # the 5 literals (`\bwhat\s+default\s+repo(?:sitory)?\b`) was UNEXERCISED
    # by any claimed corpus row — confirmed via `unexercised_literals` — and
    # is PROVABLY SHADOWED within this same list by its own earlier sibling
    # `\bwhat(?:'s|\s+is)?\s+(?:my\s+)?default\s+repo(?:sitory)?\b` (whose
    # `'s`/`is`/`my` groups are all optional, so any phrase satisfying the
    # later literal already satisfies the earlier one — confirmed empirically
    # via `PreClassifier._first_pattern_match` against three independent
    # phrasings, all claimed by the earlier sibling, never this literal; see
    # the six-list deposits lane's own dev-log for the original finding).
    # The shadowing sibling is ALSO deleted in this same commit (not a
    # survivor — this is a FULL deletion), so no corpus deposit was needed:
    # both the shadower and the shadowed literal go together. No other
    # shadowed_literals. Literals gone; the class attribute, the claim
    # branch (`pre_classify`'s GET_DEFAULT_REPO_PATTERNS if-block, checked
    # before SET_DEFAULT_REPO_PATTERNS) survive as documented,
    # structurally-inert dead code (this list has no entry in the
    # `detect_multiple_intents` pattern-groups table). Ledger: `scripts/
    # inversion_phase3_deleted_patterns.json`. Ceiling:
    # `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 175 -> 170.
    GET_DEFAULT_REPO_PATTERNS = []  # type: List[str]

    # Repo-UNLINK patterns (#1926 / Arch's 2026-10-04 re-point, §1). Moved OUT
    # of REPO_MANAGEMENT_PATTERNS (Issue #862) — a pure relocation, not an
    # addition, so the extraction ratchet's total ("pre-classifier") is
    # unchanged. The three literals below used to be claimed as
    # category:PORTFOLIO action:manage_repos, whose canonical handler branches
    # on a regex and executes the unlink UNCONFIRMED. Claiming them instead as
    # action:unlink_repo routes the turn through `_dispatch_action_rail`'s
    # existing DESTRUCTIVE block (the `unlink_repo` rail entry,
    # workflow_entries.py, already live and #1190-gated — see
    # destructive_confirm.build_unlink_repo_confirmation /
    # is_unlink_repo_action), so the turn arms a #1190 confirm instead of
    # executing on the classifying turn. No flag, no new arming site: the
    # rail dispatches any intent whose action is a registered key regardless
    # of the live-categories flag (`intent_service.py` main-path rail check).
    # Checked BEFORE REPO_MANAGEMENT_PATTERNS in both claim tables (the
    # `pre_classify` if-chain and `detect_multiple_intents`'s pattern_groups)
    # so these three literals never reach the (now link/list-only) sibling
    # list. `disconnect` still requires "repo"/"repository" immediately after
    # it (CXO constraint 5: "disconnect my GitHub" does not match — no
    # repo/repository token).
    REPO_UNLINK_PATTERNS = [
        r"\bunlink\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)",
        r"\bremove\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+from\s+",
        r"\bdisconnect\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)",
    ]

    # Repository management patterns (Issue #862)
    # #1595 Phase 3, rule-10-licensed deletion (2026-10-09, second pass):
    # PARTIALLY emptied further -- 1 MORE of the remaining 4 literals
    # deleted, 3 load-bearing literals SURVIVE. Lead's same-day score of
    # the 12 previously-UNSCORED claimed rows (12/12 MATCH, served model,
    # per-row) licensed this pass: the gate (same --live set as the first
    # pass) now reads GO (partial), 2/5 claimed rows OK, 3 FAIL (the 3
    # remaining survivors' own rows -- "add a repo to my portfolio" and
    # "link my repository to the project" stay on a NON-LIVE op,
    # manage_repos having no WorkflowEntry; "which repo connected to this
    # project should i check" still gets CLARIFY from the router). The
    # deleted literal's own row ("list my repos on github") is a plain
    # live MATCH, live via the read_portfolio group (list_repos' own rail
    # entry). 0 unexercised literals. Ledger: scripts/
    # inversion_phase3_deleted_patterns.json. Ceiling:
    # TestExtractionPatternRatchet.CEILINGS["pre-classifier"] 125 -> 124.
    REPO_MANAGEMENT_PATTERNS = [
        # Link operations - "link owner/repo to project" -- SURVIVOR
        # (manage_repos is non-live; the consult stands down).
        r"\blink\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+(?:to\s+)",
        # #1973-shape restore (2026-10-10, Lead): "connect my repository to the
        # project" — WRITE row (manage_repos) that fails (a) and can't take (b)
        # under rule 4; deleted literal restored from 20db3039d0^; re-delete
        # only with its row scoring under rules 1/10/11.
        r"\bconnect\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+(?:to\s+)",
        # Unlink operations moved to REPO_UNLINK_PATTERNS (#1926, see above).
        # Add operations - "add a repo to my portfolio" -- SURVIVOR.
        r"\badd\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+to\s+",
        # List operations - "which repos are linked?" -- SURVIVOR. "show
        # my repos"/"list my repos" form DELETED this pass (see comment
        # above).
        r"\bwhich\s+repos?\s+(?:are\s+)?(?:linked|connected)\b",
    ]

    # FILE_REFERENCE_PATTERNS (30 literals) DELETED 2026-10-13 (Arch, decisions.log
    # 4905a9d746): its only reader produced a context flag and a recent-uploads
    # string that no caller consumed (no classify call site passes a session; no
    # constructor passes an event_bus). Not a routing claim, so no corpus licence;
    # the literal ceiling falls by 30. If Piper should notice "that file", the model
    # reads the session's uploads (ADR-080 D1) — its own issue, not these regexes.

    @staticmethod
    def pre_classify(message: str) -> Optional[Intent]:
        """Pre-classify message using rule-based patterns.

        Thin delegator over :meth:`pre_classify_with_pattern_list` — the
        claim is byte-identical; the pattern-list identity is dropped here.
        Callers that need to know WHICH ``*PATTERNS`` list claimed the
        message (the pre-claim shadow probe, measurement only) call the
        sibling directly.
        """
        intent, _pattern_list = PreClassifier.pre_classify_with_pattern_list(message)
        return intent

    @staticmethod
    def pre_classify_with_pattern_list(
        message: str,
    ) -> Tuple[Optional[Intent], Optional[str]]:
        """Claim WITH list identity, declining a claim that leaves a
        substantive second clause unclaimed (#1977 residue rule; parity with
        ``detect_multiple_intents``). Delegates to
        :meth:`_pre_classify_claim`; only ever turns a claim into
        ``(None, None)``.
        """
        intent, list_name = PreClassifier._pre_classify_claim(message)
        if intent is None or list_name is None:
            return intent, list_name
        clean_for_matching = PreClassifier._clean_for_matching(message)
        if list_name == "INTEGRATION_CONNECT_PATTERNS":
            match = PreClassifier._integration_connect_match(clean_for_matching)
        else:
            patterns = vars(PreClassifier).get(list_name)
            match = (
                PreClassifier._first_pattern_match(clean_for_matching, patterns)
                if isinstance(patterns, list)
                else None
            )
        if match is None:
            # No span available (e.g. the inline MILESTONE_STATUS claim):
            # keep the claim rather than guess.
            return intent, list_name
        residue_clause = PreClassifier._substantive_residue(clean_for_matching, [match.span()])
        if residue_clause:
            import structlog

            structlog.get_logger().info(
                "preclassify_residue_declined",
                message_preview=utterance_preview(message),
                dropped=intent.action,
                pattern_list=list_name,
                residue=residue_clause,
            )
            return None, None
        return intent, list_name

    @staticmethod
    def _pre_classify_claim(
        message: str,
    ) -> Tuple[Optional[Intent], Optional[str]]:
        """Rule-based pre-classification WITH the claiming list's identity.

        Returns ``(intent, pattern_list_name)`` — the name of the class-level
        ``*PATTERNS`` list whose match produced the claim (e.g.
        ``"DISCOVERY_PATTERNS"``), or ``(None, None)`` when no pattern claims.
        Two synthetic names cover claim sites without a class-level list: the
        #1068 inline milestone-status check reports
        ``MILESTONE_STATUS_INLINE_PATTERNS``, and the helper-guarded lanes
        report their underlying lists (``INTEGRATION_CONNECT_PATTERNS``,
        ``REMINDER_QUERY_PATTERNS``). The identity is telemetry for the
        pre-claim shadow probe (2026-09-02, the measurement backbone for the
        PM-ratified 2026-08-29 narrowing schedule) — nothing routes on it.
        """
        clean_msg = message.strip().lower()
        clean_for_matching = PreClassifier._clean_for_matching(message)

        # DEBUG: Log the processing
        import structlog

        logger = structlog.get_logger()
        # 2026-10-13 (PM: "keep only fingerprints of logs"): the input lines
        # carry the sha256 by default and the text only under the opt-in knob
        # (services.utils.utterance_log — the same switch as the inversion
        # telemetry). Before this they logged every message verbatim at INFO.
        from services.utils.utterance_log import log_full_utterance, utterance_fields

        if log_full_utterance():
            logger.info(f"PRE_CLASSIFIER DEBUG - Original: '{message}'")
            logger.info(f"PRE_CLASSIFIER DEBUG - Clean: '{clean_msg}'")
            logger.info(f"PRE_CLASSIFIER DEBUG - Clean for matching: '{clean_for_matching}'")
        else:
            logger.info("PRE_CLASSIFIER DEBUG - input", **utterance_fields(message))

        # Check for greetings
        greeting_match = PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.GREETING_PATTERNS
        )
        logger.info(f"PRE_CLASSIFIER DEBUG - Greeting match: {greeting_match}")
        # #1416: the canned pleasantry short-circuits may only claim messages
        # that are ONLY pleasantries. "Hi, … How do I address you?" used to
        # match \bhi\b here and swallow the question; with substantive residue
        # the message now falls through to full classification, where the floor
        # greets AND answers.
        pleasantry_only = PreClassifier._is_pleasantry_only(clean_for_matching)
        if greeting_match and pleasantry_only:
            # Find which pattern matched for debugging
            for pattern in PreClassifier.GREETING_PATTERNS:
                if re.search(pattern, clean_for_matching):
                    logger.info(f"PRE_CLASSIFIER DEBUG - Matched greeting pattern: '{pattern}'")
                    break
            return Intent(
                category=IntentCategory.CONVERSATION,
                action="greeting",
                confidence=1.0,
                context={"original_message": message},
            ), "GREETING_PATTERNS"
        if greeting_match and not pleasantry_only:
            logger.info(
                "PRE_CLASSIFIER DEBUG - Greeting with substantive residue; "
                "falling through to full classification (#1416)"
            )

        # Check for farewells (#1416: same pleasantry-only precondition)
        if pleasantry_only and PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.FAREWELL_PATTERNS
        ):
            return Intent(
                category=IntentCategory.CONVERSATION,
                action="farewell",
                confidence=1.0,
                context={"original_message": message},
            ), "FAREWELL_PATTERNS"

        # Check for thanks (#1416: same pleasantry-only precondition)
        if pleasantry_only and PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.THANKS_PATTERNS
        ):
            return Intent(
                category=IntentCategory.CONVERSATION,
                action="thanks",
                confidence=1.0,
                context={"original_message": message},
            ), "THANKS_PATTERNS"

        # Issue #488: Check DISCOVERY before IDENTITY
        # "What can you do?" should return dynamic capabilities, not static identity
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.DISCOVERY_PATTERNS):
            return Intent(
                category=IntentCategory.DISCOVERY,
                action="get_capabilities",
                confidence=1.0,
                context={"original_message": message},
            ), "DISCOVERY_PATTERNS"

        # Issue #1030 R4: Check PROVENANCE BEFORE TRUST
        # "Why did you mention/suggest/recommend X?" routes to ProvenanceHandler
        # which looks up turn_provenance sidecar. TRUST has overlapping
        # `\bwhy did you (do|just|go ahead)\b` so order matters here.
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.PROVENANCE_PATTERNS):
            return Intent(
                category=IntentCategory.PROVENANCE,
                action="explain_suggestion",
                confidence=1.0,
                context={"original_message": message},
            ), "PROVENANCE_PATTERNS"

        # Issue #673: Check TRUST before IDENTITY
        # "Why can't you...?" and "How well do you know me?" route to ExplanationHandler
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.TRUST_PATTERNS):
            return Intent(
                category=IntentCategory.TRUST,
                action="explain_trust",
                confidence=1.0,
                context={"original_message": message},
            ), "TRUST_PATTERNS"

        # Issue #1030 INSIGHT-PULL: Check pull-mode insight queries BEFORE MEMORY
        # so "what have you learned about my work style" wins over "what do you
        # remember about me" (semantic adjacency; different routing).
        # Routes to MEMORY/pull_insights — floor-routed but with InsightRepository
        # context enrichment per context_assembler.
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.INSIGHT_PULL_PATTERNS):
            return Intent(
                category=IntentCategory.MEMORY,
                action="pull_insights",
                confidence=1.0,
                context={"original_message": message},
            ), "INSIGHT_PULL_PATTERNS"

        # Issue #674: Check MEMORY before IDENTITY
        # "What do you remember about me?" routes to UserHistoryService
        # #1756: a destructive ask ("delete our conversation history") is not a
        # memory READ — decline so it reaches a surface that can gate it.
        if not PreClassifier._is_destructive_ask(
            clean_for_matching
        ) and PreClassifier._matches_patterns(clean_for_matching, PreClassifier.MEMORY_PATTERNS):
            return Intent(
                category=IntentCategory.MEMORY,
                action="get_memory",
                confidence=1.0,
                context={"original_message": message},
            ), "MEMORY_PATTERNS"

        # RECONNECT #1327 build #2: Check GET_DEFAULT_REPO before SET_DEFAULT_REPO
        # and DOCUMENT_QUERY. The read patterns ("what/which/show ... default repo")
        # are disjoint from the set patterns (set/change/update/make/use) by
        # construction, so ordering between the two is safe; GET first lets a read
        # phrasing win deterministically. Must precede DOCUMENT_QUERY because
        # "show my default repo" would otherwise match a document/show pattern.
        # Routes a per-user preference READ (no write, no owner/name token).
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.GET_DEFAULT_REPO_PATTERNS
        ):
            return Intent(
                category=IntentCategory.QUERY,
                action="get_default_repo",
                confidence=1.0,
                context={"original_message": message},
            ), "GET_DEFAULT_REPO_PATTERNS"

        # RECONNECT #1327: Check SET_DEFAULT_REPO before DOCUMENT_QUERY and
        # REPO_MANAGEMENT. It must precede DOCUMENT_QUERY because a phrasing like
        # "change my default repo to owner/name" otherwise matches the document
        # "change ... to" pattern. These set-default patterns are highly specific
        # (they require the literal "default repo[sitory]"), so they steal no
        # legitimate document or repo-management queries. Routes a per-user
        # preference write, distinct from linking a repo to a project (manage_repos).
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.SET_DEFAULT_REPO_PATTERNS
        ):
            return Intent(
                category=IntentCategory.QUERY,
                action="set_default_repo",
                confidence=1.0,
                context={"original_message": message},
            ), "SET_DEFAULT_REPO_PATTERNS"

        # #1256: stakeholder-update composition BEFORE document patterns —
        # "write an update FOR [person]" is outbound communication, not
        # document modification (see STAKEHOLDER_UPDATE_PATTERNS comment).
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.STAKEHOLDER_UPDATE_PATTERNS
        ):
            return Intent(
                category=IntentCategory.QUERY,
                action="write_stakeholder_update",
                confidence=1.0,
                context={"original_message": message},
            ), "STAKEHOLDER_UPDATE_PATTERNS"

        # Issue #522, #681: Check Document query patterns BEFORE PORTFOLIO
        # "update the project plan doc" must route to QUERY, not PORTFOLIO
        # Document patterns are more specific (require "doc/document" suffix)
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.DOCUMENT_QUERY_PATTERNS
        ):
            return Intent(
                category=IntentCategory.QUERY,
                action="update_document_query",
                confidence=1.0,
                context={"original_message": message},
            ), "DOCUMENT_QUERY_PATTERNS"

        # #1926 / Arch's 2026-10-04 re-point (§1): check REPO_UNLINK before
        # REPO_MANAGEMENT so unlink/remove-from/disconnect phrases claim
        # action:unlink_repo (which reaches the DESTRUCTIVE rail's #1190
        # confirm) rather than action:manage_repos (whose canonical handler
        # executes unconfirmed). Moved, not added — see REPO_UNLINK_PATTERNS.
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.REPO_UNLINK_PATTERNS):
            return Intent(
                category=IntentCategory.PORTFOLIO,
                action="unlink_repo",
                confidence=1.0,
                context={"original_message": message},
            ), "REPO_UNLINK_PATTERNS"

        # Issue #862: Check REPO_MANAGEMENT before PORTFOLIO (more specific)
        # "link owner/repo to project" routes to repo management handler
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.REPO_MANAGEMENT_PATTERNS
        ):
            return Intent(
                category=IntentCategory.PORTFOLIO,
                action="manage_repos",
                confidence=1.0,
                context={"original_message": message},
            ), "REPO_MANAGEMENT_PATTERNS"

        # Issue #675: Check PORTFOLIO for project management operations
        # "Archive/delete/restore project X" routes to PortfolioService
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.PORTFOLIO_PATTERNS):
            return Intent(
                category=IntentCategory.PORTFOLIO,
                action="manage_portfolio",
                confidence=1.0,
                context={"original_message": message},
            ), "PORTFOLIO_PATTERNS"

        # Issue #901: Check feature/integration info queries BEFORE identity
        # "Tell me more about the GitHub integration" → QUERY, not IDENTITY
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.FEATURE_INFO_PATTERNS):
            return Intent(
                category=IntentCategory.QUERY,
                action="get_feature_info",
                confidence=1.0,
                context={"original_message": message},
            ), "FEATURE_INFO_PATTERNS"

        # Check for identity queries - "Who are you?"
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.IDENTITY_PATTERNS):
            return Intent(
                category=IntentCategory.IDENTITY,
                action="get_identity",
                confidence=1.0,
                context={"original_message": message},
            ), "IDENTITY_PATTERNS"

        # Issue #521: Check CONTEXTUAL_QUERY before TEMPORAL to prevent pattern collision
        # "what changed since yesterday" would match r"\bwhat.*yesterday\b" in TEMPORAL
        # but should route to changes_query instead
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.CONTEXTUAL_QUERY_PATTERNS
        ):
            # Determine specific action based on which pattern matched
            if any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bwhat changed since\b",
                    r"\bwhat'?s changed since\b",
                    r"\bshow.*changes since\b",
                    r"\bshow me.*changed\b",
                    r"\bchanges since\b",
                    r"\bactivity since\b",
                    r"\bupdates since\b",
                ]
            ):
                action = "changes_query"
            else:
                action = "attention_query"

            return Intent(
                category=IntentCategory.QUERY,
                action=action,
                confidence=1.0,
                context={"original_message": message},
            ), "CONTEXTUAL_QUERY_PATTERNS"

        # Issue #523: Phase A Canonical Query patterns
        # Issue #589: Check Calendar queries BEFORE temporal to route to QUERY handler
        # Check Calendar queries (Queries #34, #35, #61)
        # #1756: "delete my meetings this week" / "clear my agenda" are calendar
        # WRITES; this lane answers with a listing. Decline and fall through.
        # #1595 Phase 3, third deletion (2026-10-01): CALENDAR_QUERY_PATTERNS is
        # now a tombstoned empty list (see its class-attribute comment above),
        # so `_matches_patterns` can never return True here and this whole
        # branch — INCLUDING the three inline meeting_time/recurring_meetings/
        # week_calendar sub-lists immediately below, which only ever ran to
        # disambiguate an ALREADY-CLAIMED calendar phrase — is now structurally
        # INERT dead code, kept intact (not deleted) per the deletion procedure.
        if not PreClassifier._is_destructive_ask(
            clean_for_matching
        ) and PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.CALENDAR_QUERY_PATTERNS
        ):
            # Determine specific action based on which pattern matched
            # Issue #589: Today's calendar patterns route to meeting_time
            if any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bwhat'?s on my calendar\b",
                    r"\bwhat is on my calendar\b",
                    r"\bmy calendar today\b",
                    r"\bcalendar today\b",
                    r"\bmeetings today\b",
                    r"\bdo i have any meetings\b",
                    r"\bdo i have meetings\b",
                    r"\bwhat meetings do i have\b",
                    r"\bwhat meetings\b",
                    r"\bmy schedule today\b",
                    r"\btoday'?s schedule\b",
                    r"\bschedule for today\b",
                    r"\bhow much time in meetings\b",
                    r"\bhow much time.*meetings\b",
                    r"\btime spent in meetings\b",
                    r"\bmeeting time\b",
                    # Issue #588: Tomorrow patterns route to meeting_time (single-day queries)
                    r"\bcalendar.*tomorrow\b",
                    r"\btomorrow'?s calendar\b",
                    r"\bmeetings.*tomorrow\b",
                    r"\bschedule.*tomorrow\b",
                    r"\btomorrow'?s schedule\b",
                    r"\bwhat'?s on my calendar.*tomorrow\b",
                    r"\bmy calendar tomorrow\b",
                    r"\bagenda.*today\b",
                    r"\bagenda.*tomorrow\b",
                    r"\bmy agenda\b",
                    r"\bon my agenda\b",
                ]
            ):
                action = "meeting_time"
            elif any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\breview.*recurring meetings\b",
                    r"\bshow.*recurring meetings\b",
                    r"\baudit.*standing meetings\b",
                    r"\brecurring meetings\b",
                ]
            ):
                action = "recurring_meetings"
            else:
                action = "week_calendar"

            return Intent(
                category=IntentCategory.QUERY,
                action=action,
                confidence=1.0,
                context={"original_message": message},
            ), "CALENDAR_QUERY_PATTERNS"

        # Issue #1068: Status-y milestone phrasing must route to STATUS
        # before reaching GITHUB_QUERY (which has broader milestone patterns
        # for list-style queries like "show milestones"). The phrasing here
        # distinguishes "What's the next milestone?" / "milestone status" /
        # "milestone progress" (STATUS — asking about state of the work) from
        # "next milestone" / "show milestones" alone (GITHUB_QUERY listing).
        if PreClassifier._matches_patterns(
            clean_for_matching,
            [
                r"\bwhat'?s the (?:next|upcoming) milestone\b",
                r"\bmilestone status\b",
                r"\bmilestone progress\b",
            ],
        ):
            return Intent(
                category=IntentCategory.STATUS,
                action="get_project_status",
                confidence=1.0,
                context={"original_message": message},
            ), "MILESTONE_STATUS_INLINE_PATTERNS"

        # Issue #1044: Local-git status queries must be checked BEFORE
        # GITHUB_QUERY_PATTERNS — "what branch are we on?" would otherwise
        # match `\bwhat branches?\b` (optional-s plural) in the GitHub
        # remote-branches handler.
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.LOCAL_GIT_STATUS_PATTERNS
        ):
            return Intent(
                category=IntentCategory.QUERY,
                action="local_git_status_query",
                confidence=1.0,
                context={"original_message": message},
            ), "LOCAL_GIT_STATUS_PATTERNS"

        # Check GitHub queries (Queries #41, #42, #45, #59, #60)
        # #1595 Phase 3 fifth deletion: GITHUB_QUERY_PATTERNS is `[]` since
        # 2026-10-02 (tombstoned) — this branch (and its action sub-cases,
        # and _github_read_claim_blocked) is dead code, kept only for the
        # ledger's reachability resolver.
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.GITHUB_QUERY_PATTERNS):
            # Determine specific action based on which pattern matched
            if any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bwhat did we ship\b",
                    r"\bwhat shipped\b",
                    r"\bshow.*what.*shipped\b",
                    r"\bwhat.*shipped.*week\b",
                ]
            ):
                action = "shipped_query"
            elif any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bshow.*stale prs\b",
                    r"\bstale pull requests\b",
                    r"\bold prs\b",
                    r"\bprs.*needing review\b",
                ]
            ):
                action = "stale_prs_query"
            elif any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bclose issue\s*#?\d+\b",
                    r"\bclose.*completed.*issue\b",
                    r"\bclose.*issue\b",
                    # Issue #902: Confirmation patterns ("yes, close #123")
                    r"\b(yes|confirm|sure),?\s*close\s*#?\d+\b",
                ]
            ):
                action = "close_issue_query"
            elif any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\breopen\s+issue\s*#?\d+\b",
                    r"\bre-open\s+issue\s*#?\d+\b",
                    r"\breopen\s+.*issue\b",
                    r"\bre-open\s+.*issue\b",
                    # Issue #902: Confirmation patterns ("yes, reopen #123")
                    r"\b(yes|confirm|sure),?\s*reopen\s*#?\d+\b",
                ]
            ):
                action = "reopen_issue_query"
            elif any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bcomment on issue\s*#?\d+\b",
                    r"\badd comment to issue\s*#?\d+\b",
                    r"\breply to issue\s*#?\d+\b",
                    r"\bcomment\s+on\s+#?\d+\b",
                ]
            ):
                action = "comment_issue_query"
            # Issue #845: Issue listing / count queries
            elif any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bhow many.*issues\b",
                    r"\bopen issues\b",
                    r"\bmy issues\b",
                    r"\blist.*issues\b",
                    r"\bshow.*issues\b",
                    r"\bissue count\b",
                    r"\bissues.*assigned\b",
                ]
            ):
                action = "list_issues_query"
            # Issue #851: PR listing queries
            elif any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bshow my prs\b",
                    r"\bshow my pull requests\b",
                    r"\bmy prs\b",
                    r"\bmy pull requests\b",
                    r"\blist.*prs\b",
                    r"\blist.*pull requests\b",
                    r"\bopen pull requests\b",
                    r"\bopen prs\b",
                    r"\bprs assigned to me\b",
                    r"\bpull requests assigned to me\b",
                ]
            ):
                action = "list_prs_query"
            else:
                # Review issue query - Query #60
                action = "review_issue_query"

            # #1794: a destructive ask never rides out on a READ claim — only
            # the gated rail actions (close/reopen) may carry that vocabulary.
            # Blocked = fall through to later surfaces and the LLM lane.
            if not PreClassifier._github_read_claim_blocked(clean_for_matching, action):
                return Intent(
                    category=IntentCategory.QUERY,
                    action=action,
                    confidence=1.0,
                    context={"original_message": message},
                ), "GITHUB_QUERY_PATTERNS"

        # Check Session-activity recall (#1394 / ADR-078 B4) — "what did we create
        # this session". Before Productivity; distinct from GITHUB's "what did we
        # ship" (a repo-wide live query) — this reads the session_activity ledger.
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.SESSION_ACTIVITY_QUERY_PATTERNS
        ):
            return Intent(
                category=IntentCategory.QUERY,
                action="session_activity_query",
                confidence=1.0,
                context={"original_message": message},
            ), "SESSION_ACTIVITY_QUERY_PATTERNS"

        # Check Productivity query (Query #51)
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.PRODUCTIVITY_QUERY_PATTERNS
        ):
            return Intent(
                category=IntentCategory.QUERY,
                action="productivity_query",
                confidence=1.0,
                context={"original_message": message},
            ), "PRODUCTIVITY_QUERY_PATTERNS"

        # #1521: Check reminder-QUERY before reminder-CREATION and far above
        # TEMPORAL. Read-before-write mirrors GET_DEFAULT_REPO vs
        # SET_DEFAULT_REPO: the two lanes are disjoint by construction (query
        # needs a read verb + plural "reminders"; creation needs "remind
        # me"/"set a reminder"), and _reminder_query_match's blockers keep any
        # residual write phrasing out of this lane. Claiming the shape HERE is
        # what prevents the LLM-classifier temporal misroute (#1521): the LLM
        # never sees the message.
        if PreClassifier._reminder_query_match(clean_for_matching):
            return Intent(
                category=IntentCategory.QUERY,
                action="list_reminders_query",
                confidence=1.0,
                context={"original_message": message},
            ), "REMINDER_QUERY_PATTERNS"

        # Issue #903: Check Reminder patterns (Query #32) before todo patterns
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.REMINDER_PATTERNS):
            return Intent(
                category=IntentCategory.EXECUTION,
                action="create_reminder",
                confidence=1.0,
                context={"original_message": message},
            ), "REMINDER_PATTERNS"

        # Issue #904: Check Todo completion patterns (Query #55) before list patterns
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.TODO_COMPLETE_PATTERNS
        ):
            return Intent(
                category=IntentCategory.EXECUTION,
                action="complete_todo",
                confidence=1.0,
                context={"original_message": message},
            ), "TODO_COMPLETE_PATTERNS"

        # Check Todo queries (Queries #56, #57)
        # #1881: a READ lane declines a write ask — "delete my todos" /
        # "restore my todos" fall through to the surfaces that can route them
        # (the LLM lane's delete_todo emission dispatches the #1190-gated
        # rail); never a listing dressed up as the write the user asked for.
        if PreClassifier._todo_query_match(clean_for_matching):
            # Determine specific action based on which pattern matched
            if any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bshow.*completed\s+todos\b",
                    r"\bshow\s+all\s+(?:my\s+)?todos\b",
                ]
            ):
                action = "list_completed_todos"
            elif any(
                re.search(pattern, clean_for_matching)
                for pattern in [
                    r"\bshow\s+(?:my\s+)?todos\b",
                    r"\blist\s+(?:my\s+)?todos\b",
                    r"\bwhat are my todos\b",
                    r"\bmy todos\b",
                ]
            ):
                action = "list_todos_query"
            else:
                action = "next_todo_query"

            return Intent(
                category=IntentCategory.QUERY,
                action=action,
                confidence=1.0,
                context={"original_message": message},
            ), "TODO_QUERY_PATTERNS"

        # Note: DOCUMENT_QUERY check moved earlier (before PORTFOLIO) per Issue #681

        # Issue #1117 INTENT-TEMPORAL-OVERGREEDY: completion-history queries
        # ("when did I complete X") must be checked BEFORE TEMPORAL so they route
        # to STATUS (floor-routed, honest history answer) rather than falling
        # through to the LLM classifier, which misroutes them to current-time.
        # STATUS is floor-routed (#925); the floor handles completion-history
        # honestly (the "Did I ever complete X" variant already reaches it).
        if PreClassifier._matches_patterns(
            clean_for_matching, PreClassifier.COMPLETION_HISTORY_PATTERNS
        ):
            return Intent(
                category=IntentCategory.STATUS,
                action="check_completion_status",
                confidence=1.0,
                context={"original_message": message},
            ), "COMPLETION_HISTORY_PATTERNS"

        # #1417: integration-connect routes deterministically to the guidance
        # lane (the capability exists — this makes it *reachable*). Checked with
        # explicit collision blockers even though the #862 repo lane already ran
        # above (belt + suspenders; both are unit-tested).
        # #1471: checked BEFORE TEMPORAL — connect/link/set-up verbs out-rank
        # the temporal calendar-noun patterns. "connect my calendar" is a setup
        # ask, not a schedule query; the temporal `\bmy calendar\b` pattern was
        # winning and answering with the current time. The blockers keep the
        # repo lane (#862) and calendar event-writes ("add a meeting to my
        # calendar") out of this lane.
        connect_match = PreClassifier._integration_connect_match(clean_for_matching)
        if connect_match:
            return Intent(
                category=IntentCategory.GUIDANCE,
                action="get_contextual_guidance",
                confidence=1.0,
                context={
                    "original_message": message,
                    "setup_target": connect_match.group("integration").strip(),
                },
            ), "INTEGRATION_CONNECT_PATTERNS"

        # #1756: "delete the meeting tomorrow" is not a current-time query.
        # #1595 Phase 3 fourth deletion (2026-10-01): TEMPORAL_PATTERNS is now
        # `[]` (tombstoned) — this branch is structurally unreachable
        # (`_matches_patterns` against an empty list is always False). Surface
        # 1 no longer produces a TEMPORAL claim; "what time is it" and its
        # conversational siblings now reach the TEMPORAL category only via
        # the LLM classifier (surface 2), which `_requires_canonical_handler`
        # (services/intent/intent_service.py) then splits by message content
        # exactly as before.
        if not PreClassifier._is_destructive_ask(
            clean_for_matching
        ) and PreClassifier._matches_patterns(clean_for_matching, PreClassifier.TEMPORAL_PATTERNS):
            return Intent(
                category=IntentCategory.TEMPORAL,
                action="get_current_time",
                confidence=1.0,
                context={"original_message": message},
            ), "TEMPORAL_PATTERNS"

        # Issue #487: Check GUIDANCE before STATUS to catch "help setup my projects"
        # before "my projects" triggers STATUS. More specific patterns should match first.
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.GUIDANCE_PATTERNS):
            return Intent(
                category=IntentCategory.GUIDANCE,
                action="get_contextual_guidance",
                confidence=1.0,
                context={"original_message": message},
            ), "GUIDANCE_PATTERNS"

        # Issue #901: Check ANALYSIS before STATUS to catch blocker/risk queries
        # "What's blocking the milestone?" should be ANALYSIS, not STATUS
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.ANALYSIS_PATTERNS):
            return Intent(
                category=IntentCategory.ANALYSIS,
                action="analyze_blockers",
                confidence=1.0,
                context={"original_message": message},
            ), "ANALYSIS_PATTERNS"

        # #1756: "get rid of my tasks" is not a status report.
        if not PreClassifier._is_destructive_ask(
            clean_for_matching
        ) and PreClassifier._matches_patterns(clean_for_matching, PreClassifier.STATUS_PATTERNS):
            return Intent(
                category=IntentCategory.STATUS,
                action="get_project_status",
                confidence=1.0,
                context={"original_message": message},
            ), "STATUS_PATTERNS"

        # #1595 Phase 3 sixth deletion: PRIORITY_PATTERNS is `[]` since
        # 2026-10-02 (tombstoned) — this branch is dead code, kept only for
        # the ledger's reachability resolver.
        if PreClassifier._matches_patterns(clean_for_matching, PreClassifier.PRIORITY_PATTERNS):
            return Intent(
                category=IntentCategory.PRIORITY,
                action="get_top_priority",
                confidence=1.0,
                context={"original_message": message},
            ), "PRIORITY_PATTERNS"

        return None, None

    @staticmethod
    def _first_pattern_match(message: str, patterns: list):
        """The FIRST pattern object in ``patterns`` that matches, as a Match.

        #1595 unit 4: the same single ``re.search`` pass ``_matches_patterns``
        always ran — the Match is simply not thrown away, so a caller that
        needs the claim's POSITION (``.span()``) gets it without a second pass
        and without a new pattern literal. The #1755 span-aware TEMPORAL skip
        already retains a span this way; this generalizes the idiom.
        """
        for pattern in patterns:
            match = re.search(pattern, message)
            if match:
                return match
        return None

    @staticmethod
    def _matches_patterns(message: str, patterns: list) -> bool:
        """Check if message matches any of the given patterns using regex"""
        return PreClassifier._first_pattern_match(message, patterns) is not None

    @staticmethod
    def _pattern_list_name(patterns: list) -> str:
        """Resolve a pattern-list OBJECT back to its class-attribute name.

        Identity comparison against the class dict — no parallel name table to
        drift (the whack-a-mole lesson: a hand-maintained mapping is a second
        copy of the precedence order). Used by the pre-claim shadow probe's
        multi-intent threading; ``UNNAMED_PATTERNS`` is the honest fallback
        for a list object that is not a class attribute (none exists today).
        """
        for attr, val in vars(PreClassifier).items():
            if attr.endswith("PATTERNS") and val is patterns:
                return attr
        return "UNNAMED_PATTERNS"

    @staticmethod
    def _reminder_query_match(clean_message: str) -> bool:
        """#1521: True iff the message is a reminder LIST/READ ask.

        Applies REMINDER_QUERY_BLOCKERS (creation + destructive verbs) before
        the query patterns. Shared by pre_classify() and
        detect_multiple_intents() so both entry surfaces resolve the shape with
        identical precedence — the same shared-helper shape as
        _integration_connect_match (#1471).
        """
        if PreClassifier._matches_patterns(clean_message, PreClassifier.REMINDER_QUERY_BLOCKERS):
            return False
        return PreClassifier._matches_patterns(clean_message, PreClassifier.REMINDER_QUERY_PATTERNS)

    # #1794: the GITHUB_QUERY claims that are LEGITIMATELY allowed to carry
    # destructive vocabulary — each is a registered DESTRUCTIVE rail key
    # (destructive_confirm._CLOSE_FAMILY), so the #1190 confirm gate sees it.
    # Everything else the lane claims is a READ, and a read must never claim a
    # destructive ask (the #1521/#1756 class: the user asks to delete their
    # issues and gets a listing of them).
    _GITHUB_GATED_RAIL_ACTIONS = frozenset({"close_issue_query", "reopen_issue_query"})

    @staticmethod
    def _github_read_claim_blocked(clean_message: str, action: str) -> bool:
        """#1794: True iff a GITHUB_QUERY claim must DECLINE because the turn is
        a destructive ask and the resolved action is a READ.

        Per-claim discrimination — the reason #1756 left this lane out of its
        blanket read-lane guard: a blanket block on GITHUB_QUERY_PATTERNS would
        regress ``close issue 42`` / ``reopen issue 42``, whose claims are
        themselves #1190-gated and therefore correct. Shared by pre_classify()
        and detect_multiple_intents() so both surfaces resolve the shape with
        identical precedence (the #1521/#1471/#1756 shared-helper discipline).
        A True never reroutes — the turn falls through to the LLM lane, whose
        destructive emissions dispatch the gated rail.
        """
        if action in PreClassifier._GITHUB_GATED_RAIL_ACTIONS:
            return False
        return PreClassifier._is_destructive_ask(clean_message)

    @staticmethod
    def _todo_query_match(clean_message: str) -> bool:
        """#1881: True iff the message is a todo LIST/READ ask.

        Declines destructive (#1756 idiom) and restorative write asks before
        the query patterns. Shared by pre_classify() and
        detect_multiple_intents() so both entry surfaces resolve the shape
        with identical precedence — the same shared-helper shape as
        _reminder_query_match (#1521). A decline is a fall-through, never a
        reroute: no claim is created here.
        """
        if PreClassifier._is_destructive_ask(clean_message):
            return False
        if PreClassifier._matches_patterns(clean_message, PreClassifier.RESTORATIVE_ASK_BLOCKERS):
            return False
        return PreClassifier._matches_patterns(clean_message, PreClassifier.TODO_QUERY_PATTERNS)

    @staticmethod
    def _is_destructive_ask(clean_message: str) -> bool:
        """#1756: True iff the turn is a destructive ASK, not a read.

        Applied as a decline-guard on the READ lanes (STATUS, TEMPORAL,
        MEMORY, CALENDAR_QUERY) at BOTH entry surfaces — pre_classify() and
        detect_multiple_intents() — so the two resolve the shape with
        identical precedence, the same shared-helper discipline as
        _reminder_query_match (#1521) and _integration_connect_match (#1471).

        A True here makes the read lane DECLINE; the turn falls through to
        later surfaces and ultimately the LLM lane, whose destructive
        emissions dispatch the rail that the #1190 confirm gate guards.
        Never a reroute — this helper creates no claim of its own.
        """
        return PreClassifier._matches_patterns(
            clean_message, PreClassifier.DESTRUCTIVE_ASK_BLOCKERS
        )

    @staticmethod
    def _integration_connect_match(clean_message: str):
        """#1417/#1471: the integration-connect regex match for the message,
        or None.

        Applies INTEGRATION_CONNECT_BLOCKERS (repo lane #862, calendar
        event-writes #1471) before the connect-verb x integration-noun
        patterns. Shared by pre_classify() and detect_multiple_intents() so
        both entry surfaces resolve the temporal-calendar collision with
        identical precedence (#1471) — the match carries the named
        ``integration`` group for setup_target.
        """
        if PreClassifier._matches_patterns(
            clean_message, PreClassifier.INTEGRATION_CONNECT_BLOCKERS
        ):
            return None
        for pattern in PreClassifier.INTEGRATION_CONNECT_PATTERNS:
            match = re.search(pattern, clean_message, re.IGNORECASE)
            if match:
                return match
        return None

    @staticmethod
    def _temporal_disjoint_from_connect(clean_message: str, connect_span: Tuple[int, int]) -> bool:
        """#1755: True iff `clean_message` has a TEMPORAL_PATTERNS match whose
        span is disjoint from (does not overlap, is not contained in)
        `connect_span` — the integration-connect match's span.

        Span-aware refinement of the #1471 TEMPORAL-skip in
        detect_multiple_intents(). The blanket group-level skip conflated two
        shapes: a temporal match on the SAME words as the connect ask ("my
        calendar" inside "connect my calendar" — a phantom, must stay
        suppressed) and a genuinely separate temporal ask elsewhere in the
        message ("what time is it? also connect my github" — a real second
        intent, must survive). This helper distinguishes them by position
        instead of dropping the whole group whenever any connect claim fires.

        Reuses TEMPORAL_PATTERNS as-is (no new regex literal — plumbing, not
        a new extraction pattern; TestExtractionPatternRatchet-clean). Checks
        EVERY match of EVERY pattern (`re.finditer`, not just the first hit
        per pattern) so a pattern that matches once inside the connect span
        and again outside it (e.g. "my calendar" appearing both inside
        "connect my calendar" and later in the same message) is not shadowed
        by its own first, overlapping occurrence.

        #1595 Phase 3 fourth deletion (2026-10-01): TEMPORAL_PATTERNS is now
        `[]` (tombstoned) — the loop below always runs zero iterations, so
        this helper always returns False (vacuously "no disjoint temporal
        match"). Still called (the call site's `patterns is
        PreClassifier.TEMPORAL_PATTERNS` identity check is unaffected by the
        list being empty), but harmlessly inert — the TEMPORAL group it
        guards can never produce a match to suppress or preserve either way.
        """
        c_start, c_end = connect_span
        for pattern in PreClassifier.TEMPORAL_PATTERNS:
            for m in re.finditer(pattern, clean_message):
                m_start, m_end = m.span()
                if m_end <= c_start or m_start >= c_end:
                    return True
        return False

    @staticmethod
    def detect_multiple_intents(message: str) -> MultiIntentResult:
        """
        Detect ALL intents present in a message (Issue #595).

        Unlike pre_classify() which returns the first match, this method
        finds all matching patterns to support multi-intent messages like
        "Hi Piper! What's on my agenda?"

        This detection logic is designed to be reusable for #427
        (Unified Conversation Model).

        Args:
            message: The user's message to analyze

        Returns:
            MultiIntentResult containing all detected intents
        """
        import structlog

        logger = structlog.get_logger()
        clean_msg = message.strip().lower()
        clean_for_matching = PreClassifier._clean_for_matching(message)

        intents: List[Intent] = []

        # Define pattern groups with their intent mapping
        # Each tuple: (patterns, category, action_resolver)
        # action_resolver is either a string or a callable that takes the message
        pattern_groups: List[Tuple[List[str], IntentCategory, str]] = [
            # Conversational patterns (lower priority)
            (PreClassifier.GREETING_PATTERNS, IntentCategory.CONVERSATION, "greeting"),
            (PreClassifier.FAREWELL_PATTERNS, IntentCategory.CONVERSATION, "farewell"),
            (PreClassifier.THANKS_PATTERNS, IntentCategory.CONVERSATION, "thanks"),
            # Identity patterns
            (PreClassifier.IDENTITY_PATTERNS, IntentCategory.IDENTITY, "get_identity"),
            # Calendar/agenda patterns (high priority for #595)
            (PreClassifier.CALENDAR_QUERY_PATTERNS, IntentCategory.QUERY, "meeting_time"),
            # Contextual patterns
            (PreClassifier.CONTEXTUAL_QUERY_PATTERNS, IntentCategory.QUERY, "contextual_query"),
            # Issue #1044: Local-git status patterns MUST come before github_query
            # to win specificity — "what branch are we on?" should NOT route to
            # the GitHub list_branches handler (which matches `\bwhat branches?\b`
            # with optional `s`).
            (
                PreClassifier.LOCAL_GIT_STATUS_PATTERNS,
                IntentCategory.QUERY,
                "local_git_status_query",
            ),
            # GitHub patterns
            (PreClassifier.GITHUB_QUERY_PATTERNS, IntentCategory.QUERY, "github_query"),
            # Productivity patterns
            (PreClassifier.PRODUCTIVITY_QUERY_PATTERNS, IntentCategory.QUERY, "productivity_query"),
            # Session-activity recall (#1394 / ADR-078 B4)
            (
                PreClassifier.SESSION_ACTIVITY_QUERY_PATTERNS,
                IntentCategory.QUERY,
                "session_activity_query",
            ),
            # #1521: reminder LIST query — before the todo group (adjacent
            # noun space) and before TEMPORAL (the live misroute lane). The
            # loop body guards this group with _reminder_query_match, so the
            # creation/destructive blockers apply on this path too.
            (
                PreClassifier.REMINDER_QUERY_PATTERNS,
                IntentCategory.QUERY,
                "list_reminders_query",
            ),
            # Todo patterns
            (PreClassifier.TODO_QUERY_PATTERNS, IntentCategory.QUERY, "list_todos_query"),
            # #1256: stakeholder-update BEFORE document (same precedence as the
            # single-intent path — "update for [person]" is not a doc edit)
            (
                PreClassifier.STAKEHOLDER_UPDATE_PATTERNS,
                IntentCategory.QUERY,
                "write_stakeholder_update",
            ),
            # Document patterns
            (PreClassifier.DOCUMENT_QUERY_PATTERNS, IntentCategory.QUERY, "update_document_query"),
            # Issue #1117: completion-history MUST come before TEMPORAL so
            # "when did I complete X" routes to STATUS (floor, honest history
            # answer) not TEMPORAL (current-time).
            (
                PreClassifier.COMPLETION_HISTORY_PATTERNS,
                IntentCategory.STATUS,
                "check_completion_status",
            ),
            # #1505: integration-connect — the single path's #1417/#1471 claim
            # made reachable on the multi path. Before this group existed, a
            # connect ask riding with any other matched group was silently
            # dropped ("hi piper, connect my github" -> greeting only), and
            # because classify_multiple returns any non-empty detection, the
            # LLM never saw it either. Checked BEFORE TEMPORAL (same
            # precedence as pre_classify, #1471) and guarded in the loop body
            # by _integration_connect_match so the #862 repo-lane and #1471
            # event-write blockers hold here too.
            (
                PreClassifier.INTEGRATION_CONNECT_PATTERNS,
                IntentCategory.GUIDANCE,
                "get_contextual_guidance",
            ),
            # Temporal patterns
            # #1595 Phase 3 fourth deletion: TEMPORAL_PATTERNS is now `[]`
            # (tombstoned) — this group can never produce a claim
            # (`_first_pattern_match` against an empty list always returns
            # None). Kept in the table for positional/precedence symmetry
            # with its neighbors; structurally inert.
            (PreClassifier.TEMPORAL_PATTERNS, IntentCategory.TEMPORAL, "get_current_time"),
            # Issue #671-#675: MUX-WIRE patterns must come BEFORE STATUS to match first
            # Discovery patterns (Issue #671)
            (PreClassifier.DISCOVERY_PATTERNS, IntentCategory.DISCOVERY, "get_capabilities"),
            # Trust patterns (Issue #673)
            # Issue #1030 R4: PROVENANCE must precede TRUST in multi-intent
            # pattern groups too — same precedence reasoning as the explicit
            # check above.
            (PreClassifier.PROVENANCE_PATTERNS, IntentCategory.PROVENANCE, "explain_suggestion"),
            (PreClassifier.TRUST_PATTERNS, IntentCategory.TRUST, "explain_trust"),
            # Issue #1030 INSIGHT-PULL: insight pull MUST come before MEMORY so
            # "what have you learned about X" routes to MEMORY/pull_insights
            # (floor + InsightRepository enrichment) rather than MEMORY/get_memory
            # (floor + conversation history only).
            (PreClassifier.INSIGHT_PULL_PATTERNS, IntentCategory.MEMORY, "pull_insights"),
            # Memory patterns (Issue #674)
            (PreClassifier.MEMORY_PATTERNS, IntentCategory.MEMORY, "get_memory"),
            # Portfolio patterns (Issue #675)
            (PreClassifier.PORTFOLIO_PATTERNS, IntentCategory.PORTFOLIO, "manage_portfolio"),
            # Repo-unlink patterns (#1926 / Arch's 2026-10-04 re-point, §1) —
            # ordered BEFORE REPO_MANAGEMENT_PATTERNS, mirroring the
            # single-intent if-chain's precedence above.
            (PreClassifier.REPO_UNLINK_PATTERNS, IntentCategory.PORTFOLIO, "unlink_repo"),
            # Repo management patterns (Issue #862)
            (PreClassifier.REPO_MANAGEMENT_PATTERNS, IntentCategory.PORTFOLIO, "manage_repos"),
            # Issue #901: Feature info patterns
            (PreClassifier.FEATURE_INFO_PATTERNS, IntentCategory.QUERY, "get_feature_info"),
            # Issue #901: Analysis patterns
            (PreClassifier.ANALYSIS_PATTERNS, IntentCategory.ANALYSIS, "analyze_blockers"),
            # Status patterns
            (PreClassifier.STATUS_PATTERNS, IntentCategory.STATUS, "get_project_status"),
            # Priority patterns
            (PreClassifier.PRIORITY_PATTERNS, IntentCategory.PRIORITY, "get_top_priority"),
            # Guidance patterns
            (PreClassifier.GUIDANCE_PATTERNS, IntentCategory.GUIDANCE, "get_contextual_guidance"),
        ]

        # #1756: the read lanes that must DECLINE a destructive ask on this
        # path too. Membership is tested by IDENTITY below (never `in`, which
        # would compare list CONTENTS — the same reason _pattern_list_name
        # resolves by identity rather than a parallel name table).
        _READ_LANE_GROUPS = (
            PreClassifier.STATUS_PATTERNS,
            # #1595 Phase 3 fourth deletion: TEMPORAL_PATTERNS is now `[]`
            # (tombstoned) — its membership here is harmless and kept for
            # identity-comparison symmetry, but the destructive-ask guard it
            # once gated can never fire for this (empty) group.
            PreClassifier.TEMPORAL_PATTERNS,
            PreClassifier.MEMORY_PATTERNS,
            # #1595 Phase 3 third deletion: CALENDAR_QUERY_PATTERNS is now `[]`
            # (tombstoned) — its membership here is harmless and kept for
            # identity-comparison symmetry, but the destructive-ask guard it
            # once gated can never fire for this (empty) group.
            PreClassifier.CALENDAR_QUERY_PATTERNS,
        )

        # Check each pattern group
        connect_claimed = False
        # #1755: the connect match's span, retained so the TEMPORAL skip
        # below can compare positions instead of suppressing the whole
        # group. None until (unless) the INTEGRATION_CONNECT_PATTERNS group
        # below claims.
        connect_span: Optional[Tuple[int, int]] = None
        # Pre-claim shadow probe: which *PATTERNS list produced each intent,
        # keyed by object identity so the post-loop subsumption filter (which
        # preserves the surviving Intent OBJECTS) realigns for free.
        claimed_list_by_id: dict = {}
        # #1595 unit 4: the claiming match's span, keyed the SAME way (object
        # identity), so the post-loop subsumption filter realigns it for free.
        claimed_span_by_id: dict = {}
        for patterns, category, action in pattern_groups:
            # #1505: the integration-connect group is blocker-guarded — the
            # shared _integration_connect_match (not the raw pattern match)
            # decides, so the #862 repo-lane and #1471 event-write blockers
            # apply on the multi-intent path too. This general group replaces
            # the #1471 TEMPORAL-collision substitution special-case, which
            # only covered integrations whose nouns happened to collide with
            # TEMPORAL_PATTERNS (calendar) — github/slack/notion asks were
            # dropped whenever any other group matched.
            if patterns is PreClassifier.INTEGRATION_CONNECT_PATTERNS:
                connect_match = PreClassifier._integration_connect_match(clean_for_matching)
                if connect_match:
                    connect_intent = Intent(
                        category=IntentCategory.GUIDANCE,
                        action="get_contextual_guidance",
                        confidence=1.0,
                        original_message=message,
                        context={
                            "original_message": message,
                            "multi_intent_detection": True,
                            "setup_target": connect_match.group("integration").strip(),
                        },
                    )
                    intents.append(connect_intent)
                    claimed_list_by_id[id(connect_intent)] = "INTEGRATION_CONNECT_PATTERNS"
                    claimed_span_by_id[id(connect_intent)] = connect_match.span()
                    connect_claimed = True
                    connect_span = connect_match.span()
                    logger.debug(
                        "multi_intent_connect_detected",
                        category="guidance",
                        action="get_contextual_guidance",
                    )
                continue
            # #1471/#1755: a connect claim suppresses a TEMPORAL match that
            # OVERLAPS it — "connect my calendar" also matches the temporal
            # `\bmy calendar\b` pattern on the SAME words as the connect ask;
            # without this skip the user gets a current-time phantom beside
            # the setup guidance. Originally (#1471) this was a BLANKET skip
            # of the whole TEMPORAL group on any connect claim, which also
            # silently dropped a genuinely disjoint temporal ask riding in
            # the same message ("what time is it? also connect my github" ->
            # connect-only, #1755). It is now span-aware: only a temporal
            # match whose span overlaps (or is contained in) connect_span is
            # suppressed; a temporal match elsewhere in the message survives
            # and falls through to the normal match-and-append logic below.
            if (
                patterns is PreClassifier.TEMPORAL_PATTERNS
                and connect_claimed
                and connect_span is not None
                and not PreClassifier._temporal_disjoint_from_connect(
                    clean_for_matching, connect_span
                )
            ):
                continue
            # #1471: if the connect group already emitted the guidance-lane
            # intent, don't let GUIDANCE_PATTERNS add a duplicate of the same
            # (category, action) ("help me set up my calendar" matches both).
            if patterns is PreClassifier.GUIDANCE_PATTERNS and connect_claimed:
                continue
            # #1521: the reminder-query group is blocker-guarded — the shared
            # helper (not the raw pattern match) decides, so creation
            # phrasings ("remind me to X") never emit the listing intent on
            # the multi-intent path either.
            if patterns is PreClassifier.REMINDER_QUERY_PATTERNS and not (
                PreClassifier._reminder_query_match(clean_for_matching)
            ):
                continue
            # #1756: the READ lanes decline destructive asks here too — the
            # multi path is a live claim surface (classify_multiple returns on
            # any non-empty detection, so a claim here also short-circuits the
            # LLM lane and with it the #1190 gate). Same shared helper, same
            # precedence as pre_classify; a skip is a fall-through, never a
            # reroute.
            if any(patterns is group for group in _READ_LANE_GROUPS) and (
                PreClassifier._is_destructive_ask(clean_for_matching)
            ):
                continue
            # #1881: the TODO listing lane declines write asks via the same
            # shared helper the single surface uses (destructive + restorative).
            if patterns is PreClassifier.TODO_QUERY_PATTERNS and not (
                PreClassifier._todo_query_match(clean_for_matching)
            ):
                continue
            claiming_match = PreClassifier._first_pattern_match(clean_for_matching, patterns)
            if claiming_match is not None:
                # Refine action for specific pattern groups that need it
                final_action = action

                # Special handling for calendar queries to get specific action
                if category == IntentCategory.QUERY and action == "meeting_time":
                    final_action = PreClassifier._get_calendar_action(clean_for_matching)

                # Special handling for contextual queries
                elif category == IntentCategory.QUERY and action == "contextual_query":
                    final_action = PreClassifier._get_contextual_action(clean_for_matching)

                # Special handling for GitHub queries
                elif category == IntentCategory.QUERY and action == "github_query":
                    final_action = PreClassifier._get_github_action(clean_for_matching)
                    # #1794: same per-claim guard as the single-intent surface —
                    # a destructive ask never rides out on a READ claim; the
                    # gated close/reopen rail claims pass through unchanged.
                    if PreClassifier._github_read_claim_blocked(clean_for_matching, final_action):
                        continue

                # Special handling for todo queries
                elif category == IntentCategory.QUERY and action == "list_todos_query":
                    final_action = PreClassifier._get_todo_action(clean_for_matching)

                intent = Intent(
                    category=category,
                    action=final_action,
                    confidence=1.0,
                    # #1460: populate BOTH surfaces at construction. This path
                    # returns before the classify()-entry backfill
                    # (classifier.py), so attribute-only readers (e.g. the
                    # temporal detectors, _detect_setup_request) saw "" and
                    # their gates could never fire — the #1417 mis-route
                    # resurfaced on the dominant chat path.
                    original_message=message,
                    context={"original_message": message, "multi_intent_detection": True},
                )
                intents.append(intent)
                claimed_list_by_id[id(intent)] = PreClassifier._pattern_list_name(patterns)
                claimed_span_by_id[id(intent)] = claiming_match.span()

                logger.debug(
                    "multi_intent_detected",
                    category=category.value,
                    action=final_action,
                )

        # Issue #919: Subsumption filter — remove phantom intents caused
        # by pattern overlap between groups. When a more specific category
        # matches, drop the less specific one it subsumes.
        #
        # This mirrors the priority ordering in pre_classify() (which checks
        # CALENDAR_QUERY before TEMPORAL, etc.) but applies it to multi-intent
        # detection where ALL groups are checked.
        intents = PreClassifier._apply_subsumption_filter(intents, logger)

        # #1924 (the #1416 rule, on the multi path): a detection that is ONLY
        # pleasantries may claim the turn only when the message is ONLY a
        # pleasantry. As the #1595 Phase 3 deletions emptied the lists that
        # used to co-claim the substance ("Hi Piper! What's on my agenda?"
        # lost CALENDAR_QUERY's claim), the greeting was left as the sole
        # detection — and classify_multiple returns any non-empty detection,
        # so the turn was answered as a greeting and the question swallowed.
        # Return no intents instead: the caller falls through to full
        # classification of the whole message (where the floor greets AND
        # answers), exactly as pre_classify does for the same message.
        if (
            intents
            and all(i.category == IntentCategory.CONVERSATION for i in intents)
            and not PreClassifier._is_pleasantry_only(clean_for_matching)
        ):
            logger.info(
                "multi_intent_pleasantry_with_residue_declined",
                message_preview=utterance_preview(message),
                dropped=[i.action for i in intents],
            )
            intents = []
            claimed_list_by_id.clear()
            claimed_span_by_id.clear()

        # #1977: the #1416/#1924 rule generalized to EVERY claim set. If the
        # claimed spans leave a substantive second clause (coordination marker
        # + >= 2 content words) nothing deterministic may take the turn: a
        # declined set falls through to the router / LLM classifier, which
        # reads the WHOLE message. Surface 1 only declines more (ADR-080 D6).
        if intents:
            _residue_detail = PreClassifier._substantive_residue_detail(
                clean_for_matching, [claimed_span_by_id.get(id(i)) for i in intents]
            )
            if _residue_detail:
                residue_clause, _claim_clause_texts = _residue_detail
                logger.info(
                    "multi_intent_residue_declined",
                    message_preview=utterance_preview(message),
                    dropped=[i.action for i in intents],
                    residue=residue_clause,
                )
                return MultiIntentResult(
                    intents=[],
                    original_message=message,
                    is_multi_intent=False,
                    unclaimed_residue=residue_clause,
                    declined_claims=[
                        (i.category.value, i.action, _claim_clause_texts[idx])
                        for idx, i in enumerate(intents)
                    ],
                )

        result = MultiIntentResult(
            intents=intents,
            original_message=message,
            is_multi_intent=len(intents) > 1,
            # Pre-claim shadow probe: identity realigns post-filter for free —
            # the subsumption filter keeps the surviving Intent OBJECTS.
            pattern_lists=[claimed_list_by_id.get(id(i), "UNNAMED_PATTERNS") for i in intents],
            # #1595 unit 4: same identity realignment, same post-filter list.
            spans=[claimed_span_by_id.get(id(i)) for i in intents],
        )

        logger.info(
            "multi_intent_detection_complete",
            message_preview=utterance_preview(message),
            intent_count=len(intents),
            is_multi_intent=result.is_multi_intent,
            has_greeting=result.has_greeting,
            has_substantive=result.has_substantive_intent,
        )

        return result

    @staticmethod
    def _apply_subsumption_filter(intents: List[Intent], logger) -> List[Intent]:
        """
        Issue #919: Remove phantom intents from pattern overlap.

        When a message matches both a specific and a general pattern group
        (e.g., CALENDAR_QUERY and TEMPORAL), keep only the more specific one.
        This prevents the orchestrator from trying to handle categories it
        doesn't support (QUERY through canonical handlers).

        Subsumption rules (specific → general):
          QUERY (calendar) subsumes TEMPORAL
          QUERY (contextual) subsumes TEMPORAL
          PRIORITY subsumes GUIDANCE (focus/next queries)
          STATUS subsumes TEMPORAL (work-on-today queries)
          DISCOVERY subsumes GUIDANCE (help queries)
        """
        if len(intents) <= 1:
            return intents

        categories = {i.category.value.upper() for i in intents}

        # Build a set of categories to drop
        drop_categories = set()

        # Calendar queries subsume temporal
        if "QUERY" in categories and "TEMPORAL" in categories:
            # Check if any QUERY intent is calendar-related
            query_actions = {i.action for i in intents if i.category.value.upper() == "QUERY"}
            calendar_actions = {
                "meeting_time",
                "recurring_meetings",
                "week_calendar",
                "changes_query",
                "attention_query",
            }
            if query_actions & calendar_actions:
                drop_categories.add("TEMPORAL")
                logger.debug(
                    "subsumption_filter_applied",
                    kept="QUERY",
                    dropped="TEMPORAL",
                    reason="calendar_query_subsumes_temporal",
                )

        # Priority subsumes guidance
        if "PRIORITY" in categories and "GUIDANCE" in categories:
            drop_categories.add("GUIDANCE")
            logger.debug(
                "subsumption_filter_applied",
                kept="PRIORITY",
                dropped="GUIDANCE",
                reason="priority_subsumes_guidance",
            )

        # Discovery subsumes guidance (help queries)
        if "DISCOVERY" in categories and "GUIDANCE" in categories:
            drop_categories.add("GUIDANCE")
            logger.debug(
                "subsumption_filter_applied",
                kept="DISCOVERY",
                dropped="GUIDANCE",
                reason="discovery_subsumes_guidance",
            )

        # Issue #1067: Document-update queries subsume portfolio (project) intents.
        # "Update the project roadmap document" matches both DOCUMENT_QUERY_PATTERNS
        # (specific) and PORTFOLIO_PATTERNS (general — triggered by "project").
        # The document scope is the user's actual ask; portfolio is a false-positive
        # from the word "project". Without this rule, the orchestrator dispatches
        # both, the doc handler fails (no Notion config), and the portfolio fallback
        # response is what the user sees — completely wrong category.
        if "QUERY" in categories and "PORTFOLIO" in categories:
            query_actions = {i.action for i in intents if i.category.value.upper() == "QUERY"}
            document_actions = {
                "update_document_query",
                "edit_document_query",
                "modify_document_query",
            }
            if query_actions & document_actions:
                drop_categories.add("PORTFOLIO")
                logger.debug(
                    "subsumption_filter_applied",
                    kept="QUERY",
                    dropped="PORTFOLIO",
                    reason="document_query_subsumes_portfolio",
                )

        # Issue #1084: GitHub-specific QUERY actions subsume STATUS.
        # "What's the next milestone?" matches both the milestone-specific
        # GITHUB_QUERY_PATTERNS (→ QUERY/list_milestones_query) AND
        # STATUS_PATTERNS (the milestone-phrasings landed there too, likely
        # via #1068 pre-classifier tuning). The multi-intent orchestrator
        # routes through CanonicalHandlers.handle() which only covers
        # TEMPORAL/GUIDANCE/PORTFOLIO/CONVERSATION — both intents fail with
        # "No handler for category" and the user gets the
        # _aggregate_messages fallback ("I'm having trouble processing...").
        # Single-intent QUERY/list_milestones_query goes through
        # intent_service._handle_query_intent which has the working
        # _handle_list_milestones_query path; STATUS goes to the floor LLM.
        # The specific QUERY action is the user's actual ask; STATUS is the
        # false-positive overlap. Collapsing to single-intent QUERY routes
        # via the working path.
        if "QUERY" in categories and "STATUS" in categories:
            query_actions = {i.action for i in intents if i.category.value.upper() == "QUERY"}
            github_specific_query_actions = {
                "list_milestones_query",
                "list_releases_query",
                "list_labels_query",
                "list_branches_query",
                "list_prs_query",
                "list_issues_query",
            }
            if query_actions & github_specific_query_actions:
                drop_categories.add("STATUS")
                logger.debug(
                    "subsumption_filter_applied",
                    kept="QUERY",
                    dropped="STATUS",
                    reason="github_specific_query_subsumes_status",
                )

        # Issue #1738 (defect 2) / #1884: a PORTFOLIO claim subsumes a
        # phantom STATUS/get_project_status sibling caused by pattern
        # overlap on project/portfolio vocabulary.
        #
        # #1738 covered only the LIST claim: "list my archived projects"
        # matches BOTH PORTFOLIO_LIST_PATTERN (the ask: a portfolio
        # listing) AND STATUS_PATTERNS' broad r"\blist.*projects\b" /
        # r"\bshow.*projects\b". The phantom STATUS/get_project_status
        # sibling made every list-projects turn multi-intent; whenever
        # that sibling failed, _aggregate_messages stapled "I wasn't able
        # to check on project status right now…" onto a SUCCESSFUL
        # listing (PM live 2026-09-09 v70 — the §2 reportability defect in
        # the GatherOutcome contract; same rider as the #1431 screenshots).
        #
        # #1884 found the identical phantom on every OTHER PORTFOLIO write
        # verb — archive, add, restore, link — whenever the write's own
        # object phrase names "my portfolio"/"my projects" the same way
        # ("archive project X IN MY PORTFOLIO" matches STATUS's
        # r"\bmy portfolio\b" on exactly the words the PORTFOLIO write
        # already claimed; probed against the live pre-classifier, #1884
        # report). Being keyed on the LIST-only literal meant every other
        # verb still emitted the sibling and logged a skipped
        # orchestration even though #1763's write-wins gate now contains
        # the user-facing damage. "delete"-headed writes never reach this
        # filter at all — the separate #1756 DESTRUCTIVE_ASK_BLOCKERS
        # decline on the STATUS read-lane already drops the sibling before
        # detect_multiple_intents finishes its pass (verified, not
        # assumed: probed empty phantom for "delete project X from my
        # portfolio" at HEAD) — so this rule is a no-op safety net for
        # that verb, not its fix.
        #
        # The new condition: drop the get_project_status sibling when (a)
        # a PORTFOLIO intent survived this turn — ANY verb, not just LIST
        # (manage_portfolio via PORTFOLIO_PATTERNS, or manage_repos via
        # REPO_MANAGEMENT_PATTERNS, e.g. "link owner/repo to project X"),
        # AND (b) every STATUS_PATTERNS entry that actually matched the
        # raw message is one of the project/portfolio-NOUN-only entries
        # below. Those entries are copied BY VALUE from STATUS_PATTERNS
        # above — not a new pattern (#1559 moratorium / extraction-pattern
        # ratchet unaffected: this classifies vocabulary STATUS_PATTERNS
        # already matches, the same "partition already-claimed vocabulary
        # for precedence" idiom as this function's `calendar_actions` /
        # `github_specific_query_actions` sets above).
        #
        # What this deliberately does NOT subsume: a turn whose STATUS
        # match ALSO hits a genuine status-asking pattern (status
        # update/report, project status, my status, standup*, progress*,
        # "what am I working on", ...) keeps BOTH intents — a real
        # two-topic turn like "archive project Klatch and give me a
        # status update" matches ONLY r"\bstatus update\b" (not in the
        # overlap set below), so it is untouched (probed, #1884 report;
        # pinned unchanged by
        # test_portfolio_write_beside_status_ask_keeps_both). Drops only
        # the get_project_status action so STATUS/check_completion_status
        # (COMPLETION_HISTORY group) is never collateral.
        #
        # #1595 Phase 3, seventh deletion (2026-10-02, PARTIAL): 7 of the
        # original 9 overlap literals (`\bmy portfolio\b`, `\bmy
        # projects\b`, `\bcurrent projects\b`, `\bactive projects\b`,
        # `\bshow.*projects\b`, `\blist.*projects\b`, `\bprojects.*working
        # on\b`) were deleted from STATUS_PATTERNS itself — this set is a
        # VALUE COPY, so it is pruned to match, keeping only the 2 entries
        # that survive (`\bproject overview\b`, `\bproject landscape\b`).
        # Pruning here is not a new deletion decision — `matched_status_
        # patterns` below is built by filtering STATUS_PATTERNS, so an
        # entry no longer present there could never match anyway; this
        # keeps the set an honest subset rather than carrying inert dead
        # entries (pinned: TestOverlapSetIsValueCopyNotNewVocabulary).
        # 2026-10-11 (#1595): `\\bproject landscape\\b` was tombstoned in
        # STATUS_PATTERNS, so it is pruned here too (value copy).
        status_project_noun_overlap = {
            r"\bproject overview\b",
        }
        drop_intent_ids: set = set()
        if "PORTFOLIO" in categories and "STATUS" in categories:
            raw_message = next((i.original_message for i in intents if i.original_message), "")
            clean_raw = raw_message.strip().lower()
            matched_status_patterns = [
                p for p in PreClassifier.STATUS_PATTERNS if re.search(p, clean_raw)
            ]
            if matched_status_patterns and all(
                p in status_project_noun_overlap for p in matched_status_patterns
            ):
                phantom_status = [
                    i
                    for i in intents
                    if i.category.value.upper() == "STATUS" and i.action == "get_project_status"
                ]
                if phantom_status:
                    drop_intent_ids.update(id(i) for i in phantom_status)
                    logger.debug(
                        "subsumption_filter_applied",
                        kept="PORTFOLIO",
                        dropped="STATUS",
                        reason="portfolio_subsumes_status",
                    )

        if not drop_categories and not drop_intent_ids:
            return intents

        filtered = [
            i
            for i in intents
            if i.category.value.upper() not in drop_categories and id(i) not in drop_intent_ids
        ]
        logger.info(
            "subsumption_filter_result",
            original_count=len(intents),
            filtered_count=len(filtered),
            dropped=list(drop_categories),
        )
        return filtered

    @staticmethod
    def _get_calendar_action(message: str) -> str:
        """Determine specific calendar action based on pattern match.

        #1595 Phase 3 third deletion (2026-10-01): CALENDAR_QUERY_PATTERNS is
        now `[]`, so `detect_multiple_intents`'s calendar pattern group (line
        ~2141 of this module) can never claim a message and this helper's
        only call site is unreachable — structurally INERT, kept intact per
        the deletion procedure rather than deleted.
        """
        # Check for recurring meetings
        recurring_patterns = [
            r"\breview.*recurring meetings\b",
            r"\bshow.*recurring meetings\b",
            r"\baudit.*standing meetings\b",
            r"\brecurring meetings\b",
        ]
        if PreClassifier._matches_patterns(message, recurring_patterns):
            return "recurring_meetings"

        # Check for week calendar
        week_patterns = [
            r"\bwhat'?s my week look like\b",
            r"\bshow.*my week\b",
            r"\bweek ahead\b",
            r"\bweek calendar\b",
            r"\bcalendar.*this week\b",
            r"\bcalendar.*next week\b",
            r"\bschedule.*this week\b",
            r"\bschedule.*next week\b",
            r"\bmeetings.*this week\b",
            r"\bmeetings.*next week\b",
            r"\bagenda.*this week\b",
            r"\bagenda.*next week\b",
        ]
        if PreClassifier._matches_patterns(message, week_patterns):
            return "week_calendar"

        # Default: meeting_time (single day queries)
        return "meeting_time"

    @staticmethod
    def _get_contextual_action(message: str) -> str:
        """Determine specific contextual action based on pattern match."""
        changes_patterns = [
            r"\bwhat changed since\b",
            r"\bwhat'?s changed since\b",
            r"\bshow.*changes since\b",
            r"\bshow me.*changed\b",
            r"\bchanges since\b",
            r"\bactivity since\b",
            r"\bupdates since\b",
        ]
        if PreClassifier._matches_patterns(message, changes_patterns):
            return "changes_query"
        return "attention_query"

    @staticmethod
    def _get_github_action(message: str) -> str:
        """Determine specific GitHub action based on pattern match."""
        shipped_patterns = [
            r"\bwhat did we ship\b",
            r"\bwhat shipped\b",
            r"\bshow.*what.*shipped\b",
            r"\bwhat.*shipped.*week\b",
        ]
        if PreClassifier._matches_patterns(message, shipped_patterns):
            return "shipped_query"

        stale_patterns = [
            r"\bshow.*stale prs\b",
            r"\bstale pull requests\b",
            r"\bold prs\b",
            r"\bprs.*needing review\b",
        ]
        if PreClassifier._matches_patterns(message, stale_patterns):
            return "stale_prs_query"

        close_patterns = [
            r"\bclose issue\s*#?\d+\b",
            r"\bclose.*completed.*issue\b",
            r"\bclose.*issue\b",
        ]
        if PreClassifier._matches_patterns(message, close_patterns):
            return "close_issue_query"

        reopen_patterns = [
            r"\breopen\s+issue\s*#?\d+\b",
            r"\bre-open\s+issue\s*#?\d+\b",
            r"\breopen\s+.*issue\b",
            r"\bre-open\s+.*issue\b",
        ]
        if PreClassifier._matches_patterns(message, reopen_patterns):
            return "reopen_issue_query"

        comment_patterns = [
            r"\bcomment on issue\s*#?\d+\b",
            r"\badd comment to issue\s*#?\d+\b",
            r"\breply to issue\s*#?\d+\b",
            r"\bcomment\s+on\s+#?\d+\b",
        ]
        if PreClassifier._matches_patterns(message, comment_patterns):
            return "comment_issue_query"

        # Issue #845: Issue listing / count queries
        list_issues_patterns = [
            r"\bhow many.*issues\b",
            r"\bopen issues\b",
            r"\bmy issues\b",
            r"\blist.*issues\b",
            r"\bshow.*issues\b",
            r"\bissue count\b",
            r"\bissues.*assigned\b",
        ]
        if PreClassifier._matches_patterns(message, list_issues_patterns):
            return "list_issues_query"

        # Issue #851: PR listing queries
        list_prs_patterns = [
            r"\bshow my prs\b",
            r"\bshow my pull requests\b",
            r"\bmy prs\b",
            r"\bmy pull requests\b",
            r"\blist.*prs\b",
            r"\blist.*pull requests\b",
            r"\bopen pull requests\b",
            r"\bopen prs\b",
            r"\bprs assigned to me\b",
            r"\bpull requests assigned to me\b",
        ]
        if PreClassifier._matches_patterns(message, list_prs_patterns):
            return "list_prs_query"

        # Issue #1039: Milestone listing queries
        # State-filter UX deferred to #1051; default-state behavior here
        list_milestones_patterns = [
            r"\bshow.*milestones?\b",
            r"\blist.*milestones?\b",
            r"\bnext milestone\b",
            r"\bwhat milestones?\b",
            r"\bmilestones?\s+(?:status|count|list|due)\b",
            r"\bwhen.*milestone\b",
        ]
        if PreClassifier._matches_patterns(message, list_milestones_patterns):
            return "list_milestones_query"

        # Issue #1039: Release listing queries
        # Prerelease filter UX deferred to #1051; handler shows flag inline
        list_releases_patterns = [
            r"\brecent releases?\b",
            r"\bshow.*releases?\b",
            r"\blist.*releases?\b",
            r"\bwhat version (?:are we on|is current)\b",
            r"\bcurrent (?:release|version)\b",
            r"\blatest release\b",
        ]
        if PreClassifier._matches_patterns(message, list_releases_patterns):
            return "list_releases_query"

        # Issue #1040: Label listing queries
        list_labels_patterns = [
            r"\bwhat labels?\b",
            r"\bshow.*labels?\b",
            r"\blist.*labels?\b",
            r"\bissue labels?\b",
            r"\blabels?\s+(?:list|count)\b",
            r"\b(?:available|all)\s+labels?\b",
        ]
        if PreClassifier._matches_patterns(message, list_labels_patterns):
            return "list_labels_query"

        # Issue #1040: Branch listing queries
        # Per Q5 disposition: "all non-default" — handler returns all branches
        # with default-first sort. Filter syntax (claude/* patterns) deferred.
        # Local-git "what branch are we on?" is tracked by #1044.
        list_branches_patterns = [
            r"\bactive branches?\b",
            r"\bshow.*branches?\b",
            r"\blist.*branches?\b",
            r"\bfeature branches?\b",
            r"\bcurrent branches?\b",
            r"\bwhat branches?\b",
        ]
        if PreClassifier._matches_patterns(message, list_branches_patterns):
            return "list_branches_query"

        return "review_issue_query"

    @staticmethod
    def _get_todo_action(message: str) -> str:
        """Determine specific todo action based on pattern match."""
        list_patterns = [
            r"\bshow\s+(?:my\s+)?todos\b",
            r"\blist\s+(?:my\s+)?todos\b",
            r"\bwhat are my todos\b",
            r"\bmy todos\b",
        ]
        if PreClassifier._matches_patterns(message, list_patterns):
            return "list_todos_query"
        return "next_todo_query"
