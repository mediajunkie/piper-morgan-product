"""#1595 Phase 3 — pinning tests for the deletion-ratchet INSTRUMENT
(scripts/inversion_phase3_deletion_gate.py).

Epic-0's own conditions on the endpoint (dev/2026/09/25/inversion-epic0-
remaining-scope-2026-09-25.md, unit 5; issue #1595 body): "Deletion ratchet
asserts corpus non-regression ALONGSIDE shrink" and "pattern-to-corpus-case
conversion is a STEP IN the deletion procedure, not an intention." This
suite pins the census mechanics (real corpus, real pre-classifier, real
router reports, NO LLM calls anywhere here) and the non-regression checker
that a future deletion commit's ratchet test will lean on.

This suite does not itself delete anything (that happened in
``services/intent_service/pre_classifier.py``, same commit). As of
2026-10-09 ``DELETED_PATTERN_LISTS`` carries TWENTY-SIX real entries — the
thirteen below plus the 2026-10-03 thirteenth-through-eighteenth batch
(CONTEXTUAL_QUERY_PATTERNS, SESSION_ACTIVITY_QUERY_PATTERNS,
INSIGHT_PULL_PATTERNS, GET_DEFAULT_REPO_PATTERNS, and
PRODUCTIVITY_QUERY_PATTERNS, all FULL, plus LOCAL_GIT_STATUS_PATTERNS, the
SEVENTH partial) plus IDENTITY_PATTERNS (6 literals, FULL — the twentieth,
2026-10-09), FEATURE_INFO_PATTERNS (6 literals, FULL — the twenty-first,
2026-10-09), STAKEHOLDER_UPDATE_PATTERNS (3 literals, PARTIAL — the
twenty-second, 2026-10-09, the EIGHTH partial deletion in this epic: 1
load-bearing literal SURVIVES, restored under rule 10(B) when a non-corpus
end-to-end regression test proved it load-bearing), REPO_MANAGEMENT_PATTERNS
(5 literals, PARTIAL — the twenty-third, 2026-10-09, the NINTH partial
deletion: 4 load-bearing literals SURVIVE, no rule-10(B) restores needed —
every affected test converted cleanly under rule 10(A)), PROVENANCE_PATTERNS
(3 literals, PARTIAL — the twenty-fourth, 2026-10-09, the TENTH partial
deletion: 5 load-bearing literals SURVIVE, no rule-10(B) restores needed
either), TODO_COMPLETE_PATTERNS (2 literals, PARTIAL — the
twenty-fifth, 2026-10-09, the ELEVENTH partial deletion: 5 load-bearing
literals SURVIVE, no rule-10(B) restores needed), and PORTFOLIO_PATTERNS
(1 literal, PARTIAL — the twenty-sixth, 2026-10-09, the TWELFTH partial
deletion: 15 load-bearing literals SURVIVE — delete/remove/get-rid-of named
survivors until #1935 regardless of gate verdict — no rule-10(B) restores
needed), all seven rule-10-
licensed by the same-day corpus deposit (or, for REPO_MANAGEMENT_PATTERNS,
pre-existing rows the deposit's own measurement pass surfaced) — see
``test_real_ledger_has_the_first_twenty_six_deletions`` for the full
per-entry account, including PRODUCTIVITY_QUERY_PATTERNS' deletion resolving a
temporary disagreeing reabsorption INSIGHT_PULL_PATTERNS' own entry had
flagged two lists earlier. Later the SAME day, Lead scored the 12 previously-
UNSCORED claimed rows (12/12 MATCH, served model, per-row) and licensed a
SECOND pass on three of these same lists, in-place UPDATING (not duplicating)
their ledger entries: TODO_COMPLETE_PATTERNS 2 → 6 cumulative literals deleted
(1 survivor left: "mark done"), REPO_MANAGEMENT_PATTERNS 5 → 6 cumulative (3
survivors left), and a licensed-but-NOT-executed attempt on STAKEHOLDER_
UPDATE_PATTERNS' sole remaining literal — the gate read GO (its own #1256
phrase scored its own corpus row, MATCH@0.95) but a direct empirical check
showed the literal is STILL load-bearing (deleting it reopens the exact
#1256 DOCUMENT_QUERY misroute); restored unchanged, filed as GH #1971 (the
gate's per-row score can't see a DIFFERENT pre-classifier list intercepting
the phrase first — distinct from the #1969 zero-evidence gap). The paragraph
below
describes the first thirteen entries only (REMINDER_PATTERNS,
REMINDER_QUERY_PATTERNS, TODO_QUERY_PATTERNS,
CALENDAR_QUERY_PATTERNS, TEMPORAL_PATTERNS, GITHUB_QUERY_PATTERNS,
PRIORITY_PATTERNS — all emptied to ``[]``, kept as tombstones — and
STATUS_PATTERNS, GUIDANCE_PATTERNS, DISCOVERY_PATTERNS, TRUST_PATTERNS,
MEMORY_PATTERNS, and ANALYSIS_PATTERNS, the six PARTIAL deletions so far:
STATUS_PATTERNS, 52 of 56 literals deleted, 4 load-bearing literals SURVIVE;
GUIDANCE_PATTERNS, 18 of 21 literals deleted, 3 load-bearing literals
SURVIVE; DISCOVERY_PATTERNS, 19 of 20 literals deleted, 1 load-bearing
literal SURVIVES (\\bneed\\s*help\\b); TRUST_PATTERNS, 15 of 16 literals
deleted, 1 load-bearing literal SURVIVES (\\bwhy can'?t you\\b);
MEMORY_PATTERNS, 12 of 15 literals deleted, 3 load-bearing literals SURVIVE
(\\b(my|our) (conversation )?history\\b, \\bsearch (my |our )?(conversation
)?history\\b, \\bwhat (i|we) (said|talked|discussed)\\b); ANALYSIS_PATTERNS,
12 of 16 literals deleted, 4 load-bearing literals SURVIVE
(\\bwhat.*obstacle\\b, \\bwhat'?s in the way\\b, \\banalyze.*(?:risk|impact
|blocker|bottleneck)\\b, \\bimpact analysis\\b) — in all six cases the class
attribute is NOT emptied to ``[]``, it keeps exactly its survivors — see
``entry["partial"]`` / ``entry["surviving_literals"]``).
``TestNonRegressionMechanism`` still proves the non-regression MECHANISM
against synthetic entries (never the real ledger); ``TestDeletedPatternListsLedger``
now also proves the real ledger's ten entries actually pass it — including
TODO_QUERY_PATTERNS' one documented ``known_reabsorptions`` exception ("what
should I do next" reclaimed by PRIORITY_PATTERNS, a pre-existing shadowed
duplicate literal that AGREES with the ruled destination — now moot, since
PRIORITY_PATTERNS is itself deleted below), CALENDAR_QUERY_PATTERNS' 19
documented ``known_reabsorptions`` exceptions (TEMPORAL_PATTERNS reclaimed
these as ``get_current_time`` before TEMPORAL_PATTERNS was itself deleted —
reported with ``"agrees": false``, never silenced, and now also marked
``resolved_by`` since the reclaiming list is gone and the phrases are
genuinely unclaimed again), TEMPORAL_PATTERNS' own entry, whose 69 claimed
rows include the same 19 ex-CALENDAR phrases (reabsorbed, all disagreeing)
plus 5 rows passing via a THIRD documented shape, ``misserved_at_deletion``
(the deleted pattern's own claim disagreed with the ruled destination AND
the router independently declined — deletion licensed because removing a
deterministically-wrong fallback cannot regress a row that was already
unserved correctly; see ``check_deleted_entry_non_regression``'s docstring),
GITHUB_QUERY_PATTERNS' own entry (66 claimed rows, all its own — no
sibling reabsorption existed at deletion time, unlike CALENDAR/TEMPORAL),
whose ONE post-deletion ``known_reabsorptions`` entry ("any update on the
next milestone" reclaimed by STATUS_PATTERNS's pre-existing ``\bnext
milestone\b`` literal) is the SAME agreeing-reclaim shape TODO_QUERY_PATTERNS
first exercised, not a new mechanism, and PRIORITY_PATTERNS' own entry (42
claimed rows, all its own; 2 rows via ``misserved_at_deletion``, and — a
FOURTH documented shape, ``surface2_verified_at_deletion`` — 2 rows licensed
under Arch's 2026-10-02 condition (d): the router mismatched to a non-live
op, but a frozen N=5 surface-2 probe shows the LLM classifier reaching the
destination's own FLOOR category on every sample, so the pattern was never
load-bearing; see ``check_deleted_entry_non_regression``'s docstring for why
the re-verified invariant is the same narrow "still unclaimed" check
``misserved_at_deletion`` uses, never a re-derivation of the probe proof
itself). CALENDAR's and TEMPORAL's entries are the first two to require the
live-flag ``cats`` parameter (their MISMATCH-but-live-route rows need
``read_temporal`` in the live set); the other six (including
GITHUB_QUERY_PATTERNS, PRIORITY_PATTERNS, and STATUS_PATTERNS) never
strictly needed it but are still checked with ``_LIVE_CATS`` for
consistency with production's actual live flag.

STATUS_PATTERNS' own entry (2026-10-02, seventh deletion) is the FIRST
PARTIAL one: ``entry["partial"]`` is ``True`` and ``entry["surviving_literals"]``
names the 4 literals the class attribute still carries (the attribute is
NOT emptied to ``[]``). Its 48 ``rows_claimed_at_deletion`` split across
every documented shape this suite already covers (18 live-group MATCH, 4
ruled-floor MATCH, 9 ``misserved_at_deletion``, 17 ``surface2_verified_at_deletion``)
plus a FIFTH shape in ``shadowed_literals``: 3 of its unexercised literals
are CROSS-LIST shadowed — byte-identical duplicates of literals inside the
inline (non-class-attribute) ``MILESTONE_STATUS_INLINE_PATTERNS`` check in
``pre_classifier.py`` (Issue #1068), checked BEFORE ``STATUS_PATTERNS`` in
``pre_classify``'s if-chain, so those 3 STATUS_PATTERNS copies could never
fire regardless of this deletion — confirmed via
``PreClassifier.pre_classify_with_pattern_list`` (the real production
if-chain), not ``_first_pattern_match`` against ``STATUS_PATTERNS`` alone
(which only proves reachability WITHIN one list and wrongly flagged these
three as needing a corpus deposit on a first pass).

GUIDANCE_PATTERNS' own entry (2026-10-02, eighth deletion) is the SECOND
PARTIAL one: ``entry["partial"]`` is ``True`` and ``entry["surviving_literals"]``
names the 3 literals the class attribute still carries. Its 18
``rows_claimed_at_deletion`` split across 17 ``surface2_verified_at_deletion``
rows (a frozen N=5 surface-2 probe, both provider legs, 10/10 combined per
phrase, landing the phrase in the GUIDANCE category) and 1
``misserved_at_deletion`` row ("just getting started here": the deleted
``\bgetting started\b`` literal claims ``get_contextual_guidance``,
disagreeing with the ruled ``action:greeting``). ``shadowed_literals`` is
empty for this entry — all 18 deleted literals were exercised 1:1 by a
claimed row and ``claim_for_phrase``'s real if-chain attributed every one of
the 21 claimed rows to GUIDANCE_PATTERNS itself, so no cross-list shadowing
was found. ``known_reabsorptions`` is also empty: zero reabsorptions across
all 18 deleted-literal rows post-deletion. A prior same-day attempt at a
FULL deletion of this list had STOPPED on 4 disagreeing reabsorptions via
STATUS_PATTERNS's then-live ``\bmy projects\b``/``\bmy portfolio\b``
literals; STATUS_PATTERNS's own seventh deletion removed both literals
first, and this PARTIAL additionally keeps GUIDANCE's own setup/portfolio
literals alive regardless, so the collision cannot recur.

DISCOVERY_PATTERNS' own entry (2026-10-03, ninth deletion) is the THIRD
PARTIAL one: ``entry["partial"]`` is ``True`` and ``entry["surviving_literals"]``
names the 1 literal (\\bneed\\s*help\\b) the class attribute still carries.
Its 19 ``rows_claimed_at_deletion`` are ALL live-group MATCH/REVIEW-agrees
rows (18 MATCH + 1 REVIEW-agrees — get_capabilities is itself a LIVE op
under the dispatch's --live set, and the router actually serves it live on
every one of these rows), so unlike STATUS/GUIDANCE neither
``surface2_verified_at_deletion`` nor ``misserved_at_deletion`` has any
entries here — no row needed a surface-2 floor probe or a mis-serve
licence. ``shadowed_literals`` is empty: all 20 literals (19 deleted + the
1 survivor) were exercised 1:1 by a claimed row (confirmed via
``unexercised_literals("DISCOVERY_PATTERNS", lv.rows)`` returning zero), so
no cross-list shadowing was found and no corpus deposit was needed.
``known_reabsorptions`` is also empty: zero reabsorptions across all 19
deleted-literal rows post-deletion (checked both entry surfaces via
``claim_for_phrase``).

TRUST_PATTERNS' own entry (2026-10-03, tenth deletion) is the FOURTH PARTIAL
one: ``entry["partial"]`` is ``True`` and ``entry["surviving_literals"]``
names the 1 literal (\\bwhy can'?t you\\b) the class attribute still
carries. Its 15 ``rows_claimed_at_deletion`` split across 14 live-group MATCH
rows (explain_trust/get_capabilities/pull_insights are all live under this
flag) and 1 ``misserved_at_deletion`` row ("why are you always cautious
about this suggestion": TRUST_PATTERNS's claim disagrees with the ruled
``action:explain_suggestion``; the router independently reaches
explain_suggestion@0.95 live, and a frozen N=10 surface-2 probe does NOT
show the LLM classifier landing PROVENANCE on every sample — 0/10 — so the
surface2_verified_at_deletion escape does not apply and the row passes via
the mis-serve rule instead). ``surface2_verified_at_deletion`` is empty for
this entry — the one row that attempted that escape failed its probe.
``shadowed_literals`` is empty: all 16 literals (15 deleted + the 1
survivor) were exercised 1:1 by a claimed row (confirmed via
``unexercised_literals("TRUST_PATTERNS", lv.rows)`` returning zero), so no
cross-list shadowing was found and no corpus deposit was needed.
``known_reabsorptions`` is also empty: zero reabsorptions across all 15
deleted-literal rows post-deletion (checked both entry surfaces via
``claim_for_phrase``).

MEMORY_PATTERNS' own entry (2026-10-03, eleventh deletion) is the FIFTH
PARTIAL one: ``entry["partial"]`` is ``True`` and ``entry["surviving_literals"]``
names the 3 literals (\\b(my|our) (conversation )?history\\b, \\bsearch (my
|our )?(conversation )?history\\b, \\bwhat (i|we) (said|talked|discussed)\\b)
the class attribute still carries. Its 11 ``rows_claimed_at_deletion`` split
across 10 live-group MATCH rows and 1 ``misserved_at_deletion`` row
("remember when we shipped the last release?": MEMORY_PATTERNS's claim
(get_memory) disagrees with the ruled ``action:check_completion_status``;
the router independently MATCHes check_completion_status@0.85 on a
non-live op, and a frozen N=10 surface-2 probe does NOT show the LLM
classifier landing STATUS on every sample — 0/10 — so the
surface2_verified_at_deletion escape does not apply and the row passes via
the mis-serve rule instead). ``surface2_verified_at_deletion`` is empty for
this entry. ``shadowed_literals`` carries ONE entry — unlike the prior four
partials, MEMORY_PATTERNS has a genuinely UNEXERCISED literal
(\\bhow (much|far back) do you remember\\b, confirmed via
``unexercised_literals("MEMORY_PATTERNS", lv.rows)`` returning exactly this
one) that is PROVABLY SHADOWED within the same list by its own earlier
sibling \\bdo you remember\\b (checked before it in list order, and a
guaranteed substring of every phrase the unexercised literal would ever
match) — confirmed via ``PreClassifier.pre_classify_with_pattern_list``
against candidate phrasings ("how much do you remember", "how far back do
you remember", etc.), never claimed by the shadowed literal. \\bdo you
remember\\b is itself also deleted (not a survivor), so the shadowing
changes nothing about this deletion's safety; no corpus deposit was
needed. ``known_reabsorptions`` carries ONE entry: "can you show my
conversation history" (formerly claimed by the deleted
\\b(show|view|see) ... history\\b literal) is reabsorbed by the surviving
\\b(my|our) (conversation )?history\\b literal — AGREEING (same action
get_memory, same list). The other 10 deleted-literal rows plus both of the
shadowed literal's candidate phrasings are genuinely UNCLAIMED post-deletion
(checked both entry surfaces via ``claim_for_phrase``).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import inversion_phase0_baseline as p0  # noqa: E402
import inversion_phase3_deletion_gate as gate  # noqa: E402
import inversion_phase3_surface2_floor_probe as s2  # noqa: E402
import pattern_literal_counts  # noqa: E402

from services.intent_service.pre_classifier import PreClassifier  # noqa: E402


def _write_probe_file(tmp_path, rows, name="probe.md"):
    """#1933: a minimal frozen surface-2 probe file for monkeypatching
    gate.SURFACE2_FLOOR_PROBES — same idiom
    test_inversion_phase3_surface2_floor_1595.py's ``_probe_file`` uses."""
    for r in rows:
        r.setdefault("served", "stub:stub-model")  # a served line is required (Arch condition 1)
    out = tmp_path / name
    s2.write_report(rows, out, samples=max(r["sample"] for r in rows))
    return out


