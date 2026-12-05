#!/usr/bin/env python3
"""Inversion Phase 3 — the DELETION-RATCHET INSTRUMENT (#1595, epic-0 unit 5).

Builds the census + per-list GO/NO-GO verdict the deletion procedure needs.
**This script deletes nothing** — it is the gate a future deletion commit
must pass, and the pattern→corpus conversion audit that commit must satisfy
first (epic-0's own condition: "pattern→corpus-case conversion is a STEP IN
the deletion procedure, not an intention").

m-43 (name the layer): three layers are joined here, each read exactly as
production reads it — none re-derived:

  1. **Surface 1's claim** — ``PreClassifier.pre_classify_with_pattern_list``
     (the single-intent entry ``classifier.py``'s ``classify`` consults) and
     ``PreClassifier.detect_multiple_intents`` (the ``classify_multiple``
     entry), exactly as production calls them. The claiming ``*_PATTERNS``
     list's NAME comes from the pre-claim shadow probe's own threading
     (``pre_classify_with_pattern_list`` / ``MultiIntentResult.pattern_lists``)
     — never a second regex pass, per the #1595 Phase-3 prompt's explicit
     condition.
  2. **The router's verdict** — parsed from the two LATEST Phase-1 shadow-score
     reports' own markdown tables (asserted-rows MATCH/MISMATCH and the
     REVIEW-rows question book), never re-scored (NO LLM CALLS in this
     script).
  3. **The live flag's routable set** — ``PIPER_INVERSION_LIVE_CATEGORIES``,
     read via the SAME ``resolve_live_match`` production's live consult
     uses (``services/intent_service/inversion_live.py``), never
     re-implemented.

PRECEDENCE (documented, not implicit): for TEMPORAL-category corpus rows,
the 2026-09-25 TEMPORAL RE-SCORE report OVERRIDES the same-day full run —
the re-score exists precisely because the full run's TEMPORAL numbers used a
pre-sharpening registry description (Lead's read in that report). Every
other category reads the full run only; the temporal-rescore file carries no
other categories.

GO/NO-GO rule for a ``*_PATTERNS`` list (Phase-3 prompt, verbatim): a list is
DELETABLE iff every corpus row it claims is one of —
  (a) MATCH under the router,
  (b) REVIEW where the router's own route equals the SAME row's surface-1
      claimed action (the inversion agrees with surface 1 on this specific
      case), or
  (c) the row's corpus-expected action is already a member of the LIVE
      flag's routable set (``--live`` / ``PIPER_INVERSION_LIVE_CATEGORIES``)
      — deleting the pattern only matters if the row would otherwise fall to
      an unproven destination; a row whose expected action already flipped
      live falls to a destination the Phase-2 per-category gate already
      covers.
Any row failing all three (MISMATCH, UNSCORED, or a REVIEW disagreement to a
non-live destination) makes the WHOLE list NO-GO, named.

Usage:
    scripts/inversion_phase3_deletion_gate.py --list TEMPORAL_PATTERNS
    scripts/inversion_phase3_deletion_gate.py --all
    scripts/inversion_phase3_deletion_gate.py --all --live read_temporal,read_strategic,create_todo,create_reminder,delete_todo,set_default_repo
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import inversion_phase0_baseline as p0  # noqa: E402  (load_corpus, same_operation)
import inversion_phase1_shadow_score as p1  # noqa: E402  (_norm_phrase, _prefix_candidates)
import pattern_literal_counts  # noqa: E402  (shared literal counter)

CORPUS_PATH = ROOT / "tests" / "fixtures" / "inversion_corpus_phase0.yaml"
FULL_REPORT = (
    ROOT
    / "docs"
    / "internal"
    / "architecture"
    / "current"
    / "inversion-phase1-shadow-score-2026-09-25.md"
)
TEMPORAL_RESCORE_REPORT = (
    ROOT
    / "docs"
    / "internal"
    / "architecture"
    / "current"
    / "inversion-phase1-shadow-score-2026-09-25-temporal-rescore.md"
)
# Phase-3 reports, NEWEST FIRST — an explicit, ordered list, not a glob (a
# glob's order would be an accident of naming; this is a precedence rule).
# Each Phase-3 scoring run (a conversion-deposits score, or a one-row
# re-score after a destination ruling) writes its own report; the lookup
# checks them in this order before the 09-25 full report and the TEMPORAL
# re-score, so a later re-score of a phrase overrides its earlier verdict
# (2026-09-27: "what should I do next" scored MISMATCH against the pattern's
# list_todos_query, then RULED get_top_priority by CXO/PPM and re-scored
# 1/1 MATCH — the re-score report is first, so that verdict wins). Asserted
# rows only: these partial runs' REVIEW tables are empty boilerplate.
# Append a new run at the FRONT.
_P3 = ROOT / "docs" / "internal" / "architecture" / "current"
# 2026-10-06 (Lead): inversion-args-score-2026-10-06-anthropic.md (full corpus, 514) and its
# one-row rescore are NOT wired here yet. Wiring them flips 5 gate pins (CALENDAR ledger
# non-regression, STATUS/PORTFOLIO census rows): ×6 same-session controls show every changed
# row routes identically under the old and new complete_todo text — the shifts are the 10-05
# grammar growth (link_repo/unlink_repo/read_canonical/calendar ops) meeting expectations
# written before those ops existed. Row re-judgements are with PPM/CXO (issue filed 10-06);
# wire the reports at the FRONT in the same commit that updates the rows and the pins.
PHASE3_REPORTS: List[Path] = [
    _P3
    / "inversion-phase3-2195-change-to-row-b-score-2026-12-01-anthropic.md",  # issue 2195, the `change … to` literal: the armed drafted-issue row "Actually, change the title to '…'", stateless router CLARIFY (served Haiku 4.5, 1 call)
    _P3
    / "inversion-phase3-2195-change-to-row-a-score-2026-12-01-anthropic.md",  # issue 2195, the `change … to` literal: "change the title of 7 to Fix login", update_issue MATCH (served Haiku 4.5, 1 call)
    _P3
    / "inversion-phase3-1977-trade-row-score-2026-10-11-anthropic.md",  # the #1977 request-statement plan row ("… and I need the archived list too"), PLAN[session_activity_query→list_archived_projects], 1 call (6/6 on the control)
    _P3
    / "inversion-phase3-rule10-portfolio-rows-score-2026-10-11b-anthropic.md",  # the 20 PORTFOLIO rule-10 rows incl. the #1884 two-topic PLAN row (Arch 2026-10-11: a pinned surface-1 split becomes a plan row) and the 2 test_portfolio_patterns phrasings; supersedes the 10-11 (a) portfolio report for its rows
    _P3
    / "inversion-phase3-rule10-completion-history-rows-score-2026-10-11b-anthropic.md",  # the 7 COMPLETION_HISTORY rule-10 rows (4 per-literal + 3 pin phrasings from test_completion_history_routes_to_status_not_temporal), served Haiku 4.5; supersedes the 10-11 (a) report for its rows
    _P3
    / "inversion-phase3-rule10-portfolio-rows-score-2026-10-11-anthropic.md",  # the 5 PORTFOLIO pin phrasings as rule-10 rows (Arch-approved 10-11), served Haiku 4.5 17/17: all 5 route as their pins assert; the 12 older rule-10 PORTFOLIO rows it also re-scores route the same ops as the 10-10 full run and 3 of them were UNSCORED there (single-sample partial, placed first for its own rows only)
    _P3
    / "inversion-phase3-rule10-completion-history-rows-score-2026-10-11-anthropic.md",  # the 4 COMPLETION_HISTORY rule-10 rows (one per held literal), served Haiku 4.5 4/4; 3 MATCH >=0.85, 'show me when we shipped the API' -> shipped_this_week @0.72 (survivor; surface 2 N=5 lands get_release_history)
    _P3
    / "inversion-phase3-1973-n5-rescore-2026-10-09-anthropic.md",  # #1973: N=5 fresh served scores for the 9 past-deletion rows (min of 5 recorded); 5 pass (a), 4 go to surface-2 (b)
    _P3
    / "inversion-phase3-guidance-pin-rows-score-2026-10-09-anthropic.md",  # the 6 GUIDANCE pin phrasings (#1460/#814 setup + contracts' example), rule-10 rows, served model (6/6 MATCH, 0.85-0.95)
    _P3
    / "inversion-week-calendar-description-full-score-2026-10-10-anthropic.md",  # FULL run (577, 455/515) for the week_calendar description landing (rule 7); behind the N=5 #1973 report so conservative min-of-5 values stay first
    _P3
    / "inversion-phase3-rule11-sweep-rows-score-2026-10-09-anthropic.md",  # the rule-11 sweep's licensing rows (GUIDANCE 3, COMPLETION_HISTORY 1) + the 3 #1117 rule-10 rows, served model; neither list deleted (#1972 hold; 0.72 sub-threshold)
    _P3
    / "inversion-phase3-rule10-llm-identity-rows-score-2026-10-09-anthropic.md",  # the 2 IDENTITY replacing rows for the llm-marked pins (Arch's rule-10 amendment), served model (2/2 MATCH)
    _P3
    / "inversion-phase3-unscored-rows-score-2026-10-09-anthropic.md",  # the 12 claimed rows the gate reported UNSCORED (no verdict anywhere), scored per-row on the served model (12/12 MATCH)
    _P3
    / "inversion-phase3-rule10b-1256-row-score-2026-10-09-anthropic.md",  # the one rule-10 (B) restore's phrasing (#1256), scored on the served model (1/1 MATCH)
    _P3
    / "inversion-phase3-rule10-rows-score-2026-10-09-anthropic.md",  # the 47 rule-10 rows (one per HELD literal), scored on the served model (Haiku 4.5, 47/47, 0 ERROR); same catalog as the 10-08 run
    _P3
    / "inversion-guidance-floor-rejudge-offline-reverdict-2026-10-08.md",  # the 3 GUIDANCE + 1 PRIORITY rows re-pointed to floor (CXO conditions A+B met): RECORDED 10-08 run-2 decisions (router CLARIFY), verdicts recomputed offline (no LLM)
    _P3
    / "inversion-clear-family-rejudge-offline-reverdict-2026-10-08.md",  # the 2 project rows re-pointed on the 10-08 catalog: RECORDED run-2 decisions, verdicts recomputed offline (no LLM)
    _P3
    / "inversion-rejudge-landed-offline-reverdict-2026-10-06.md",  # PPM REV3 landed re-judge: RECORDED 10-06 decisions, verdicts recomputed offline (no LLM), Arch ledger rule 1
    _P3
    / "inversion-phase3-portfolio-deadclaims-score-2026-10-04.md",  # PORTFOLIO update/edit dead-claim rows (Haiku, 0/2: router says update_document)
    _P3
    / "inversion-phase3-contextual-query-score-2026-10-03.md",  # CONTEXTUAL_QUERY deposits first score (Haiku)
    _P3
    / "inversion-phase3-get-default-repo-score-2026-10-03.md",  # GET_DEFAULT_REPO deposits first score (Haiku)
    _P3
    / "inversion-phase3-insight-pull-score-2026-10-03.md",  # INSIGHT_PULL deposits first score (Haiku)
    _P3
    / "inversion-phase3-local-git-status-score-2026-10-03.md",  # LOCAL_GIT_STATUS deposits first score (Haiku)
    _P3
    / "inversion-phase3-productivity-query-score-2026-10-03.md",  # PRODUCTIVITY_QUERY deposits first score (Haiku)
    _P3
    / "inversion-phase3-session-activity-query-score-2026-10-03.md",  # SESSION_ACTIVITY_QUERY deposits first score (Haiku)
    _P3
    / "inversion-phase3-repo-management-score-2026-10-03.md",  # REPO_MANAGEMENT 10 deposits first score (Haiku, 8/10)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-03-01.md",  # C1 reversed by CXO (Haiku)
    _P3
    / "inversion-phase3-memory-rescore-2026-10-03.md",  # MEMORY after the D1 session-scope description (Haiku, 10/13)
    _P3
    / "inversion-phase3-analysis-rescore-2026-10-03.md",  # ANALYSIS, simplified analyze_blockers text (Haiku, 10/15)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-67.md",  # CXO/PPM converged ruling (Haiku)
    _P3
    / "inversion-phase3-trust-rescore-03-2026-10-02.md",  # TRUST_PATTERNS after read_floor + descriptions (Haiku)
    _P3
    / "inversion-phase3-memory-rescore-02-2026-10-02.md",  # MEMORY_PATTERNS after read_floor + descriptions (Haiku)
    _P3
    / "inversion-phase3-analysis-rescore-02-2026-10-02.md",  # ANALYSIS_PATTERNS after read_floor + descriptions (Haiku)
    _P3
    / "inversion-phase3-discovery-rescore-02-2026-10-02.md",  # DISCOVERY_PATTERNS after read_floor + descriptions (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-66.md",  # PPM ruling, four small lists (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-65.md",  # PPM ruling, four small lists (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-64.md",  # PPM ruling, four small lists (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-63.md",  # PPM ruling, four small lists (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-62.md",  # PPM ruling, four small lists (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-61.md",  # PPM ruling, four small lists (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-60.md",  # PPM ruling, four small lists (Haiku)
    _P3
    / "inversion-phase3-memory-score-2026-10-02.md",  # MEMORY_PATTERNS deposits first score (Haiku)
    _P3
    / "inversion-phase3-trust-score-2026-10-02.md",  # TRUST_PATTERNS deposits first score (Haiku)
    _P3
    / "inversion-phase3-analysis-score-2026-10-02.md",  # ANALYSIS_PATTERNS deposits first score (Haiku)
    _P3
    / "inversion-phase3-discovery-score-2026-10-02.md",  # DISCOVERY_PATTERNS deposits first score (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-02-59.md",  # PRIORITY late deposit (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-02-58.md",  # PRIORITY late deposit (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-02-57.md",  # PRIORITY late deposit (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-56.md",  # PRIORITY holdout re-score under the FLOOR-op scorer rule (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-55.md",  # PRIORITY holdout re-score under the FLOOR-op scorer rule (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-54.md",  # PRIORITY holdout re-score under the FLOOR-op scorer rule (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-02-53.md",  # PRIORITY holdout re-score under the FLOOR-op scorer rule (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-52.md",  # after attention_query/list_releases description sharpening (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-51.md",  # after attention_query/list_releases description sharpening (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-50.md",  # after attention_query/list_releases description sharpening (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-49.md",  # after attention_query/list_releases description sharpening (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-48.md",  # after attention_query/list_releases description sharpening (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-47.md",  # after attention_query/list_releases description sharpening (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-46.md",  # after attention_query/list_releases description sharpening (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-45.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-44.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-43.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-42.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-41.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-40.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-39.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-38.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-37.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-36.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-35.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-34.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-33.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-32.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-31.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-30.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-29.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-28.md",  # CXO/PPM evening ruling (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-27.md",  # CXO/PPM evening ruling (Haiku)
    _P3
    / "inversion-phase3-github-rescore-02-2026-10-01.md",  # 53 rows after CXO/PPM rulings + review_issue/list_issues description sharpening (Haiku, 50/53)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-26.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-25.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-24.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-23.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-22.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-21.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-20.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-19.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-18.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-17.md",  # CXO/PPM day-bundle ruling (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-16.md",  # ruled row, archived projects (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-15.md",  # ruled row, archived projects (Haiku)
    _P3
    / "inversion-phase3-ruled-rows-rescore-2026-10-01-14.md",  # ruled row, archived projects (Haiku)
    _P3
    / "inversion-phase3-status-rescore-2026-10-01.md",  # 46 rows after 4 anchored corrections + FLOOR-disposition scoring rule (Haiku, 29/46)
    _P3
    / "inversion-phase3-status-score-2026-10-01.md",  # 46 rows first score (Haiku, 15/46 — pre FLOOR-rule)
    _P3
    / "inversion-phase3-github-rescore-2026-10-01.md",  # 53 rows after the 21 list-op corrections (Haiku)
    _P3 / "inversion-phase3-github-score-2026-10-01.md",  # 53 rows first score (Haiku, 24/53)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-13.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-01.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-02.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-03.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-04.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-05.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-06.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-07.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-08.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-09.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-10.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-11.md",  # ruled row (Haiku)
    _P3 / "inversion-phase3-ruled-rows-rescore-2026-10-01-12.md",  # ruled row (Haiku)
    _P3
    / "inversion-phase3-plan-rows-rescore-2026-10-01-thisweekspri.md",  # 1 row, plan expectation (Haiku)
    _P3
    / "inversion-phase3-plan-rows-rescore-2026-10-01-nextweekspri.md",  # 1 row, plan expectation (Haiku)
    _P3
    / "inversion-phase3-plan-rows-rescore-2026-10-01-thismonthsnu.md",  # 1 row, plan expectation (Haiku)
    _P3
    / "inversion-phase3-temporal-rescore-2026-10-01.md",  # TEMPORAL category after the per-row sort (Haiku, 55/65)
    _P3
    / "inversion-phase3-next-to-do-rescore-2026-10-01.md",  # 1 row re-expected after the Haiku baseline (Haiku)
    # 2026-10-01: the SERVED model on alpha is Anthropic Haiku (the user's stored
    # key), not the dev scorer's gpt-4o-mini. This full-corpus Haiku run is the
    # verdict of record for every row; the per-list reports below it stay as
    # history and as the fallback for rows a later run omits.
    _P3 / "inversion-phase1-shadow-score-2026-10-01-haiku-baseline.md",  # 283 rows, served model
    _P3
    / "inversion-phase3-calendar-query-rescore-2026-10-01.md",  # 46 rows after CXO/PPM rulings (39/46)
    _P3
    / "inversion-phase3-priority-rescore-2026-10-01.md",  # 38 rows after CXO/PPM rulings (35/38)
    _P3
    / "inversion-phase3-calendar-rescore-2026-09-30.md",  # 46 rows re-scored after the description fix (32/46)
    _P3 / "inversion-phase3-calendar-score-2026-09-30.md",  # 46 rows: CALENDAR_QUERY (24/46)
    _P3 / "inversion-phase3-priority-score-2026-09-30.md",  # 38 rows: PRIORITY (26/38)
    _P3
    / "inversion-phase3-guidance-rescore-2026-09-28.md",  # 20 rows re-scored after the registry-description fix (18/20)
    _P3 / "inversion-phase3-guidance-score-2026-09-28.md",  # 20 rows: GUIDANCE (8/20 — NO-GO)
    _P3 / "inversion-phase3-todo-query-rescore-2026-09-27.md",  # 1 row, ruled destination
    _P3
    / "inversion-phase3-deposits-score-2026-09-27.md",  # 15 rows: REMINDER/REMINDER_QUERY/TODO_QUERY
]
# Backward-compatible name for the first deposits report (tests/docs cite it).
DEPOSITS_REPORT = PHASE3_REPORTS[-1]

# 2026-10-02: SURFACE-2 floor probes (scripts/inversion_phase3_surface2_floor_probe.py),
# newest first. A FLOOR-destination row whose pattern the router does not
# replace is honestly FAIL at surface 1 — but deleting the pattern hands the
# phrase to the LLM classifier, and when a frozen probe shows EVERY sample
# landing in the expected action's own category, the user reaches the same
# floor either way. Read, never assumed; a phrase absent from every probe
# gets no credit.
SURFACE2_FLOOR_PROBES: List[Path] = [
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-12-01-n10-anthropic-2195-change-to.md",  # issue 2195: "Actually, change the title to '…'" 10/10 EXECUTION/update_issue @0.95, claude-sonnet-4-6; update_issue is the row's ruled destination (Arch 11-06 11:49 exemption)
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-11-06-n10-anthropic-2271-hide.md",  # #2271 (Arch 11:13 bar): "hide the project Beta" 10/10 EXECUTION/hide_project @0.82, claude-sonnet-4-6; hide_project is an alias of archive_project_entry (the row's ruled destination) since 510fc2aa66
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-11-01-n5-anthropic-2197-deadline.md",  # #2197 (Arch 12:11): "when's the milestone deadline" 5/5 TEMPORAL/meeting_time @0.82 (a READ op), claude-sonnet-4-6 (anthropic leg only; openai has no credits)
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-10-n5-anthropic-nr.md",  # #1973 (b): "what am I working on?" 5/5 STATUS/get_project_status @0.95, claude-sonnet-4-6 (anthropic leg only; openai had no credits)
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-10-n5-anthropic-risk.md",  # #1973 (b): "what risk do we have in this plan" 5/5 ANALYSIS (READ ops), claude-sonnet-4-6 (anthropic leg only; openai had no credits)
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-09-n5-anthropic-1973.md",  # #1973 (b): 4 rows x 5, claude-sonnet-4-6, 20/20 same category; openai leg unmeasurable (account 429, no credits)
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-04-n5-anthropic-set9.md",  # 1933 re-verify: 10 ledgered misserved rows × 5, claude-sonnet-4-6
    _P3 / "inversion-phase3-surface2-floor-probe-2026-10-04-n5-openai-set9.md",  # same 10, gpt-4o
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-04-n5-anthropic-set8.md",  # PORTFOLIO dead claims × 5, claude-sonnet-4-6
    _P3 / "inversion-phase3-surface2-floor-probe-2026-10-04-n5-openai-set8.md",  # same 2, gpt-4o
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-03-n5-anthropic-set7.md",  # INSIGHT_PULL 8 rows × 5, claude-sonnet-4-6
    _P3 / "inversion-phase3-surface2-floor-probe-2026-10-03-n5-openai-set7.md",  # same 8, gpt-4o
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-03-n5-anthropic-set6.md",  # REPO_MANAGEMENT 12 rows × 5, claude-sonnet-4-6
    _P3 / "inversion-phase3-surface2-floor-probe-2026-10-03-n5-openai-set6.md",  # same 12, gpt-4o
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-02-n5-anthropic-set5.md",  # DISCOVERY/ANALYSIS/TRUST/MEMORY 62 rows × 5, claude-sonnet-4-6
    _P3 / "inversion-phase3-surface2-floor-probe-2026-10-02-n5-openai-set5.md",  # same 62, gpt-4o
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-02-n5-anthropic-set4.md",  # 40 GUIDANCE/STATUS open rows × 5, claude-sonnet-4-6
    _P3 / "inversion-phase3-surface2-floor-probe-2026-10-02-n5-openai-set4.md",  # same 40, gpt-4o
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-02-n5-anthropic-set3.md",  # 14 follow-ups (rail-by-name writes, TODO/TEMPORAL rows, a category row), claude-sonnet-4-6
    _P3 / "inversion-phase3-surface2-floor-probe-2026-10-02-n5-openai-set3.md",  # same 14, gpt-4o
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-02-n5-anthropic-set2.md",  # 43 PRIORITY retro-probe rows × 5, claude-sonnet-4-6 (GUIDANCE/STATUS rows of this run were mis-keyed and removed; see the file NOTE)
    _P3 / "inversion-phase3-surface2-floor-probe-2026-10-02-n5-openai-set2.md",  # same 43, gpt-4o
    # 2026-10-02, Arch's conditions: N=5 and the served model printed. Two
    # legs because alpha serves each user on THEIR key — both providers the
    # testers hold. A phrase is credited from the FIRST report that carries
    # it; the gate's all-samples rule applies within that report. The two
    # earlier reports (…-2026-10-02.md, …-b.md: N=3, no served line) are kept
    # as history and are REFUSED by report_served() if ever listed again.
    _P3
    / "inversion-phase3-surface2-floor-probe-2026-10-02-n5-anthropic.md",  # 9 phrases × 5, claude-sonnet-4-6, 45/45
    _P3 / "inversion-phase3-surface2-floor-probe-2026-10-02-n5.md",  # 9 phrases × 5, gpt-4o, 45/45
]


def _surface2_probe_rows(phrase: str) -> List[dict]:
    """All samples for ``phrase`` across SURFACE2_FLOOR_PROBES (newest file wins
    per phrase — a later re-probe supersedes an earlier one)."""
    import inversion_phase3_surface2_floor_probe as s2

    # Every served report that carries the phrase contributes its samples —
    # alpha serves each user on THEIR key, so both provider legs must agree;
    # a phrase that is unanimous on one leg and split on the other is NOT
    # credited (2026-10-02: "comment on 99" — 5/5 on claude-sonnet-4-6, 3/5
    # on gpt-4o; the ledger records that one as an accepted variance with
    # its reason rather than the gate pretending unanimity).
    rows: List[dict] = []
    for path in SURFACE2_FLOOR_PROBES:
        # Arch condition 1 (2026-10-02): a report that does not say which model
        # answered is REFUSED — the gpt-4o-mini/Haiku catch, one layer down.
        if s2.report_served(path) is None:
            continue
        rows.extend(s2.parse_report(path).get(phrase) or [])
    return rows


# The categories CanonicalHandlers dispatches as a whole (read from the
# source, not re-declared: services/intent_service/canonical_handlers.py).
#
# 2026-10-04 (Arch's split-predicate ruling, unparking "the rail owns every
# rail key"): introspects `claims_category`, NOT `can_handle`. Before that
# ruling, the category-membership literals (`IntentCategoryEnum.TEMPORAL`
# etc.) lived directly in `can_handle`'s own source, which is what this
# regex originally targeted. The split moved that category-only check into
# the new `claims_category` method; `can_handle` now just delegates to it
# before its own rail-key decline, so `can_handle`'s source no longer
# contains the literals at all — introspecting it here would silently
# return an EMPTY frozenset (regex finds nothing), not an error. See
# CanonicalHandlers.claims_category's own docstring for why the split exists
# (the multi-intent orchestrator cannot use a rail-aware predicate).
def _canonical_categories() -> frozenset:
    import inspect
    import re as _re

    from services.intent_service.canonical_handlers import CanonicalHandlers

    src = inspect.getsource(CanonicalHandlers.claims_category)
    return frozenset(_re.findall(r"IntentCategoryEnum\.([A-Z_]+)", src))


_CANONICAL_CATEGORIES = _canonical_categories()


def _floor_op_behind_unflipped_entry(action: str, op_categories: dict) -> bool:
    """A FLOOR-disposition op whose rail entry exists but whose flip group is
    NOT live (2026-10-03, read_floor_2): production still reaches it exactly as
    before the entry existed, by category, through the floor, because the
    consult only dispatches live groups. The read_floor adapters are routing
    adapters, never a disposition change (workflow_entries.py), so building one
    must not withdraw the floor credit a deleted list's rows already earned.
    Once the group IS live, the op is served by name and row_disposition's
    live branch credits it instead. Mirrors the flag via
    CURRENT_LIVE_CATEGORIES, which by rule changes in the same commit as any flip."""
    from services.intent_service.action_registry import (
        ACTION_REGISTRY,
        ActionDisposition,
        get_disposition,
    )
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    category = op_categories.get(action)
    if category is None or (category.upper(), action) not in ACTION_REGISTRY:
        return False
    if get_disposition(category, action) is not ActionDisposition.FLOOR:
        return False
    register_default_workflows()  # idempotent
    entry = get_action_workflows().get(action)
    if entry is None or not entry.flip_group:
        return False
    return entry.flip_group.upper() not in CURRENT_LIVE_CATEGORIES


def _surface2_reaches_floor(phrase: str, expected: str) -> Tuple[bool, str]:
    """True iff ``expected`` is an ``action:`` reached BY CATEGORY once surface 1
    is gone — (a) a FLOOR-disposition action (the floor engages for its
    category) or (b) an action in a category CanonicalHandlers dispatches as a
    whole (GUIDANCE, TEMPORAL, PORTFOLIO, CONVERSATION, PROVENANCE —
    ``can_handle`` is category-keyed; the action gate then disposes the action
    exactly as today) — AND a probe exists for ``phrase`` whose samples ALL
    land in that category. A rail-served action is reached by NAME and never
    takes this route. The per-row denominator (m-44) is in the reason."""
    if expected.startswith("category:"):
        # A category expectation IS the surface-2 question, directly.
        want = expected.split(":", 1)[1].upper()
        rows = _surface2_probe_rows(phrase)
        if not rows:
            return False, "no surface-2 probe for this phrase"
        hits = sum(1 for r in rows if r["category"] == want)
        if hits == len(rows):
            return (
                True,
                f"surface 2 reaches the ruled category ({want}) in {hits}/{len(rows)} probe samples",
            )
        return False, f"surface 2 lands in {want} only {hits}/{len(rows)} probe samples"
    if not expected.startswith("action:"):
        return False, "expected-not-action-shaped"
    action = expected.split(":", 1)[1]
    op_categories = p1._op_category_map()
    want = (op_categories.get(action) or "").upper()
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()  # idempotent
    if p1._expected_action_is_floor_disposition(
        action, op_categories
    ) or _floor_op_behind_unflipped_entry(action, op_categories):
        kind = "floor"
    elif want in _CANONICAL_CATEGORIES:
        kind = "canonical category"
    elif action in get_action_workflows():
        # A rail entry reached by NAME but not live-flagged (a write, or a
        # read outside the flag): once surface 1 is gone the LLM classifier
        # must name the SAME operation — category alone proves nothing.
        kind = "rail action by name"
    else:
        return False, f"{action} is neither FLOOR-disposition, canonical-category, nor a rail key"
    rows = _surface2_probe_rows(phrase)
    if not rows:
        return False, "no surface-2 probe for this phrase"
    if kind == "rail action by name":
        hits = sum(1 for r in rows if p0.same_operation(r["action"], action))
        if hits == len(rows):
            return (
                True,
                f"surface 2 names the same rail action ({action}) in {hits}/{len(rows)} probe samples",
            )
        return False, f"surface 2 names {action} only {hits}/{len(rows)} probe samples"
    hits = sum(1 for r in rows if r["category"] == want)
    if hits == len(rows):
        return (
            True,
            f"surface 2 reaches the same {kind} ({want}) in {hits}/{len(rows)} probe samples",
        )
    return False, f"surface 2 lands in {want} only {hits}/{len(rows)} probe samples"


def _surface2_misserve_safe(
    phrase: Optional[str], ruled_destination: Optional[str] = None
) -> Tuple[bool, str]:
    """#1933: is the mis-serve credit's premise — "the pattern claims a
    different op, so deleting it cannot make the fallback worse" — actually
    true for ``phrase``? It is NOT true when the fallback the phrase falls
    to once the pattern is gone (surface 2) lands on a WRITE or DESTRUCTIVE
    rail op: a deterministic wrong READ-ish answer (the old ``manage_portfolio``
    mis-claim) is not worse than today, but mis-routing "edit my project
    description" into ``update_document_query`` (effect WRITE) IS worse —
    that is a mutation nobody asked for, not an honest miss.

    Requires BOTH:
      1. a frozen surface-2 probe exists for ``phrase`` (no probe → no
         evidence the fallback is safe → never credited, reported as an
         honest open item rather than silently passed); and
      2. none of the probe's samples resolve to a REGISTERED rail op whose
         declared effect is WRITE or DESTRUCTIVE. Resolution reuses the
         SAME registry ``_surface2_reaches_floor``/``p0.same_operation``
         read — ``get_action_workflows()`` (alias-aware: ``update_document``
         and ``update_document_query`` are the same entry) — and the SAME
         declared-effect predicate the consent gate uses
         (``WorkflowEntry.needs_consent`` = effect >= WRITE; Arch's
         2026-08-09 ruling, never re-derived here). A sampled action absent
         from the registry (unknown/invented — an LLM hallucinating an op
         name) is NOT WRITE/DESTRUCTIVE by this check: only a REGISTERED
         non-READ rail op disqualifies (m-43 — this checks what the op
         actually DOES, not whether its name sounds mutating).

    One exemption (Arch, decisions.log 2026-11-06 11:49): a sample whose rail
    entry is the SAME entry object as the row's ``ruled_destination`` is the
    op the row was ruled to reach, behind its own gates, so it is not "worse".
    ``ruled_destination`` comes from the ledger row or the corpus row's
    ``action:`` expectation, never inferred from the phrase or the samples; a
    missing or unregistered destination exempts nothing, and every OTHER
    registered WRITE/DESTRUCTIVE sample still disqualifies (#2271: aliases of
    ``link_repo`` such as ``link_repository`` reach the ruled op).
    """
    if not phrase:
        return False, "mis-serve, no phrase threaded"
    rows = _surface2_probe_rows(phrase)
    if not rows:
        return False, "mis-serve, no surface-2 probe"
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()  # idempotent
    workflows = get_action_workflows()
    ruled_op = (ruled_destination or "").split(":", 1)[-1] if ruled_destination else ""
    ruled_entry = workflows.get(ruled_op) if ruled_op else None
    bad = []
    exempted = 0
    for r in rows:
        sampled_action = r.get("action") or ""
        entry = workflows.get(sampled_action)
        if entry is not None and entry.needs_consent:  # effect >= WRITE
            if ruled_entry is not None and entry is ruled_entry:
                exempted += 1
                continue  # the ruled destination's own entry (Arch 11-06 11:49)
            bad.append(sampled_action)
    if bad:
        return False, (
            f"surface 2 lands a WRITE/DESTRUCTIVE op ({bad[0]}) in {len(bad)}/{len(rows)} "
            "probe samples — the fallback would be WORSE, not cannot-be-worse"
        )
    # Arch 11-06 14:09: when the exemption applied, say so; "no WRITE op" is untrue
    # when the samples land on the ruled destination's own write.
    if exempted == len(rows):
        landed = "lands only on the ruled destination's own entry"
    elif exempted:
        landed = "lands on no WRITE/DESTRUCTIVE op but the ruled destination's own entry"
    else:
        landed = "lands on no WRITE/DESTRUCTIVE op"
    return True, f"surface 2 {landed} in {len(rows)}/{len(rows)} probe samples"


DELETED_PATTERNS_JSON = ROOT / "scripts" / "inversion_phase3_deleted_patterns.json"

# The --live categories every Phase-3 deletion run (gate GO reads, deletion
# commits, non-regression ledger pins) has used throughout this epic —
# promoted to a single shared constant 2026-10-01 (#1595 Phase 3 fourth
# deletion) when a second caller needed it (TestChatPointersReachabilityRatchet
# ._phase3_ledger_resolve, tests/test_architecture_enforcement.py): a POINTER
# phrase ledgered under an entry with a MISMATCH-but-live-route row (e.g.
# TEMPORAL_PATTERNS' "what is on my calendar") needs this exact set to pass
# check_deleted_entry_non_regression — the "unknown" (cats=None) strictest
# reading, correct for an entry with no deployment context, is NOT what the
# reachability ratchet wants: it exists to confirm a chat pointer resolves
# the way PRODUCTION actually resolves it, and production's live flag does
# carry these categories (dispatch-verified, repeatedly, across this epic).
# "Reuse it, don't re-implement it" — same principle as Arch's gate-defect
# ruling (mailboxes/lead/read/rule-arch-to-lead-cc-ppm-cxo-temporal-...-
# 2026-10-01.md) applied to this constant specifically.
# Mirrors alpha's PIPER_INVERSION_LIVE_CATEGORIES. Updated 2026-10-03 (Lead):
# + DELETE_TODO (PM flipped 10-01) and + READ_FLOOR (PM flipped 10-03 ~09:5x,
# v166) — the constant had lagged production by one token for two days,
# which is exactly the stale-ref shape CLAUDE.md warns about; re-read the
# flag whenever a wave flips and change this line in the same commit.
CURRENT_LIVE_CATEGORIES: frozenset = frozenset(
    {
        # + COMPLETE_TODO (2026-10-09, Lead): alpha's live flag gained this
        # token on 2026-10-07 — re-read the flag whenever a wave flips and
        # change this line in the same commit (same discipline as the
        # DELETE_TODO/READ_FLOOR update above).
        # + ADD_PROJECT (2026-10-18, Lead; Arch's #2069 ruling 07:22, one op
        # token, never PORTFOLIO): the add-project turn fell to the legacy
        # path with no router args because the op was not live. Mirror
        # commit lands BEFORE xian sets the token on piper-morgan (Arch's
        # condition 3); near-miss screen 9/9 clean (condition 2).
        # + SET_DEFAULT_REPO (2026-10-31, CIO; Arch's #2230 ruling, one op
        # token, never QUERY; xian's by-name word 20:21): allowlisted WRITE
        # with no flip_group, so the turn got no-match. Mirror commit lands
        # BEFORE the token is set on piper-morgan, after the v0.9.0.0 checks.
        # + UPDATE_ISSUE (2026-11-28, Lead; Arch's GO for issue 2469, mail
        # 01M8J5WVGG, one op token, never QUERY): the title phrasings reached an
        # unwired action because the op was not live. Mirror commit lands BEFORE
        # xian sets the token on piper-morgan, as for ADD_PROJECT.
        # + LINK_REPO and UNLINK_REPO (2026-12-05, Lead; Arch's ruling for issue 2526,
        # mail 01M93CNMVQ, two op tokens, never PORTFOLIO): unlink had no door on beta
        # (the legacy classifier named `unlink_repository`, registered nowhere), and
        # link worked only through the legacy door. Local measure on both providers
        # first (dev/2026/12/05/2526-link-unlink-local/). Mirror commit lands BEFORE
        # xian sets the tokens on piper-morgan, as for ADD_PROJECT and UPDATE_ISSUE.
        "ADD_PROJECT",
        "COMPLETE_TODO",
        "CREATE_REMINDER",
        "CREATE_TODO",
        "DELETE_TODO",
        "LINK_REPO",
        "READ_CANONICAL",
        "READ_FLOOR",
        "READ_FLOOR_2",
        "READ_PORTFOLIO",
        "READ_REFERENT",
        "READ_STATUS",
        "READ_STRATEGIC",
        "READ_SYNTHESIS",
        "READ_TEMPORAL",
        "SET_DEFAULT_REPO",
        "UNLINK_REPO",
        "UPDATE_ISSUE",
    }
)

_ROUTE_CELL_RE = re.compile(r"^`([^`]+)`(?:\s*@([0-9.]+))?$")


# ---------------------------------------------------------------------------
# Layer 1 — surface-1 claim census (no LLM, no re-matching: reuses the
# pre-claim shadow probe's own claiming-list threading).
# ---------------------------------------------------------------------------


@dataclass
class ClaimResult:
    pattern_list: Optional[str]
    action: Optional[str]
    category: Optional[str]
    entry_surface: Optional[str]  # "pre_classify" | "detect_multiple_intents" | None


def claim_for_phrase(pc, phrase: str) -> ClaimResult:
    """Surface 1's claim for one corpus phrase, exactly as production's two
    entry points would claim it — no new matching logic.

    Precedence: ``pre_classify_with_pattern_list`` (the single-intent entry,
    ``classifier.classify``'s branch) wins if it claims; otherwise
    ``detect_multiple_intents``'s PRIMARY intent (the ``classify_multiple``
    entry) is consulted. This mirrors the two claim sites the pre-claim
    shadow probe itself instruments (intent-routing-stack.md, surface 1) —
    a row claimed by neither is UNCLAIMED, never guessed.
    """
    single_intent, single_list = pc.pre_classify_with_pattern_list(phrase)
    if single_intent is not None:
        return ClaimResult(
            pattern_list=single_list,
            action=single_intent.action,
            category=(
                single_intent.category.value
                if hasattr(single_intent.category, "value")
                else str(single_intent.category)
            ),
            entry_surface="pre_classify",
        )

    multi = pc.detect_multiple_intents(phrase)
    primary = multi.primary_intent
    if primary is not None:
        idx = next((i for i, it in enumerate(multi.intents) if it is primary), None)
        multi_list = (
            multi.pattern_lists[idx] if idx is not None and idx < len(multi.pattern_lists) else None
        )
        return ClaimResult(
            pattern_list=multi_list,
            action=primary.action,
            category=(
                primary.category.value
                if hasattr(primary.category, "value")
                else str(primary.category)
            ),
            entry_surface="detect_multiple_intents",
        )

    return ClaimResult(pattern_list=None, action=None, category=None, entry_surface=None)


# ---------------------------------------------------------------------------
# Layer 2 — router verdicts, parsed from the existing shadow-score reports
# (no LLM calls here; the reports already carry the LLM-produced verdicts).
# ---------------------------------------------------------------------------


@dataclass
class RouterLookup:
    route: Optional[str]
    conf: Optional[float]
    verdict: str  # "MATCH" | "MISMATCH" | "REVIEW" | "UNSCORED"
    source_table: Optional[str]


def _parse_route_cell(cell: str) -> Tuple[Optional[str], Optional[float]]:
    m = _ROUTE_CELL_RE.match(cell.strip())
    if not m:
        return None, None
    route = m.group(1)
    conf = float(m.group(2)) if m.group(2) else None
    return route, conf


def parse_asserted_rows(path: Path) -> List[dict]:
    """Parse a Phase-1 report's '## Row detail (asserted rows)' table,
    RETAINING the route column that
    ``inversion_phase1_shadow_score.parse_phase1_report_row_detail`` drops
    (that function is the scorer's shared-subset input, whose shape this
    script deliberately doesn't touch — see the module docstring on why a
    separate parser, not a shared-code edit, was the lower-risk reuse here).
    Same column-split idiom as that function; same table shape
    (``| phrase | category | expected | router route @conf | verdict | note |``).
    """
    lines = path.read_text().splitlines()
    try:
        start = next(
            i for i, line in enumerate(lines) if line.strip() == "## Row detail (asserted rows)"
        )
    except StopIteration:
        raise ValueError(f"{path}: no '## Row detail (asserted rows)' section")
    rows: List[dict] = []
    in_table = False
    for line in lines[start + 1 :]:
        stripped = line.strip()
        if stripped.startswith("| phrase |"):
            in_table = True
            continue
        if not in_table:
            continue
        if stripped.startswith("|---"):
            continue
        if not stripped.startswith("|"):
            break
        cols = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cols) < 6:
            continue
        phrase, category, expected, route_cell, verdict, _note = cols[:6]
        route, conf = _parse_route_cell(route_cell)
        rows.append(
            {
                "phrase": phrase,
                "category": category,
                "expected": expected,
                "route": route,
                "conf": conf,
                "verdict": verdict,
            }
        )
    if not rows:
        raise ValueError(f"{path}: parsed zero rows from '## Row detail (asserted rows)'")
    return rows


def parse_review_rows(path: Path) -> List[dict]:
    """Parse a Phase-1 report's '## REVIEW rows' table
    (``| phrase | category | router route @conf | rationale | source |``).
    No existing parser covers this table shape (the asserted-rows parsers
    both skip REVIEW rows by construction); this is markdown-table parsing,
    not a second pass over surface-1's regex patterns, so it is outside the
    Phase-3 prompt's "never re-match" constraint."""
    lines = path.read_text().splitlines()
    try:
        start = next(
            i
            for i, line in enumerate(lines)
            if line.strip()
            == "## REVIEW rows — the router's answers as data (informational, unscored)"
        )
    except StopIteration:
        raise ValueError(f"{path}: no '## REVIEW rows' section")
    rows: List[dict] = []
    in_table = False
    for line in lines[start + 1 :]:
        stripped = line.strip()
        if stripped.startswith("| phrase |"):
            in_table = True
            continue
        if not in_table:
            continue
        if stripped.startswith("|---"):
            continue
        if not stripped.startswith("|"):
            break
        cols = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cols) < 5:
            continue
        phrase, category, route_cell, _rationale, _source = cols[:5]
        route, conf = _parse_route_cell(route_cell)
        rows.append({"phrase": phrase, "category": category, "route": route, "conf": conf})
    if not rows:
        raise ValueError(f"{path}: parsed zero rows from '## REVIEW rows'")
    return rows