# ── (a) the census runs over the REAL corpus and REAL pre-classifier, and
#        its denominators add up ────────────────────────────────────────────


class TestCensusDenominators:
    def test_claimed_plus_unclaimed_equals_corpus_size(self):
        records, by_list = gate.build_census(cats=None)
        corpus_size = len(p0.load_corpus())
        assert len(records) == corpus_size, "one record per corpus row"

        claimed = sum(1 for r in records if r.claim.pattern_list is not None)
        unclaimed = sum(1 for r in records if r.claim.pattern_list is None)
        assert claimed + unclaimed == len(records)
        assert claimed + unclaimed == 662, (
            "the corpus is 662 rows as of the 2026-12-27 rows for issues 2869 and 2871 (+7: "
            "four neighbours that must not become a complete, Arch's bar, mail "
            "01MAWC0DMKQ4ADMJNACJ9XC8XY, and three target rows, a "
            "completion said without a verb in front: 'bake the loaf done', 'I finished "
            "polish the lamp' and the same with 'today', action:complete_todo; PPM's "
            "ruling, mail 01MAWBGE5H7ENS6MQDGDCK9GWM); "
            "655 as of the 2026-12-26 issue 2843 rows (+4, titled adds "
            "with a month-and-day due date, action:create_todo, issue 2843's acceptance row "
            "4); 651 as of the 2026-12-21 landing of the issue 2547 rows (+3, "
            "the three spending-limit phrasings imported from corpus-1283 as REVIEW: a "
            "curated decline the router has no operation for; the milestone phrase was "
            "already a row; Arch's ruling, mail 01MA8W8F25VN80SCWXRFYRCAB8); "
            "648 as of the 2026-12-20 issue 2748 row (+1, 'delete 1 and "
            "99', REVIEW; Arch's ruling, mail 01MAB7WRS2); "
            "647 as of the 2026-12-15 issue 2691 rows (+4, the yes/no "
            "connection asks, get_contextual_guidance; Arch's ruling, mail 01M9XAVFM1); "
            "643 as of the 2026-12-14 issue 2660 rows (+2, the hyphen "
            "spelling of the list request: 'show all my to-dos' and 'show my completed "
            "to-dos', list_todos_query; Arch's ruling, mail 01M9PPB02T); "
            "641 as of the 2026-12-06 issue 2562 rows (+3, the 2541 "
            "question naming a .txt, .md and .csv file, recorded as known OpenAI misses; "
            "Arch's ruling, mail 01M95Z4FJ9); 638 as of the 2026-12-05 issue 2541 rows (+2, the two "
            "document-question forms, answer_document_question; Arch's ruling on the issue); "
            "636 as of the 2026-12-05 issue 2539 row (+1, 'link "
            "pipermorgan/piper-test', link_repo, routing only; Arch's ruling, mail 01M93VNW4B); "
            "635 as of the 2026-12-04 issue 2512 deliberate-mark row (+1, 'add a "
            "todo: zz handle the vendor call', create_todo, routing only; Arch's re-ruling, mail "
            "01M91JY7F2); 634 as of the 2026-12-02 issue 2500 served row (+1, 'draft an "
            "issue: login page fails to load on Safari', create_issue, framing: compose; Arch's "
            "condition, mail 01M8W234ET); 633 as of the 2026-11-28 issue 2469 title-phrasing args rows "
            "(+3: 'set the title of 7 to …', 'rename 7 to …', 'change the title of 7 to …', "
            "Arch's condition 3, mail 01M8FWBQ9F); 630 as of the 2026-11-14 #2269 3a archive how-to row (+1, "
            "'archive project Mobile Redesign', Arch's yes of 11-14); 629 as of the "
            "2026-11-08 #955 'take care of' REVIEW rows (+2, "
            "Arch 13:32: the classifier names the clear aliases for both); 627 rows as of the 2026-11-08 #955 REVIEW row (+1, 'make clear "
            "mark them done', a standing classifier complete_todo miss, Arch 07:53); "
            "626 as of the 2026-11-07 #2270 row (+1, the advisor's turn 1 "
            "'look at this project/repository…' get_project_status, Arch 17:05); "
            "625 as of the 2026-11-06 #2314 args row (+1, 'add project zz "
            "link test' with expected_args.name 'zz link test'); 624 as of the 2026-11-06 #2269 3a rows (+2, the link/unlink "
            "instruction constants: 'link repo octocat/hello-world to Mobile Redesign' "
            "link_repo, 'unlink repo octocat/hello-world from Mobile Redesign' unlink_repo; "
            "ADR-083 batch arm A); 622 as of the 2026-11-06 #2271 add-repo row (+1, 'I want to add a "
            "repo to my zz share-hide project', action:link_repo, framing declarative per Arch "
            "14:29); 621 as of the #2271 link row (+1, PA's alpha phrasing, "
            "action:link_repo per Arch 14:09: 'link repo dinp-machine/piper-test-activity to zz "
            "share-hide project'); 620 as of "
            "the 2026-11-02 #2255 row (+1, the armed set ask; Arch 15:11) "
            "after the 2026-11-01 #2197 rows (+3, CXO's list 11:17, PPM's placement 11:18/11:19: 'what's the progress on the MVP milestone?', 'how is the Production milestone going', 'status of the Fast Follow milestone', each action:get_project_status; the third a known router miss); before that 616 as of the 2026-10-28 #2184 two-step REVIEW rows (+2, context-dependent, informational: 'can you show me issues from just one milestone?' and 'MVP', router CLARIFY 0.40/0.30 x3; the milestones list now arms an exact-title pick); before that 614 as of the 2026-10-28 #2186 args rows (+4, measured ×3 on main's wording: 'show my last two new issues' count=2, 'show my open issues in the MVP milestone' milestone=MVP, 'open bugs labeled needs-triage' label=needs-triage, 'what closed issues do I have' state=closed); before that 610 as of the 2026-10-23 #2132 rows (+4: 'Analyze this document' (Q17), 'What does this document say?', 'Summarize this file', 'Analyze the document called PRD Writing Guidelines'); before that 606 as of the 2026-10-20 #2112 twin row (+1: 'Find time for a 1:1 with the team lead' expecting floor, Q33 served); before that 605 as of the 2026-10-20 #2113 row (+1: 'Update issue #123' expecting update_issue; the verb shim gained a (UPDATE, github_issue) cell); before that 604 as of the 2026-10-20 #2114 row (+1: 'Show me that issue.' expecting review_issue_query, the scenario-A4 turn whose referent the handler now reads from the session ledger); before that 603 as of the 2026-10-20 #2110 rows (+2: the colon-and-quotes create with and without a repo clause); before that 601 as of the 2026-10-20 #2098 consult rows (+2: the scenario-B3 title change with its value, and Arch's misfire control 'Also we should call it out in the release notes' expecting floor); before that 599 as of the 2026-10-19 #2094 'Create three todos: review the roadmap, email the team, and book the launch venue' args row (+1, measured: expected_args.items, three elements; the one NEW failure of Tests run 39334911042 on 2ba2cefc4f, this pin lagging the row); "
            "598 rows as of the 2026-10-17 #2051 'what issues are assigned to me?' row (+1, list_assigned_issues alias; measured in the rule-7 batch run); "
            "597 rows as of the 2026-10-16 #2069 'Add a project called Baz with description testing the description' args row (+1, unmeasured at deposit: expected_args.name/description); "
            "596 as of the 2026-10-13 #1976 'add a todo to web test one' args row (+1, measured: expected_args.text); 595 as of the 2026-10-13 #1987 'delete a reminder' row (+1, context-dependent, informational — the half-2 numbered pick); 594 as of the 2026-10-12 #1987 'delete that reminder' row (+1, context-dependent, informational — "
            "the referent is the previous turn's created row; expected_args deliberately absent); "
            "593 rows as of the 2026-10-11 #1977 request-statement plan row (+1, the first cut's trade, now declined); "
            "592 rows as of the 2026-10-11 PORTFOLIO two-topic plan row + 2 pin phrasings (+3, Arch's rule-10 extension to splits); "
            "589 rows as of the 2026-10-11 COMPLETION_HISTORY pin phrasings (+3, test_completion_history_routes_to_status_not_temporal); "
            "586 rows as of the 2026-10-11 PORTFOLIO rule-10 rows (+5, the #1431/#1757/#1738 pin phrasings, Arch-approved); "
            "581 rows as of the 2026-10-11 COMPLETION_HISTORY rule-10 rows (+4, one phrasing per held literal); "
            "577 rows as of the 2026-10-09 GUIDANCE rule-10 rows (+6, the 15 pins' setup phrasings); "
            "571 rows as of the 2026-10-09 COMPLETION_HISTORY rule-10 rows (+3, the #1117 phrasings); "
            "568 rows as of the 2026-10-09 rule-10 llm-retirement rows (+2 IDENTITY, Arch's amendment); "
            "566 after the 2026-10-09 rule-10 (B) row (+1, the #1256 phrasing); "
            "565 after the rule-10 deposit (+47 rows, one per "
            "literal the gate HELD the 2 non-imperatives marked framing: declarative per Arch; "
            "PPM-ruled expectations, 3 project-delete rows REVIEW until #1935); before that 518 rows as of the 2026-10-08 clear-family deposit (+3 clear_todos "
            "rows and +1 delete_todo row carrying expected_args — Arch's (a) pieces 1-2); "
            "before that 514 rows as of the 2026-10-06 phase3-args/complete_todo deposit "
            "(+14 EXECUTION rows carrying expected_args — Arch's (a), router-extracted "
            "targets; PM's 10-05 phrasings first); before that "
            "500 rows as of the 2026-10-05 list_repos not-found deposit "
            "(+2 PORTFOLIO rows, CXO's ruling §1a: 'list my repos on github' / 'show all "
            "of my repos', expected action:list_repos); before that 498 after the "
            "2026-10-04 PORTFOLIO update/edit-project dead-claim deposit (+2 floor rows, "
            "Arch's ruling); before that 496 after the 2026-10-03 six-list "
            "(CONTEXTUAL_QUERY/GET_DEFAULT_REPO/INSIGHT_PULL/LOCAL_GIT_STATUS/"
            "PRODUCTIVITY_QUERY/SESSION_ACTIVITY_QUERY) phase3-conversion deposit "
            "(#1595 epic-0 unit 5: 457 + 39 new claimed rows = 496, claimed 75 -> 114, "
            "unclaimed unchanged at 382); if this drifts, the corpus grew/shrank — "
            "update the pinned number in the same commit as the corpus change, don't "
            "just widen this test"
        )

    def test_every_claimed_row_has_a_pattern_list_with_a_literal_count(self):
        """A row claimed by a list that per_list_literal_counts() cannot see
        (a synthetic/non-class-attribute name, e.g. MILESTONE_STATUS_INLINE_
        PATTERNS) is allowed — the gate defaults its literal count to 0 —
        but every OTHER claimed row's list must resolve to a real, counted
        `*PATTERNS` class attribute. This is the vacuity guard the census
        table's per-list literal column depends on."""
        records, by_list = gate.build_census(cats=None)
        literal_counts = pattern_literal_counts.per_list_literal_counts()
        claimed_lists = {r.claim.pattern_list for r in records if r.claim.pattern_list}
        unresolvable = claimed_lists - set(literal_counts) - {"MILESTONE_STATUS_INLINE_PATTERNS"}
        assert not unresolvable, (
            f"claimed pattern-list name(s) with no literal count and no known "
            f"synthetic-name exemption: {unresolvable} — either "
            f"per_list_literal_counts() needs to see this list, or "
            f"pre_classify_with_pattern_list's synthetic-name docstring "
            f"needs updating (and this test's exemption set with it)"
        )

    def test_every_list_in_by_list_carries_its_real_literal_count(self):
        """by_list's literal_count for every REAL (non-synthetic) list must
        equal the extraction ratchet's own count for that list — the same
        number TestExtractionPatternRatchet sums to 567. A mismatch here
        would mean the deletion gate's 'ceiling 567 -> 567-N' arithmetic is
        wrong."""
        _records, by_list = gate.build_census(cats=None)
        literal_counts = pattern_literal_counts.per_list_literal_counts()
        for name, count in literal_counts.items():
            if name in by_list:
                assert by_list[name].literal_count == count, name


# ── (b) DELETED_PATTERN_LISTS — empty today; the non-regression MECHANISM
#        is proven with a synthetic entry, never the real ledger ───────────


class TestDeletedPatternListsLedger:
    # The exact --live categories every Phase-3 deletion gate run has used
    # throughout this epic (2026-10-01: promoted to a shared constant,
    # gate.CURRENT_LIVE_CATEGORIES, when TestChatPointersReachabilityRatchet
    # needed the identical set — see that constant's own docstring). Threaded
    # into check_deleted_entry_non_regression for every entry below —
    # harmless for REMINDER_PATTERNS/REMINDER_QUERY_PATTERNS/
    # TODO_QUERY_PATTERNS (none of their rows ever need a live condition to
    # pass) and REQUIRED for CALENDAR_QUERY_PATTERNS' and TEMPORAL_PATTERNS'
    # MISMATCH-but-live-route rows.
    _LIVE_CATS = gate.CURRENT_LIVE_CATEGORIES

    def test_real_ledger_has_the_first_twenty_six_deletions(self):
        """2026-09-27, #1595 Phase 3: REMINDER_PATTERNS (5 literals) and
        REMINDER_QUERY_PATTERNS (4 literals) were emptied first, then
        TODO_QUERY_PATTERNS (10 literals) on 2026-09-28, then
        CALENDAR_QUERY_PATTERNS (52 literals) and TEMPORAL_PATTERNS (56
        literals) on 2026-10-01, then GITHUB_QUERY_PATTERNS (64 literals) and
        PRIORITY_PATTERNS (47 literals) on 2026-10-02 — all emptied to `[]` in
        services/intent_service/pre_classifier.py (kept as tombstones — the
        class attributes and their consumer code paths survive; only the
        literals were deleted). Then STATUS_PATTERNS (56 literals) on
        2026-10-02, the FIRST PARTIAL deletion: 52 literals deleted, 4
        SURVIVE (the class attribute is NOT emptied to `[]` — it keeps
        exactly the 4 load-bearing literals; see ``entry["partial"]`` and
        ``entry["surviving_literals"]`` on that entry). Then GUIDANCE_PATTERNS
        (21 literals) on 2026-10-02, the SECOND PARTIAL deletion: 18 literals
        deleted, 3 SURVIVE. Then DISCOVERY_PATTERNS (20 literals) on
        2026-10-03, the THIRD PARTIAL deletion: 19 literals deleted, 1
        SURVIVES (\\bneed\\s*help\\b). Then TRUST_PATTERNS (16 literals) on
        2026-10-03, the FOURTH PARTIAL deletion: 15 literals deleted, 1
        SURVIVES (\\bwhy can'?t you\\b). Then MEMORY_PATTERNS (15 literals) on
        2026-10-03, the FIFTH PARTIAL deletion: 12 literals deleted, 3
        SURVIVE (\\b(my|our) (conversation )?history\\b, \\bsearch (my
        |our )?(conversation )?history\\b, \\bwhat (i|we)
        (said|talked|discussed)\\b). Then ANALYSIS_PATTERNS (16 literals) on
        2026-10-03, the SIXTH PARTIAL deletion: 12 literals deleted, 4
        SURVIVE (\\bwhat.*obstacle\\b, \\bwhat'?s in the way\\b,
        \\banalyze.*(?:risk|impact|blocker|bottleneck)\\b,
        \\bimpact analysis\\b). Then, same day, the thirteenth-through-
        eighteenth deletions (#1595 Phase 3's 2026-10-03 six-list batch):
        CONTEXTUAL_QUERY_PATTERNS (13 literals, FULL), SESSION_ACTIVITY_
        QUERY_PATTERNS (6, FULL), INSIGHT_PULL_PATTERNS (7, FULL),
        GET_DEFAULT_REPO_PATTERNS (5, FULL), PRODUCTIVITY_QUERY_PATTERNS
        (4, FULL — this one RESOLVED a temporary disagreeing reabsorption
        INSIGHT_PULL_PATTERNS' own entry had flagged two lists earlier; see
        that entry's ``known_reabsorptions`` ``resolved_by`` field), and
        LOCAL_GIT_STATUS_PATTERNS (12 literals, the SEVENTH PARTIAL
        deletion: 11 deleted, 1 SURVIVES — \\bbehind (?:main|origin|
        upstream|master)\\b). Then, 2026-10-09, the TWENTIETH deletion:
        IDENTITY_PATTERNS (6 literals, FULL) — rule-10-licensed by the
        same-day corpus deposit (PPM-ruled, scored on the served model);
        5 of its 6 claimed rows are that deposit's own rows, the 6th
        ("who are you?") a pre-existing 09-25 probe row. Then the
        TWENTY-FIRST deletion, same day: FEATURE_INFO_PATTERNS (6 literals,
        FULL) — same rule-10 licensing shape, 5 of 6 claimed rows from the
        deposit, the 6th ("tell me more about the github integration") a
        pre-existing 09-25 probe row. Then the TWENTY-SECOND deletion, same
        day: STAKEHOLDER_UPDATE_PATTERNS (3 of 4 literals, PARTIAL — the
        EIGHTH partial deletion in this epic). Unlike IDENTITY/FEATURE_INFO,
        the BEFORE gate read GO (full, 5/5 claimed rows [OK]) but a
        non-corpus end-to-end regression test
        (test_pre_classifier_stakeholder_update_1256.py::
        test_judge_experiment_query_routes_to_stakeholder_update) FAILED
        when the "write ... update for" literal was emptied alongside the
        other 3 — the phrase mis-routed to `update_document_query`,
        reopening the original #1256 bug. Rule 10(B): that literal RESTORED
        (and only it) — see ``entry["partial"]`` and
        ``entry["surviving_literals"]`` on that entry. Then the
        TWENTY-THIRD deletion, same day: REPO_MANAGEMENT_PATTERNS (5 of 9
        literals, PARTIAL — the NINTH partial deletion in this epic, 4
        load-bearing literals SURVIVE). BEFORE gate read GO (partial)
        directly — no rule-10(B) restore needed here: 3 of the 5 deleted
        rows pass via the mis-serve escape (claim manage_repos disagrees
        with ruled link_repo, which has no live token; surface-2 probe
        shows no WRITE/DESTRUCTIVE op), 1 via a live-group MISMATCH
        (get_contextual_guidance, live via read_canonical), 1 via a plain
        live MATCH (list_repos, live via read_portfolio); all 7 affected
        test assertions converted cleanly under rule 10(A), every decline
        confirmed empirically (no reabsorption, no production misroute).
        Then the TWENTY-FOURTH deletion, same day: PROVENANCE_PATTERNS (3
        of 8 literals, PARTIAL — the TENTH partial deletion, 5 load-bearing
        literals SURVIVE). BEFORE gate read GO (partial) directly — no
        rule-10(B) restore needed: 1 deleted row is a pre-existing probe
        row (REVIEW-agrees, live via read_floor_2), 2 are the same-day
        rule-10 deposit (1 plain live MATCH, 1 live-group MISMATCH where
        the router's own route, explain_trust, is live via the same
        group); the file's own 21-phrase loop test was split into a
        9-survivor assertion plus a new 12-phrase decline test, and the
        noted test_spend_free_canonical_ratchet_1818.py landmine
        (("PROVENANCE", "explain_suggestion")'s probe) was swapped to a
        surviving literal's phrase. Then the TWENTY-FIFTH deletion, same
        day: TODO_COMPLETE_PATTERNS (2 of 7 literals, PARTIAL — the
        ELEVENTH partial deletion, 5 load-bearing literals SURVIVE). BEFORE
        gate read GO (partial) directly — no rule-10(B) restore needed:
        both deleted rows ("finish todo about deployment", "complete todo
        for the deploy checklist") are the same-day rule-10 deposit, both
        MATCH live via the complete_todo operation directly (no flip_group
        needed); the one affected test
        (test_todo_completion_lifecycle.py::test_finish_todo_pattern)
        converted cleanly under rule 10(A). Then the TWENTY-SIXTH deletion,
        same day: PORTFOLIO_PATTERNS (1 of 16 literals, PARTIAL — the
        TWELFTH partial deletion, 15 load-bearing literals SURVIVE — per
        PM/PPM ruling, delete/remove/get-rid-of are named survivors until
        #1935 regardless of the gate's own per-literal verdict). The ONLY
        deletable literal is the "search projects for Y" form; its own
        corpus row ("search projects for budget", today's rule-10 deposit)
        is a plain live MATCH (search_projects, live via read_portfolio).
        No rule-10(B) restore needed; the two affected tests
        (test_pre_classifier.py::test_portfolio_patterns split off its own
        corpus-row phrase; test_subsumption_portfolio_write_family_1884.py's
        control-case probe swapped to a surviving literal) converted
        cleanly under rule 10(A). Then the TWENTY-SEVENTH deletion, 2026-10-11:
        COMPLETION_HISTORY_PATTERNS (3 of 5 literals, PARTIAL, 2 survivors
        held by surface 2); its 3 rule-10 rows are plain live MATCHes
        (check_completion_status). Then the THIRTY-FIRST deletion,
        2026-10-29 (issue 2195): INTEGRATION_CONNECT_PATTERNS (1 literal,
        FULL); its 8 claimed rows all route get_contextual_guidance on the
        router (3 MATCH, 5 REVIEW-agrees, live via read_canonical). This
        assertion is pinned to the
        CURRENT ledger contents, per this test's own prior docstring ("this
        assertion needs updating in the SAME commit as the deletion") — a
        future deletion updates it again, in that commit."""
        entries = gate.load_deleted_pattern_lists()
        names = {e["list"] for e in entries}
        assert names == {
            "REMINDER_PATTERNS",
            "REMINDER_QUERY_PATTERNS",
            "TODO_QUERY_PATTERNS",
            "CALENDAR_QUERY_PATTERNS",
            "TEMPORAL_PATTERNS",
            "GITHUB_QUERY_PATTERNS",
            "PRIORITY_PATTERNS",
            "STATUS_PATTERNS",
            "GUIDANCE_PATTERNS",
            "DISCOVERY_PATTERNS",
            "TRUST_PATTERNS",
            "MEMORY_PATTERNS",
            "ANALYSIS_PATTERNS",
            "CONTEXTUAL_QUERY_PATTERNS",
            "SESSION_ACTIVITY_QUERY_PATTERNS",
            "INSIGHT_PULL_PATTERNS",
            "GET_DEFAULT_REPO_PATTERNS",
            "PRODUCTIVITY_QUERY_PATTERNS",
            "LOCAL_GIT_STATUS_PATTERNS",
            "IDENTITY_PATTERNS",
            "FEATURE_INFO_PATTERNS",
            "STAKEHOLDER_UPDATE_PATTERNS",
            "REPO_MANAGEMENT_PATTERNS",
            "PROVENANCE_PATTERNS",
            "TODO_COMPLETE_PATTERNS",
            "PORTFOLIO_PATTERNS",
            "COMPLETION_HISTORY_PATTERNS",
            "INTEGRATION_CONNECT_PATTERNS",
            # 2026-12-01, issue 2195 (Arch mails 01M8T14J6P and 01M8T2CRM4; condition 5
            # of the update_issue flip): PARTIAL, the ``change … to`` literal only.
            "DOCUMENT_QUERY_PATTERNS",
        }, (
            f"DELETED_PATTERN_LISTS contents changed — update this pin in the "
            f"same commit as the ledger change. Got: {sorted(names)}"
        )
        document_query_entry = next(e for e in entries if e["list"] == "DOCUMENT_QUERY_PATTERNS")
        assert document_query_entry.get("literals") == 1
        assert document_query_entry.get("partial") is True
        assert len(document_query_entry.get("surviving_literals", {})) == 9
        assert document_query_entry.get("expected_ops") == ["update_issue"]
        armed_row = (
            "Actually, change the title to 'Implement full-text search across nav and "
            "global search bar'"
        )
        assert set(document_query_entry.get("misserved_at_deletion", {})) == {armed_row}
        assert set(document_query_entry.get("surface2_verified_at_deletion", {})) == {armed_row}
        status_entry = next(e for e in entries if e["list"] == "STATUS_PATTERNS")
        assert status_entry.get("partial") is True
        assert (
            status_entry.get("literals") == 52
        ), "literals is the DELETED count (56 minus the 4 survivors), not the original 56"
        # 2026-10-11: `project landscape` and `upcoming milestones?` deleted (partial);
        # 4 survivors remain (3 original + the 10-10 `status report` restore).
        assert set(status_entry.get("surviving_literals", {})) == {
            r"\bnext milestone\b",
            r"\bcurrent work\b",
            r"\bproject overview\b",
            r"\bstatus report\b",
        }
        guidance_entry = next(e for e in entries if e["list"] == "GUIDANCE_PATTERNS")
        # 2026-10-09: FULL tombstone — the 3 eighth-deletion survivors were
        # deleted under rule 10 once their own rows plus the 6 pin-phrasing
        # rows scored MATCH. partial is now False and literals covers all 21.
        assert guidance_entry.get("partial") is False
        assert (
            guidance_entry.get("literals") == 21
        ), "literals is the DELETED count, now the full original 21"
        assert set(guidance_entry.get("surviving_literals", {})) == set()
        discovery_entry = next(e for e in entries if e["list"] == "DISCOVERY_PATTERNS")
        assert discovery_entry.get("partial") is True
        assert (
            discovery_entry.get("literals") == 19
        ), "literals is the DELETED count, not the original 20"
        assert set(discovery_entry.get("surviving_literals", {})) == {
            r"\bneed\s*help\b",
        }
        trust_entry = next(e for e in entries if e["list"] == "TRUST_PATTERNS")
        assert trust_entry.get("partial") is True
        assert (
            trust_entry.get("literals") == 15
        ), "literals is the DELETED count, not the original 16"
        assert set(trust_entry.get("surviving_literals", {})) == {
            r"\bwhy can'?t you\b",
        }
        memory_entry = next(e for e in entries if e["list"] == "MEMORY_PATTERNS")
        assert memory_entry.get("partial") is True
        assert (
            memory_entry.get("literals") == 12
        ), "literals is the DELETED count, not the original 15"
        assert set(memory_entry.get("surviving_literals", {})) == {
            r"\b(my|our) (conversation )?history\b",
            r"\bsearch (my |our )?(conversation )?history\b",
            r"\bwhat (i|we) (said|talked|discussed)\b",
        }
        analysis_entry = next(e for e in entries if e["list"] == "ANALYSIS_PATTERNS")
        assert analysis_entry.get("partial") is True
        assert (
            analysis_entry.get("literals") == 12
        ), "literals is the DELETED count, not the original 16"
        assert set(analysis_entry.get("surviving_literals", {})) == {
            r"\bwhat.*obstacle\b",
            r"\bwhat'?s in the way\b",
            r"\banalyze.*(?:risk|impact|blocker|bottleneck)\b",
            r"\bimpact analysis\b",
        }
        contextual_entry = next(e for e in entries if e["list"] == "CONTEXTUAL_QUERY_PATTERNS")
        # 2026-10-10: #1973-shape restore of `\bneeds my attention\b` -> PARTIAL.
        assert contextual_entry.get("partial") is True
        assert contextual_entry.get("literals") == 12
        assert set(contextual_entry.get("surviving_literals", {})) == {
            r"\bneeds my attention\b",
        }
        reminder_entry = next(e for e in entries if e["list"] == "REMINDER_PATTERNS")
        # 2026-10-10: #1973-shape restore of `\bset\s+(?:a\s+)?reminder\b` -> PARTIAL.
        assert reminder_entry.get("partial") is True
        assert reminder_entry.get("literals") == 4
        assert set(reminder_entry.get("surviving_literals", {})) == {
            r"\bset\s+(?:a\s+)?reminder\b",
        }
        priority_entry = next(e for e in entries if e["list"] == "PRIORITY_PATTERNS")
        # 2026-10-11: `\\bwhere.*focus\\b` (the 10-10 restore) re-deleted under
        # misserved_at_deletion -> FULL tombstone again (47 of 47 literals).
        assert priority_entry.get("partial") is False
        assert priority_entry.get("literals") == 47
        assert set(priority_entry.get("surviving_literals", {})) == set()
        session_activity_entry = next(
            e for e in entries if e["list"] == "SESSION_ACTIVITY_QUERY_PATTERNS"
        )
        assert session_activity_entry.get("partial") is not True
        assert session_activity_entry.get("literals") == 6
        insight_pull_entry = next(e for e in entries if e["list"] == "INSIGHT_PULL_PATTERNS")
        assert insight_pull_entry.get("partial") is not True
        assert insight_pull_entry.get("literals") == 7
        assert (
            insight_pull_entry["known_reabsorptions"][
                "what insights do you have about my productivity"
            ]["resolved_by"]
            == "PRODUCTIVITY_QUERY_PATTERNS deletion 2026-10-03"
        )
        get_default_repo_entry = next(
            e for e in entries if e["list"] == "GET_DEFAULT_REPO_PATTERNS"
        )
        assert get_default_repo_entry.get("partial") is not True
        assert get_default_repo_entry.get("literals") == 5
        assert set(get_default_repo_entry.get("shadowed_literals", {})) == {
            r"\bwhat\s+default\s+repo(?:sitory)?\b",
        }
        productivity_entry = next(e for e in entries if e["list"] == "PRODUCTIVITY_QUERY_PATTERNS")
        assert productivity_entry.get("partial") is not True
        assert productivity_entry.get("literals") == 4
        assert (
            "what insights do you have about my productivity"
            in productivity_entry["misserved_at_deletion"]
        )
        local_git_status_entry = next(
            e for e in entries if e["list"] == "LOCAL_GIT_STATUS_PATTERNS"
        )
        assert local_git_status_entry.get("partial") is True
        assert (
            local_git_status_entry.get("literals") == 11
        ), "literals is the DELETED count, not the original 12"
        assert set(local_git_status_entry.get("surviving_literals", {})) == {
            r"\bbehind (?:main|origin|upstream|master)\b",
        }
        identity_entry = next(e for e in entries if e["list"] == "IDENTITY_PATTERNS")
        assert identity_entry.get("partial") is not True
        assert identity_entry.get("literals") == 6
        feature_info_entry = next(e for e in entries if e["list"] == "FEATURE_INFO_PATTERNS")
        assert feature_info_entry.get("partial") is not True
        assert feature_info_entry.get("literals") == 6
        stakeholder_update_entry = next(
            e for e in entries if e["list"] == "STAKEHOLDER_UPDATE_PATTERNS"
        )
        assert stakeholder_update_entry.get("partial") is True
        assert (
            stakeholder_update_entry.get("literals") == 3
        ), "literals is the DELETED count, not the original 4"
        assert set(stakeholder_update_entry.get("surviving_literals", {})) == {
            r"\bwrite\s+(?:me\s+)?(?:a|an)?\s*(?:\w+\s+){0,3}update\s+for\b",
        }
        repo_management_entry = next(e for e in entries if e["list"] == "REPO_MANAGEMENT_PATTERNS")
        assert repo_management_entry.get("partial") is True
        assert (
            repo_management_entry.get("literals") == 5
        ), "literals is the CUMULATIVE deleted count (5 first pass + 1 second pass - 1 #1973-shape restore), not the original 9"
        assert set(repo_management_entry.get("surviving_literals", {})) == {
            r"\blink\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+(?:to\s+)",
            r"\badd\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+to\s+",
            r"\bwhich\s+repos?\s+(?:are\s+)?(?:linked|connected)\b",
            r"\bconnect\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+(?:to\s+)",
        }
        provenance_entry = next(e for e in entries if e["list"] == "PROVENANCE_PATTERNS")
        assert provenance_entry.get("partial") is True
        assert (
            provenance_entry.get("literals") == 3
        ), "literals is the DELETED count, not the original 8"
        assert set(provenance_entry.get("surviving_literals", {})) == {
            r"\bwhere did (you get|that come from|you find)\b",
            r"\bhow did you know( about| that)?\b",
            r"\bwhy.* on (my|your|the) (list|radar|mind)\b",
            r"\bbased on what\b",
            r"\bwhat'?s that based on\b",
        }
        todo_complete_entry = next(e for e in entries if e["list"] == "TODO_COMPLETE_PATTERNS")
        assert todo_complete_entry.get("partial") is True
        assert (
            todo_complete_entry.get("literals") == 6
        ), "literals is the CUMULATIVE deleted count (2 first pass + 4 second pass), not the original 7"
        assert set(todo_complete_entry.get("surviving_literals", {})) == {
            r"\bmark\s+done\b",
        }
        portfolio_entry = next(e for e in entries if e["list"] == "PORTFOLIO_PATTERNS")
        assert portfolio_entry.get("partial") is True
        assert (
            portfolio_entry.get("literals") == 3
        ), "literals is the DELETED count (search 2026-10-09, show/list/view 2026-10-11, hide 2026-11-06), not the original 16"
        assert len(portfolio_entry.get("surviving_literals", {})) == 13

    def test_real_ledger_entries_pass_non_regression(self):
        """Every entry in the real (now non-empty) ledger passes
        non-regression: neither deleted list's claimed phrases is
        re-claimed by an UNDOCUMENTED surviving surface-1 list, and each is
        still a corpus row scoring MATCH, an agreeing REVIEW, or a
        live-MISMATCH (the router's own route is itself a live op) under
        the SAME --live categories the CALENDAR_QUERY_PATTERNS gate run
        used. This is the real deletion evidence, not the synthetic proof
        (TestNonRegressionMechanism, below) that the mechanism works."""
        entries = gate.load_deleted_pattern_lists()
        assert entries, "expected the seven real entries — ledger is empty"
        for entry in entries:
            ok, problems = gate.check_deleted_entry_non_regression(entry, cats=self._LIVE_CATS)
            assert ok, f"{entry.get('list')}: {problems}"

    def test_calendar_entry_fails_non_regression_without_the_live_flag(self):
        """The CALENDAR_QUERY_PATTERNS entry's 3 MISMATCH-but-live-route rows
        (1 unclaimed, 2 reclaimed-but-independently-reproved) genuinely
        NEED read_temporal in the live set — this is not a decorative
        parameter. Proven here so a future refactor that silently drops the
        cats threading is caught: the SAME entry that passes with
        ``_LIVE_CATS`` must fail without it."""
        entries = {e["list"]: e for e in gate.load_deleted_pattern_lists()}
        entry = entries["CALENDAR_QUERY_PATTERNS"]
        ok, problems = gate.check_deleted_entry_non_regression(entry)  # cats=None
        assert not ok
        # Was 3 when written; the mis-serve rule (same morning) resolved one
        # without the live set, and the 2026-10-02 MATCH-on-non-live rule
        # made EVERY MATCH row depend on the live set too (a MATCH is only
        # "the consult owns it" when the op is live — unknowable without the
        # flag). The property pinned is "needs the flag", not the count.
        assert len(problems) >= 1, problems
        assert all("live-set-unknown" in p for p in problems), problems

    def test_calendar_entry_known_reabsorptions_are_all_documented_disagreements(self):
        """#1595 Phase 3 third deletion's defining finding: TEMPORAL_PATTERNS
        reabsorbs 19 of CALENDAR_QUERY_PATTERNS' 49 claimed phrases as
        ``get_current_time`` — NONE of them agree with the ruled
        destination. Pinned so a future router/prompt change that makes one
        of these agree (or disagree differently) is visible, not silently
        absorbed into a passing suite."""
        entries = {e["list"]: e for e in gate.load_deleted_pattern_lists()}
        entry = entries["CALENDAR_QUERY_PATTERNS"]
        reabsorptions = entry["known_reabsorptions"]
        assert len(reabsorptions) == 19, sorted(reabsorptions)
        for phrase, info in reabsorptions.items():
            assert info["reclaimed_by"] == "TEMPORAL_PATTERNS", phrase
            assert info["claimed_action"] == "get_current_time", phrase
            assert info["agrees"] is False, phrase