class RouterReports:
    """Joins a corpus phrase to its router verdict, applying the documented
    TEMPORAL-rescore precedence. Built once; reused per row."""

    def __init__(
        self,
        full_report: Path,
        temporal_report: Path,
        phase3_reports: Optional[List[Path]] = None,
    ):
        self.full_asserted = parse_asserted_rows(full_report)
        self.full_review = parse_review_rows(full_report)
        self.temporal_asserted = parse_asserted_rows(temporal_report)
        self.temporal_review = parse_review_rows(temporal_report)
        # Phase-3 reports, newest first; asserted-rows table only (their
        # REVIEW tables are empty boilerplate — parse_review_rows would raise
        # on zero rows). A missing file is skipped: a report is evidence when
        # present, never a crash when absent.
        self.deposits_asserted: List[dict] = []
        for rp in phase3_reports or []:
            if rp.exists():
                self.deposits_asserted.extend(parse_asserted_rows(rp))

        self._full_asserted_by_norm = {p1._norm_phrase(r["phrase"]): r for r in self.full_asserted}
        self._full_review_by_norm = {p1._norm_phrase(r["phrase"]): r for r in self.full_review}
        self._temporal_asserted_by_norm = {
            p1._norm_phrase(r["phrase"]): r for r in self.temporal_asserted
        }
        self._temporal_review_by_norm = {
            p1._norm_phrase(r["phrase"]): r for r in self.temporal_review
        }
        # First occurrence wins (newest report first) — never overwrite.
        self._deposits_asserted_by_norm: Dict[str, dict] = {}
        for r in self.deposits_asserted:
            self._deposits_asserted_by_norm.setdefault(p1._norm_phrase(r["phrase"]), r)

    @staticmethod
    def _find(norm: str, table: Dict[str, dict]) -> Optional[dict]:
        if norm in table:
            return table[norm]
        candidates = p1._prefix_candidates(norm, table.keys())
        if len(candidates) == 1:
            return table[candidates[0]]
        return None

    def lookup(self, phrase: str, category: str) -> RouterLookup:
        norm = p1._norm_phrase(phrase)
        search_order: List[Tuple[str, Dict[str, dict], bool]] = []
        # Phase-3 reports checked first, all categories, newest report first:
        # they carry only conversion-deposit rows and ruled re-scores, none of
        # which overlap FULL_REPORT or TEMPORAL_RESCORE_REPORT's phrases, so
        # this is additive, not an override of the TEMPORAL precedence below.
        if self._deposits_asserted_by_norm:
            search_order.append(("deposits-asserted", self._deposits_asserted_by_norm, True))
        if category == "TEMPORAL":
            search_order.append(
                ("temporal-rescore-asserted", self._temporal_asserted_by_norm, True)
            )
            search_order.append(("temporal-rescore-review", self._temporal_review_by_norm, False))
        search_order.append(("full-asserted", self._full_asserted_by_norm, True))
        search_order.append(("full-review", self._full_review_by_norm, False))

        for source, table, is_asserted in search_order:
            hit = self._find(norm, table)
            if hit is None:
                continue
            if is_asserted:
                return RouterLookup(
                    route=hit["route"],
                    conf=hit["conf"],
                    verdict=hit["verdict"],
                    source_table=source,
                )
            return RouterLookup(
                route=hit["route"], conf=hit["conf"], verdict="REVIEW", source_table=source
            )
        return RouterLookup(route=None, conf=None, verdict="UNSCORED", source_table=None)