class TestNonRegressionMechanism:
    """Proves check_deleted_entry_non_regression's TWO failure modes fire —
    against SYNTHETIC entries only. Never touches the real (empty) ledger."""

    def test_passes_for_a_phrase_still_matching_and_unclaimed(self):
        # "who am I?" is a real corpus row (IDENTITY, action:get_identity)
        # that scores MATCH in the 09-25 full report — and, measured
        # directly, is NOT claimed by IDENTITY_PATTERNS or any other
        # surface-1 list today (only its sibling "who are you?" is; a real
        # finding of the census, not a fixture artifact). It is therefore a
        # genuinely clean stand-in for "the deleted list's phrase is
        # unclaimed post-deletion and still scores MATCH".
        # 2026-10-02: under the MATCH-on-non-live rule a MATCH is "the consult
        # owns it" only for a LIVE op, so the stand-in must be a live one —
        # "what time is it?" (get_current_time, read_temporal, MATCH@0.99,
        # unclaimed since the TEMPORAL deletion) — checked WITH the live set.
        # "who am I?" (get_identity, a floor op) would now need a surface-2
        # probe, which is the rule working, not the fixture breaking.
        phrase = "what time is it?"
        assert (
            gate.claim_for_phrase(PreClassifier, phrase).pattern_list is None
        ), "test fixture assumption broke — pick another unclaimed live MATCH row"
        entry = {
            "list": "SYNTHETIC_NEVER_CLAIMED_LIST",
            "rows_claimed_at_deletion": [phrase],
        }
        ok, problems = gate.check_deleted_entry_non_regression(
            entry, cats=gate.CURRENT_LIVE_CATEGORIES
        )
        assert ok, problems

    def test_fails_when_phrase_is_claimed_by_a_surviving_list(self):
        # SET_DEFAULT_REPO_PATTERNS genuinely claims the #1606 plan-row
        # phrase below today (verified by the census — unaffected by any of
        # the six deletions; STATUS_PATTERNS/GUIDANCE_PATTERNS deliberately
        # NOT used here — both are the next two lists scheduled for
        # deletion in this epic, so a fixture built on either would just
        # break again next session). Naming that SAME list as the "deleted"
        # one in a synthetic entry must fail loud — the list obviously was
        # not deleted (it still claims), so a real deletion commit that
        # forgot to actually remove the list would be caught here. (Was
        # PRIORITY_PATTERNS/"what should I do next" before #1595 Phase 3's
        # sixth deletion emptied PRIORITY_PATTERNS itself, which broke this
        # fixture's own premise — the same shape TEMPORAL_PATTERNS'
        # deletion caused here before it, when this fixture was
        # TEMPORAL_PATTERNS/"when is my next meeting?".)
        # 2026-10-11 (#1977 step 1): the #1606 plan-row phrase this fixture used
        # ('please clear the reminders … - also, are you able to set my default
        # repo…') is now DECLINED at surface 1 (its clear-reminders clause is an
        # unclaimed leading clause), so it no longer claims. Swapped for a
        # single-clause floor-expected row PORTFOLIO_PATTERNS still claims
        # (ruled survivor #1933): claim manage_portfolio, row ruled floor, the
        # row's own verdict MATCH (ruled floor) — the same shape.
        phrase = "update my project name to Atlas"
        entry = {
            "list": "PORTFOLIO_PATTERNS",
            "rows_claimed_at_deletion": [phrase],
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)
        assert not ok
        assert any("claimed again by PORTFOLIO_PATTERNS" in p for p in problems)

    def test_restored_shape_passes_only_when_literal_is_a_recorded_survivor(self):
        """#1973-shape restore (2026-10-10): a `known_reabsorptions` record
        with ``restored: true`` is accepted only if its ``reclaiming_literal``
        is listed in the entry's ``surviving_literals`` (the restore is
        recorded, not silent). Synthetic entry on a row the PORTFOLIO edit
        survivor (#1933, RULED_SURVIVORS) really claims with a wrong op and a
        router that does not independently serve it; the same record WITHOUT
        the survivor listing must fail. (2026-10-11: re-pointed from the STATUS
        `upcoming milestones` restore, which was re-deleted.)"""
        phrase = "edit my project description"
        lit = r"\bedit\s+(?:my\s+)?(?:the\s+)?project\b"
        known = {
            phrase: {
                "reclaimed_by": "PORTFOLIO_PATTERNS",
                "reclaiming_literal": lit,
                "claimed_action": "manage_portfolio",
                "agrees": False,
                "restored": True,
            }
        }
        entry = {
            "list": "PORTFOLIO_PATTERNS",
            "rows_claimed_at_deletion": [phrase],
            "known_reabsorptions": known,
            "surviving_literals": {lit: [phrase]},
        }
        ok, problems = gate.check_deleted_entry_non_regression(
            entry, cats=gate.CURRENT_LIVE_CATEGORIES
        )
        assert ok, problems
        unrecorded = dict(entry, surviving_literals={})
        ok, problems = gate.check_deleted_entry_non_regression(
            unrecorded, cats=gate.CURRENT_LIVE_CATEGORIES
        )
        assert not ok
        assert any("claimed again by PORTFOLIO_PATTERNS" in p for p in problems)

    def test_fails_for_a_phrase_that_is_no_longer_a_corpus_row(self):
        entry = {
            "list": "SYNTHETIC_NEVER_CLAIMED_LIST",
            "rows_claimed_at_deletion": ["this phrase does not exist in the corpus, at all, ever"],
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)
        assert not ok
        assert any("no longer a corpus row" in p for p in problems)

    def test_fails_for_a_phrase_whose_router_verdict_is_not_match_or_agreeing_review(self):
        # "analyze the file I uploaded" is a real corpus row (QUERY,
        # action:analyze_data), unclaimed by any surface-1 list today, whose
        # router verdict in the 09-25 full report is MISMATCH
        # (analyze_document vs expected analyze_data). A synthetic entry
        # citing it as safely-deleted evidence must fail non-regression.
        assert (
            gate.claim_for_phrase(PreClassifier, "analyze the file I uploaded").pattern_list is None
        ), "test fixture assumption broke — pick another unclaimed MISMATCH row"
        entry = {
            "list": "SYNTHETIC_NEVER_CLAIMED_LIST",
            "rows_claimed_at_deletion": ["analyze the file I uploaded"],
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)
        assert not ok
        assert any("no longer MATCH or an agreeing REVIEW" in p for p in problems)

    def test_passes_for_an_unclaimed_floor_expected_phrase_that_matches(self):
        # #1595 Phase 3 third deletion (CALENDAR_QUERY_PATTERNS): a `floor`
        # corpus expectation scores MATCH when the router declines
        # (outcome in none/clarify) — scripts/inversion_phase1_shadow_score
        # .py's router_matches encodes this at SCORE time, so by the time
        # this phrase reaches check_deleted_entry_non_regression it is
        # already a MATCH row like any other; the unclaimed path's unified
        # row_disposition reuse passes it with ZERO need for cats or
        # expected_op_by_phrase (MATCH never consults either). "time spent
        # in meetings is high lately" is a real corpus row (CALENDAR,
        # expected: floor) confirmed unclaimed by any surviving surface-1
        # list post-CALENDAR_QUERY_PATTERNS-deletion.
        assert (
            gate.claim_for_phrase(
                PreClassifier, "time spent in meetings is high lately"
            ).pattern_list
            is None
        ), "test fixture assumption broke — pick another unclaimed floor row"
        entry = {
            "list": "SYNTHETIC_FLOOR_LIST",
            "rows_claimed_at_deletion": ["time spent in meetings is high lately"],
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)  # no cats needed
        assert ok, problems

    def test_passes_for_a_floor_expected_phrase_reclaimed_but_documented_disagreeing(self):
        # The companion shape: a floor/plan row a SURVIVING list now claims
        # (disagreeing — any real action disagrees with "floor"/"plan" by
        # construction, p0.same_operation(action, "floor"/"plan") is always
        # False). Documented via known_reabsorptions with explicit
        # "agrees": false, it must still pass IF the row's own frozen
        # router verdict is independently MATCH — SET_DEFAULT_REPO_PATTERNS'
        # #1606 two-op plan-row shape (expected: "plan"; SET_DEFAULT_REPO_
        # PATTERNS claims it as set_default_repo; the row itself scores
        # MATCH via the deposits-asserted PLAN[...] route, so no cats are
        # even needed here). STATUS_PATTERNS/GUIDANCE_PATTERNS deliberately
        # NOT used — both are the next two lists scheduled for deletion;
        # checked empirically (2026-10-02) that no other surviving list
        # claims ANY floor-expected corpus row today, so this "plan"-typed
        # row is the only non-STATUS/GUIDANCE example of this shape.
        # (Was PRIORITY_PATTERNS' "list priorities for the team" shape
        # before #1595 Phase 3's sixth deletion emptied PRIORITY_PATTERNS
        # itself and left that phrase genuinely unclaimed, breaking this
        # fixture's own premise — the SAME fixture-breakage shape
        # CALENDAR_QUERY_PATTERNS'/TEMPORAL_PATTERNS' own deletions caused
        # here before it, each time swapped to a still-claimed example.)
        # 2026-10-11 (#1977 step 1): the #1606 plan-row phrase this fixture used
        # ('please clear the reminders … - also, are you able to set my default
        # repo…') is now DECLINED at surface 1 (its clear-reminders clause is an
        # unclaimed leading clause), so it no longer claims. Swapped for a
        # single-clause floor-expected row PORTFOLIO_PATTERNS still claims
        # (ruled survivor #1933): claim manage_portfolio, row ruled floor, the
        # row's own verdict MATCH (ruled floor) — the same shape.
        phrase = "update my project name to Atlas"
        claim = gate.claim_for_phrase(PreClassifier, phrase)
        assert claim.pattern_list is not None, "test fixture assumption broke"
        entry = {
            "list": "SYNTHETIC_FLOOR_RECLAIMED_LIST",
            "rows_claimed_at_deletion": [phrase],
            "expected_op_by_phrase": {phrase: "plan"},
            "known_reabsorptions": {
                phrase: {
                    "reclaimed_by": claim.pattern_list,
                    "claimed_action": claim.action,
                    "agrees": False,
                }
            },
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)
        assert ok, problems

    def test_fails_for_an_undocumented_reclaim_even_when_independently_safe(self):
        # The SAME plan row as above, WITHOUT a known_reabsorptions entry.
        # The reclaim is a SURPRISE the ledger author never named — must
        # fail loud regardless of whether the underlying router evidence
        # happens to be fine (that is the whole point of requiring
        # documentation: catching the unexpected reclaim itself, not just
        # its eventual safety).
        # 2026-10-11 (#1977 step 1): the #1606 plan-row phrase this fixture used
        # ('please clear the reminders … - also, are you able to set my default
        # repo…') is now DECLINED at surface 1 (its clear-reminders clause is an
        # unclaimed leading clause), so it no longer claims. Swapped for a
        # single-clause floor-expected row PORTFOLIO_PATTERNS still claims
        # (ruled survivor #1933): claim manage_portfolio, row ruled floor, the
        # row's own verdict MATCH (ruled floor) — the same shape.
        phrase = "update my project name to Atlas"
        entry = {
            "list": "SYNTHETIC_UNDOCUMENTED_RECLAIM_LIST",
            "rows_claimed_at_deletion": [phrase],
            "expected_op_by_phrase": {phrase: "plan"},
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)
        assert not ok
        assert any("reabsorbed by a surviving pattern" in p for p in problems)

    def test_passes_for_a_surface2_verified_phrase_still_unclaimed(self):
        # #1595 Phase 3 sixth deletion's new shape: a FLOOR-destination row
        # whose own deleted pattern's claim AGREED with the ruling, but the
        # router MISMATCHED to a non-live op (ordinarily NOT OK — the
        # pattern was the live path). Arch's 2026-10-02 condition (d)
        # licenses it when a frozen surface-2 probe shows the LLM classifier
        # landing the phrase in the destination's own category on every
        # sample. "what are my focus areas this sprint" is a real corpus
        # row, genuinely unclaimed post-PRIORITY_PATTERNS-deletion (measured
        # — no surviving list reclaims it), whose frozen router verdict is
        # MISMATCH (route=get_contextual_guidance@0.72, below dispatch
        # threshold) — i.e. it would FAIL non-regression without the
        # surface2_verified_at_deletion documentation (proven by the
        # companion test below).
        phrase = "what are my focus areas this sprint"
        assert (
            gate.claim_for_phrase(PreClassifier, phrase).pattern_list is None
        ), "test fixture assumption broke — pick another unclaimed, surface-2-verified row"
        entry = {
            "list": "SYNTHETIC_SURFACE2_VERIFIED_LIST",
            "rows_claimed_at_deletion": [phrase],
            "expected_op_by_phrase": {phrase: "get_top_priority"},
            "surface2_verified_at_deletion": {
                phrase: {
                    "probe_report": "inversion-phase3-surface2-floor-probe-2026-10-02-n5-anthropic.md",
                    "samples": "5/5",
                    "served": "anthropic:claude-sonnet-4-6",
                }
            },
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)
        assert ok, problems

    def test_fails_for_the_same_phrase_without_the_surface2_documentation(self):
        # The SAME row as above, WITHOUT surface2_verified_at_deletion. The
        # MISMATCH-to-a-non-live-op verdict alone is not sufficient — the
        # probe proof must be named, not inferred.
        # 2026-10-02 (Lead): the re-proof now threads the phrase, so a frozen
        # probe on disk re-fires condition (d) at re-verification time — the
        # ledger key is documentation, the probe is the proof. To show the
        # documentation is not what passes the row, remove the probes: an
        # undocumented row then fails, a documented one still passes.
        phrase = "what are my focus areas this sprint"
        entry = {
            "list": "SYNTHETIC_SURFACE2_UNDOCUMENTED_LIST",
            "rows_claimed_at_deletion": [phrase],
            "expected_op_by_phrase": {phrase: "get_top_priority"},
        }
        import pytest as _pytest

        mp = _pytest.MonkeyPatch()
        try:
            mp.setattr(gate, "SURFACE2_FLOOR_PROBES", [])
            ok, problems = gate.check_deleted_entry_non_regression(entry)
            assert not ok
            assert any("no longer MATCH or an agreeing REVIEW" in p for p in problems)
            documented = dict(
                entry,
                surface2_verified_at_deletion={
                    phrase: {"probe_report": "x", "samples": "5/5", "served": "stub:model"}
                },
            )
            ok, problems = gate.check_deleted_entry_non_regression(documented)
            assert ok, problems
        finally:
            mp.undo()

    def test_documented_disagreeing_reclaim_needs_the_live_flag_when_the_row_is_mismatch(self):
        # A MISMATCH-but-live-route row (not a plain MATCH like the floor
        # cases above) genuinely needs cats to pass even when documented.
        # This fixture needs a phrase whose REAL corpus `expected` field is
        # NOT `action:`-shaped (REVIEW/floor/plan) — only then does
        # expected_op_for_phrase fall through to this entry's OWN synthetic
        # expected_op_by_phrase (rule 1 in that function's docstring always
        # prefers the real corpus row's own asserted `action:` expectation,
        # which would silently override anything synthesized here). Uses
        # IDENTITY_PATTERNS' "who are you?" (REVIEW-expected, claimed as
        # get_identity) purely as a stable, unrelated-to-#1595 REVIEW-shaped
        # carrier for the synthetic SYNTHETIC_MISMATCH_RECLAIM_LIST scenario
        # — the router verdict below is a full stub, so neither IDENTITY_
        # PATTERNS' real claim nor "who are you?"'s real router history
        # matters beyond "claimed, REVIEW-expected". (Previously CALENDAR_
        # QUERY_PATTERNS' "what is on my calendar" shape reclaimed by
        # TEMPORAL_PATTERNS, broken when #1595 Phase 3's fourth deletion
        # emptied TEMPORAL_PATTERNS and left that phrase unclaimed; then
        # STATUS_PATTERNS' "give me a project status report" shape, broken
        # when the seventh deletion (2026-10-02, PARTIAL) deleted its
        # claiming literal \bstatus report\b; a same-day STATUS_PATTERNS
        # replacement, "can you summarize my current work", broke
        # IMMEDIATELY on first use — that phrase's real corpus `expected` is
        # itself `action:get_project_status`, so rule 1 made target_op equal
        # the real claim's own action and the reclaim always "agreed",
        # never exercising the disagreeing-but-live-proved-safe branch this
        # test exists to pin. Picking a REVIEW-expected carrier phrase
        # sidesteps that trap structurally, not by coincidence.)
        # #1595 Phase 3, rule-10-licensed deletion (2026-10-09): swapped from
        # "who are you?"/IDENTITY_PATTERNS — IDENTITY_PATTERNS is now fully
        # tombstoned (this list's own deletion this session), so it can no
        # longer serve as a stable REVIEW-expected carrier. "why can't you
        # create issues?" / TRUST_PATTERNS is outside this session's touch
        # set (TRUST_PATTERNS' own one load-bearing survivor, landed
        # 2026-10-03) and is REVIEW-expected, claimed as explain_trust —
        # same carrier shape the docstring above requires.
        phrase = "why can't you create issues?"
        claim = gate.claim_for_phrase(PreClassifier, phrase)
        assert claim.pattern_list == "TRUST_PATTERNS", "test fixture assumption broke"
        entry = {
            "list": "SYNTHETIC_MISMATCH_RECLAIM_LIST",
            "rows_claimed_at_deletion": [phrase],
            "expected_op_by_phrase": {phrase: "update_issue"},
            "known_reabsorptions": {
                phrase: {
                    "reclaimed_by": "TRUST_PATTERNS",
                    "claimed_action": "explain_trust",
                    "agrees": False,
                }
            },
        }
        # The router verdict is a full stub: MISMATCH, route
        # generate_report@0.92 (live only via the read_referent group). The
        # claim side stays real (TRUST_PATTERNS really does claim the
        # phrase as explain_trust); only the router is synthesized, because
        # this test is about the MECHANISM, not any phrase's live verdict.

        class _StubReports:
            def lookup(self, phrase_, category_):
                return gate.RouterLookup(
                    route="generate_report", conf=0.92, verdict="MISMATCH", source_table="stub"
                )

        ok_without, problems_without = gate.check_deleted_entry_non_regression(
            entry, reports=_StubReports()
        )
        assert not ok_without, problems_without

        ok_with, problems_with = gate.check_deleted_entry_non_regression(
            entry, cats=frozenset({"READ_REFERENT"}), reports=_StubReports()
        )
        assert ok_with, problems_with