# ---------------------------------------------------------------------------
# Layer 3 — the live flag's routable set (reused, not re-implemented).
# ---------------------------------------------------------------------------


def live_set(explicit: Optional[str]) -> Tuple[Optional[frozenset], str]:
    """Returns (cats, source). cats is None iff the flag is genuinely unknown
    (unset AND no --live override) — callers must handle that honestly
    rather than treating it as empty."""
    if explicit is not None:
        cats = frozenset(t.strip().upper() for t in explicit.split(",") if t.strip())
        return cats, "--live"
    import os

    raw = os.environ.get("PIPER_INVERSION_LIVE_CATEGORIES", "")
    if raw.strip():
        from services.intent_service.inversion_live import live_categories

        return live_categories(), "PIPER_INVERSION_LIVE_CATEGORIES (env)"
    return None, "unknown"


def expected_action_is_live(expected: str, cats: Optional[frozenset]) -> Tuple[bool, str]:
    """Condition (c): is this corpus row's corpus-EXPECTED action already a
    member of the live flag's routable set? Only applicable to
    ``action:<name>`` expectations (category:/REVIEW expectations don't name
    a single action to check). Reuses inversion_live.resolve_live_match —
    the SAME function the live consult itself calls — never re-derived."""
    if cats is None:
        return False, "live-set-unknown"
    if not expected.startswith("action:"):
        return False, "expected-not-action-shaped"
    action = expected.split(":", 1)[1]

    from services.intent_service.inversion_live import (
        _category_by_operation,
        _effect_guard_passes,
        resolve_live_match,
    )
    from services.intent_service.inversion_router import derive_routing_grammar
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()  # idempotent
    grammar = derive_routing_grammar()
    canonical = grammar.alias_to_canonical.get(action, action)
    category = _category_by_operation(grammar).get(action)
    entry = get_action_workflows().get(action)
    # Arch, 2026-10-01: "live" at the gate must mean what it means in
    # production. consult_inversion_live dispatches ONLY rail keys
    # (get_action_workflows) that pass the #1677 effect guard — a name that
    # merely matches the flag (op / group / category) but has no WorkflowEntry
    # (e.g. get_current_time, CANONICAL/floor-routed) can never be served by
    # the live consult, so a GO on its rows would delete a pattern for rows
    # the router will never dispatch. Same functions production uses, never
    # re-derived; checked BEFORE naming so the reason names the real gap.
    if entry is None:
        return False, "not-live (no WorkflowEntry — the live consult dispatches rail keys only)"
    if not _effect_guard_passes(entry, action, canonical):
        return False, "not-live (WorkflowEntry fails the #1677 effect guard)"
    flip_group = entry.flip_group
    match = resolve_live_match(
        operation=action, canonical=canonical, flip_group=flip_group, category=category, cats=cats
    )
    if match is None:
        return False, f"not-live (checked op/canonical/group/category, none in {sorted(cats)})"
    return True, f"live via {match}"


# ---------------------------------------------------------------------------
# The census + per-list verdict
# ---------------------------------------------------------------------------


@dataclass
class RowRecord:
    phrase: str
    category: str
    expected: str
    source: str
    claim: ClaimResult
    router: RouterLookup
    row_ok: bool
    reason: str


@dataclass
class ListVerdict:
    list_name: str
    literal_count: int
    rows: List[RowRecord] = field(default_factory=list)
    deletable: bool = False
    failing_rows: List[RowRecord] = field(default_factory=list)


def _sub_threshold(router: "RouterLookup") -> Optional[str]:
    """Production dispatches a live op only at confidence >= live_min_confidence()
    (0.8 default); below it the consult STANDS DOWN exactly as on NONE. The
    MISMATCH arm has applied this since 2026-10-01; the MATCH and REVIEW-agrees
    arms did not, so a 0.72 MATCH read as "the consult owns this phrase" (#1973,
    Arch's ruling 2026-10-09: the threshold applies in every arm). Returns the
    stand-down reason when the score is KNOWN and below threshold; None
    otherwise (a report row without a confidence is not failed here)."""
    from services.intent_service.inversion_live import live_min_confidence

    min_conf = live_min_confidence()
    if router.conf is not None and router.conf < min_conf:
        return (
            f"router named {router.route} @{router.conf} < dispatch threshold {min_conf} "
            "— the consult stands down"
        )
    return None