# ── (c) REPO_MANAGEMENT_PATTERNS against the frozen reports — print it,
#        don't pin GO/NO-GO as a fact of the world ─────────────────────────


class TestPriorityPatternsVerdictIsReported:
    """Exercises the SAME verdict-reporting mechanism the five deletion
    sessions each ran by hand before their own list's deletion — originally
    pinned against TEMPORAL_PATTERNS as a stable, many-rows example, then
    PRIORITY_PATTERNS after TEMPORAL_PATTERNS' own fourth deletion. #1595
    Phase 3's sixth deletion emptied PRIORITY_PATTERNS itself (it now claims
    ZERO corpus rows — "NO ROWS" in the `--all` census, not GO/NO-GO), which
    broke this class's own fixture premise a second time. Swapped to
    REPO_MANAGEMENT_PATTERNS (still live, 2 claimed rows as of 2026-10-02 —
    STATUS_PATTERNS/GUIDANCE_PATTERNS deliberately NOT used, both being the
    next two lists scheduled for deletion in this epic) rather than deleted
    — same idiom as every other pin swap in this deletion series. Class name
    kept (not renamed per-list) since it is cited by file path elsewhere;
    the docstring is the source of truth for which list it currently
    exercises."""

    def test_returns_a_verdict_with_named_rows(self, capsys):
        """Runs the real census (real corpus, real pre-classifier, the real
        frozen router reports — no LLM call anywhere) and asserts only that
        REPO_MANAGEMENT_PATTERNS gets a verdict backed by named rows.
        Whether that verdict is GO or NO-GO is data, printed for the test
        log, never asserted as a fixed fact — the router reports (and
        therefore the verdict) can change out from under this test on a
        future re-score, and pinning GO/NO-GO here would silently start
        lying the day that happens."""
        _records, by_list = gate.build_census(cats=None)
        lv = by_list.get("REPO_MANAGEMENT_PATTERNS")
        assert lv is not None, "REPO_MANAGEMENT_PATTERNS must appear in the census"
        assert len(lv.rows) > 0, "REPO_MANAGEMENT_PATTERNS must claim at least one corpus row"

        verdict = "GO" if lv.deletable else "NO-GO"
        print(f"\nREPO_MANAGEMENT_PATTERNS verdict (frozen reports): {verdict}")
        print(f"literals: {lv.literal_count}  rows claimed: {len(lv.rows)}")
        for rec in lv.rows:
            mark = "OK" if rec.row_ok else "FAIL"
            print(f"  [{mark}] {rec.phrase!r} -> {rec.reason}")

        # The only pinned facts: every claimed row is NAMED (phrase is
        # non-empty) and carries a reason string (never silently blank) —
        # the verdict itself is read, not asserted.
        for rec in lv.rows:
            assert rec.phrase, "every row backing the verdict must be named"
            assert rec.reason, f"{rec.phrase!r} has no reason recorded"
        assert verdict in ("GO", "NO-GO")

    def test_temporal_patterns_now_claims_zero_rows(self):
        """#1595 Phase 3 fourth deletion: TEMPORAL_PATTERNS is tombstoned —
        pins the post-deletion state directly rather than leaving it as an
        implicit consequence of the ledger entry alone."""
        _records, by_list = gate.build_census(cats=None)
        lv = by_list.get("TEMPORAL_PATTERNS")
        assert (
            lv is not None
        ), "TEMPORAL_PATTERNS must still appear in the census (0 rows, not absent)"
        assert len(lv.rows) == 0
        assert lv.deletable is False, "an empty list reports NO ROWS, not GO"

    def test_priority_patterns_now_claims_zero_rows(self):
        """#1595 Phase 3 sixth deletion: PRIORITY_PATTERNS is tombstoned —
        pins the post-deletion state directly rather than leaving it as an
        implicit consequence of the ledger entry alone (same idiom as
        test_temporal_patterns_now_claims_zero_rows above).

        2026-10-10 (#1973-shape restore, Lead) put `\\bwhere.*focus\\b` back;
        2026-10-11 it is re-deleted under misserved_at_deletion (CXO withdrew the
        survivor, Arch: the restore restored nothing), so the list claims no rows."""
        _records, by_list = gate.build_census(cats=None)
        lv = by_list.get("PRIORITY_PATTERNS")
        assert lv is not None, "PRIORITY_PATTERNS must still appear in the census"
        # 2026-10-11: re-deleted under misserved_at_deletion (CXO withdrew the survivor;
        # Arch: the restore restored nothing) -> 0 rows again.
        assert len(lv.rows) == 0, [r.phrase for r in lv.rows]

    @pytest.mark.asyncio
    async def test_where_focus_today_declines_and_falls_to_the_floor(self, monkeypatch):
        """2026-10-11 (#1595): the `\\bwhere.*focus\\b` literal is gone, so surface 1
        declines "where should my focus be today" (it has a corpus row). The router
        names get_top_priority @0.95 (the SERVED answer; attention_query is the
        ruling, so the row is a known miss against the 10-10 week_calendar landing,
        ledger: misserved_at_deletion). get_top_priority is a floor-disposition op
        with no rail entry, so the live consult cannot dispatch it (an Intent with
        that action is never returned); it declines and the turn falls to the floor
        (surface 2), where PRIORITY lands get_top_priority. Router stubbed, no LLM."""
        from types import SimpleNamespace

        from services.intent_service import inversion_live
        from services.intent_service.pre_classifier import PreClassifier
        from services.intent_service.workflow_entries import register_default_workflows
        from tests.unit.services.intent_service._inversion_pin_helper import (
            stub_router_operation,
        )

        phrase = "where should my focus be today"
        assert r"\bwhere.*focus\b" not in PreClassifier.PRIORITY_PATTERNS
        assert PreClassifier.pre_classify(phrase) is None
        monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "read_floor")
        stub_router_operation(monkeypatch, "get_top_priority", confidence=0.95)
        register_default_workflows()
        intent = await inversion_live.consult_inversion_live(
            phrase,
            session_id=None,
            user_id=None,
            intent_service=SimpleNamespace(intent_classifier=None),
        )
        assert intent is None, intent

    def test_status_patterns_now_claims_four_rows(self):
        """#1595 Phase 3 seventh deletion, the FIRST PARTIAL one:
        STATUS_PATTERNS keeps exactly its 4 load-bearing survivor literals
        (\\bnext milestone\\b, \\bcurrent work\\b, \\bproject overview\\b,
        \\bproject landscape\\b) — unlike a full tombstone (0 rows), a
        partial deletion's list still claims rows: exactly the 4 the
        survivors own. All 4 are [FAIL] under THIS gate run's --live set
        (each is a MATCH on a non-live op the surface-2 probe doesn't cover
        on every sample) — that is WHY they survive, not a regression."""
        cats = gate.CURRENT_LIVE_CATEGORIES
        _records, by_list = gate.build_census(cats=cats)
        lv = by_list.get("STATUS_PATTERNS")
        assert lv is not None, "STATUS_PATTERNS must still appear in the census"
        # 2026-10-10: the two #1973-shape restores (`\\bupcoming milestones?\\b`,
        # `\\bstatus report\\b`) add their own rows plus "give me a project status
        # report" (collateral of `\\bstatus report\\b`): 7 rows.
        # 2026-10-11: `project landscape` and `upcoming milestones?` deleted again
        # (their two rows leave the census): 5 rows.
        assert len(lv.rows) == 5, [r.phrase for r in lv.rows]
        assert {r.phrase for r in lv.rows} == {
            "give me a project status report",
            "I need a status report",
            "any update on the next milestone",
            "can you summarize my current work",
            "give me a project overview",
        }
        # 2026-10-10: the week_calendar full run (577, wired into
        # PHASE3_REPORTS) re-scored "what's the project landscape" as
        # MISMATCH-but-the-router's-own-route-is-live (the consult owns it),
        # so that ONE row now passes; the other 3 still FAIL. It is NOT
        # deleted here (not in the six-restore brief; flagged to Lead).
        # 2026-10-29 (2195): get_project_status gained its READ WorkflowEntry
        # (read_floor_2, flip_group STATUS, STATUS live). Before it, the gate said
        # "not-live (no WorkflowEntry)" for every row expecting that op, so 3 rows
        # failed. Now the live consult can serve the op by name (resolve_live_match:
        # "live via group"), so they credit: 'I need a status report' (MISMATCH whose
        # router route is a live op), 'can you summarize my current work' and 'give me
        # a project overview' (MATCH, live via group). The sub-threshold rule still
        # applies in every arm (_sub_threshold), so a known score under 0.8 would fail
        # the row; the one row at 0.72 ('any update on the next milestone') still does.
        ok_phrases = {r.phrase for r in lv.rows if r.row_ok}
        assert ok_phrases == {
            "give me a project status report",
            "I need a status report",
            "can you summarize my current work",
            "give me a project overview",
        }, ok_phrases
        assert lv.deletable is False, "a list with any FAIL row is NO-GO, not GO"

    def test_guidance_patterns_now_claims_zero_rows(self):
        """#1595 Phase 3, rule-10-licensed FULL deletion (2026-10-09):
        GUIDANCE_PATTERNS' 3 eighth-deletion survivors (\\bsetup.*projects?\\b,
        \\bset up.*projects?\\b, \\bset up.*portfolio\\b) are tombstoned —
        pins the post-deletion state directly rather than leaving it as an
        implicit consequence of the ledger entry alone (same idiom as
        test_temporal_patterns_now_claims_zero_rows above). The 3 own rows
        plus the 6 rule-10 pin-phrasing rows (source phase3-rule10-guidance/)
        all scored MATCH get_contextual_guidance once deposited and rescored
        — see the ledger's updated GUIDANCE_PATTERNS entry — licensing the
        full tombstone; with the class attribute empty, the list claims
        nothing."""
        _records, by_list = gate.build_census(cats=None)
        lv = by_list.get("GUIDANCE_PATTERNS")
        assert (
            lv is not None
        ), "GUIDANCE_PATTERNS must still appear in the census (0 rows, not absent)"
        assert len(lv.rows) == 0
        assert lv.deletable is False, "an empty list reports NO ROWS, not GO"

    def test_discovery_patterns_now_claims_one_row(self):
        """#1595 Phase 3 ninth deletion, the THIRD PARTIAL one:
        DISCOVERY_PATTERNS keeps exactly its 1 load-bearing survivor literal
        (\\bneed\\s*help\\b) — unlike a full tombstone (0 rows), a partial
        deletion's list still claims rows: exactly the 1 the survivor owns.
        That 1 row is [FAIL] under THIS gate run's --live set (a MISMATCH
        where the router declines with CLARIFY@0.6 and a frozen N=10
        surface-2 probe shows the LLM classifier landing get_capabilities
        0/10 samples) — that is WHY it survives, not a regression."""
        cats = gate.CURRENT_LIVE_CATEGORIES
        _records, by_list = gate.build_census(cats=cats)
        lv = by_list.get("DISCOVERY_PATTERNS")
        assert lv is not None, "DISCOVERY_PATTERNS must still appear in the census"
        assert len(lv.rows) == 1, [r.phrase for r in lv.rows]
        assert {r.phrase for r in lv.rows} == {
            "I need help understanding something",
        }
        assert all(
            not r.row_ok for r in lv.rows
        ), "the 1 row is the FAIL row that keeps the literal"
        assert lv.deletable is False, "a list with any FAIL row is NO-GO, not GO"

    def test_trust_patterns_now_claims_one_row(self):
        """#1595 Phase 3 tenth deletion, the FOURTH PARTIAL one:
        TRUST_PATTERNS keeps exactly its 1 load-bearing survivor literal
        (\\bwhy can'?t you\\b) — unlike a full tombstone (0 rows), a partial
        deletion's list still claims rows: exactly the 1 the survivor owns.
        That 1 row is [FAIL] under THIS gate run's --live set (a
        REVIEW-disagrees row: the router names get_capabilities@0.9, a live
        op, but the expected destination is REVIEW/not-action-shaped) —
        that is WHY it survives, not a regression."""
        cats = gate.CURRENT_LIVE_CATEGORIES
        _records, by_list = gate.build_census(cats=cats)
        lv = by_list.get("TRUST_PATTERNS")
        assert lv is not None, "TRUST_PATTERNS must still appear in the census"
        assert len(lv.rows) == 1, [r.phrase for r in lv.rows]
        assert {r.phrase for r in lv.rows} == {
            "why can't you create issues?",
        }
        assert all(
            not r.row_ok for r in lv.rows
        ), "the 1 row is the FAIL row that keeps the literal"
        assert lv.deletable is False, "a list with any FAIL row is NO-GO, not GO"

    def test_memory_patterns_now_claims_four_rows(self):
        """#1595 Phase 3 eleventh deletion, the FIFTH PARTIAL one:
        MEMORY_PATTERNS keeps exactly its 3 load-bearing survivor literals
        (\\b(my|our) (conversation )?history\\b, \\bsearch (my |our )?
        (conversation )?history\\b, \\bwhat (i|we) (said|talked|discussed)\\b)
        — unlike a full tombstone (0 rows), a partial deletion's list still
        claims rows: the 3 the survivors own, PLUS 1 reabsorbed row ("can
        you show my conversation history", formerly claimed by the deleted
        \\b(show|view|see) ... history\\b literal, now reclaimed by the
        surviving \\b(my|our) (conversation )?history\\b literal — an
        AGREEING reabsorption, see known_reabsorptions on the ledger entry).
        The 3 survivor rows are [FAIL] under THIS gate run's --live set
        (each has no live fallback naming the same op) — that is WHY they
        survive; the 1 reabsorbed row is [OK] (a plain live MATCH) — it was
        never load-bearing for the deletion, it just happens to still be
        claimed by a different (surviving) literal now."""
        cats = gate.CURRENT_LIVE_CATEGORIES
        _records, by_list = gate.build_census(cats=cats)
        lv = by_list.get("MEMORY_PATTERNS")
        assert lv is not None, "MEMORY_PATTERNS must still appear in the census"
        assert len(lv.rows) == 4, [r.phrase for r in lv.rows]
        assert {r.phrase for r in lv.rows} == {
            "our history together has been good",
            "search history for that conversation topic",
            "what we discussed yesterday was helpful",
            "can you show my conversation history",
        }
        failing = {r.phrase for r in lv.rows if not r.row_ok}
        assert failing == {
            "our history together has been good",
            "search history for that conversation topic",
            "what we discussed yesterday was helpful",
        }, "exactly the 3 survivor rows are FAIL; the reabsorbed row is OK"
        assert lv.deletable is False, "a list with any FAIL row is NO-GO, not GO"

    def test_analysis_patterns_now_claims_four_rows(self):
        """#1595 Phase 3 twelfth deletion, the SIXTH PARTIAL one:
        ANALYSIS_PATTERNS keeps exactly its 4 load-bearing survivor literals
        (\\bwhat.*obstacle\\b, \\bwhat'?s in the way\\b,
        \\banalyze.*(?:risk|impact|blocker|bottleneck)\\b,
        \\bimpact analysis\\b) — unlike a full tombstone (0 rows), a partial
        deletion's list still claims rows: exactly the 4 the survivors own.
        Unlike MEMORY_PATTERNS' eleventh deletion, there is NO reabsorbed row
        here — post-deletion, all 12 deleted-literal phrases were verified
        genuinely UNCLAIMED (known_reabsorptions is empty on this ledger
        entry), so the census count stays exactly 4. All 4 rows are [FAIL]
        under THIS gate run's --live set (each is a MISMATCH where the
        router declines with CLARIFY@0.4 and the pattern is the only live
        path) — that is WHY they survive, not a regression."""
        cats = gate.CURRENT_LIVE_CATEGORIES
        _records, by_list = gate.build_census(cats=cats)
        lv = by_list.get("ANALYSIS_PATTERNS")
        assert lv is not None, "ANALYSIS_PATTERNS must still appear in the census"
        assert len(lv.rows) == 4, [r.phrase for r in lv.rows]
        assert {r.phrase for r in lv.rows} == {
            "what's the main obstacle here",
            "what's in the way of finishing this",
            "let's analyze the risk here",
            "can you run an impact analysis on this change",
        }
        assert all(
            not r.row_ok for r in lv.rows
        ), "all 4 rows are the FAIL rows that keep the literal"
        assert lv.deletable is False, "a list with any FAIL row is NO-GO, not GO"