def row_disposition(
    claim: ClaimResult,
    router: RouterLookup,
    expected: str,
    cats: Optional[frozenset],
    phrase: Optional[str] = None,
) -> Tuple[bool, str]:
    """The per-row deletion rule, factored out of build_census so it can be
    pinned with synthetic inputs (2026-10-01). Returns (row_ok, reason).
    A row is OK to lose its pattern when the router already owns the phrase
    live (MATCH, agreeing REVIEW, or a MISMATCH whose ROUTER route is a live
    op); it is NOT OK when the router declined (the pattern is the live
    path), when the destination merely exists, or when nothing scored it."""
    row_ok = False
    reason = ""
    if claim.pattern_list is None:
        # Unclaimed by surface 1 — not part of any list's census, but
        # still recorded (denominator: claimed + unclaimed == corpus size).
        reason = "unclaimed-by-surface-1"
    elif router.verdict == "MATCH":
        # 2026-10-02 (Lead, found by the GUIDANCE lane's STOP): a MATCH says
        # the router NAMES the ruled op — it does not say the consult SERVES
        # it. On a non-live op (a floor action, a canonical-category action)
        # the consult stands down and the phrase goes to surface 2 exactly as
        # a declined row does, so "MATCH" alone is the same unmeasured hand-
        # off condition (d) exists for. A MATCH credits the row when the op
        # is live (the consult owns it) OR when the surface-2 probe shows the
        # same category every sample; otherwise it is open, named as such.
        live_ok, live_reason = expected_action_is_live(expected, cats)
        stand_down = _sub_threshold(router)
        if live_ok and stand_down:
            live_ok, live_reason = False, stand_down
        if expected in ("floor", "plan"):
            # A ruled floor/plan expectation names no operation to serve: the
            # router declining (floor) or planning (plan) IS the destination,
            # and surface 2 reaches the floor for any category. Nothing to
            # probe — the MATCH is the whole claim.
            row_ok = True
            reason = f"MATCH (ruled {expected})"
        elif live_ok:
            row_ok = True
            reason = f"MATCH (expected action {live_reason})"
        elif (
            expected.startswith("category:")
            and router.route
            and not stand_down
            and expected_action_is_live(f"action:{router.route}", cats)[0]
        ):
            # A category expectation matched by a LIVE op the router named:
            # the consult dispatches that op — it owns the phrase.
            row_ok = True
            reason = f"MATCH (ruled category; the router's own route {router.route} is live)"
        else:
            s2_ok, s2_reason = (
                _surface2_reaches_floor(phrase, expected)
                if phrase
                else (False, "no phrase threaded")
            )
            if s2_ok:
                row_ok = True
                reason = f"MATCH on a non-live op, and {s2_reason}"
            elif (
                expected.startswith("action:")
                and claim.action
                and not p0.same_operation(claim.action, expected.split(":", 1)[1])
            ):
                # The same mis-serve rule as the MISMATCH branch: the pattern
                # claims a DIFFERENT op than the ruled one, so it already
                # serves this row wrong (2026-10-02: STATUS_PATTERNS claims
                # "what are my projects?" as get_project_status; ruled
                # manage_portfolio) — but "deleting it cannot make the
                # fallback worse" only holds when surface 2 (what the phrase
                # falls to once the pattern is gone) doesn't land on a
                # WRITE/DESTRUCTIVE mis-route (#1933). Gated, never assumed.
                ms_ok, ms_reason = _surface2_misserve_safe(phrase, expected)
                if ms_ok:
                    row_ok = True
                    reason = (
                        f"MATCH on a non-live op, and the pattern mis-serves this row "
                        f"(claim={claim.action} != ruled {expected}) — deleting cannot make the "
                        f"fallback worse; {ms_reason}"
                    )
                else:
                    reason = (
                        f"MATCH on a non-live op; the pattern mis-serves this row "
                        f"(claim={claim.action} != ruled {expected}) but {ms_reason} — not credited"
                    )
            else:
                reason = (
                    f"MATCH on a NON-LIVE op ({live_reason}) — the consult stands down, so "
                    f"deletion hands this phrase to surface 2; {s2_reason}"
                )
    elif router.verdict == "REVIEW":
        if router.route is not None and p0.same_operation(router.route, claim.action or ""):
            live_ok, live_reason = expected_action_is_live(
                f"action:{claim.action}" if claim.action else expected, cats
            )
            stand_down = _sub_threshold(router)
            if live_ok and stand_down:
                live_ok, live_reason = False, stand_down
            if live_ok:
                row_ok = True
                reason = (
                    f"REVIEW-agrees (route={router.route} == claim={claim.action}; {live_reason})"
                )
            else:
                s2_ok, s2_reason = (
                    _surface2_reaches_floor(phrase, f"action:{claim.action}")
                    if phrase and claim.action
                    else (False, "no phrase threaded")
                )
                if s2_ok:
                    row_ok = True
                    reason = f"REVIEW-agrees on a non-live op, and {s2_reason}"
                else:
                    reason = (
                        f"REVIEW-agrees (route={router.route} == claim={claim.action}) but on a "
                        f"NON-LIVE op ({live_reason}); {s2_reason}"
                    )
        else:
            live_ok, live_reason = expected_action_is_live(expected, cats)
            if live_ok:
                row_ok = True
                reason = f"REVIEW-disagrees but expected action {live_reason}"
            else:
                reason = (
                    f"REVIEW-disagrees (route={router.route} != claim={claim.action}); "
                    f"{live_reason}"
                )
    elif router.verdict == "MISMATCH":
        # 2026-10-01 (Lead, found on CALENDAR's GO read): a MISMATCH is
        # harmless to delete only when the ROUTER's answer is itself a
        # live operation — then the live consult already owns the phrase
        # and the pattern is dead weight. When the router said NONE /
        # CLARIFY / REFUSED, or named an op the live set can't dispatch,
        # the consult STANDS DOWN and surface 1 — this pattern — is the
        # live path; deleting it moves the phrase to the LLM classifier.
        # The old rule checked the EXPECTED action's liveness, which is
        # the wrong object (m-43): it says the destination exists, not
        # that the router reaches it.
        route_is_op = (
            bool(router.route)
            and router.route.upper()
            not in (
                "NONE",
                "CLARIFY",
                "REFUSED",
                "ERROR",
            )
            and not str(router.route).startswith("PLAN[")
        )
        # 2026-10-01 (Lead, found on STATUS's score: "show today's
        # assignments" → meeting_time @0.6): production dispatches a live op
        # only at confidence >= live_min_confidence() (0.8 default). Below
        # it the consult STANDS DOWN exactly as on NONE, so a sub-threshold
        # op must not read as "the consult owns this phrase". Same object
        # the consult itself checks, never re-derived.
        from services.intent_service.inversion_live import live_min_confidence

        min_conf = live_min_confidence()
        if route_is_op and (router.conf is None or router.conf < min_conf):
            live_ok, live_reason = (
                False,
                f"router named {router.route} @{router.conf} < dispatch threshold {min_conf} "
                "— the consult stands down",
            )
        else:
            live_ok, live_reason = (
                expected_action_is_live(f"action:{router.route}", cats)
                if route_is_op
                else (False, f"router did not name an operation (route={router.route})")
            )
        if live_ok:
            row_ok = True
            reason = (
                f"MISMATCH but the router's own route {live_reason} — the consult owns this phrase"
            )
        elif (
            expected.startswith("action:")
            and claim.action
            and not p0.same_operation(claim.action, expected.split(":", 1)[1])
        ) or (expected in ("floor", "plan") and claim.action):
            # 2026-10-01 (Lead, found on TEMPORAL after the CALENDAR deletion):
            # the pattern IS the live path here, but it serves the row WRONG —
            # its claim disagrees with the ruled destination (e.g. TEMPORAL
            # claims "pull up my calendar" as get_current_time; ruled
            # week_calendar / floor). Deleting it moves the fallback from a
            # deterministic wrong answer to the LLM classifier — but that can
            # only be "cannot be worse" when the LLM classifier's own answer
            # (surface 2, measured) isn't itself a WRITE/DESTRUCTIVE mis-route
            # (#1933: deleting a pattern that mis-serves a row as "unrecognized"
            # is fine; deleting one whose fallback mutates something is not).
            # Gated, never assumed; a missing probe is an honest open item,
            # not a free pass. The row stays open for the ROUTER regardless
            # (it still declined), which is a grammar question, not a reason
            # to keep a mis-serving regex.
            ms_ok, ms_reason = _surface2_misserve_safe(
                phrase, expected if expected.startswith("action:") else None
            )
            if ms_ok:
                row_ok = True
                reason = (
                    f"MISMATCH and the router declined (route={router.route}), but the pattern "
                    f"mis-serves this row (claim={claim.action} != ruled {expected}) — deleting "
                    f"cannot make the fallback worse; {ms_reason}"
                )
            else:
                reason = (
                    f"MISMATCH and the router declined (route={router.route}); the pattern "
                    f"mis-serves this row (claim={claim.action} != ruled {expected}) but "
                    f"{ms_reason} — not credited"
                )
        else:
            # 2026-10-02 (Lead, STATUS's three sub-threshold rows): the pattern
            # IS the live path and it serves the row RIGHT — but its
            # destination is the FLOOR. Deleting it hands the phrase to
            # surface 2; if a frozen probe shows the LLM classifier landing
            # it in the same category every time, the user reaches the same
            # floor and the pattern is not load-bearing. Measured, not assumed.
            s2_ok, s2_reason = (
                _surface2_reaches_floor(phrase, expected)
                if phrase
                else (False, "no phrase threaded")
            )
            if s2_ok:
                row_ok = True
                reason = (
                    f"MISMATCH (route={router.route}) but the destination is reached by category and "
                    f"{s2_reason} — the pattern is not load-bearing"
                )
            else:
                reason = (
                    f"MISMATCH (route={router.route} != expected {expected}); the pattern is the "
                    f"live path for this phrase — {live_reason}; {s2_reason}"
                )
    else:  # UNSCORED
        # 2026-10-01: an unscored row is a row we know nothing about. The
        # pre-deposit rule let "expected action live" stand in for a
        # verdict; with deposits + the served-model baseline there is no
        # excuse for not scoring it. Never OK.
        live_ok, live_reason = False, "UNSCORED — score it (one router call); no verdict, no GO"
        if live_ok:
            row_ok = True
            reason = f"UNSCORED but expected action {live_reason}"
        else:
            reason = f"UNSCORED; {live_reason}"

    return row_ok, reason


# Arch 2026-10-04 / 2026-10-09: pre-classifier lists that are NOT routing claims —
# skipped BY NAME, with the reason, never by inference (so a future scan neither
# re-lists them as deletion work nor silently drops a list that later starts
# routing). They still count toward the literal-ratchet CEILING (nothing may
# grow); they are only excluded from the Phase 3 routing TAIL.
NOT_ROUTING: Dict[str, str] = {
    # FILE_REFERENCE_PATTERNS was the one entry (Arch 10-04/10-09, "context flag");
    # Arch 2026-10-13 (decisions.log 4905a9d746) found the flag unconsumed and the
    # list was DELETED outright (Lead, same day). The dict stays so a future
    # non-routing list is still skipped BY NAME with its reason, never by inference.
}


def routing_tail(literal_counts: Dict[str, int]) -> int:
    """Live literals in the Phase 3 ROUTING tail (all lists minus NOT_ROUTING)."""
    return sum(n for name, n in literal_counts.items() if name not in NOT_ROUTING)


def build_census(cats: Optional[frozenset]) -> Tuple[List[RowRecord], Dict[str, ListVerdict]]:
    from services.intent_service.pre_classifier import PreClassifier

    rows = p0.load_corpus()
    literal_counts = pattern_literal_counts.per_list_literal_counts()

    records: List[RowRecord] = []
    by_list: Dict[str, ListVerdict] = {
        name: ListVerdict(list_name=name, literal_count=count)
        for name, count in literal_counts.items()
    }

    reports = RouterReports(FULL_REPORT, TEMPORAL_RESCORE_REPORT, PHASE3_REPORTS)

    for r in rows:
        phrase = r["phrase"]
        category = r.get("category", "")
        expected = r.get("expected", "")
        source = r.get("source", "")

        claim = claim_for_phrase(PreClassifier, phrase)
        router = reports.lookup(phrase, category)

        row_ok, reason = row_disposition(claim, router, expected, cats, phrase=phrase)
        rec = RowRecord(
            phrase=phrase,
            category=category,
            expected=expected,
            source=source,
            claim=claim,
            router=router,
            row_ok=row_ok,
            reason=reason,
        )
        records.append(rec)

        if claim.pattern_list is not None:
            lv = by_list.setdefault(
                claim.pattern_list,
                ListVerdict(
                    list_name=claim.pattern_list,
                    literal_count=literal_counts.get(claim.pattern_list, 0),
                ),
            )
            lv.rows.append(rec)
            if not row_ok:
                lv.failing_rows.append(rec)

    for lv in by_list.values():
        lv.deletable = (
            lv.list_name not in NOT_ROUTING and len(lv.rows) > 0 and len(lv.failing_rows) == 0
        )

    return records, by_list


# ---------------------------------------------------------------------------
# Layer 4 — pattern→corpus conversion check for a DELETABLE list.
# ---------------------------------------------------------------------------


def _clean_for_matching(message: str) -> str:
    """The exact two-line preprocessing
    ``PreClassifier.pre_classify_with_pattern_list`` applies before matching
    (its own docstring/body, replicated verbatim here — NOT new matching
    logic, just the cleaning step, so ``_first_pattern_match`` sees the same
    string production matched against)."""
    import string

    clean_msg = message.strip().lower()
    return clean_msg.rstrip(string.punctuation + "!?.,;:😊🙂👋")


def unexercised_literals(list_name: str, claimed_rows: List[RowRecord]) -> List[str]:
    """For a DELETABLE list, which of its regex literals matched NO corpus
    row at all. Calls the production matcher (``PreClassifier._first_pattern_match``)
    on each claiming row's cleaned text against the ALREADY-KNOWN claiming
    list — reusing the real matcher on a known list is not the "second
    regex pass" the Phase-3 prompt prohibits (that phrase means inventing
    new matching/claim logic; this calls the existing one, read-only, to
    report which literal fired)."""
    from services.intent_service.pre_classifier import PreClassifier

    patterns = getattr(PreClassifier, list_name, None)
    if patterns is None:
        return []
    exercised: set = set()
    for rec in claimed_rows:
        cleaned = _clean_for_matching(rec.phrase)
        match = PreClassifier._first_pattern_match(cleaned, patterns)
        if match is not None:
            exercised.add(match.re.pattern)
    return [p for p in patterns if p not in exercised]


def PreClassifier_claims_any(list_name: str, phrase: str, survivors: Dict[str, List[str]]) -> bool:
    """True iff ``phrase`` is claimed by one of the SURVIVING literals — i.e. a
    failing row that no survivor covers (the matcher found no literal, e.g. a
    row claimed via a synthetic/inline list) blocks the partial verdict."""
    return any(phrase in phrases for phrases in survivors.values())


def load_bearing_literals(list_name: str, failing_rows: List[RowRecord]) -> Dict[str, List[str]]:
    """PARTIAL deletion (2026-10-02, found on GUIDANCE/STATUS): a list whose
    rows are all OK but a few is not NO-GO as a whole — the literals the
    FAILING rows depend on are load-bearing and SURVIVE; every other literal
    goes. Returns {literal: [failing phrases it claims]}, resolved with the
    production matcher exactly as ``unexercised_literals`` does. A list with
    survivors is reported as "GO (partial)" with the exact survivor set, so
    the deletion lane empties everything but those and the ceiling drops by
    literals − survivors."""
    from services.intent_service.pre_classifier import PreClassifier

    patterns = getattr(PreClassifier, list_name, None)
    if patterns is None:
        return {}
    survivors: Dict[str, List[str]] = {}
    for rec in failing_rows:
        cleaned = _clean_for_matching(rec.phrase)
        match = PreClassifier._first_pattern_match(cleaned, patterns)
        if match is not None:
            survivors.setdefault(match.re.pattern, []).append(rec.phrase)
    return survivors


_PLAN_LABEL_RE = re.compile(r"^PLAN\[(.*)\]$")


def plan_ops_from_label(route: Optional[str]) -> List[str]:
    """``PLAN[a→b→c]`` (the scorer's route label, #1595 unit 4b) → ``[a, b, c]``."""
    m = _PLAN_LABEL_RE.match(str(route or "").strip())
    if not m:
        return []
    return [op.strip() for op in re.split(r"→|->", m.group(1)) if op.strip()]


def surface1_fallback_claims(pc, phrase: str) -> List[Tuple[Optional[str], Optional[str], str]]:
    """What the LEGACY chain would claim for ``phrase`` when the live consult
    stands down (armed snapshot, router error, sub-threshold — Arch
    2026-10-11): ``classify_multiple`` runs ``detect_multiple_intents``
    FIRST and takes its intents (one or many); only when that finds nothing
    does the single-intent entry get the turn. Returns
    ``[(pattern_list, action, CATEGORY), …]`` — empty means unclaimed, the
    whole message goes to the LLM classifier and nothing deterministic
    swallows a half."""
    multi = pc.detect_multiple_intents(phrase)
    out = []
    for i, it in enumerate(multi.intents):
        lst = multi.pattern_lists[i] if i < len(multi.pattern_lists) else None
        cat = it.category.value if hasattr(it.category, "value") else str(it.category)
        out.append((lst, it.action, str(cat).upper()))
    if out:
        return out
    single_intent, single_list = pc.pre_classify_with_pattern_list(phrase)
    if single_intent is not None:
        cat = single_intent.category
        cat = cat.value if hasattr(cat, "value") else str(cat)
        return [(single_list, single_intent.action, str(cat).upper())]
    return []


def plan_fallback_outcome(
    pc, phrase: str, plan_ops: List[str], before_halves: List[str]
) -> Tuple[str, ClaimResult, str]:
    """Arch's plan-aware rule 11 (2026-10-11): a ``plan`` row's served path is
    the router's plan, but the consult's stand-down branch (armed snapshot,
    router error, sub-threshold) is real and common, so the deletion must not
    leave a fallback that drops a half. The fallback is surface 1 alone, so
    the question is surface 1's own: does the split AFTER the removal still
    cover every half it covered BEFORE (``before_halves`` = the claim
    categories with the literals present)? Caller has swapped the class list.
      unclaimed                        → "planned"           (OK: the whole turn reaches the LLM classifier)
      covers every pre-removal half    → "planned-shadowed"  (OK)
      a single claim / a partial split → "planned-partial"   (NO-GO, names the dropping list)
    """
    claims = surface1_fallback_claims(pc, phrase)
    if not claims:
        if STEP2_ACKNOWLEDGEMENT_LANDED:
            return (
                "planned",
                ClaimResult(None, None, None, None),
                "fallback unclaimed — the legacy LLM classifier returns one intent and the reply "
                "acknowledges the other half (#1977 step 2)",
            )
        return (
            "planned-unacknowledged",
            ClaimResult(None, None, None, None),
            "fallback unclaimed — the legacy LLM classifier returns ONE intent, so the other half "
            "is dropped by the model (Arch 2026-10-11 correction); OK once #1977 step 2 lands",
        )
    after_halves = {c for _, _, c in claims}
    first = claims[0]
    after = ClaimResult(
        pattern_list=first[0],
        action=first[1],
        category=first[2],
        entry_surface="detect_multiple_intents",
    )
    before = set(h.upper() for h in before_halves)
    if before <= after_halves:
        return (
            "planned-shadowed",
            after,
            (
                f"fallback split still covers every half ({', '.join(sorted(before))}) — nothing dropped"
            ),
        )
    dropped = sorted(before - after_halves)
    lists = sorted({str(lst) for lst, _, _ in claims})
    return (
        "planned-partial",
        after,
        (
            f"fallback claims {', '.join(sorted(after_halves))} only ({', '.join(lists)}) — drops the "
            f"{', '.join(dropped)} half; plan {'→'.join(plan_ops)} answers both only when the consult runs"
        ),
    )


def plan_fallback_outcome_cached(list_name: str, rec: RowRecord) -> Tuple[str, ClaimResult, str]:
    """Re-derive one plan row's fallback outcome with THIS list's licensed
    literals removed — the same swap ``reabsorption_check`` does — so the
    renderer can print the reason without threading it through every tuple."""
    from services.intent_service.pre_classifier import PreClassifier

    patterns = getattr(PreClassifier, list_name, None) or []
    lv_licensed = _LAST_LICENSED.get(list_name, set())
    before = [c for _, _, c in surface1_fallback_claims(PreClassifier, rec.phrase)]
    setattr(PreClassifier, list_name, [p for p in patterns if p not in lv_licensed])
    try:
        return plan_fallback_outcome(
            PreClassifier, rec.phrase, plan_ops_from_label(rec.router.route), before
        )
    finally:
        setattr(PreClassifier, list_name, patterns)


_LAST_LICENSED: Dict[str, set] = {}


def reabsorption_check(
    list_name: str, licensed: List[str], rows: List[RowRecord]
) -> List[Tuple[RowRecord, str, ClaimResult]]:
    """Arch's standing rule 11 (2026-10-09, #1971): before any GO, re-claim
    each LICENSING row with the licensed literals removed from ``list_name``.
    A row's router MATCH says what the router would do IF the phrase reached
    it; it cannot see a DIFFERENT surface-1 list intercepting the phrase once
    the candidate is gone (the #1256 sentence: STAKEHOLDER_UPDATE's literal
    deleted -> DOCUMENT_QUERY's "update ... with" reclaims it as
    update_document_query, twice).

    Removes the WHOLE licensed set at once, not one literal at a time: that is
    the actual post-deletion state, and it also catches a row whose fallback
    would be another literal deleted in the same pass. Production's own claim
    entry points (``claim_for_phrase``) run against the swapped list; the
    class attribute is restored in ``finally``. Returns, per licensing row:
    ("unclaimed" | "shadowed" | "reabsorbed", the post-removal claim).
    shadowed = still claimed with the SAME action (by a survivor or another
    list); reabsorbed = claimed with a DIFFERENT action.
    """
    from services.intent_service.pre_classifier import PreClassifier

    patterns = getattr(PreClassifier, list_name, None)
    if not patterns or not licensed:
        return []
    licensed_set = set(licensed)
    _LAST_LICENSED[list_name] = licensed_set
    licensing = []
    for rec in rows:
        match = PreClassifier._first_pattern_match(_clean_for_matching(rec.phrase), patterns)
        if match is not None and match.re.pattern in licensed_set:
            licensing.append(rec)
    out: List[Tuple[RowRecord, str, ClaimResult]] = []
    # Pre-removal halves for plan rows (surface 1 with the literals present).
    before_halves: Dict[str, List[str]] = {}
    for rec in licensing:
        if rec.expected == "plan" and plan_ops_from_label(rec.router.route):
            before_halves[rec.phrase] = [
                c for _, _, c in surface1_fallback_claims(PreClassifier, rec.phrase)
            ]
    setattr(PreClassifier, list_name, [p for p in patterns if p not in licensed_set])
    try:
        for rec in licensing:
            plan_ops = plan_ops_from_label(rec.router.route)
            if rec.expected == "plan" and plan_ops and rec.router.verdict == "MATCH":
                outcome, after, _why = plan_fallback_outcome(
                    PreClassifier, rec.phrase, plan_ops, before_halves.get(rec.phrase, [])
                )
                out.append((rec, outcome, after))
                continue
            after = claim_for_phrase(PreClassifier, rec.phrase)
            if after.action is None:
                outcome = "unclaimed"
            elif after.action == rec.claim.action:
                outcome = "shadowed"
            else:
                outcome = "reabsorbed"
            out.append((rec, outcome, after))
    finally:
        setattr(PreClassifier, list_name, patterns)
    return out


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


# Lists the gate's evidence would license but that are held for a cause the gate
# cannot see. Each entry names an open issue, and is removed when that issue closes.
HELD_FOR_CAUSE: Dict[str, str] = {}

# Lists a RULING keeps for good (Arch 2026-10-11: HELD_FOR_CAUSE's contract expires
# when its issue closes, so a ruled keep needs its own record). They still CLAIM
# turns, so they stay in the routing tail — that is what separates them from
# NOT_ROUTING; the census prints them by name with the ruling. The first named
# exception to ADR-080 D6 ("the interpretation layer only shrinks").
_1974 = "ruled keep, CXO #1974 (issuecomment-6110663876): pure pleasantries keep the canned short-circuit; #1416 residue rule unchanged"
# #1977 step 2 (the reply acknowledges an unanswered half on the legacy branch).
# Arch's 2026-10-11 correction: an UNCLAIMED post-removal fallback is not OK on
# its own — classify_multiple's LLM fallback returns ONE intent, so the half is
# dropped by the model instead of by a literal. Until step 2 landed, unclaimed
# read "planned, fallback unacknowledged" (NO-GO). LANDED 2026-10-11: the legacy
# branch now appends the one-line acknowledgement of the unanswered half
# (IntentService._unanswered_half_line, CXO's copy) — flipped in the same
# commit as its pin (test_plan_row_fallback_acknowledged_...).
STEP2_ACKNOWLEDGEMENT_LANDED = True  # 2026-10-11 19:2x: licensed by the preregistered 20 (Arch 13:1x thresholds) at 0 silent partials / 0 neither on the #1979 fix tree (controls/probes20-1979-fix-branch-2026-10-11.txt); Arch ruled the run counts. History: withdrawn 12:3x (Arch + CXO) when the 12:0x quote named the other half by luck; the licence became a measurement, not a quote.

PERMANENT_FLOOR: Dict[str, str] = {
    "GREETING_PATTERNS": _1974,
    "FAREWELL_PATTERNS": _1974,
    "THANKS_PATTERNS": _1974,
    "_PLEASANTRY_FILLER_PATTERNS": _1974,
}


@dataclass
class ListAssessment:
    """The verdict computation, shared by BOTH renderers (see assess_list)."""

    failing: list
    survivors: dict
    partial: bool
    held: List[str]
    n_surv: int
    licensed: int
    reabsorbed: list
    shadowed: list
    kind: str  # rule11 | survivors | rule10 | go | go-partial | no-go
    ruled: dict = field(default_factory=dict)  # literal -> RULED_SURVIVORS record
    planned: list = field(
        default_factory=list
    )  # plan rows: (rec, "planned[-shadowed|-partial]", after)


CENSUS_LABELS = {
    "rule11": "NO-GO (r11)",
    "survivors": "NO-GO",
    "rule10": "NO-GO (r10)",
    "go": "GO",
    "go-partial": "GO (partial)",
    "no-go": "NO-GO",
}


def assess_list(list_name: str, lv: ListVerdict) -> ListAssessment:
    """One verdict computation for ``--list`` AND the ``--all`` census table.

    Until 2026-10-11 the census table printed GO/NO-GO from ``lv.deletable``
    alone — no partial GO, no rule 10, no rule 11 — so the same run read
    STAKEHOLDER_UPDATE "GO" in the table and "NO-GO (rule 11)" per list, and
    STATUS/PORTFOLIO "NO-GO" in the table and "GO (partial)" per list. Same
    evidence, two answers. The per-list computation is the authority; the
    table now calls it (``census_verdict_label``).
    """
    failing = [r for r in lv.rows if not r.row_ok]
    survivors = load_bearing_literals(list_name, failing) if (failing and lv.rows) else {}
    partial = (
        bool(failing)
        and survivors
        and all(PreClassifier_claims_any(list_name, r.phrase, survivors) for r in failing)
    )
    # Arch's standing rule 10 (2026-10-09, #1969): a GO licenses ONLY literals
    # that have their OWN claiming corpus rows. A zero-row literal is HELD — the
    # same as a zero-row list — because "the corpus doesn't exercise it" is not
    # evidence nothing depends on it (the 10-09 batch: 95 unit regressions).
    held: List[str] = []
    if lv.rows and (lv.deletable or partial):
        held = [p for p in unexercised_literals(list_name, lv.rows) if p not in survivors]
    n_surv = len(survivors) if partial else 0
    # Ruled survivors (ledger RULED_SURVIVORS, Arch 2026-10-11): a ruling keeps the
    # literal although the evidence would license it. Out of `licensed` like a
    # load-bearing survivor; printed by --list; never silently GO.
    ruled = {
        lit: rec
        for lit, rec in load_ruled_survivors().get(list_name, {}).items()
        if lit not in (survivors if partial else {}) and lit not in held
    }
    licensed = lv.literal_count - n_surv - len(held) - len(ruled)
    # Rule 11 (#1971): re-claim the licensing rows with the licensed literals gone.
    reabsorbed: List[Tuple[RowRecord, str, ClaimResult]] = []
    shadowed: List[Tuple[RowRecord, str, ClaimResult]] = []
    planned: List[Tuple[RowRecord, str, ClaimResult]] = []
    if (lv.deletable or partial) and licensed > 0:
        from services.intent_service.pre_classifier import PreClassifier as _PC

        licensed_literals = [
            p
            for p in (getattr(_PC, list_name, None) or [])
            if p not in (survivors if partial else {}) and p not in held and p not in ruled
        ]
        checked = reabsorption_check(list_name, licensed_literals, lv.rows)
        reabsorbed = [
            c
            for c in checked
            if c[1] in ("reabsorbed", "planned-partial", "planned-unacknowledged")
        ]
        shadowed = [c for c in checked if c[1] == "shadowed"]
        planned = [c for c in checked if c[1].startswith("planned")]
    if reabsorbed:
        kind = "rule11"
    elif (lv.deletable or partial) and licensed <= 0 and not held:
        kind = "survivors"
    elif (lv.deletable or partial) and licensed <= 0:
        kind = "rule10"
    elif lv.deletable and not held and not ruled:
        kind = "go"
    elif lv.deletable or partial:
        kind = "go-partial"
    else:
        kind = "no-go"
    return ListAssessment(
        failing=failing,
        survivors=survivors,
        partial=bool(partial),
        held=held,
        n_surv=n_surv,
        licensed=licensed,
        reabsorbed=reabsorbed,
        shadowed=shadowed,
        kind=kind,
        ruled=ruled,
        planned=planned,
    )