# ── router-report parsers (route column, REVIEW table) ─────────────────────


class TestReportParsers:
    def test_parse_asserted_rows_retains_route(self):
        rows = gate.parse_asserted_rows(gate.FULL_REPORT)
        assert rows, "must parse at least one asserted row"
        sample = next(r for r in rows if r["phrase"] == "who am I?")
        assert sample["route"] == "get_identity"
        assert sample["conf"] == 1.0
        assert sample["verdict"] == "MATCH"

    def test_parse_review_rows(self):
        rows = gate.parse_review_rows(gate.FULL_REPORT)
        assert rows, "must parse at least one REVIEW row"
        sample = next(r for r in rows if r["phrase"] == "what reminders do I have?")
        assert sample["route"] == "list_reminders_query"
        assert sample["conf"] == 1.0

    def test_temporal_rescore_overrides_full_report_for_temporal_category(self):
        """The documented precedence: 'what's on my calendar today?' is
        MISMATCH in the full 09-25 report (week_calendar vs expected
        meeting_time) but MATCH in the same-day temporal re-score (after the
        registry-description sharpening). The gate's lookup must return the
        re-score's MATCH for this TEMPORAL-category row."""
        reports = gate.RouterReports(gate.FULL_REPORT, gate.TEMPORAL_RESCORE_REPORT)
        full_hit = reports._find(
            gate.p1._norm_phrase("what's on my calendar today?"), reports._full_asserted_by_norm
        )
        assert full_hit is not None and full_hit["verdict"] == "MISMATCH"

        lookup = reports.lookup("what's on my calendar today?", "TEMPORAL")
        assert lookup.verdict == "MATCH", "temporal re-score must override the full run"
        assert lookup.source_table == "temporal-rescore-asserted"

    def test_non_temporal_category_never_consults_temporal_rescore(self):
        reports = gate.RouterReports(gate.FULL_REPORT, gate.TEMPORAL_RESCORE_REPORT)
        lookup = reports.lookup("who am I?", "IDENTITY")
        assert lookup.source_table == "full-asserted"


# ── live-set resolution (condition (c)) ─────────────────────────────────────


class TestLiveSetResolution:
    def test_unknown_when_unset_and_no_override(self, monkeypatch):
        monkeypatch.delenv("PIPER_INVERSION_LIVE_CATEGORIES", raising=False)
        cats, source = gate.live_set(explicit=None)
        assert cats is None
        assert source == "unknown"

    def test_explicit_override_wins(self, monkeypatch):
        monkeypatch.setenv("PIPER_INVERSION_LIVE_CATEGORIES", "read_status")
        cats, source = gate.live_set(explicit="create_todo,create_reminder")
        assert cats == {"CREATE_TODO", "CREATE_REMINDER"}
        assert source == "--live"

    def test_condition_c_false_when_live_set_unknown(self):
        ok, reason = gate.expected_action_is_live("action:create_todo", cats=None)
        assert ok is False
        assert reason == "live-set-unknown"

    def test_condition_c_false_for_non_action_expected(self):
        ok, reason = gate.expected_action_is_live("category:STATUS", cats=frozenset({"QUERY"}))
        assert ok is False
        assert reason == "expected-not-action-shaped"

    def test_condition_c_true_when_action_is_live_by_operation_name(self):
        ok, reason = gate.expected_action_is_live(
            "action:create_todo", cats=frozenset({"CREATE_TODO"})
        )
        assert ok is True
        assert "live via" in reason


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))


class TestLiveMeansDispatchable:
    """Arch's 2026-10-01 ruling: the gate's "live" must mean what production
    means — a rail key (WorkflowEntry) that passes the #1677 effect guard AND
    matches the flag. A name that only matches the flag (op / group /
    category) but has no WorkflowEntry can never be served by the live
    consult, so the gate must read NOT-live for it even when the operator
    passes its own name as a token. Latent false GO before this pin."""

    def test_floor_routed_canonical_is_not_live_even_when_named_in_the_flag(self):
        # #1595 Phase 3 (2026-10-01): get_current_time now HAS a rail entry
        # (Arch's ruling, workflow_entries.py get_current_time_entry,
        # flip_group read_temporal) — swapped to explain_suggestion
        # (PROVENANCE, CANONICAL disposition, no WorkflowEntry) per this
        # test's own original instruction: the property pinned is "a
        # floor-routed canonical with no rail entry is not live", not this
        # specific example. explain_suggestion verified still rail-free
        # 2026-10-01 (same session that added get_current_time's entry).
        #
        # #1595 Phase 3 (2026-10-04, Arch's ruling section 3 "Two 'CANONICAL
        # writes' are reads"): explain_suggestion ITSELF gained a
        # read_canonical rail entry in this build, so swapped again to
        # manage_portfolio (PORTFOLIO, CANONICAL disposition, no
        # WorkflowEntry — confirmed rail-free this session;
        # `"manage_portfolio" in get_action_workflows()` is False). Same
        # property, same stand-in-swap shape as the first swap above.
        from services.intent_service.workflow_dispatcher import get_action_workflows
        from services.intent_service.workflow_entries import register_default_workflows

        register_default_workflows()
        assert get_action_workflows().get("manage_portfolio") is None, (
            "manage_portfolio now has a rail entry — pick another floor-routed canonical "
            "for this pin rather than deleting it"
        )
        ok, reason = gate.expected_action_is_live(
            "action:manage_portfolio",
            frozenset({"MANAGE_PORTFOLIO", "PORTFOLIO", "READ_TEMPORAL"}),
        )
        assert ok is False
        assert "no WorkflowEntry" in reason

    def test_rail_key_in_a_live_group_is_live(self):
        ok, reason = gate.expected_action_is_live(
            "action:meeting_time", frozenset({"READ_TEMPORAL"})
        )
        assert ok is True, reason
        assert reason.startswith("live via")


class TestMismatchRowRuleMeasuresTheRouterNotTheDestination:
    """2026-10-01: a MISMATCH row is safe to delete only when the ROUTER's own
    answer is a live operation (the consult already owns the phrase). When the
    router declined (NONE/CLARIFY/REFUSED) the consult stands down and the
    pattern IS the live path, so deletion changes behaviour. The old rule
    checked whether the EXPECTED action was live — the wrong object. Pinned
    on synthetic rows through the factored row_disposition(), so the pin does
    not depend on the census happening to contain a broken row."""

    LIVE = frozenset({"READ_TEMPORAL", "READ_STATUS"})
    CLAIM = gate.ClaimResult(
        pattern_list="CALENDAR_QUERY_PATTERNS",
        action="week_calendar",
        category="QUERY",
        entry_surface="pre_classify",
    )

    def _router(self, route, verdict):
        return gate.RouterLookup(route=route, conf=0.85, verdict=verdict, source_table="synthetic")

    def test_router_declined_mismatch_is_not_ok_even_when_the_expected_action_is_live(self):
        for route in ("NONE", "CLARIFY", "REFUSED"):
            ok, reason = gate.row_disposition(
                self.CLAIM, self._router(route, "MISMATCH"), "action:week_calendar", self.LIVE
            )
            assert ok is False, (route, reason)
            assert "the pattern is the live path" in reason

    def test_router_answered_with_a_live_op_mismatch_is_ok(self):
        ok, reason = gate.row_disposition(
            self.CLAIM, self._router("meeting_time", "MISMATCH"), "action:week_calendar", self.LIVE
        )
        assert ok is True, reason
        assert "the consult owns this phrase" in reason

    def test_router_answered_with_a_live_op_below_dispatch_threshold_is_not_ok(self):
        # 2026-10-01: STATUS score — "show today's assignments" → meeting_time
        # @0.6. meeting_time is live, but production dispatches only at
        # >= live_min_confidence() (0.8); below it the consult stands down and
        # the pattern is still the live path.
        low = gate.RouterLookup(
            route="meeting_time", conf=0.6, verdict="MISMATCH", source_table="synthetic"
        )
        ok, reason = gate.row_disposition(self.CLAIM, low, "action:week_calendar", self.LIVE)
        assert ok is False, reason
        assert "dispatch threshold" in reason
        # And with no confidence recorded at all, the same stand-down applies.
        none_conf = gate.RouterLookup(
            route="meeting_time", conf=None, verdict="MISMATCH", source_table="synthetic"
        )
        ok, reason = gate.row_disposition(self.CLAIM, none_conf, "action:week_calendar", self.LIVE)
        assert ok is False, reason

    def test_router_answered_with_a_not_live_op_mismatch_is_not_ok(self):
        # get_top_priority has no live group in this flag set.
        ok, reason = gate.row_disposition(
            self.CLAIM,
            self._router("get_top_priority", "MISMATCH"),
            "action:week_calendar",
            self.LIVE,
        )
        assert ok is False, reason

    def test_unscored_rows_are_never_ok(self):
        ok, reason = gate.row_disposition(
            self.CLAIM, self._router(None, "UNSCORED"), "action:week_calendar", self.LIVE
        )
        assert ok is False
        assert "UNSCORED" in reason

    def test_match_is_ok(self):
        ok, _ = gate.row_disposition(
            self.CLAIM, self._router("week_calendar", "MATCH"), "action:week_calendar", self.LIVE
        )
        assert ok is True

    def test_router_declined_but_pattern_misserves_the_row_with_no_probe_is_not_credited(self):
        # #1933: the mis-serve credit's premise -- "deleting cannot make the
        # fallback worse" -- requires surface-2 EVIDENCE that the fallback
        # isn't itself worse (a WRITE/DESTRUCTIVE mis-route). No phrase
        # threaded (the pre-#1933 call shape) means no probe lookup is even
        # possible: NOT credited, named honestly rather than assumed safe.
        claim = gate.ClaimResult(
            pattern_list="TEMPORAL_PATTERNS",
            action="get_current_time",
            category="TEMPORAL",
            entry_surface="pre_classify",
        )
        ok, reason = gate.row_disposition(
            claim, self._router("CLARIFY", "MISMATCH"), "action:week_calendar", self.LIVE
        )
        assert ok is False, reason
        assert "mis-serves this row" in reason
        assert "no phrase threaded" in reason

    def test_router_declined_but_pattern_misserves_the_row_is_credited_when_surface2_is_safe(
        self, tmp_path, monkeypatch
    ):
        # Same mis-serve shape, now WITH a frozen surface-2 probe threaded,
        # and every sample lands on a non-rail (unregistered) action -- the
        # fallback genuinely cannot be made worse. Credited.
        claim = gate.ClaimResult(
            pattern_list="TEMPORAL_PATTERNS",
            action="get_current_time",
            category="TEMPORAL",
            entry_surface="pre_classify",
        )
        phrase = "pull up my calendar"
        rows = [
            {
                "phrase": phrase,
                "sample": n,
                "category": "TEMPORAL",
                "action": "week_calendar",
                "confidence": 0.7,
            }
            for n in (1, 2, 3)
        ]
        monkeypatch.setattr(gate, "SURFACE2_FLOOR_PROBES", [_write_probe_file(tmp_path, rows)])
        ok, reason = gate.row_disposition(
            claim,
            self._router("CLARIFY", "MISMATCH"),
            "action:week_calendar",
            self.LIVE,
            phrase=phrase,
        )
        assert ok is True, reason
        assert "mis-serves this row" in reason
        assert "no WRITE/DESTRUCTIVE op" in reason

    def test_router_declined_but_pattern_misserves_the_row_is_not_credited_when_surface2_lands_a_write_op(
        self, tmp_path, monkeypatch
    ):
        # #1933's defining counter-example shape: surface 2 lands a
        # REGISTERED WRITE rail op (update_document_query) on every sample.
        # The fallback would be WORSE than the pattern's own wrong answer --
        # NOT credited, and the reason names the WRITE op.
        claim = gate.ClaimResult(
            pattern_list="TEMPORAL_PATTERNS",
            action="get_current_time",
            category="TEMPORAL",
            entry_surface="pre_classify",
        )
        phrase = "pull up my calendar"
        rows = [
            {
                "phrase": phrase,
                "sample": n,
                "category": "EXECUTION",
                "action": "update_document_query",
                "confidence": 0.9,
            }
            for n in (1, 2, 3)
        ]
        monkeypatch.setattr(gate, "SURFACE2_FLOOR_PROBES", [_write_probe_file(tmp_path, rows)])
        ok, reason = gate.row_disposition(
            claim,
            self._router("CLARIFY", "MISMATCH"),
            "action:week_calendar",
            self.LIVE,
            phrase=phrase,
        )
        assert ok is False, reason
        assert "WRITE/DESTRUCTIVE" in reason
        assert "update_document_query" in reason

    def test_router_declined_and_pattern_serves_the_row_right_is_still_not_ok(self):
        # Same decline, but the claim AGREES with the ruling: the pattern is
        # the live path and correct — keep it.
        ok, reason = gate.row_disposition(
            self.CLAIM, self._router("CLARIFY", "MISMATCH"), "action:week_calendar", self.LIVE
        )
        assert ok is False, reason