def census_verdict_label(list_name: str, lv: ListVerdict) -> str:
    """The ``--all`` table's verdict column — the per-list verdict, abbreviated."""
    if list_name in NOT_ROUTING:
        return "NOT ROUTING"
    if list_name in HELD_FOR_CAUSE:
        return "HELD"
    if list_name in PERMANENT_FLOOR:
        return "FLOOR (ruled)"
    if not lv.rows:
        return "NO ROWS"
    return CENSUS_LABELS[assess_list(list_name, lv).kind]


def render_list_report(
    list_name: str,
    by_list: Dict[str, ListVerdict],
    all_literal_counts: Dict[str, int],
    corpus_total: int,
) -> str:
    lines: List[str] = []
    if list_name in NOT_ROUTING:
        return f"{list_name}: NOT ROUTING — outside the Phase 3 tail ({NOT_ROUTING[list_name]})"
    if list_name in HELD_FOR_CAUSE:
        return f"{list_name}: HELD — {HELD_FOR_CAUSE[list_name]}"
    if list_name in PERMANENT_FLOOR:
        return f"{list_name}: PERMANENT FLOOR — {PERMANENT_FLOOR[list_name]} (in the routing tail)"
    lv = by_list.get(list_name)
    if lv is None:
        lines.append(f"{list_name}: not found in the census (0 rows claimed, 0 literals?)")
        return "\n".join(lines)

    total_literals = sum(all_literal_counts.values())
    lines.append(f"## {list_name}")
    lines.append(f"literals: {lv.literal_count}  |  rows claimed: {len(lv.rows)}/{corpus_total}")
    a = assess_list(list_name, lv)
    failing, survivors, partial = a.failing, a.survivors, a.partial
    held, n_surv, licensed = a.held, a.n_surv, a.licensed
    reabsorbed, shadowed, ruled, planned = a.reabsorbed, a.shadowed, a.ruled, a.planned
    if reabsorbed:
        greedy = sorted(
            {f"{c[2].pattern_list} -> {c[2].action}" for c in reabsorbed if c[2].pattern_list}
        ) or ["(none — the fallback is unclaimed)"]
        n_partial = sum(
            1 for c in reabsorbed if c[1] in ("planned-partial", "planned-unacknowledged")
        )
        lines.append(
            f"verdict: NO-GO (rule 11) — {len(reabsorbed)} licensing row(s) REABSORBED by a "
            f"different action once the licensed literals are removed: {'; '.join(greedy)} "
            "(blocked on the greedy list, not on this list's evidence; rule 4 applies if that "
            "action writes)"
            + (
                f"; {n_partial} of them PLANNED rows whose FALLBACK (the consult's stand-down "
                "branch: armed snapshot, router error, sub-threshold) would drop a half — Arch "
                "2026-10-11, #1977"
                if n_partial
                else ""
            )
        )
        for rec, outcome, after in reabsorbed:
            if outcome == "planned-partial":
                _, _, why = plan_fallback_outcome_cached(list_name, rec)
                lines.append(
                    f'  planned, fallback partial ({after.pattern_list}): "{rec.phrase}" '
                    f"{rec.router.route} — {why}"
                )
            elif outcome == "planned-unacknowledged":
                _, _, why = plan_fallback_outcome_cached(list_name, rec)
                lines.append(
                    f'  planned, fallback unacknowledged: "{rec.phrase}" {rec.router.route} — {why}'
                )
            else:
                lines.append(
                    f'  reabsorbed: "{rec.phrase}" {rec.claim.action} -> '
                    f"{after.pattern_list} -> {after.action}"
                )
    elif (lv.deletable or partial) and licensed <= 0 and not held:
        lines.append("verdict: NO-GO — only load-bearing survivors remain in this list")
    elif (lv.deletable or partial) and licensed <= 0:
        lines.append(
            f"verdict: NO-GO (rule 10) — {len(held)} non-survivor literal(s) lack their own "
            "claiming corpus row; deposit rows first"
        )
    elif lv.deletable and not held and not ruled:
        lines.append(
            f"verdict: GO (deletable) — deleting removes {lv.literal_count} literals: "
            f"ceiling {total_literals} -> {total_literals - lv.literal_count}"
        )
    elif lv.deletable or partial:
        lines.append(
            f"verdict: GO (partial) — {n_surv} load-bearing literal(s) SURVIVE, {len(held)} HELD "
            f"(rule 10: no claiming row), deleting {licensed}: "
            f"ceiling {total_literals} -> {total_literals - licensed}"
        )
        for lit, phrases in survivors.items() if partial else []:
            lines.append(f'  survives: r"{lit}"  <- {", ".join(repr(p) for p in phrases)}')
    else:
        lines.append("verdict: NO-GO")
    for rec, _, after in shadowed:
        lines.append(
            f'  shadowed (rule 11, same action): "{rec.phrase}" still claimed by '
            f"{after.pattern_list} -> {after.action}"
        )
    for rec, outcome, after in planned:
        if outcome in ("planned-partial", "planned-unacknowledged"):
            continue  # printed under the verdict above
        _, _, why = plan_fallback_outcome_cached(list_name, rec)
        tag = "planned" if outcome == "planned" else "planned, shadowed"
        lines.append(f'  {tag} (rule 11, plan row): "{rec.phrase}" {rec.router.route} — {why}')
    for lit, rec in ruled.items():
        lines.append(f'  ruled survivor: r"{lit}"  — {rec.get("ruling", "?")}')
    for pat in held:
        lines.append(f'  HELD (rule 10, needs its own corpus row before deletion): r"{pat}"')
    if held:
        lines.append(
            "  (and land any deletion only on CI's full tier: tests/ -m 'not llm' + backlog gate + "
            "completion ratchets — rule 10 as amended 2026-10-09)"
        )
    if lv.rows:
        lines.append("")
        lines.append("rows claimed:")
        for rec in lv.rows:
            mark = "OK" if rec.row_ok else "FAIL"
            lines.append(
                f'  [{mark}] "{rec.phrase}" -> claim={rec.claim.action} '
                f"expected={rec.expected} router={rec.router.route}@{rec.router.conf} "
                f"verdict={rec.router.verdict} :: {rec.reason}" + ledger_key_hint(rec.reason)
            )
    else:
        lines.append("")
        lines.append(
            "(zero corpus rows claim this list — deletable on the corpus evidence alone, "
            "but that is also the honest signal that the corpus doesn't exercise this list; "
            "deleting on zero coverage is NOT the same as deleting on proven agreement.)"
        )

    if (lv.deletable or partial) and lv.rows and not held:
        lines.append("")
        lines.append(
            "pattern->corpus conversion: every non-survivor literal is exercised by >=1 corpus row."
        )

    return "\n".join(lines)


def render_census_table(by_list: Dict[str, ListVerdict]) -> str:
    lines: List[str] = []
    lines.append(f"{'list':<40} {'literals':>8} {'rows':>6} {'verdict':>14}")
    lines.append("-" * 72)
    total_rows_claimed = 0
    for name in sorted(by_list):
        lv = by_list[name]
        n_rows = len(lv.rows)
        total_rows_claimed += n_rows
        verdict = census_verdict_label(name, lv)
        lines.append(f"{name:<40} {lv.literal_count:>8} {n_rows:>6} {verdict:>14}")
    lines.append("-" * 72)
    lines.append(
        f"total rows claimed (may double-count if a row's list changes across parses): {total_rows_claimed}"
    )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# The deletion ledger — DELETED_PATTERN_LISTS non-regression check (the
# pinning test's mechanism half; #1595 Phase-3 prompt condition (b)).
# ---------------------------------------------------------------------------


def ledger_key_hint(reason: str) -> str:
    """Which DELETED_PATTERN_LISTS key a licensing row's credit must travel in
    (Arch 2026-10-11, after the census/non-regression 'disagreement' turned out
    to be a mis-serve credit with no ledger record): the non-regression re-proof
    cannot re-derive a mis-serve or surface-2 credit, so the deletion entry
    carries it. Printed per row by --list so the lane sees it up front."""
    keys = []
    if "mis-serve" in reason:
        keys.append("misserved_at_deletion")
    if "probe samples" in reason:
        keys.append("surface2_verified_at_deletion")
    return f"  [ledger: {', '.join(keys)}]" if keys else ""


def load_ruled_survivors() -> Dict[str, Dict[str, dict]]:
    """Read the ledger's ``RULED_SURVIVORS`` map (list -> literal -> record).
    The ``_comment`` key is documentation, not a list."""
    import json

    data = json.loads(DELETED_PATTERNS_JSON.read_text())
    out = data.get("RULED_SURVIVORS", {}) or {}
    return {k: v for k, v in out.items() if not k.startswith("_")}


def load_deleted_pattern_lists() -> List[dict]:
    """Read scripts/inversion_phase3_deleted_patterns.json's
    ``DELETED_PATTERN_LISTS`` array. As of 2026-09-27 this carries the
    first two real entries (REMINDER_PATTERNS, REMINDER_QUERY_PATTERNS);
    each future deletion commit appends its own entry, carrying
    ``rows_claimed_at_deletion``, ``verdict_report``, and ``expected_ops``
    for later re-check."""
    import json

    data = json.loads(DELETED_PATTERNS_JSON.read_text())
    return data.get("DELETED_PATTERN_LISTS", [])


def expected_op_for_phrase(entry: dict, phrase: str, corpus_row: Optional[dict]) -> Optional[str]:
    """The specific canonical action THIS phrase is licensed against, within
    one ``DELETED_PATTERN_LISTS`` entry — never "any of the entry's ops"
    once a per-phrase answer is available (TODO_QUERY_PATTERNS is the first
    entry whose ``expected_ops`` has more than one member: 'what should I do
    next' ruled ``get_top_priority``, its ten siblings ``list_todos_query``
    — treating either as valid for every row would silently accept a row
    that drifted to the WRONG one of the two).

    Precedence:
      1. the corpus row's own asserted ``expected`` (an ``action:<name>``
         row already names its own destination — the entry's
         ``expected_ops``/``expected_op_by_phrase`` are irrelevant to it);
      2. the entry's own ``expected_op_by_phrase`` map, when the ledger
         author supplied one (required once ``expected_ops`` has more than
         one member and an UN-asserted ``REVIEW`` row is in play);
      3. ``expected_ops`` itself, ONLY when it has exactly one member (the
         original, unambiguous single-destination shape the REMINDER_*
         entries have — unchanged behavior for those).

    Returns ``None`` when none of these can name a single action for this
    phrase — never a guess.
    """
    expected = (corpus_row or {}).get("expected", "")
    if expected.startswith("action:"):
        return expected.split(":", 1)[1]
    by_phrase = entry.get("expected_op_by_phrase") or {}
    if phrase in by_phrase:
        return by_phrase[phrase]
    expected_ops = entry.get("expected_ops") or []
    if len(expected_ops) == 1:
        return expected_ops[0]
    return None


def check_deleted_entry_non_regression(
    entry: dict,
    reports: Optional[RouterReports] = None,
    cats: Optional[frozenset] = None,
) -> Tuple[bool, List[str]]:
    """Non-regression check for ONE ``DELETED_PATTERN_LISTS`` entry.

    Two things must hold for every phrase in ``entry["rows_claimed_at_deletion"]``:
      1. if a SURVIVING surface-1 ``*_PATTERNS`` list claims it now, that
         reclaim must be DOCUMENTED (``known_reabsorptions`` — never
         inferred, always an explicit deposit; an undocumented reclaim fails
         loud unconditionally, because the SURPRISE itself — a pattern
         silently reabsorbing territory the ledger author didn't expect — is
         what this check exists to catch, independent of whether the end
         state happens to be harmless);
      2. the phrase's own frozen router evidence — the SAME MATCH /
         agreeing-REVIEW / live-MISMATCH proof ``row_disposition`` used to
         call the deleting list GO in the first place — still holds, re-run
         against ``reports`` and this phrase's resolved target op
         (:func:`expected_op_for_phrase`; never a guess).

    ``cats`` is the live-flag routable set (same shape ``row_disposition``'s
    condition (c) takes) — pass it when an entry's rows depend on a
    MISMATCH-but-live-route proof (CALENDAR_QUERY_PATTERNS, #1595 Phase 3
    third deletion, is the first entry that does); omitted/``None`` means
    "live set unknown," the strictest reading, matching every prior caller's
    behavior byte-for-byte (REMINDER_PATTERNS/REMINDER_QUERY_PATTERNS/
    TODO_QUERY_PATTERNS never needed a live condition, so this parameter
    changes nothing for them).

    A DOCUMENTED reclaim comes in two shapes, both keyed by ``known_reabsorptions``:
      (a) **AGREEING** (the original, #1595 second deletion shape; ``agrees``
          omitted or not explicitly ``False``) — the reclaiming list's own
          claimed action still equals this phrase's target op.
      (b) **DISAGREEING**, explicitly marked ``"agrees": false`` (#1595 third
          deletion — CALENDAR_QUERY_PATTERNS rows TEMPORAL_PATTERNS reclaims
          as ``get_current_time``) — the reclaim is WRONG and is NAMED as
          wrong, never silenced, but the phrase's own frozen router evidence
          independently still proves it safe regardless of what the
          reclaiming pattern itself claims. This is sound because production
          consults the live Inversion router BEFORE this surface-1 fallback
          (``consult_inversion_live``'s precedence —
          docs/internal/architecture/current/intent-routing-stack.md): the
          fallback reclaim only matters when the live consult stands down, a
          pre-existing, orthogonal fallback-quality question this deletion
          did not introduce and this check does not adjudicate — it only
          proves the phrase's PRIMARY (live) path is unaffected.

    A phrase can also be licensed by a third, UNCLAIMED shape, keyed by
    ``misserved_at_deletion`` (#1595 Phase 3 fourth deletion —
    TEMPORAL_PATTERNS): the deleted pattern's OWN claim for this phrase
    disagreed with the ruled destination AND the router independently
    declined (``row_disposition``'s "mis-serves this row" branch, at GATE
    time) — deletion was licensed because removing a deterministically-wrong
    fallback cannot regress a row that was already unserved correctly. That
    proof can never be re-derived here (this function's synthetic claim is
    deliberately the CORRECT target op, so the mis-serve condition can never
    fire on it), so the re-verified invariant is narrower: the phrase must
    still be UNCLAIMED (``claim.pattern_list is None``) — strictly as safe or
    safer than being wrongly claimed. A phrase that instead gets reclaimed by
    some surviving pattern falls through to the reclaim branch above, which
    still demands ``known_reabsorptions`` documentation — this shape never
    bypasses that check.

    A fourth, UNCLAIMED shape, keyed by ``surface2_verified_at_deletion``
    (#1595 Phase 3 sixth deletion — PRIORITY_PATTERNS, Arch's 2026-10-02
    condition (d)): the deleted pattern's claim AGREED with the ruled
    destination (a FLOOR-disposition action), but the router MISMATCHED to a
    different, non-live op — ordinarily NOT OK (the pattern is the live path
    and serves the row right, so losing it changes behavior). Condition (d)
    licenses it anyway when a frozen N=5 surface-2 probe shows the LLM
    classifier landing the phrase in the destination's own category on EVERY
    sample (``row_disposition``'s "the destination is reached by category"
    branch, via ``_surface2_reaches_floor``, at GATE time): once surface 1 is
    gone, the LLM classifier reaches the SAME floor by category, so the
    pattern was never load-bearing. That proof is a one-time fact recorded at
    GO time. (Amended the same day: the re-proof now threads ``phrase``, so
    a frozen probe on disk DOES re-fire condition (d) here — the probe is the
    proof and the ledger key is the record; a documented row whose probe
    file is gone still passes on the narrower invariant below.) The
    re-verified invariant is the SAME narrower, cheaper one
    ``misserved_at_deletion`` already uses: the phrase must still be
    UNCLAIMED. A phrase that instead gets reclaimed by some surviving pattern
    falls through to the reclaim branch above, which still demands
    ``known_reabsorptions`` documentation — this shape never bypasses that
    check either.

    Returns ``(ok, problems)`` — problems is empty iff ok.
    """
    from services.intent_service.pre_classifier import PreClassifier

    problems: List[str] = []
    reports = reports or RouterReports(FULL_REPORT, TEMPORAL_RESCORE_REPORT, PHASE3_REPORTS)
    corpus_by_phrase = {r["phrase"]: r for r in p0.load_corpus()}

    planned_at = entry.get("planned_at_deletion") or {}
    for phrase in entry.get("rows_claimed_at_deletion", []):
        claim = claim_for_phrase(PreClassifier, phrase)
        corpus_row = corpus_by_phrase.get(phrase)
        if corpus_row is None:
            problems.append(f"{phrase!r}: no longer a corpus row — cannot re-verify")
            continue
        if phrase in planned_at:
            # Arch's plan-aware rule 11 (2026-10-11): the served path is the
            # router's validated plan; re-check it from the NEWEST report, then
            # re-check the fallback (today's surface 1) still drops nothing.
            want_ops = list(planned_at[phrase].get("ops") or [])
            lookup = reports.lookup(phrase, corpus_row.get("category", ""))
            got_ops = plan_ops_from_label(lookup.route)
            if got_ops != want_ops:
                problems.append(
                    f"{phrase!r}: planned_at_deletion expects PLAN[{'→'.join(want_ops)}] but the "
                    f"newest report says {lookup.route} — a single-op or declined sample holds (Arch 2026-10-11)"
                )
                continue
            outcome, _after, why = plan_fallback_outcome(
                PreClassifier, phrase, want_ops, list(planned_at[phrase].get("halves") or [])
            )
            if outcome in ("planned-partial", "planned-unacknowledged"):
                problems.append(f"{phrase!r}: planned, but today's fallback drops a half — {why}")
            continue

        target_op = expected_op_for_phrase(entry, phrase, corpus_row)
        expected = corpus_row.get("expected", "")
        lookup = reports.lookup(phrase, corpus_row.get("category", ""))
        # Re-derive the SAME row-safety proof build_census's row_disposition
        # used at deletion time, driven by THIS phrase's resolved target op
        # — never the (possibly reabsorbing, possibly wrong) surface-1
        # claim. A synthetic non-None pattern_list only satisfies
        # row_disposition's "was this row claimed by something" branch point;
        # it names no real list and is never compared against anything.
        synthetic_claim = ClaimResult(
            pattern_list="phase3-non-regression-reproof",
            action=target_op,
            category=None,
            entry_surface=None,
        )
        row_ok, reason = row_disposition(synthetic_claim, lookup, expected, cats, phrase=phrase)

        if claim.pattern_list is not None:
            known = (entry.get("known_reabsorptions") or {}).get(phrase)
            if known is not None and known.get("reclaimed_by") == claim.pattern_list:
                agrees = (
                    target_op is not None
                    and claim.action is not None
                    and p0.same_operation(claim.action, target_op)
                )
                if agrees:
                    continue
                if known.get("agrees") is False and row_ok:
                    continue
                # #1973-shape restore (2026-10-10): a ledger-RECORDED restore
                # ("restored": true, the literal is back by explicit ruling and
                # listed in the entry's surviving_literals) is not a
                # reabsorption to catch: the deletion's claim is moot for it.
                # The invariant that remains is that the restoring list still
                # claims the phrase (checked by the enclosing branch) and that
                # the literal is genuinely a recorded survivor.
                if known.get("restored") is True and known.get("reclaiming_literal") in (
                    entry.get("surviving_literals") or {}
                ):
                    continue
            problems.append(
                f"{phrase!r}: claimed again by {claim.pattern_list} — the deleted "
                f"list's territory was reabsorbed by a surviving pattern"
                + (
                    ""
                    if known is None
                    else " (documented reabsorption, but the claim no longer agrees and "
                    f"the independent live-routing re-proof failed: {reason})"
                )
            )
            continue

        if row_ok:
            continue

        # Documented MISSERVED-at-deletion shape (#1595 Phase 3 fourth
        # deletion, TEMPORAL_PATTERNS): a phrase whose ORIGINAL pattern claim
        # disagreed with the ruled destination AND the router independently
        # declined (row_disposition's "mis-serves this row" branch in
        # build_census, at GATE time). That proof is a one-time fact about
        # the deleted pattern's own (wrong) claim — it can never be
        # reproduced here, because `synthetic_claim.action` is deliberately
        # the CORRECT target_op, not the deleted pattern's wrong one (so
        # `row_disposition`'s mis-serve condition, which requires
        # claim.action to DISAGREE with expected, can structurally never
        # fire on this re-derivation). The invariant actually worth
        # re-verifying forever is narrower and cheaper: is this phrase STILL
        # at least as safe as it was when a demonstrably-wrong pattern owned
        # it? Since `claim.pattern_list is None` here (just checked above —
        # we're past the reclaim branch), the phrase is UNCLAIMED, which is
        # strictly safer than being wrongly claimed. A phrase that instead
        # gets reclaimed by some OTHER pattern is caught by the reclaim
        # branch above (still requires documentation via
        # known_reabsorptions), so this escape only ever fires on the
        # genuinely-unclaimed case.
        misserved = (entry.get("misserved_at_deletion") or {}).get(phrase)
        if misserved is not None:
            # #1933: this escape used to be unconditional ("documented, so
            # trust it forever") — but the mis-serve premise it records
            # ("deleting cannot make the fallback worse") is only true when
            # surface 2 (what the phrase falls to today, now that the
            # pattern is gone) doesn't land on a WRITE/DESTRUCTIVE mis-route.
            # Re-verify against the SAME gate ``row_disposition`` now applies
            # at GATE time — never silently pass a ledgered row through
            # unchecked, and never edit the ledger to hide a re-verification
            # failure: a FAIL here is a real finding (a deletion already on
            # main may mis-route this phrase) for Lead to decide, not this
            # function's to paper over.
            ms_ok, ms_reason = _surface2_misserve_safe(phrase, misserved.get("ruled_destination"))
            if ms_ok:
                continue
            problems.append(
                f"{phrase!r}: ledgered misserved_at_deletion (claimed_action="
                f"{misserved.get('claimed_action')!r}, ruled_destination="
                f"{misserved.get('ruled_destination')!r}), but re-verification against "
                f"surface 2 now FAILS ({ms_reason}) — this deletion may mis-route the "
                "phrase to a WRITE/DESTRUCTIVE op (#1933)"
            )
            continue

        # Documented SURFACE2-VERIFIED-at-deletion shape (#1595 Phase 3 sixth
        # deletion — PRIORITY_PATTERNS, condition (d)): same narrower,
        # re-verified invariant as misserved_at_deletion above — by
        # construction we only reach here when claim.pattern_list is None
        # (the "still UNCLAIMED" check this docstring promises), so the only
        # thing left to confirm is that the deposit is documented at all.
        surface2_verified = (entry.get("surface2_verified_at_deletion") or {}).get(phrase)
        if surface2_verified is not None:
            continue
        # Documented ACCEPTED-VARIANCE shape (2026-10-02, "comment on 99"): the
        # surface-2 probe was unanimous on one served leg and split on the
        # other, and the Lead/CXO accepted that as the honest post-deletion
        # behaviour for an elliptical phrasing (a clarification is defensible)
        # rather than restoring a literal. Same narrower invariant — the
        # phrase must still be UNCLAIMED — and the entry must carry the reason.
        variance = (entry.get("surface2_variance_accepted") or {}).get(phrase)
        if variance is not None and variance.get("reason"):
            continue

        problems.append(
            f"{phrase!r}: router verdict now {lookup.verdict} (route={lookup.route}) — "
            f"no longer MATCH or an agreeing REVIEW ({reason})"
        )

    return (len(problems) == 0, problems)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", dest="list_name", help="Report GO/NO-GO for one *_PATTERNS list")
    ap.add_argument("--all", action="store_true", help="Print the full census table")
    ap.add_argument(
        "--live",
        dest="live",
        default=None,
        help="Comma-separated live-flag token override (else reads PIPER_INVERSION_LIVE_CATEGORIES)",
    )
    args = ap.parse_args()

    cats, live_source = live_set(args.live)
    print(
        f"live set source: {live_source}"
        + (f" = {sorted(cats)}" if cats is not None else " (UNKNOWN — pass --live)")
    )

    records, by_list = build_census(cats)
    claimed = sum(1 for r in records if r.claim.pattern_list is not None)
    unclaimed = len(records) - claimed
    print(
        f"corpus denominator: {len(records)} rows total = {claimed} claimed + {unclaimed} unclaimed"
    )
    print()

    literal_counts = pattern_literal_counts.per_list_literal_counts()

    if args.list_name:
        print(render_list_report(args.list_name, by_list, literal_counts, len(records)))

    if args.all or not args.list_name:
        print(render_census_table(by_list))
        print()
        floor_n = sum(literal_counts.get(n, 0) for n in PERMANENT_FLOOR)
        print(
            f"routing tail (Phase 3 scope): {routing_tail(literal_counts)} literals, of which "
            f"{floor_n} are a ruled permanent floor (#1974: "
            + ", ".join(f"{n} ({literal_counts.get(n, 0)})" for n in sorted(PERMANENT_FLOOR))
            + f")  |  ratchet ceiling counts all: {sum(literal_counts.values())}  |  "
            f"not routing, by name: "
            + ", ".join(f"{n} ({literal_counts.get(n, 0)})" for n in sorted(NOT_ROUTING))
        )
        zero_claim = sorted(
            n
            for n in literal_counts
            if n not in NOT_ROUTING
            and n not in HELD_FOR_CAUSE
            and n not in PERMANENT_FLOOR
            and (n not in by_list or len(by_list[n].rows) == 0)
        )
        if zero_claim:
            print()
            print(
                f"lists with ZERO corpus claims ({len(zero_claim)}): deletable on corpus evidence alone, "
                f"but this is also an honest 'corpus doesn't exercise this list' signal:"
            )
            for n in zero_claim:
                print(f"  {n}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