# ── #1933 — the MATCH-arm's mis-serve credit needs the SAME surface-2 gate
#        the MISMATCH-arm pins above exercise ──────────────────────────────


class TestMatchArmMisserveCreditRequiresSurface2Safety:
    """row_disposition's MATCH-verdict branch has its OWN "MATCH on a
    non-live op, and the pattern mis-serves this row" credit (distinct code
    path from the MISMATCH-arm one TestMismatchRowRuleMeasuresTheRouterNot
    TheDestination pins) — #1933 requires the same surface-2 gate on it.
    Synthetic rows; mirrors that class's shape for this branch."""

    LIVE = frozenset({"READ_TEMPORAL", "READ_STATUS"})

    def _router(self, route, verdict, conf=0.95):
        return gate.RouterLookup(route=route, conf=conf, verdict=verdict, source_table="synthetic")

    def test_match_on_non_live_op_mis_serve_with_no_probe_is_not_credited(self):
        # STATUS_PATTERNS-shaped claim (the real pre-deletion shape, per the
        # ledger's own misserved_at_deletion note): claims get_project_status
        # for a row ruled manage_portfolio; the router independently MATCHes
        # manage_portfolio (a non-live, unregistered op). No phrase threaded
        # -> no probe lookup possible -> NOT credited.
        claim = gate.ClaimResult(
            pattern_list="STATUS_PATTERNS",
            action="get_project_status",
            category="STATUS",
            entry_surface="pre_classify",
        )
        ok, reason = gate.row_disposition(
            claim, self._router("manage_portfolio", "MATCH"), "action:manage_portfolio", self.LIVE
        )
        assert ok is False, reason
        assert "mis-serves this row" in reason
        assert "no phrase threaded" in reason

    def test_match_on_non_live_op_mis_serve_is_credited_when_surface2_is_safe(
        self, tmp_path, monkeypatch
    ):
        claim = gate.ClaimResult(
            pattern_list="STATUS_PATTERNS",
            action="get_project_status",
            category="STATUS",
            entry_surface="pre_classify",
        )
        phrase = "what are my projects?"
        rows = [
            {
                "phrase": phrase,
                "sample": n,
                "category": "QUERY",
                "action": "manage_portfolio",
                "confidence": 0.85,
            }
            for n in (1, 2, 3)
        ]
        monkeypatch.setattr(gate, "SURFACE2_FLOOR_PROBES", [_write_probe_file(tmp_path, rows)])
        ok, reason = gate.row_disposition(
            claim,
            self._router("manage_portfolio", "MATCH"),
            "action:manage_portfolio",
            self.LIVE,
            phrase=phrase,
        )
        assert ok is True, reason
        assert "mis-serves this row" in reason
        assert "no WRITE/DESTRUCTIVE op" in reason

    def test_match_on_non_live_op_mis_serve_is_not_credited_when_surface2_lands_a_write_op(
        self, tmp_path, monkeypatch
    ):
        # #1933's actual PORTFOLIO shape (STATUS_PATTERNS carrier): surface 2
        # lands a REGISTERED WRITE rail op (update_document_query) on every
        # sample -- the fallback would be WORSE. NOT credited.
        claim = gate.ClaimResult(
            pattern_list="STATUS_PATTERNS",
            action="get_project_status",
            category="STATUS",
            entry_surface="pre_classify",
        )
        phrase = "what are my projects?"
        rows = [
            {
                "phrase": phrase,
                "sample": n,
                "category": "EXECUTION",
                "action": "update_document_query",
                "confidence": 0.9,
            }
            for n in (1, 2, 3)
        ]
        monkeypatch.setattr(gate, "SURFACE2_FLOOR_PROBES", [_write_probe_file(tmp_path, rows)])
        ok, reason = gate.row_disposition(
            claim,
            self._router("manage_portfolio", "MATCH"),
            "action:manage_portfolio",
            self.LIVE,
            phrase=phrase,
        )
        assert ok is False, reason
        assert "WRITE/DESTRUCTIVE" in reason
        assert "update_document_query" in reason


# ── #1933 — PORTFOLIO's real dead-claim rows (today's deposit, set8): the
#        counter-example the issue was filed against, pinned against the
#        REAL corpus + REAL frozen probe files on disk (no LLM calls) ──────


class TestPortfolioDeadClaimRowsAreNotMisserveCredited:
    """The two PORTFOLIO_PATTERNS update/edit-project dead-claim rows
    (Arch-ruled: delete; today's conversion deposit,
    docs/internal/architecture/current/inversion-phase3-portfolio-
    deadclaims-score-2026-10-04.md) are the issue's defining counter-example:
    pattern claim manage_portfolio, ruled destination floor, router
    (Haiku) MISMATCH to update_document, and the frozen N=5x2-leg surface-2
    probe (SURFACE2_FLOOR_PROBES' set8 entries) lands update_document_query
    -- a registered WRITE rail op -- 10/10. Before #1933 the gate's
    mis-serve rule credited both rows regardless; after, neither is
    credited, and the reason names the WRITE op."""

    def test_update_project_name_row_is_not_misserve_credited(self):
        records, by_list = gate.build_census(cats=gate.CURRENT_LIVE_CATEGORIES)
        rec = next(
            (r for r in records if r.phrase == "update my project name to Atlas"),
            None,
        )
        assert rec is not None, "corpus row must exist (2026-10-04 PORTFOLIO deposit)"
        assert rec.claim.pattern_list == "PORTFOLIO_PATTERNS", rec.claim
        # 2026-10-10: the week_calendar full run (577) scores this phrase
        # CLARIFY @0.4 = MATCH (ruled floor), so it is now credited by the
        # router itself (rule 1), NOT by the #1933 mis-serve path this class
        # guards; the mis-serve guard is still pinned by the sibling "edit my
        # project description" row below (still MISMATCH, surface 2 lands
        # update_document_query).
        assert rec.row_ok is True, rec.reason
        assert "MATCH (ruled floor)" in rec.reason

    def test_edit_project_description_row_is_not_misserve_credited(self):
        records, by_list = gate.build_census(cats=gate.CURRENT_LIVE_CATEGORIES)
        rec = next(
            (r for r in records if r.phrase == "edit my project description"),
            None,
        )
        assert rec is not None, "corpus row must exist (2026-10-04 PORTFOLIO deposit)"
        assert rec.claim.pattern_list == "PORTFOLIO_PATTERNS", rec.claim
        assert rec.row_ok is False, rec.reason
        assert "update_document_query" in rec.reason
        assert "WRITE/DESTRUCTIVE" in rec.reason

    def test_portfolio_patterns_is_no_go_because_of_these_two_rows(self):
        _records, by_list = gate.build_census(cats=gate.CURRENT_LIVE_CATEGORIES)
        lv = by_list.get("PORTFOLIO_PATTERNS")
        assert lv is not None, "PORTFOLIO_PATTERNS must appear in the census"
        failing = {r.phrase for r in lv.rows if not r.row_ok}
        # 2026-10-10: "update my project name to Atlas" now passes on the
        # router's own MATCH (ruled floor), see the pin above.
        assert "edit my project description" in failing
        assert "update my project name to Atlas" not in failing
        assert lv.deletable is False, "a list with any FAIL row is NO-GO, not GO"


# ── #1933 — the misserved_at_deletion ESCAPE in check_deleted_entry_non_
#        regression is RE-VERIFIED, not unconditional ──────────────────────


class TestMisservedAtDeletionEscapeIsReVerified:
    """Before #1933, a ledgered ``misserved_at_deletion`` entry passed
    check_deleted_entry_non_regression unconditionally forever ("documented,
    so trust it"). After, it is re-verified against the SAME surface-2
    safety gate row_disposition's mis-serve branches now apply -- a FAIL is
    reported as a real finding (named phrase + reason), never silently
    passed and never papered over by editing the ledger."""

    def test_misserved_entry_with_no_probe_now_fails_and_names_the_phrase(self, monkeypatch):
        phrase = "pull up my calendar"  # real corpus row, genuinely unclaimed
        # Hermetic: "no probe" by construction. The real probe set gained a probe
        # for this phrase on 2026-10-04 (set9, the 1933 re-verification), so
        # relying on the on-disk reports would test nothing.
        monkeypatch.setattr(gate, "SURFACE2_FLOOR_PROBES", [])
        assert (
            gate.claim_for_phrase(PreClassifier, phrase).pattern_list is None
        ), "test fixture assumption broke — pick another unclaimed phrase"
        entry = {
            "list": "SYNTHETIC_MISSERVED_NO_PROBE_LIST",
            "rows_claimed_at_deletion": [phrase],
            "misserved_at_deletion": {
                phrase: {
                    "claimed_action": "get_current_time",
                    "ruled_destination": "week_calendar",
                    "router_route": "CLARIFY@0.6",
                }
            },
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)
        assert not ok
        assert any(
            phrase in p and "re-verification against surface 2 now FAILS" in p for p in problems
        )
        assert any("no surface-2 probe" in p for p in problems)

    def test_misserved_entry_passes_when_surface2_confirms_safety(self, tmp_path, monkeypatch):
        phrase = "pull up my calendar"
        rows = [
            {
                "phrase": phrase,
                "sample": n,
                "category": "TEMPORAL",
                "action": "week_calendar",
                "confidence": 0.7,
            }
            for n in (1, 2, 3)
        ]
        monkeypatch.setattr(gate, "SURFACE2_FLOOR_PROBES", [_write_probe_file(tmp_path, rows)])
        entry = {
            "list": "SYNTHETIC_MISSERVED_SAFE_PROBE_LIST",
            "rows_claimed_at_deletion": [phrase],
            "misserved_at_deletion": {
                phrase: {
                    "claimed_action": "get_current_time",
                    "ruled_destination": "week_calendar",
                    "router_route": "CLARIFY@0.6",
                }
            },
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)
        assert ok, problems

    def test_misserved_entry_fails_when_surface2_lands_a_write_op(self, tmp_path, monkeypatch):
        # The actual #1933 shape, exercised through the ledger escape
        # itself (not just row_disposition directly): a documented
        # misserved_at_deletion row whose surface-2 evidence shows a
        # REGISTERED WRITE rail op -- re-verification must FAIL, naming the
        # WRITE op, never silently pass because the ledger says so.
        phrase = "pull up my calendar"
        rows = [
            {
                "phrase": phrase,
                "sample": n,
                "category": "EXECUTION",
                "action": "update_document_query",
                "confidence": 0.9,
            }
            for n in (1, 2, 3)
        ]
        monkeypatch.setattr(gate, "SURFACE2_FLOOR_PROBES", [_write_probe_file(tmp_path, rows)])
        entry = {
            "list": "SYNTHETIC_MISSERVED_WRITE_PROBE_LIST",
            "rows_claimed_at_deletion": [phrase],
            "misserved_at_deletion": {
                phrase: {
                    "claimed_action": "get_current_time",
                    "ruled_destination": "week_calendar",
                    "router_route": "CLARIFY@0.6",
                }
            },
        }
        ok, problems = gate.check_deleted_entry_non_regression(entry)
        assert not ok
        assert any("update_document_query" in p and "WRITE/DESTRUCTIVE" in p for p in problems)


# --- Arch 2026-10-09: non-routing lists are skipped BY NAME, never by inference ---


def test_file_reference_list_is_gone_and_nothing_is_named_not_routing():
    """Arch 2026-10-13 (decisions.log 4905a9d746): FILE_REFERENCE_PATTERNS's only
    reader produced outputs no caller consumed, so the list was DELETED (Lead,
    same day) rather than carried as a non-routing exception. The by-name
    mechanism stays for a future list; today it names nothing."""
    from services.intent_service.pre_classifier import PreClassifier

    assert not hasattr(PreClassifier, "FILE_REFERENCE_PATTERNS")
    assert not hasattr(PreClassifier, "detect_file_reference")
    assert not hasattr(PreClassifier, "get_file_reference_confidence")
    assert gate.NOT_ROUTING == {}
    # Pleasantry filler stays IN the tail, with the greeting family (Arch 10-09).
    assert "_PLEASANTRY_FILLER_PATTERNS" not in gate.NOT_ROUTING


def test_routing_tail_excludes_not_routing_but_the_ceiling_counts_everything():
    counts = pattern_literal_counts.per_list_literal_counts()
    skipped = sum(counts.get(n, 0) for n in gate.NOT_ROUTING)
    assert gate.routing_tail(counts) == sum(counts.values()) - skipped
    assert skipped == 0  # nothing is named non-routing since the 10-13 deletion


def test_a_not_routing_list_can_never_be_reported_deletable():
    _records, by_list = gate.build_census(None)
    for name in gate.NOT_ROUTING:
        if name in by_list:
            assert by_list[name].deletable is False


# --- Arch's standing rule 10 (2026-10-09, #1969): a GO licenses only literals
# with their OWN claiming corpus rows; zero-row non-survivors are HELD. ---


def _census_without_rule10_rows():
    """The census as it stood BEFORE the 2026-10-09 rule-10 deposit, so these pins
    keep testing the HOLD mechanism rather than today's corpus coverage."""
    counts = pattern_literal_counts.per_list_literal_counts()
    records, by_list = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    for lv in by_list.values():
        lv.rows = [r for r in lv.rows if not r.source.startswith("phase3-rule10")]
        lv.failing_rows = [r for r in lv.failing_rows if not r.source.startswith("phase3-rule10")]
    return counts, records, by_list


def test_rule10_holds_zero_row_partial_literals_portfolio_delete_family():
    """The 10-09 batch would have deleted PORTFOLIO's delete/remove/hide literals
    (zero claiming rows) and broke 95 unit regressions. The gate must hold them."""
    counts, records, by_list = _census_without_rule10_rows()
    report = gate.render_list_report("PORTFOLIO_PATTERNS", by_list, counts, len(records))
    assert "HELD (rule 10" in report
    assert r"\bdelete\s+" in report.split("HELD (rule 10", 1)[1]
    assert "deleting 12" not in report


def test_rule10_report_names_the_ci_tier_requirement_when_holding():
    """Rule 10 as amended 2026-10-09 (Arch): CI's full tier, not tests/unit alone —
    the IDENTITY deletion's 7 pins lived in tests/integration + tests/intent."""
    counts, records, by_list = _census_without_rule10_rows()
    report = gate.render_list_report("PORTFOLIO_PATTERNS", by_list, counts, len(records))
    assert "CI's full tier" in report
    assert "FULL tests/unit" not in report


# Standing rule 11 (Arch 2026-10-09, #1971): before any GO, re-claim each licensing
# row with the licensed literals removed. A different action reclaiming it is NO-GO.

_1256 = (
    "Write a short update for the client CEO on where we are with "
    "the Piper Morgan alpha testing."
)


def test_rule11_1256_is_no_go_reabsorbed_by_document_query():
    """The #1256 literal has its own MATCH row, so rule 10 alone read GO — and the
    deletion lane had to catch DOCUMENT_QUERY's reclaim by hand, twice."""
    counts = pattern_literal_counts.per_list_literal_counts()
    records, by_list = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    report = gate.render_list_report("STAKEHOLDER_UPDATE_PATTERNS", by_list, counts, len(records))
    assert "NO-GO (rule 11)" in report
    assert "DOCUMENT_QUERY_PATTERNS -> update_document_query" in report
    assert _1256 in report


def test_1973_completion_history_is_no_go_on_the_dispatch_threshold_itself():
    """#1973 (Arch 2026-10-09: the dispatch threshold applies in EVERY arm). The
    #1117 row "When did we launch the beta?" MATCHes check_completion_status at
    0.72 < 0.8, so the consult stands down and the literal claiming it is
    load-bearing. Before the fix the MATCH arm credited it and the gate read GO,
    and a hand-held HELD_FOR_CAUSE entry stood in. Now the gate itself holds it.

    Converted 2026-10-11 (Lead): the 4 other literals got their own rule-10 rows
    that day, so the LIST may read GO (partial) — what this pin protects is that
    the threshold keeps the beta row's literal (``when did (i|we) …``) a SURVIVOR,
    never that the whole list stays NO-GO."""
    counts = pattern_literal_counts.per_list_literal_counts()
    records, by_list = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    report = gate.render_list_report("COMPLETION_HISTORY_PATTERNS", by_list, counts, len(records))
    verdict = next(line for line in report.splitlines() if line.startswith("verdict:"))
    assert not verdict.startswith("verdict: GO (deletable)"), verdict
    beta = next(
        line
        for line in report.splitlines()
        if "When did we launch the beta?" in line and line.lstrip().startswith("[")
    )
    assert beta.lstrip().startswith("[FAIL]") and "dispatch threshold" in beta
    if verdict.startswith("verdict: GO (partial)"):
        survivor = next(
            line
            for line in report.splitlines()
            if line.lstrip().startswith("survives:") and "when did (i|we)" in line
        )
        assert "When did we launch the beta?" in survivor, survivor
    # 2026-10-11: HELD_FOR_CAUSE is empty again; the #1974 pleasantry family is a
    # ruled PERMANENT_FLOOR (Arch: a held-for-cause entry expires with its issue).
    assert gate.HELD_FOR_CAUSE == {}


def test_1973_match_arm_applies_the_dispatch_threshold():
    """Unit-level: a MATCH on a live op below 0.8 is NOT credited; at 0.8 it is."""
    claim = gate.ClaimResult(
        pattern_list="X_PATTERNS",
        action="week_calendar",
        category="TEMPORAL",
        entry_surface="pre_classify",
    )
    cats = gate.CURRENT_LIVE_CATEGORIES
    low = gate.RouterLookup(route="week_calendar", conf=0.72, verdict="MATCH", source_table="t")
    ok_low, reason_low = gate.row_disposition(
        claim, low, "action:week_calendar", cats, phrase="zz-no-probe-phrase"
    )
    assert ok_low is False
    assert "dispatch threshold" in reason_low
    high = gate.RouterLookup(route="week_calendar", conf=0.8, verdict="MATCH", source_table="t")
    ok_high, _ = gate.row_disposition(
        claim, high, "action:week_calendar", cats, phrase="zz-no-probe-phrase"
    )
    assert ok_high is True


def test_rule11_check_restores_the_list_it_swapped():
    before = list(PreClassifier.STAKEHOLDER_UPDATE_PATTERNS)
    _, by_list = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    gate.reabsorption_check(
        "STAKEHOLDER_UPDATE_PATTERNS", before, by_list["STAKEHOLDER_UPDATE_PATTERNS"].rows
    )
    assert PreClassifier.STAKEHOLDER_UPDATE_PATTERNS == before


def test_rule11_outcomes_unclaimed_shadowed_reabsorbed():
    """Unit-level: the three outcomes, keyed on the post-removal claim's action vs
    the row's original claim action."""
    _, by_list = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    rows = by_list["STAKEHOLDER_UPDATE_PATTERNS"].rows
    checked = gate.reabsorption_check(
        "STAKEHOLDER_UPDATE_PATTERNS", list(PreClassifier.STAKEHOLDER_UPDATE_PATTERNS), rows
    )
    by_phrase = {rec.phrase: (outcome, after) for rec, outcome, after in checked}
    outcome, after = by_phrase[_1256]
    assert outcome == "reabsorbed"
    assert after.action == "update_document_query"
    assert set(o for o, _ in by_phrase.values()) <= {"unclaimed", "shadowed", "reabsorbed"}
    # An empty licensed set checks nothing (no swap, no rows).
    assert gate.reabsorption_check("STAKEHOLDER_UPDATE_PATTERNS", [], rows) == []


# 2026-10-11 (Lead): the `--all` census table and the `--list` report must give
# ONE answer per list. Before this pin the table printed GO/NO-GO from
# `lv.deletable` alone (no partial GO, no rule 10, no rule 11), so one run read
# STAKEHOLDER_UPDATE "GO" in the table and "NO-GO (rule 11)" per list, and
# STATUS/PORTFOLIO "NO-GO" in the table and "GO (partial)" per list.
_TABLE_TO_REPORT = {
    "GO": "verdict: GO (deletable)",
    "GO (partial)": "verdict: GO (partial)",
    "NO-GO (r10)": "verdict: NO-GO (rule 10)",
    "NO-GO (r11)": "verdict: NO-GO (rule 11)",
    "NO-GO": "verdict: NO-GO",
}


def test_census_table_verdict_agrees_with_the_per_list_report_for_every_list():
    counts = pattern_literal_counts.per_list_literal_counts()
    records, by_list = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    checked = 0
    for name, lv in by_list.items():
        if (
            name in gate.NOT_ROUTING
            or name in gate.HELD_FOR_CAUSE
            or name in gate.PERMANENT_FLOOR
            or not lv.rows
        ):
            continue
        label = gate.census_verdict_label(name, lv)
        report = gate.render_list_report(name, by_list, counts, len(records))
        verdict_line = next(l for l in report.splitlines() if l.startswith("verdict:"))
        assert label in _TABLE_TO_REPORT, (name, label)
        assert verdict_line.startswith(_TABLE_TO_REPORT[label]), (name, label, verdict_line)
        if label == "NO-GO":
            assert "(rule 1" not in verdict_line, (name, verdict_line)
        checked += 1
    assert checked >= 10, checked


# Arch's restore rule (2026-10-11): a restore is valid only when the restored
# literal claims the row's ruled op; otherwise it restores nothing and the row is
# a candidate-attributed KNOWN MISS, recorded as such. Two of the six 10-10
# restores (focus-today, upcoming-milestones) were exactly that. The same rule
# applies to RULED_SURVIVORS (the #1933 update/edit pair carries known_miss).
def _ruled_op(expected: str) -> str:
    return expected.split(":", 1)[1] if expected.startswith("action:") else expected


def test_restored_literals_claim_the_ruled_op_or_carry_a_known_miss():
    records, _ = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    by_phrase = {r.phrase: r for r in records}
    checked = 0
    for entry in gate.load_deleted_pattern_lists():
        for phrase, rec in (entry.get("known_reabsorptions") or {}).items():
            if not rec.get("restored"):
                continue
            r = by_phrase[phrase]
            if r.claim.action != _ruled_op(r.expected):
                assert rec.get("known_miss"), (entry["list"], phrase, r.claim.action, r.expected)
            checked += 1
    # 2026-10-11: both `restored: true` records (focus-today, upcoming-milestones) were
    # re-deleted under misserved_at_deletion, so none remain; the loop stays as the
    # guard for any future restore record.
    assert checked >= 0, checked


def test_ruled_survivors_cite_a_ruling_and_claim_the_ruled_op_or_carry_a_known_miss():
    from services.intent_service.pre_classifier import PreClassifier

    records, by_list = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    by_phrase = {r.phrase: r for r in records}
    ruled = gate.load_ruled_survivors()
    assert ruled, "RULED_SURVIVORS is empty — the #1933 pair should be in it"
    for list_name, lits in ruled.items():
        for lit, rec in lits.items():
            assert lit in getattr(PreClassifier, list_name), (list_name, lit)
            assert rec.get("ruling"), (list_name, lit)
            for phrase in rec.get("rows", []):
                r = by_phrase[phrase]
                if r.claim.action != _ruled_op(r.expected):
                    assert rec.get("known_miss"), (
                        list_name,
                        lit,
                        phrase,
                        r.claim.action,
                        r.expected,
                    )
    counts = pattern_literal_counts.per_list_literal_counts()
    report = gate.render_list_report("PORTFOLIO_PATTERNS", by_list, counts, len(records))
    assert "ruled survivor:" in report
    assert "deleting 2" not in report, "a ruled survivor must not be licensed"


def test_permanent_floor_is_the_1974_family_cites_the_ruling_and_stays_in_the_tail():
    """Arch 2026-10-11: a ruled keep is a PERMANENT_FLOOR record, not HELD_FOR_CAUSE
    (whose contract expires when its issue closes). Each entry cites its ruling; a
    list may not be both a permanent floor and NOT_ROUTING, because floor lists
    still claim turns and therefore count in the routing tail."""
    assert set(gate.PERMANENT_FLOOR) == {
        "GREETING_PATTERNS",
        "FAREWELL_PATTERNS",
        "THANKS_PATTERNS",
        "_PLEASANTRY_FILLER_PATTERNS",
    }
    for name, ruling in gate.PERMANENT_FLOOR.items():
        assert "#1974" in ruling and "issuecomment-" in ruling, (name, ruling)
        assert name not in gate.NOT_ROUTING, name
        assert name not in gate.HELD_FOR_CAUSE, name
    counts = pattern_literal_counts.per_list_literal_counts()
    # 29 = GREETING 9 + FAREWELL 5 + THANKS 5 + filler 10: the three lists WHOLE
    # (16 rule-10-held literals + the 3 survivor literals) plus the filler. The
    # "26" in the 10-11 memos counted the held literals, not the lists.
    floor_n = sum(counts.get(n, 0) for n in gate.PERMANENT_FLOOR)
    assert floor_n == 29
    # in the tail: removing the floor lists from the counts lowers routing_tail by exactly 29
    without = {k: v for k, v in counts.items() if k not in gate.PERMANENT_FLOOR}
    assert gate.routing_tail(counts) - gate.routing_tail(without) == 29
    _, by_list = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    for name in ("GREETING_PATTERNS", "FAREWELL_PATTERNS", "THANKS_PATTERNS"):
        assert gate.census_verdict_label(name, by_list[name]) == "FLOOR (ruled)"


# Arch's plan-aware rule 11 (2026-10-11, after the #1884 two-topic finding): a
# `plan` row is "planned" (OK) when its post-removal fallback is unclaimed,
# "planned, shadowed" (OK) when surface 1 still covers every half it covered
# before, and "planned, fallback partial" (NO-GO, naming the dropping list) when
# a single claim or a partial split would drop a half on the consult's
# stand-down branch. PORTFOLIO's last literal reads partial today (#1977).
_TWO_TOPIC = "list my archived projects and summarize my current work"


def test_plan_row_fallback_acknowledged_after_the_served_flip_licenses_portfolio():
    """#1977 step 2's licence is the preregistered measurement Arch set on
    2026-10-11 13:1x (20 armed-branch declines, >=3 phrasings, 0 silent
    partials, <=2 "neither"). The first run read 6 neither (HOLD) -- all one
    phrasing, "summarize my current work ...", which the legacy classifier
    sent to the summarize_document rail and its upload prompt (#1979). With
    the #1979 rail guard on main (0efe6f4c99), the SAME 20 read 0 silent
    partials, 0 neither, 20 both
    (dev/2026/10/11/controls/probes20-1979-fix-branch-2026-10-11.txt); Arch
    ruled 19:2x that the run counts (tree identical to main). So the #1884
    plan row no longer blocked PORTFOLIO's show/list/view literal (GO partial,
    deleting 1, 121 -> 120). CONVERTED 2026-10-11 (#1595) when that deletion
    landed: the ledger carries the row under ``planned_at_deletion`` and the
    non-regression re-check reads it; the gate's list report for PORTFOLIO is
    survivors-only."""
    assert gate.STEP2_ACKNOWLEDGEMENT_LANDED is True
    entry = next(
        e
        for e in json.loads(gate.DELETED_PATTERNS_JSON.read_text())["DELETED_PATTERN_LISTS"]
        if e["list"] == "PORTFOLIO_PATTERNS"
    )
    assert _TWO_TOPIC in entry["rows_claimed_at_deletion"]
    assert entry["planned_at_deletion"][_TWO_TOPIC]["ops"] == [
        "list_archived_projects",
        "get_project_status",
    ]
    ok, problems = gate.check_deleted_entry_non_regression(entry, cats=gate.CURRENT_LIVE_CATEGORIES)
    assert ok, problems
    counts = pattern_literal_counts.per_list_literal_counts()
    records, by_list = gate.build_census(gate.CURRENT_LIVE_CATEGORIES)
    a = gate.assess_list("PORTFOLIO_PATTERNS", by_list["PORTFOLIO_PATTERNS"])
    assert not [c for c in a.reabsorbed if c[0].phrase == _TWO_TOPIC]
    report = gate.render_list_report("PORTFOLIO_PATTERNS", by_list, counts, len(records))
    # 2026-10-11 .. 2026-10-18: "nothing left to delete: survivors only". Since
    # the add_project flip (#2069, Arch 2026-10-18 07:22; ADD_PROJECT in
    # CURRENT_LIVE_CATEGORIES) the row "I'd like to start a new project" is a
    # MATCH on a LIVE op, so the `\bnew project\b` literal is deletable again:
    # GO (partial), deleting 1. The deletion is a separate unit (the live
    # router runs before surface 1, so served behaviour does not wait on it);
    # this pin records the gate's reading so the next change is visible.
    # 2026-11-06 (#2271, Arch 15:43): that literal is now a RULED_SURVIVOR (it carries
    # #1856's PM turn 2 and the #1977 mid-flow correction), so the list is survivors-only.
    assert "NO-GO — only load-bearing survivors remain" in report, report
    assert 'ruled survivor: r"\\bnew project\\b"' in report, report


def test_plan_row_fallback_partial_names_the_dropping_list(monkeypatch):
    """Unit-level partial outcome: before = PORTFOLIO + STATUS, the post-removal
    fallback claims STATUS only → "planned-partial" naming STATUS_PATTERNS
    (the pre-step-1 reading of the #1884 row, kept as the shape the rule
    must still catch when a surviving literal takes a two-topic turn whole)."""
    from services.intent_service.pre_classifier import PreClassifier

    monkeypatch.setattr(
        gate,
        "surface1_fallback_claims",
        lambda pc, phrase: [("STATUS_PATTERNS", "get_project_status", "STATUS")],
    )
    outcome, after, why = gate.plan_fallback_outcome(
        PreClassifier,
        _TWO_TOPIC,
        ["list_archived_projects", "get_project_status"],
        ["PORTFOLIO", "STATUS"],
    )
    assert outcome == "planned-partial", (outcome, why)
    assert after.pattern_list == "STATUS_PATTERNS" and "drops the PORTFOLIO half" in why


def test_plan_row_is_shadowed_when_the_split_still_covers_both_halves(monkeypatch):
    """Unit-level: with nothing removed, surface 1 still claims PORTFOLIO + STATUS
    for the phrase → both halves covered → shadowed."""
    from services.intent_service.pre_classifier import PreClassifier

    # Hand-built (the show/list/view literal is deleted, #1595 2026-10-11, so
    # surface 1 no longer yields the PORTFOLIO half live): the shape the rule
    # must still read as shadowed.
    before = ["PORTFOLIO", "STATUS"]
    monkeypatch.setattr(
        gate,
        "surface1_fallback_claims",
        lambda pc, phrase: [
            ("PORTFOLIO_PATTERNS", "manage_portfolio", "PORTFOLIO"),
            ("STATUS_PATTERNS", "get_project_status", "STATUS"),
        ],
    )
    outcome, _, why = gate.plan_fallback_outcome(
        PreClassifier, _TWO_TOPIC, ["list_archived_projects", "get_project_status"], before
    )
    assert outcome == "planned-shadowed", (outcome, why)


def test_non_regression_rechecks_a_planned_row_from_the_newest_report_and_todays_fallback():
    entry = {
        "list": "PORTFOLIO_PATTERNS",
        "rows_claimed_at_deletion": [_TWO_TOPIC],
        "planned_at_deletion": {
            _TWO_TOPIC: {
                "ops": ["list_archived_projects", "get_project_status"],
                "halves": ["PORTFOLIO", "STATUS"],
            }
        },
        "expected_ops": [],
    }
    ok, problems = gate.check_deleted_entry_non_regression(entry, cats=gate.CURRENT_LIVE_CATEGORIES)
    assert ok, problems  # the literal is still present today, so the fallback covers both halves
    wrong = {
        **entry,
        "planned_at_deletion": {
            _TWO_TOPIC: {"ops": ["get_project_status"], "halves": ["PORTFOLIO", "STATUS"]}
        },
    }
    ok, problems = gate.check_deleted_entry_non_regression(wrong, cats=gate.CURRENT_LIVE_CATEGORIES)
    assert not ok and any("planned_at_deletion expects PLAN[" in p for p in problems), problems
