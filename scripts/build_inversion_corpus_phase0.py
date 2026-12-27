#!/usr/bin/env python3
"""Build the Inversion Phase-0 corpus (#1595) from its cited sources.

Phase 0 (proposal §Migration): "corpus grows from PM's live failures — every
transcript sentence becomes a judged case; baseline the current architecture's
corpus score honestly." Arch's conditions carried here:
  - per-CATEGORY gate → every row carries a category bucket (the denominator)
  - every row cites its SOURCE (probe row / issue / transcript / corpus-1283)
    — "a narrowing without its probe row is not narrowing, it is guessing"
  - "what reminders do I have?" MUST be present (Arch's one demand)

The builder is deterministic and re-runnable: structured sources are PARSED
(routing_corpus_1283.yaml; the surface-1 counterfactual results table), and
only genuinely unstructured sources (PM transcript verbatims already pinned in
tests, corpus-tagged issue phrasings) are inlined by hand WITH their citation.

Output: tests/fixtures/inversion_corpus_phase0.yaml

#2073 (Arch, 2026-10-17, ruling (a)): THIS BUILDER IS THE SOURCE OF TRUTH AND
NOBODY HAND-EDITS THE FIXTURE. A new row goes in HAND_ROWS; a ruling on a
structured-source row goes in RULED_EXPECTATIONS; then regenerate. The pin
tests/unit/scripts/test_inversion_corpus_builder_2073.py rebuilds into a temp
path and fails on any byte that differs from the committed fixture, so a hand
edit is caught at the next test run. Every string scalar is emitted with
json.dumps (a JSON string is a valid YAML double-quoted scalar), so the file
parses under yaml.safe_load and every loader reads it that way.

Usage: python scripts/build_inversion_corpus_phase0.py [--out PATH]
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS_1283 = ROOT / "tests" / "fixtures" / "routing_corpus_1283.yaml"
PROBE_RESULTS = (
    ROOT
    / "docs"
    / "internal"
    / "architecture"
    / "current"
    / "surface1-counterfactual-results-2026-08-08.md"
)
OUT = ROOT / "tests" / "fixtures" / "inversion_corpus_phase0.yaml"

# Category bucket per expected-destination, for rows whose category isn't
# already explicit. Buckets follow IntentCategory values (upper-cased).
_ACTION_CATEGORY = {
    "show_standup": "STATUS",
    "meeting_time": "TEMPORAL",
    "get_identity": "IDENTITY",
    "manage_portfolio": "PORTFOLIO",
    "get_default_repo": "QUERY",
    "set_default_repo": "EXECUTION",
    "close_issue_query": "EXECUTION",
    "reopen_issue_query": "EXECUTION",
    "comment_issue_query": "EXECUTION",
    "update_document_query": "EXECUTION",
    "create_issue": "EXECUTION",
    "create_reminder": "TEMPORAL",
    "list_archived_projects": "PORTFOLIO",
    "update_issue": "EXECUTION",
    "list_reminders_query": "TEMPORAL",
    "stale_prs_query": "QUERY",
    "pull_insights": "MEMORY",
    "get_capabilities": "DISCOVERY",
    "explain_suggestion": "PROVENANCE",
    "explain_trust": "TRUST",
    "get_memory": "MEMORY",
    "write_stakeholder_update": "SYNTHESIS",
    "summarize_document": "SYNTHESIS",  # #1624: uploaded-document summarize rail entry
    "greeting": "CONVERSATION",
    "farewell": "CONVERSATION",
    "thanks": "CONVERSATION",
}

# ---------------------------------------------------------------------------
# Hand-inlined rows: PM live-failure verbatims + corpus-tagged issues. Each
# cites the artifact that carries the verbatim (test file that pins it, issue
# number, or transcript reference). REVIEW = expected destination is the
# Inversion's question to answer, not an assertion.
# ---------------------------------------------------------------------------
HAND_ROWS = [
    # #2314 (PA, served on 771eb4f9bd 11-06 19:1x): "add project zz link test" created a
    # project named "zz" -- the name was cut at "link", read as the start of a repo
    # clause (the local #1856 extractor yields "zz link test", so the cut is upstream,
    # most likely the router's name arg). A failing phrasing gets an args row, not a regex.
    {
        "phrase": "add project zz link test",
        "category": "PORTFOLIO",
        "expected": "action:add_project",
        "expected_args": {"name": "zz link test"},
        "source": "phase3-args/add_project name — #2314 (PA's served run on 771eb4f9bd, 2026-11-06)",
        "notes": (
            "args row: the whole name, no repo. Unmeasured at deposit; the next screen scores "
            "it. 'link' inside a name is not a repo clause without an owner/name token."
        ),
    },
    # #2269 3a (Lead's sprint item 8; ADR-083 batch preregistration, arm A, 11-06): a row
    # per instruction constant that tells the person what to type. ADOPTED_REPO_LINK_LINE
    # ("link repo {repo} to <project name>") and its unlink sibling. The bare
    # "link owner/repo to [project]" shape is already a row (corpus-1283).
    {
        "phrase": "link repo octocat/hello-world to Mobile Redesign",
        "category": "PORTFOLIO",
        "expected": "action:link_repo",
        "source": "#2269 3a: adopted_category_reads_only.ADOPTED_REPO_LINK_LINE",
        "notes": "The phrasing Piper tells the person to type; it must route where it says.",
    },
    {
        "phrase": "unlink repo octocat/hello-world from Mobile Redesign",
        "category": "PORTFOLIO",
        "expected": "action:unlink_repo",
        "source": "#2269 3a: adopted_category_reads_only's unlink line",
        "notes": "The phrasing Piper tells the person to type; it must route where it says.",
    },
    # #2269 3a, the archive how-to line (Arch 11-14 YES under his 11-04 rule; PPM and CXO
    # agree): ADOPTED_WRITE_HOW_TO_LINES["archive"] says "say 'archive project {name}'".
    # add and restore already had a row of their instruction's exact shape; archive had
    # only near phrasings ("Archive my project Test."). Scored on arm B's run.
    {
        "phrase": "archive project Mobile Redesign",
        "category": "PORTFOLIO",
        "expected": "action:archive_project",
        "source": "#2269 3a: adopted_category_reads_only.ADOPTED_WRITE_HOW_TO_LINES['archive']",
        "notes": "The phrasing Piper tells the person to type; it must route where it says. Unmeasured at deposit; the next screen scores it.",
    },
    # #2271 (PA's served phrasings on alpha, 2026-11-06; Arch 14:09, decisions.log): linking a
    # repo to that project. A failing phrasing gets a corpus row, not a regex. The second is a
    # first-person wish: Arch 14:29 declined "I want to" for _EXECUTE_RE and ruled the row
    # lands as it serves today, asking first (framing declarative, his 10-09 rule).
    {
        "phrase": "link repo dinp-machine/piper-test-activity to zz share-hide project",
        "category": "PORTFOLIO",
        "expected": "action:link_repo",
        "source": "#2271 (PA's alpha phrasing 2026-11-06; Arch 14:09)",
        "notes": "Legacy classifier invented link_repository_to_project; served via the rail alias.",
    },
    {
        "phrase": "I want to add a repo to my zz share-hide project",
        "category": "PORTFOLIO",
        "expected": "action:link_repo",
        "framing": "declarative",
        "source": "#2271 (PA's alpha phrasing 2026-11-06; Arch 14:09 and 14:29)",
        "notes": (
            "No repo named: link_repo's handler asks which one (the served expectation). "
            "framing declarative per Arch 14:29 (a first-person wish asks first; 'I want to' "
            "declined for _EXECUTE_RE). Surface 1's REPO_MANAGEMENT literal claims it as "
            "manage_repos, the legacy umbrella."
        ),
    },
    # #2255 (PA's P2 probe 2026-11-02 15:07; Arch's ruling 15:11, decisions.log): the armed set
    # ask. On the turn right after an armed issue draft the live consult stands down by design
    # (#1190's armed guard) and the legacy path answers with a false "didn't recognize" while the
    # draft is dropped. The routing is intended; the reply is #2255's defect. This row holds the
    # phrase's destination on the flat router (P1, the fresh-session ask, routes it since #2230's
    # flag). No alias for the legacy name set_default_github_repo (Arch: the interpretation layer
    # only shrinks).
    {
        "phrase": "Set my default GitHub repository to owner/name",
        "category": "EXECUTION",
        "expected": "action:set_default_repo",
        "source": "#2255 (PA's armed-draft P2 probe 2026-11-02 15:07; Arch 15:11)",
        "notes": (
            "Armed-draft context: the consult stands down on the turn after an armed draft "
            "(#1190), so the served reply there is #2255's fix, not this row's. On the flat "
            "router the phrase routes set_default_repo (PA's P1, 2026-11-02 15:07)."
        ),
    },
    # #2270 (the advisor's turn 1 in the 11-04 beta session, recovered from xian's call
    # transcript by Exec 11-07; Arch 17:05): a repo/project read answered as a document
    # request. Expected get_project_status; the handler resolves "this" from recorded
    # state. A document op (analyze_document / summarize_document / search_documents) is
    # the failure this row exists for.
    {
        "phrase": "look at this project/repository. Give me quick feedback and then help me "
        "to move forward.",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": "#2270 the advisor's turn 1, 11-04 beta session (Exec's recovery 2026-11-07)",
        "notes": (
            "Arch 2026-11-07 17:05: not CLARIFY at the router; which project is the handler's. "
            "The screen reports a document-op outcome on this row separately"
        ),
    },
    # #2197 (CXO's list 2026-11-01 11:17; PPM's placement 11:18/11:19; Arch's destination (A)):
    # a progress ask about a named milestone routes get_project_status, whose handler resolves
    # the milestone op-locally from this turn's read. No router change for any of these.
    {
        "phrase": "what's the progress on the MVP milestone?",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": "#2197 CXO's phrasing list 2026-11-01 11:17",
        "notes": "CXO/PPM destination ruling 2026-11-01 11:17/11:19",
    },
    {
        "phrase": "how is the Production milestone going",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": "#2197 CXO's phrasing list 2026-11-01 11:17",
        "notes": "CXO/PPM destination ruling 2026-11-01 11:17/11:19",
    },
    {
        "phrase": "status of the Fast Follow milestone",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": "#2197 CXO's phrasing list 2026-11-01 11:17",
        "notes": (
            "CXO/PPM destination ruling 2026-11-01 11:17/11:19. Known router miss: review_issue x6 "
            "in the 11-01 x6 control; no description edit for it alone (Rule 7, Arch)"
        ),
    },
    {
        "phrase": "can you show me issues from just one milestone?",
        "category": "QUERY",
        "expected": "REVIEW",
        "source": "#2184 alpha a1f46faafc 2026-10-28 10:12 (xian's served two-step exchange, turn 1)",
        "notes": (
            "Router ×3 on main 10-28: CLARIFY @0.40 (sub-threshold). CORRECTED 2026-10-29 "
            "(alpha 49e0904c3c served FAIL, Arch's diagnosis on #2184): nothing claims the CLARIFY, "
            "so a MODEL composed 'Which milestone — MVP, Production, …?' from a context slice; the "
            "milestones handler never ran and the #2184 pick never armed (the earlier note's "
            "'surface 1 claims it and the handler lists them' was wrong). The fix is a "
            "list_milestones router description (rule 7): wording 1's x6 routes this row "
            "list_milestones 6/6 @0.95 but flips the add-family sentinel, NO-GO "
            "(dev/2026/10/29/controls/). Context-dependent (Phase-0 convention: informational). "
            "REVIEW, not asserted."
        ),
    },
    {
        "phrase": "MVP",
        "category": "QUERY",
        "expected": "REVIEW",
        "source": "#2184 alpha a1f46faafc 2026-10-28 10:12 (xian's served two-step exchange, turn 2)",
        "notes": (
            "Router ×3 on main 10-28: CLARIFY @0.30 (sub-threshold); nothing claims it; the floor "
            "composed three priority-slice issue numbers as the milestone's (#2042's class). Since "
            "#2184 the armed pick binds this exact title at the pop seam and runs the issues read with "
            "milestone='MVP' and the listed repo. Re-measured x6 10-29 on main: CLARIFY @0.40 x6. "
            "It binds only when turn 1 ran the milestones read and armed the pick (Arch 10-29: never "
            "from a model-written question). Two-turn shape, context-dependent (informational). REVIEW."
        ),
    },
    # 2026-10-06 (Lead) — Arch's (a), 2026-10-05: complete_todo consumes router-extracted
    # TARGETS. These rows assert the target set (expected_args), not just the action.
    # Mini-grammar: "1" ordinal · "1-3" range · "last" · "all" · "name:<text>"; exclude =
    # the same shape for carve-outs. PM's own 10-05 phrasings first (they failed live).
    {
        "phrase": "Mark the first three complete and leave the fourth one pending.",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["1-3"]},
        "source": "phase3-args/complete_todo PM live 2026-10-05 test C",
        "notes": (
            "2026-10-06 first score: router gave targets 1-3 and NO exclude for 'leave the "
            "fourth one pending'. exclude is only load-bearing when targets is 'all' (the "
            "handler enumerates 'Leaving D' from candidates minus targets), so this row asserts "
            "targets only; the 'all … except' rows keep asserting exclude."
        ),
    },
    {
        "phrase": "Mark the first one complete and leave the second one pending.",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["1"], "exclude": ["2"]},
        "source": "phase3-args/complete_todo PM live 2026-10-01 (#1914)",
    },
    {
        "phrase": "I want you to clear 'check the test card again,' and 'review the pr' — mark them done",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["name:check the test card again", "name:review the pr"]},
        "source": "phase3-args/complete_todo PM live 2026-10-05 clear-family answer",
    },
    # 2026-10-08 (Lead): clear-family resolver + delete_todo targets (Arch's (a), 1943 pieces 1-2).
    {
        "phrase": "clear the first two reminders",
        "category": "EXECUTION",
        "expected": "action:clear_todos",
        "expected_args": {"targets": ["1-2"]},
        "source": "phase3-args/clear_todos 2026-10-08 (verb-ambiguous family, router decides membership)",
    },
    {
        "phrase": "take care of the last reminder",
        "category": "EXECUTION",
        "expected": "action:clear_todos",
        "expected_args": {"targets": ["last"]},
        "source": "phase3-args/clear_todos 2026-10-08",
    },
    {
        "phrase": "clear all my reminders except the first one",
        "category": "EXECUTION",
        "expected": "action:clear_todos",
        "expected_args": {"targets": ["all"], "exclude": ["1"]},
        "source": "phase3-args/clear_todos 2026-10-08 (carve-out)",
    },
    {
        "phrase": "delete the first two reminders",
        "category": "EXECUTION",
        "expected": "action:delete_todo",
        "expected_args": {"targets": ["1-2"]},
        "source": "phase3-args/delete_todo 2026-10-08 (explicit verb — not clear_todos)",
    },
    {
        "phrase": "delete that reminder",
        "category": "EXECUTION",
        "expected": "action:delete_todo",
        "source": "#1987 alpha c613beabf5 2026-10-12 (Web's served run, the turn after 'Reminder saved: …')",
        "notes": (
            "two-turn shape, context-dependent (Phase-0 convention: informational). The referent "
            "is the row the PREVIOUS turn created — nothing in this text names it (no number, no "
            "title), so expected_args are deliberately absent. #1987's gate leg binds the "
            "just-created row from the session (conversation_context.last_created_todo) into the "
            "#1666 title-bound confirm; the router's job here is the verb, not the target."
        ),
    },
    {
        "phrase": "delete a reminder",
        "category": "EXECUTION",
        "expected": "action:delete_todo",
        "source": "#1987 (CXO addition) alpha 651756d520 2026-10-12 (Web's served run, two reminders just set)",
        "notes": (
            "indefinite ask, context-dependent (Phase-0 convention: informational). Nothing in the "
            "text names a row (no number, no title, no pointer), so expected_args are deliberately "
            "absent; the handler's which-todo ask lists the known candidates numbered and arms the "
            "pick via the #846 store (#1987 half 2, delete_todo_pick.py). The router's job here is "
            "the verb."
        ),
    },
    {
        "phrase": "mark all my reminders done except for 'revise the pr'",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["all"], "exclude": ["name:revise the pr"]},
        "source": "phase3-args/complete_todo exception clause (#1605 shape, explicit verb)",
    },
    {
        "phrase": "mark the first two complete",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["1-2"]},
        "source": "phase3-args/complete_todo range",
    },
    {
        "phrase": "complete the last one",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["last"]},
        "source": "phase3-args/complete_todo last",
    },
    {
        "phrase": "mark #2 as done",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["2"]},
        "source": "phase3-args/complete_todo hash ordinal",
    },
    {
        "phrase": "mark todo 3 as complete",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["3"]},
        "source": "phase3-args/complete_todo numbered (#904 shape)",
    },
    {
        "phrase": "mark 1, 2 and 4 done",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["1", "2", "4"]},
        "source": "phase3-args/complete_todo list of ordinals (the router prompt's own example)",
    },
    {
        "phrase": "complete 'review the pr'",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["name:review the pr"]},
        "source": "phase3-args/complete_todo quoted name",
    },
    {
        "phrase": "finish the second one",
        "category": "EXECUTION",
        "expected": "REVIEW",
        "source": "phase3-args/complete_todo finish verb",
        "notes": (
            "2026-10-06 first score: CLARIFY @0.3 — without the turn before it ('second one' of "
            "WHAT?) the router honestly asks; the corpus is context-free (Phase-0 convention: "
            "context-dependent rows are informational). REVIEW, not asserted."
        ),
    },
    {
        "phrase": "I'm done with the first and the third",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["1", "3"]},
        "source": "phase3-args/complete_todo two ordinals",
    },
    {
        "phrase": "mark the PR review todo as done",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["name:pr review"]},
        "source": "phase3-args/complete_todo unquoted name (#904 fuzzy shape)",
    },
    {
        "phrase": "mark everything done except the last one",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "expected_args": {"targets": ["all"], "exclude": ["last"]},
        "source": "phase3-args/complete_todo all-but-last",
    },
    # 2026-10-04 (Lead): PORTFOLIO_PATTERNS' update/edit-project literals have NO handler
    # branch (manage_portfolio inventory row 12: they land in the fallback). Arch ruled
    # 2026-10-04: dead claims, rows expect floor (an honest "I can't edit projects yet").
    {
        "phrase": "update my project name to Atlas",
        "category": "PORTFOLIO",
        "expected": "floor",
        "source": 'phase3-conversion/PORTFOLIO_PATTERNS literal r"\\bupdate\\s+(?:my\\s+)?(?:the\\s+)?project\\b"',
        "notes": "Arch 2026-10-04 ruling: no update-project handler exists; dead claim, floor is the honest destination",
    },
    {
        "phrase": "edit my project description",
        "category": "PORTFOLIO",
        "expected": "floor",
        "source": 'phase3-conversion/PORTFOLIO_PATTERNS literal r"\\bedit\\s+(?:my\\s+)?(?:the\\s+)?project\\b"',
        "notes": "Arch 2026-10-04 ruling: no edit-project handler exists; dead claim, floor is the honest destination",
    },
    # — Live-drift deposits, 2026-09-23 (supersession gate: failing phrasings
    #   become corpus rows, never local patches) —
    {
        "phrase": "show me all project plans",
        "category": "QUERY",
        "expected": "action:search_documents",
        "source": "#1841 (Arch ruled 2026-09-22: search_documents; manage_portfolio is the drift)",
        "notes": (
            "document-genre search — 'plans' names a document type in the same slot as "
            "'design docs'/'technical specifications'; gpt-4o pattern-matches the surface "
            "token 'project' toward manage_portfolio (whose canonical is 'List my projects', "
            "CRUD on tracked Project entities). Pinned live-failing in "
            "tests/intent/test_coverage_pm039.py until the slot-emission lane learns it."
        ),
    },
    {
        "phrase": "do a standup",
        "category": "STATUS",
        "expected": "action:show_standup",
        "source": "#1860 (PM live 2026-09-23: fell to the honest no-result fallback)",
        "notes": (
            "initiation VERB family — bare \\bstandup\\b was deliberately removed from the "
            "pre-classifier (temporal false-positive: 'what time is standup'), leaving "
            "do/run/start/let's-do phrasings to the LLM leg, which did not dispatch live. "
            "Destination is the report-or-offer entry the working phrasing "
            "('show my standup for today') reaches; the offer seam arms the interview."
        ),
    },
    {
        "phrase": "let's do a standup",
        "category": "STATUS",
        "expected": "action:show_standup",
        "source": "#1860 (PM live 2026-09-23: got a conversational floor reply instead)",
        "notes": "same initiation-verb family as 'do a standup'; see that row",
    },
    # — Exhibit A (PM T6 transcript 2026-08-08, log line 26; pinned in tests) —
    {
        "phrase": "Yes please",
        "category": "CONVERSATION",
        "expected": "REVIEW",
        "source": "exhibit-a/1529 (test_offer_binding_1529.py PM_YES_PLEASE)",
        "notes": "must bind to the pending contextual offer, never claimed by a suspended flow",
    },
    {
        "phrase": "end standup",
        "category": "CONVERSATION",
        "expected": "REVIEW",
        "source": "exhibit-a/1529 (test_offer_binding_1529.py PM_END_STANDUP)",
        "notes": "flow-exit against a suspended standup; historically misrouted to todo-complete",
    },
    {
        "phrase": "i am not doing the standup right now. restore CoVa",
        "category": "PORTFOLIO",
        "expected": "REVIEW",
        "source": "exhibit-a/1529 (test_flow_escape_1529.py PM_REFUSAL_WITH_COMMAND)",
        "notes": "refusal closes the flow; residual 'restore CoVa' proceeds as normal intent",
    },
    {
        "phrase": "restore CoVa",
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": "exhibit-a/1529 (PM live 2026-08-08 13:22, v38 — bare restore command, issued TWICE during the standup hijack per the issue body's 'NINE attempts to execute one restore', both swallowed)",
        "notes": (
            "#1595 completeness audit deposit (2026-09-25): the issue's embedded-refusal "
            "sibling row above pins the compound 'i am not doing... restore CoVa' shape; "
            "this bare form was a separately-swallowed attempt in the same hijack sequence "
            "and had no row of its own"
        ),
    },
    {
        "phrase": "Please list my archived projects",
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": (
            "exhibit-a/1529 (PM live 2026-08-08 13:22, v38 — issued during the standup "
            "hijack and composed into standup content instead of reaching the archived-list "
            "lane; cf. issue-1579's unprefixed 'list my archived projects' sibling row below "
            "for the non-hijack destination)"
        ),
        "notes": "#1595 completeness audit deposit (2026-09-25): the 'Please'-prefixed exact verbatim had no row",
    },
    {
        "phrase": "what projects do I have?",
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": "exhibit-a/1530 (chat omitted active CoVa; wrong source + wrong denominator)",
    },
    {
        "phrase": "what are my projects?",
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": (
            "exhibit-a/1530 (PM live 2026-08-08 13:19, v38 — the LITERAL Exhibit-A "
            "verbatim: chat answered 'two projects: Klatch and One Job', omitting active "
            "CoVa and volunteering a wrong denominator; closed 2026-08-09 PM live-verified)"
        ),
        "notes": (
            "#1595 completeness audit deposit (2026-09-25): the sibling row above "
            "('what projects do I have?') is a PARAPHRASE the builder mislabeled as this "
            "issue's exhibit — it is not PM's exact words. This row is the actual verbatim"
        ),
    },
    # — corpus-tagged issues (the moratorium's deposit box) —
    {
        "phrase": "remind me at 3pm tomorrow to review the PR",
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": (
            "issue-1559 (turn-1 PM verbatim, #1517 T4 2026-08-08; pinned in "
            "test_reminder_time_binding_1490.py)"
        ),
        "notes": (
            "adjacency-gap twin of the 9:41 row — misses REMINDER_PATTERNS at "
            "surface 1 (re-verified 2026-09-12: pre_classify -> None); turn 1 "
            "executed live only because the LLM happened to emit create_reminder. "
            "Both PM verbatims are the issue's stated Inversion acceptance cases"
        ),
    },
    {
        "phrase": "remind me at 9:41 today to check in with the lead developer",
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": "issue-1559 (adjacency gap: 'remind me at <time> <day> to X' misses the reminder pattern)",
    },
    {
        "phrase": "Remind me tomorrow at 3pm to review the PR",
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": (
            "issue-1490 (PM 8/7 original verbatim: date-then-time-then-task ordering — "
            "'I didn't catch what you'd like to be reminded about'; the WHAT slot was lost "
            "when time preceded task. Distinct from the T4 time-first inversion "
            "'remind me at 3pm tomorrow...' already pinned above under issue-1559's row; "
            "closed 2026-08-09 PM live-verified)"
        ),
        "notes": (
            "#1595 completeness audit deposit (2026-09-25): the issue's own original "
            "exemplar phrase had no row — only its later T4 inverted-order retry did"
        ),
    },
    {
        "phrase": "show me my archived projects",
        "category": "PORTFOLIO",
        "expected": "action:list_archived_projects",
        "source": "issue-1579 (PORTFOLIO list pattern rejects the 'me' token; claimed by STATUS @1.0)",
    },
    {
        "phrase": "list my archived projects",
        "category": "PORTFOLIO",
        "expected": "action:list_archived_projects",
        "source": "issue-1579 (the working sibling phrasing — the 'me' token is the discriminator)",
    },
    {
        "phrase": "list my archive projects",
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": (
            "issue-1579 comment 2026-09-09 (PM live v70: 'archive' for 'archived' -> "
            "I couldn't find a project called 'projects')"
        ),
        "notes": (
            "routing is CORRECT for this drift form (re-verified 2026-09-12: "
            "pre_classify -> portfolio/manage_portfolio @1.0) — the failure is the "
            "name-slot extractor taking the literal word 'projects' as a project "
            "name. Deposited as a routing regression pin with the extraction gap "
            "on record; one character of drift must not turn a list into a lookup"
        ),
    },
    {
        "phrase": "Archive my project Test.",
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": "issue-1492 (trailing punctuation breaks extraction)",
    },
    {
        "phrase": 'Archive my project "Test"',
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": "issue-1492 (quoted name breaks extraction)",
    },
    {
        "phrase": "Archive the project called Test",
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": "issue-1492 ('called X' phrasing breaks extraction)",
    },
    {
        "phrase": "Archive my Test project, please.",
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": (
            "issue-1492 (PM 8/7 EXACT verbatim: adjective-position 'my Test project' plus "
            "trailing comma/politeness — extraction produced 'test project, please.'; "
            "closed 2026-09-09 PM live-verified as the Test1 instance)"
        ),
        "notes": (
            "#1595 completeness audit deposit (2026-09-25): the sibling row above "
            "('Archive my project Test.') is a DIFFERENT word order (noun-then-adjective, "
            "no politeness tail) — it does not cover the adjective-position bug this exact "
            "phrase named"
        ),
    },
    {
        "phrase": 'Archive my project called "Test" please',
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": (
            "issue-1492 (PM 8/7 EXACT verbatim: quoted 'called \"X\"' form — extraction "
            "produced 'called \"test\"'; closed 2026-09-09 PM live-verified as the Test2 "
            "instance)"
        ),
        "notes": (
            "#1595 completeness audit deposit (2026-09-25): the sibling row above "
            "('Archive the project called Test') drops the quote marks and the trailing "
            "'please' — it is a paraphrase, not this exact PM verbatim"
        ),
    },
    {
        "phrase": "archive CoVa",
        "category": "PORTFOLIO",
        "expected": "action:manage_portfolio",
        "source": (
            "issue-1492 comment (PM live T6, 2026-08-08 13:19, v38 — Exhibit-A window: "
            "case-sensitivity bug — lowercase 'archive CoVa' NOT FOUND while 'Archive CoVa' "
            "(capital A) succeeded on the identical remaining words; closed 2026-09-09 "
            "PM live-verified)"
        ),
        "notes": "#1595 completeness audit deposit (2026-09-25): no prior row exercised the case-sensitivity failure mode",
    },
    {
        "phrase": "delete my reminders",
        "category": "TEMPORAL",
        "expected": "REVIEW",
        "source": "issue-1527 (greedy portfolio delete pattern claims non-portfolio deletes)",
        "notes": "verb decision (clear=complete/delete/dismiss) is #1605/#1569's product question",
    },
    {
        "phrase": "delete my hydrate reminder",
        "category": "TEMPORAL",
        "expected": "action:delete_todo",
        "source": (
            "issue-1527 (v70 live 2026-09-08: LLM emitted execution/delete_reminder — "
            "verb=delete source_type=reminder — which no registry surface recognized; "
            "fell to the generic unwired-write decline, a false capability denial)"
        ),
        "notes": "pinned: test_reminder_delete_live_emission_1527.py (real classifier path)",
    },
    {
        "phrase": "remind me",
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": (
            "issue-1654 (v70 live 2026-09-08: bare 'remind me' drew unknown/"
            "clarification_needed -> floor composed a merged what-and-when question "
            "with NO carrier armed; the bare answer 'make coffee' orphaned into the "
            "routing chain as a literal request)"
        ),
        "notes": (
            "incomplete but lane-known: create_reminder's handler owns the clarify "
            "(no-task ask arms the 1654 task carrier; answer binds at the offer seam)"
        ),
    },
    {
        "phrase": "hi piper, connect my github",
        "category": "EXECUTION",
        "expected": "REVIEW",
        "source": "issue-1505 (multi-intent path drops the connect ask; resolves to greeting only)",
    },
    {
        "phrase": "what time is it? also connect my github",
        "category": "TEMPORAL",
        "expected": "REVIEW",
        "source": (
            "issue-1755 (found during the 1505 fix, 2026-09-12 repro probe: the "
            "multi-intent TEMPORAL-skip was group-level, not span-aware, so a "
            "connect claim anywhere in the message suppressed the WHOLE temporal "
            "group, dropping a genuinely disjoint second ask — resolved to "
            "guidance/get_contextual_guidance only)"
        ),
        "notes": (
            "REVIEW, not a single scored action, because the row is genuinely "
            "MULTI-INTENT (guidance/get_contextual_guidance + temporal/"
            "get_current_time) — the Phase-0 schema asserts one action per row, "
            "same shape as the 'hi piper, connect my github' sibling row above. "
            "Fixed in the deterministic pre-classifier by "
            "PreClassifier._temporal_disjoint_from_connect (span-overlap check, "
            "not group suppression); deposited so the Inversion router's own "
            "answer is on record for this shape too — "
            "test_multi_intent_temporal_span_1755.py pins the pre-classifier fix."
        ),
    },
    {
        "phrase": 'please clear the reminders except for "Review the PR" - also, are you able to set my default repo for me conversationally?',
        "category": "TEMPORAL",
        "expected": "REVIEW",
        "source": "issue-1606 (PM live 2026-08-12: request 1 dropped; request 2 — a question — parsed as a malformed set-command)",
    },
    {
        "phrase": "are you able to set my default repo for me conversationally?",
        "category": "DISCOVERY",
        "expected": "REVIEW",
        "source": "issue-1606 (interrogative parsed as imperative-with-garbage-args)",
    },
    # — issue-1606 comment thread: the deposit box's own deposits (08-13/15/18
    #   comments filed these verbatims "per the deposit discipline"; none had
    #   reached the corpus — deposited 2026-09-12). Elided fragments in the
    #   08-13 comment ('…the status field of Issue #108…', '…the state field…',
    #   the typo'd 'emind' retry) are NOT deposited: no full verbatim, nothing
    #   invented. Grammar templates ('remind me: X') likewise stay out — the
    #   corpus is live verbatims only.
    {
        "phrase": "use the interview from now on",
        "category": "STATUS",
        "expected": "REVIEW",
        "source": "issue-1606 comment 2026-08-13 (PM 3:27-3:32 session; floor false-denial, #1591 verdict)",
        "notes": (
            "#1591 built the standup-mode declaration store AFTER this failure, but "
            "deliberately excludes this tokenless form (pinned: "
            "test_standup_mode_declaration_1591.py — no standup token, not a "
            "declaration; surface 1 None re-verified 2026-09-12). What the turn "
            "SHOULD do without conversational context is the open question"
        ),
    },
    {
        "phrase": "use the standup interview format by default from now on",
        "category": "STATUS",
        "expected": "REVIEW",
        "source": "issue-1606 comment 2026-08-13 (floor improvised an unstored promise)",
        "notes": (
            "since HANDLED by #1591: detect_standup_mode_declaration stores the "
            "interview default and confirms (pinned: "
            "test_standup_mode_declaration_1591.py PM_DECLARATION). REVIEW because "
            "the handling seam is the standup declaration detector, not an "
            "action:/category: destination this schema can assert — regression "
            "coverage lives in the 1591 pins"
        ),
    },
    {
        "phrase": "change the status of issue #108 to Done",
        "category": "EXECUTION",
        "expected": "action:update_issue",
        "source": "issue-1606 comment 2026-08-13 (alternating-slot-loss family, #1411)",
        "notes": (
            "destination is the #1411 update lane (surface 1 None re-verified "
            "2026-09-12 — LLM-layer routing); the recorded failures are slot loss, "
            "not lane choice. Bare '#108' repo resolution is the B3/default-repo "
            "question downstream of routing"
        ),
    },
    {
        "phrase": "please mark issue #108 in the mediajunkie/test-piper-morgan repo complete",
        "category": "EXECUTION",
        "expected": "REVIEW",
        "source": "issue-1606 comment 2026-08-13 (cross-domain claim by the todo handler)",
        "notes": (
            "still claimed today: pre_classify -> execution/complete_todo @1.0 "
            "(re-verified 2026-09-12) — a GitHub issue captured by the todo domain. "
            "GH lane either way; REVIEW because close_issue_query vs update_issue "
            "is undecided"
        ),
    },
    {
        "phrase": "add a reminder: test the safe clarification",
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": (
            "issue-1606 comment 2026-08-15 (v53 retest: colon-form not extracted — "
            "'I didn't catch what you'd like to be reminded about'; the taught "
            "rephrase worked)"
        ),
        "notes": (
            "surface 1 None (re-verified 2026-09-12): 'add a reminder' matches no "
            "REMINDER_PATTERNS form; per the 08-18 comment the colon-form is the "
            "highest-frequency reminder phrasing miss"
        ),
    },
    {
        "phrase": 'please remind me: ask Lead how to test "outwardness disclosure" today',
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": "issue-1606 comment 2026-08-18 (corpus +2: colon-form unparsed, twice in one session)",
    },
    {
        "phrase": "please mark 1, 2, 4, and 5 done",
        "category": "EXECUTION",
        "expected": "REVIEW",
        "source": "PM live 2026-08-12 (#1603 session; multi-ordinal completion has no handler shape)",
    },
    {
        "phrase": "Create a doc from this conversation",
        "category": "SYNTHESIS",
        "expected": "REVIEW",
        "source": "issue-1674 (canonical Q36 mode-4 drift, Run 14 2026-08-21: rail key create_content reachable by NO deterministic surface)",
        "notes": "History: floored at Run 11 (then-expected floor); routed action Run 15 + 08-01 baseline -> 1395-rev flipped expectation to action on those 2 observations; Run 14 floors again (synthesis) — an oscillator like Q22, no intervening routing-code change explains the flip-back. No surface ever claimed it: pre-classifier None, no prompt example teaches create_content, no verb-shim CREATE cell, no rail aliases, normalize_action has no create_ prefix. Inversion router 2026-08-22: route NONE @0.85 (no catalog op handles it) — defensible, since _handle_generate_content requires content_type in {status_report, readme_section, issue_template} and the asked capability (conversation->document export) exists nowhere; the historic action-routing was name-similarity and ended in a content_type clarification. REVIEW = is NONE/clarify the right destination, or should a real conversation-export op exist?",
    },
    # — #1595 completeness audit deposit, 2026-09-25: the Exhibit-A catalog's
    #   8th entry (#1488-class) had NO corpus row at all. PM's literal beta-
    #   account phrase is redacted in the issue ("'create a todo: …' (bare AND
    #   'Please '-prefixed, greeting-primed)") — genuinely unrecoverable as an
    #   exact quote. #1677's investigation (2026-08-22) found the real
    #   mechanism with a MEASURED, non-fabricated phrase: real classifier,
    #   cache off, 3 samples — "add todo buy oat milk" drew create_ticket 2/3,
    #   the worst draw in the table. Using that measured phrase rather than
    #   inventing PM's redacted one.
    {
        "phrase": "add a todo to web test one",
        "category": "EXECUTION",
        "expected": "action:create_todo",
        "expected_args": {"text": "web test one"},
        "source": "phase3-args/create_todo text — #1976 alpha 4bd1a236e9 2026-10-11 (Web's served run: the stored title was 'to web test one')",
        "notes": (
            "args row (Arch's (a) shape): the router must name the todo's own words WITHOUT the "
            "command lead-in — 'add a todo to X' is a todo ABOUT X. The handler consumes "
            "inversion_args.text (#1976) with the regex extractor as the fallback; the regex "
            "alone stores 'to web test one'."
        ),
    },
    # Issue 2539 (2026-12-05): a repository named with no project. Routing row only.
    {
        "phrase": "link pipermorgan/piper-test",
        "category": "PORTFOLIO",
        "expected": "action:link_repo",
        "source": "issue-2539 beta 0d82a686c6 2026-12-05 (Web's served run, Anthropic: not-recognized, action link_github_repo)",
        "notes": (
            "A repository named with no project. On Anthropic the router made two calls "
            "and did not settle, 3 of 3 locally (dev/2026/12/05/2526-link-unlink-local/), "
            "and the legacy classifier emitted link_github_repo, a name registered "
            "nowhere. Arch 2026-12-05 (mail 01M93VNW4B): the name is aliased to "
            "link_repo's entry, and the router's own miss is MEASURED by this row, not "
            "patched; a render lever for it is its own candidate under rule 7. The "
            "handler asks the armed which-project question and writes nothing."
        ),
    },
    # Issue 2541 (2026-12-05): a question about one named file. Two forms. The ROUTE is
    # analyze_document; the fact-or-whole choice is made op-locally after the file is bound.
    {
        "phrase": "how many bags did section 2 collect in harbor-report.pdf?",
        "category": "ANALYSIS",
        "expected": "action:analyze_document",
        "source": "issue-2541 beta 310178415b 2026-12-05 (Web's served run, Anthropic: analyze_document, and the reply was the file's summary)",
        "notes": (
            "A question about a fact in one named file. The router sends it to "
            "analyze_document (served, and 6 of 6 on main). A separate catalog entry for "
            "document questions was screened under rule 7 three times on 2026-12-05 and "
            "HELD: on OpenAI it moved unrelated rows. Arch's ruling (mail 01M94C7K9E; "
            "ADR-085 section 2 extended): no catalog change; after analyze binds the "
            "person's file, one light-tier mode call answers fact or whole, and fact goes "
            "to the question path. CXO's bar is judged on a SERVED turn: 'From "
            "harbor-report.pdf:' and the answer in a sentence, no summary."
        ),
    },
    {
        "phrase": "what does harbor-report.pdf say about section 3?",
        "category": "ANALYSIS",
        "expected": "action:analyze_document",
        "source": "issue-2541 2026-12-05 (Lead; a second question form, Arch's ruling)",
        "notes": (
            "The 'what does X say about Y' form: a fact question about one named file. "
            "Route analyze_document; mode resolved op-locally (see the row above)."
        ),
    },
    # Issue 2562 (2026-12-06): the 2541 question naming a .txt, .md or .csv file. KNOWN
    # MISSES ON OPENAI, recorded as such on Arch's ruling (mail 01M95Z4FJ9).
    {
        "phrase": "how many bags did section 2 collect in harbor-report.txt?",
        "category": "ANALYSIS",
        "expected": "action:analyze_document",
        "source": (
            "issue-2562 local 2026-12-06 (Lead's trace, OpenAI: the router returned NONE "
            "3 of 3 and the floor said it could not read the file)"
        ),
        "notes": (
            "KNOWN MISS ON OPENAI (issue 2562, open). Anthropic routes it 6 of 6. On "
            "OpenAI the router returns NONE for the 2541 question when the file name "
            "ends .txt, .md or .csv, reading the file as data, not a document; .pdf and "
            ".docx route (dev/2026/12/06/2562-trace/). A word in analyze_document's "
            "description was screened x6 in three wordings on 2026-12-06 and none "
            "landed: .txt stayed NONE 6 of 6 and 'What does this document say?' moved "
            "off summarize. No code step after NONE (ADR-080)."
        ),
    },
    {
        "phrase": "how many bags did section 2 collect in harbor-report.md?",
        "category": "ANALYSIS",
        "expected": "action:analyze_document",
        "source": "issue-2562 local 2026-12-06 (Lead's trace, OpenAI: NONE 3 of 3)",
        "notes": (
            "KNOWN MISS ON OPENAI (issue 2562, open). The Markdown form of the row "
            "above; Anthropic routes it 6 of 6."
        ),
    },
    {
        "phrase": "how many bags did section 2 collect in harbor-report.csv?",
        "category": "ANALYSIS",
        "expected": "action:analyze_document",
        "source": (
            "issue-2562 local 2026-12-06 (Lead's trace, OpenAI: NONE 3 of 3, 'a question "
            "about data in a file')"
        ),
        "notes": (
            "KNOWN MISS ON OPENAI (issue 2562, open). The CSV form of the row above; "
            "Anthropic routes it 6 of 6."
        ),
    },
    # Issue 2512 (2026-12-04): a deliberate leading mark. Routing row only.
    {
        "phrase": "add a todo: zz handle the vendor call",
        "category": "EXECUTION",
        "expected": "action:create_todo",
        "source": "issue-2512 beta 19c3184628 2026-12-04 (Web's served run, Anthropic: the stored title lost its leading 'zz')",
        "notes": (
            "A deliberate leading mark (xian 2026-12-04: 'zz {anything}' is a hack for "
            "de-ranking an item alphabetically). Routing row only, no expected_args: on main "
            "the router passes text 'handle the vendor call' 6 of 6 "
            "(dev/2026/12/04/2512-render-candidate/x6-table.txt), and a wording aimed at that "
            "argument was screened under rule 7 and DROPPED the same day. The stored title is "
            "kept whole by code, TodoIntentHandlers._typed_after_colon (Arch's re-ruling, mail "
            "01M91JY7F2), when the router returns text and no other field. CXO's bar is judged "
            "on a SERVED create: the stored title equals what was typed."
        ),
    },
    {
        "phrase": "Add three todos for the launch: draft brief, book venue, send invites",
        "category": "EXECUTION",
        "expected": "action:create_todo",
        "expected_args": {"items": ["draft brief", "book venue", "send invites"]},
        "source": "phase3-args/create_todo items — #2094 alpha e801b1a309 2026-10-19 (xian's A7 P2: the handler refused the list)",
        "notes": (
            "args row (Arch's #2094 shape): a list of todo titles in ONE message; the router names "
            "each title as its own element (measured 3/3 on 2026-10-19 with no prompt change, plus "
            "context='launch' which the handler ignores); the handler makes one todo per element "
            "and never splits a string."
        ),
    },
    {
        "phrase": "show my last two new issues",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "expected_args": {"count": "2"},
        "source": "phase3-args/list_issues count — #2186 alpha a1f46faafc 2026-10-28 (xian's served run; the handler read one qualifier, repository, and dropped the rest)",
        "notes": "args row (#2186): the router already names the qualifier (Lead's x3, dev/2026/10/28/controls/2186-args-baseline-x3-main-args-2026-10-28.txt); the handler consumes inversion_args.count under the #1976 guard and the rail applies it in code.",
    },
    {
        "phrase": "show my open issues in the MVP milestone",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "expected_args": {"milestone": "MVP"},
        "source": "phase3-args/list_issues milestone — #2186 alpha a1f46faafc 2026-10-28 (xian's served run; the handler read one qualifier, repository, and dropped the rest)",
        "notes": "args row (#2186): the router already names the qualifier (Lead's x3, dev/2026/10/28/controls/2186-args-baseline-x3-main-args-2026-10-28.txt); the handler consumes inversion_args.milestone under the #1976 guard and the rail applies it in code.",
    },
    {
        "phrase": "open bugs labeled needs-triage",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "expected_args": {"label": "needs-triage"},
        "source": "phase3-args/list_issues label — #2186 alpha a1f46faafc 2026-10-28 (xian's served run; the handler read one qualifier, repository, and dropped the rest)",
        "notes": "args row (#2186): the router already names the qualifier (Lead's x3, dev/2026/10/28/controls/2186-args-baseline-x3-main-args-2026-10-28.txt); the handler consumes inversion_args.label under the #1976 guard and the rail applies it in code.",
    },
    {
        "phrase": "what closed issues do I have",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "expected_args": {"state": "closed"},
        "source": "phase3-args/list_issues state — #2186 alpha a1f46faafc 2026-10-28 (xian's served run; the handler read one qualifier, repository, and dropped the rest)",
        "notes": "args row (#2186): the router already names the qualifier (Lead's x3, dev/2026/10/28/controls/2186-args-baseline-x3-main-args-2026-10-28.txt); the handler consumes inversion_args.state under the #1976 guard and the rail applies it in code.",
    },
    {
        "phrase": "Add a project called Baz with description testing the description",
        "category": "PORTFOLIO",
        "expected": "action:add_project",
        "expected_args": {"name": "Baz", "description": "testing the description"},
        "source": "phase3-args/add_project name+description — #2069 (Web, alpha 2026-10-16: the stored name was 'Baz with description testing the description', description empty)",
        "notes": (
            "args row (Arch's 2026-10-16 ruling, the #1943 shape): the router names name and "
            "description apart. The handler stores a description ONLY from "
            "inversion_args.description; the #1856 extractor is the fallback, not widened (no "
            "'with description' regex), and alone stores the whole tail as the name. MEASURED "
            "2026-10-17 (rule-7 lane): action AND args right 3/3 through the scorer under MAIN's "
            "wording; the rail description is UNCHANGED — three wordings naming the args were "
            "screened ×6 and DROPPED on the attributed row 'add octocat/hello-world to the "
            "project' (link_repo ×6 → CLARIFY ×6; controls dev/2026/10/17/controls/). The handler "
            "consumes the router's args behind the #1976 honesty guard."
        ),
    },
    {
        "phrase": "add todo buy oat milk",
        "category": "EXECUTION",
        "expected": "action:create_todo",
        "source": (
            "issue-1488 (beta account misroute to GitHub-connect decline, 8/2 + 8/7 v30, "
            "class of the bare/greeting-primed 'create a todo: …' family whose exact PM "
            "wording is redacted in the issue) + issue-1677 (2026-08-22 real-classifier "
            "measurement, cache off, 3 samples/variant: this colonless phrasing drew "
            "create_ticket 2/3 — the worst draw of the probed table; pinned verbatim in "
            "test_inversion_write_allowlist_1677.py:101)"
        ),
        "notes": (
            "closed with #1677 on PM's live evidence 2026-08-29: create_todo now routes "
            "via the Inversion's allowlisted-write flip, 5/5 clean under the watched flip, "
            "zero create_ticket draws"
        ),
    },
    # phase3-conversion — #1595 epic-0 unit 5 Phase-3 deletion-gate deposits,
    # 2026-09-27. `scripts/inversion_phase3_deletion_gate.py --list <NAME>`
    # reported these regex literals as unexercised by any corpus row (the
    # gate's own pattern->corpus conversion check, `_first_pattern_match`
    # called read-only on the already-known claiming list — no new matching
    # logic). Each phrase below was verified against the REAL production
    # matcher before being deposited: `PreClassifier.pre_classify_with_pattern_list`
    # returns the named list (not a different one — no phrase here is
    # shadowed by an earlier-checked list), AND `PreClassifier._first_pattern_match`
    # against that list's own literals returns exactly the cited literal (not
    # an earlier sibling literal in the same list stealing the claim first).
    # `expected` names the REGISTRY CANONICAL action (list_completed_todos and
    # next_todo_query are aliases of list_todos_query per
    # `inversion_phase1_shadow_score.py --dry-run`'s grammar table — same
    # canonical `same_operation` would already resolve them to, stated
    # explicitly here per the deposit convention).
    #
    # — REMINDER_PATTERNS (4 literals; the 5th, `\bremind\s+me\s+(?:to|about)\b`,
    #   was already exercised by the existing "remind me to review the
    #   roadmap tomorrow" row) —
    {
        "phrase": "set a reminder for the dentist appointment",
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": 'phase3-conversion/REMINDER_PATTERNS literal r"\\bset\\s+(?:a\\s+)?reminder\\b"',
    },
    {
        "phrase": "create a reminder to call the plumber",
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": 'phase3-conversion/REMINDER_PATTERNS literal r"\\bcreate\\s+(?:a\\s+)?reminder\\b"',
    },
    {
        "phrase": "don't let me forget to submit the report",
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": 'phase3-conversion/REMINDER_PATTERNS literal r"\\bdon\'?t\\s+let\\s+me\\s+forget\\b"',
    },
    {
        "phrase": "I need to remember to submit my timesheet",
        "category": "TEMPORAL",
        "expected": "action:create_reminder",
        "source": 'phase3-conversion/REMINDER_PATTERNS literal r"\\bneed\\s+to\\s+remember\\s+to\\b"',
    },
    # — REMINDER_QUERY_PATTERNS (3 literals; the 4th, `\bwhat reminders\b`, was
    #   already exercised by the existing "what reminders do I have?" row) —
    {
        "phrase": "what are my reminders",
        "category": "TEMPORAL",
        "expected": "action:list_reminders_query",
        "source": 'phase3-conversion/REMINDER_QUERY_PATTERNS literal r"\\bmy reminders\\b"',
    },
    {
        "phrase": "show reminders",
        "category": "TEMPORAL",
        "expected": "action:list_reminders_query",
        "source": (
            "phase3-conversion/REMINDER_QUERY_PATTERNS literal "
            'r"\\b(?:show|list|view|see|check)\\s+(?:me\\s+)?(?:all\\s+)?(?:my\\s+)?reminders\\b"'
        ),
    },
    {
        "phrase": "do I have any reminders",
        "category": "TEMPORAL",
        "expected": "action:list_reminders_query",
        "source": 'phase3-conversion/REMINDER_QUERY_PATTERNS literal r"\\bdo i have (?:any\\s+)?reminders\\b"',
    },
    # — TODO_QUERY_PATTERNS (8 literals; the 2 not deposited here,
    #   `\bshow.*completed\s+todos\b`'s and `\bshow\s+all\s+(?:my\s+)?todos\b`'s
    #   near neighbor `\bmy todos\b`, and `\bwhat'?s my next todo\b`, were
    #   already exercised by the existing "show me my todos" / "show all my
    #   todos" / "what's my next todo?" rows) —
    {
        "phrase": "show todos",
        "category": "QUERY",
        "expected": "action:list_todos_query",
        "source": 'phase3-conversion/TODO_QUERY_PATTERNS literal r"\\bshow\\s+(?:my\\s+)?todos\\b"',
    },
    {
        "phrase": "list my todos",
        "category": "QUERY",
        "expected": "action:list_todos_query",
        "source": 'phase3-conversion/TODO_QUERY_PATTERNS literal r"\\blist\\s+(?:my\\s+)?todos\\b"',
    },
    {
        "phrase": "what are my todos",
        "category": "QUERY",
        "expected": "action:list_todos_query",
        "source": 'phase3-conversion/TODO_QUERY_PATTERNS literal r"\\bwhat are my todos\\b"',
    },
    {
        "phrase": "show me completed todos",
        "category": "QUERY",
        "expected": "action:list_todos_query",
        "source": 'phase3-conversion/TODO_QUERY_PATTERNS literal r"\\bshow.*completed\\s+todos\\b"',
        "notes": "surface-1 claims list_completed_todos (alias of canonical list_todos_query)",
    },
    {
        "phrase": "show all todos",
        "category": "QUERY",
        "expected": "action:list_todos_query",
        "source": 'phase3-conversion/TODO_QUERY_PATTERNS literal r"\\bshow\\s+all\\s+(?:my\\s+)?todos\\b"',
        "notes": (
            "surface-1 claims list_completed_todos (alias of canonical list_todos_query); "
            "'my' deliberately omitted so `\\bmy todos\\b` (an earlier literal in the same "
            "list, already exercised) does not steal the claim first"
        ),
    },
    {
        "phrase": "next todo",
        "category": "QUERY",
        "expected": "action:list_todos_query",
        "source": 'phase3-conversion/TODO_QUERY_PATTERNS literal r"\\bnext todo\\b"',
        "notes": "surface-1 claims next_todo_query (alias of canonical list_todos_query)",
    },
    {
        "phrase": "what should I do next",
        "category": "QUERY",
        # RULED 2026-09-27 (CXO, PPM concurring): this asks Piper to DECIDE, not
        # to enumerate — get_top_priority ("What should I work on first?" in the
        # registry), never list_todos_query. Surface 1's next_todo_query claim
        # was the pattern's reading, not the product's. First scored MISMATCH
        # against the old expectation (deposits report 09-27); re-scored under
        # this one in inversion-phase3-todo-query-rescore-2026-09-27.md.
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/TODO_QUERY_PATTERNS literal r"\\bwhat should i do next\\b"',
        "notes": "surface-1 claims next_todo_query; product destination ruled get_top_priority (CXO/PPM 09-27)",
    },
    {
        "phrase": "what do I have next to do",
        "category": "QUERY",
        "expected": "action:get_top_priority",  # RE-EXPECTED 2026-10-01: Haiku (served model) routes get_top_priority — the decide-for-me "next" shape CXO ruled 09-27; flagged to CXO
        "source": 'phase3-conversion/TODO_QUERY_PATTERNS literal r"\\bwhat.*next.*do\\b"',
        "notes": (
            "surface-1 claims next_todo_query (alias of canonical list_todos_query); phrased "
            "so 'next' precedes 'do' in the text (the literal's own left-to-right order — "
            "'what do I do next' does NOT match this literal and falls through to "
            "PRIORITY_PATTERNS instead, an unreachable-at-surface-1 finding for that word "
            "order, not a deposit)"
        ),
    },
    # — GUIDANCE_PATTERNS (20 of 21 literals; `\bget started\b` was already
    #   exercised by the existing "how do I get started?" row, category
    #   GUIDANCE per that row's convention — matched here, not the QUERY
    #   category used by the separate INTEGRATION_CONNECT_PATTERNS-claimed
    #   rows that also expect get_contextual_guidance). `expected` is the
    #   REGISTRY CANONICAL action: get_contextual_guidance is itself
    #   canonical (ACTION_REGISTRY ActionDisposition.CANONICAL for
    #   ("GUIDANCE", "get_contextual_guidance")), not an alias — no
    #   per-row alias note needed. All 20 phrases verified against the REAL
    #   production matcher: `PreClassifier.pre_classify_with_pattern_list`
    #   returns GUIDANCE_PATTERNS (no earlier-checked sibling list steals the
    #   claim — GUIDANCE is checked well before ANALYSIS/STATUS/etc. in
    #   pre_classify order) AND `PreClassifier._first_pattern_match` against
    #   GUIDANCE_PATTERNS's own literals returns exactly the cited literal
    #   (not an earlier sibling literal in the same list stealing the claim
    #   first — one phrase needed rewording for this, noted below).
    {
        "phrase": "where should I focus this week",
        "category": "GUIDANCE",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bwhere should i focus\\b"',
        "notes": "surface-1 claims GUIDANCE; RULED get_top_priority (CXO 09-28: decide-for-me shape, as 'what next')",
    },
    {
        "phrase": "I could use some guidance on this",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bguidance\\b"',
    },
    {
        "phrase": "do you have a recommendation",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\brecommendation\\b"',
    },
    {
        "phrase": "what's your advice here",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\badvice\\b"',
    },
    {
        "phrase": "ok that's merged, what now?",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bwhat now\\b"',
    },
    {
        "phrase": "what are the next steps",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bnext steps\\b"',
    },
    {
        "phrase": "what should I do about this bug",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": (
            'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bwhat should (i|we) do '
            '(about|with)\\b"'
        ),
    },
    {
        "phrase": "advise me on this decision",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\badvise (me|us) on\\b"',
    },
    {
        "phrase": "what's the process for filing a bug",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": (
            "phase3-conversion/GUIDANCE_PATTERNS literal " 'r"\\bwhat(\'?s| is) the process for\\b"'
        ),
    },
    {
        "phrase": "can you help me setup the integration",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bhelp.*setup\\b"',
    },
    {
        "phrase": "can you help me configure the connector",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bhelp.*configure\\b"',
    },
    {
        "phrase": "I need to setup my projects",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bsetup.*projects?\\b"',
    },
    {
        "phrase": "how do I configure my projects",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bconfigure.*projects?\\b"',
    },
    {
        "phrase": "how do I setup the connector",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bhow do i.*setup\\b"',
    },
    {
        "phrase": "how do I configure the connector",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bhow do i.*configure\\b"',
    },
    {
        "phrase": "just getting started here",
        "category": "GUIDANCE",
        "expected": "action:greeting",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bgetting started\\b"',
        "notes": "surface-1 claims GUIDANCE; RULED greeting is a reasonable landing (CXO 09-28)",
    },
    {
        "phrase": "can you help me set up the integration",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bhelp.*set up\\b"',
    },
    {
        "phrase": "I want to set up my projects",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bset up.*projects?\\b"',
    },
    {
        "phrase": "how do I set up the connector",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bhow do i.*set up\\b"',
    },
    {
        "phrase": "I'd like to set up my portfolio",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": 'phase3-conversion/GUIDANCE_PATTERNS literal r"\\bset up.*portfolio\\b"',
        "notes": (
            "phrased without a leading 'how do I' so the earlier sibling literal "
            "r'\\bhow do i.*set up\\b' does not steal the claim first — 'how do I set up my "
            "portfolio' hits that literal instead, verified empirically before rewording"
        ),
    },
    # — PRIORITY_PATTERNS (38 of 43 unexercised literals; 4 of 47 were already
    #   exercised before this deposit — "my priorities" / "top priorities" /
    #   "what should i focus on" / "what should i do next", the last one
    #   reclaimed from TODO_QUERY_PATTERNS's second deletion — so this block
    #   covers the remaining 43 minus 5 structurally unreachable literals,
    #   named below). `expected` is `action:get_top_priority` throughout —
    #   PRIORITY_PATTERNS has exactly one destination in both
    #   `pre_classify`/`pre_classify_with_pattern_list` (single-intent) and the
    #   multi-intent pattern-group table, `("PRIORITY", "get_top_priority")`,
    #   confirmed `ActionDisposition.FLOOR` in `action_registry.py` (routes to
    #   the conversational floor, no WORKFLOW rail entry — same disposition as
    #   STATUS/get_project_status) and not an alias of any other canonical
    #   action; this exact action:get_top_priority expectation already scored
    #   MATCH once, in the TODO_QUERY_PATTERNS re-expected "what should I do
    #   next" row (CXO/PPM ruling, 2026-09-27). All 38 phrases verified
    #   against the REAL production matcher: `PreClassifier.
    #   pre_classify_with_pattern_list(phrase)` returns `"PRIORITY_PATTERNS"`
    #   (no earlier-checked list in `pre_classify`'s own if-chain —
    #   GREETING/FAREWELL/THANKS/DISCOVERY/PROVENANCE/TRUST/INSIGHT_PULL/
    #   MEMORY/…/GUIDANCE/ANALYSIS/STATUS all precede PRIORITY there — steals
    #   the claim) AND `PreClassifier._first_pattern_match` against
    #   PRIORITY_PATTERNS's own literals (in list order) returns exactly the
    #   cited literal, not an earlier sibling literal in the SAME list
    #   stealing the claim first (several needed rewording for this, noted
    #   per row below).
    #
    #   Five literals are UNREACHABLE at surface 1 and get no deposit here —
    #   every string satisfying the later literal necessarily also satisfies
    #   an earlier sibling literal in the same list (first-match-wins, so the
    #   earlier one always claims first; confirmed empirically with multiple
    #   phrasing attempts, not just inferred from the regex text):
    #     r"\bwhat are my priorities\b"      — always contains "my priorities",
    #       claimed first by r"\bmy priorities\b" (list position 0).
    #     r"\bmost important task\b"         — always contains "most important",
    #       claimed first by r"\bmost important\b" (earlier in the list).
    #     r"\bmost important work\b"         — same shadow as above.
    #     r"\bwhat'?s most important\b"      — same shadow as above.
    #     r"\bwhat.*work on next\b"          — always contains "work on next",
    #       which also satisfies the alternation in
    #       r"\bwhat.*(?:do|work on|tackle|handle)\s+next\b" (earlier in the
    #       list), so it is always claimed there first.
    {
        "phrase": "what's my top priority",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat\'?s my top priority\\b"',
    },
    {
        "phrase": "this is top priority for the team",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\btop priority\\b"',
    },
    {
        "phrase": "this is the highest priority item",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bhighest priority\\b"',
    },
    {
        "phrase": "mark this as priority one",
        "category": "PRIORITY",
        "expected": "action:prioritize",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bpriority one\\b"',
    },
    {
        "phrase": "show priorities for this sprint",
        "category": "PRIORITY",
        "expected": "floor",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bshow.*priorities\\b"',
        "notes": (
            "phrased without 'my' so the earlier sibling literal r'\\bmy priorities\\b' "
            "does not steal the claim first — 'show me my priorities' hits that literal "
            "instead, verified empirically before rewording"
        ),
    },
    {
        "phrase": "list priorities for the team",
        "category": "PRIORITY",
        "expected": "floor",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\blist.*priorities\\b"',
        "notes": (
            "phrased without 'my' so the earlier sibling literal r'\\bmy priorities\\b' "
            "does not steal the claim first — 'list my priorities' hits that literal "
            "instead, verified empirically before rewording"
        ),
    },
    {
        "phrase": "what are my current priorities",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bcurrent priorities\\b"',
    },
    {
        "phrase": "what are the key priorities this quarter",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bkey priorities\\b"',
    },
    {
        "phrase": "what's most important right now",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bmost important\\b"',
    },
    {
        "phrase": "what matters most this week",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat matters most\\b"',
    },
    {
        "phrase": "what are the key tasks for this sprint",
        "category": "PRIORITY",
        "expected": "floor",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bkey tasks\\b"',
    },
    {
        "phrase": "what are the key items on my plate",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-10-01 (CXO): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bkey items\\b"',
    },
    {
        "phrase": "should i focus on the bug first",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bshould i focus\\b"',
    },
    {
        "phrase": "what could I focus on",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat.*focus on\\b"',
        "notes": (
            "phrased as 'what could I' rather than 'what should I' so the earlier "
            "sibling literal r'\\bwhat should i focus on\\b' does not steal the claim "
            "first — 'what should I focus on' hits that literal instead, verified "
            "empirically before rewording"
        ),
    },
    {
        "phrase": "where should my focus be today",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-10-01 (CXO): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhere.*focus\\b"',
    },
    {
        "phrase": "what are my focus areas this sprint",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bfocus areas\\b"',
    },
    {
        "phrase": "let's focus on today's priorities",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bfocus on today\\b"',
        "notes": (
            "phrased without a leading 'what should I' so the earlier sibling literal "
            "r'\\bwhat should i focus on\\b' does not steal the claim first — 'what "
            "should I focus on today' hits that literal instead, verified empirically "
            "before rewording"
        ),
    },
    {
        "phrase": "what's my focus this week",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bfocus this week\\b"',
    },
    {
        "phrase": "not sure what to focus next",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat to focus\\b"',
        "notes": (
            "phrased without a trailing 'on' so the earlier sibling literal "
            "r'\\bwhat.*focus on\\b' does not steal the claim first — 'what to focus "
            "on next' hits that literal instead, verified empirically before rewording"
        ),
    },
    {
        "phrase": "what's urgent right now",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat\'?s urgent\\b"',
    },
    {
        "phrase": "what are my urgent tasks",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\burgent tasks\\b"',
    },
    {
        "phrase": "what are my urgent items",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\burgent items\\b"',
    },
    {
        "phrase": "what's my urgent work today",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-10-01 (CXO): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\burgent work\\b"',
    },
    {
        "phrase": "what's the most urgent thing",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bmost urgent\\b"',
    },
    {
        "phrase": "what needs my focus today",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bneeds.*focus\\b"',
    },
    {
        "phrase": "what requires attention right now",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\brequires attention\\b"',
    },
    {
        "phrase": "what's critical right now",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-10-01 (CXO): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat\'?s critical\\b"',
    },
    {
        "phrase": "what are my critical tasks",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-10-01 (CXO): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bcritical tasks\\b"',
    },
    {
        "phrase": "what are my critical items",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bcritical items\\b"',
    },
    {
        "phrase": "what's my critical work today",
        "category": "PRIORITY",
        "expected": "action:attention_query",  # RULED 2026-10-01 (CXO): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bcritical work\\b"',
    },
    {
        "phrase": "what's the most critical thing",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bmost critical\\b"',
    },
    {
        "phrase": "what should I do first",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat should i do first\\b"',
    },
    {
        "phrase": "what should I tackle next",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": (
            "phase3-conversion/PRIORITY_PATTERNS literal "
            'r"\\bwhat.*(?:do|work on|tackle|handle)\\s+next\\b"'
        ),
    },
    {
        "phrase": "what's next for me",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat(?:\'s| is) next\\b"',
    },
    {
        "phrase": "what should I review first",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat.*first\\b"',
    },
    {
        "phrase": "which project should get my focus today",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhich project.*focus\\b"',
        "notes": (
            "phrased as 'should get my focus' rather than 'should I focus' so the "
            "earlier sibling literals r'\\bshould i focus\\b' and r'\\bneeds.*focus\\b' "
            "do not steal the claim first — 'which project should I focus on' hits "
            "r'\\bshould i focus\\b' instead, verified empirically before rewording"
        ),
    },
    {
        "phrase": "which task should get my focus next",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhich task.*focus\\b"',
        "notes": (
            "phrased as 'should get my focus' rather than 'should I focus' so the "
            "earlier sibling literal r'\\bshould i focus\\b' does not steal the claim "
            "first, same rewording as the 'which project' row above"
        ),
    },
    {
        "phrase": "not sure what to do about this",
        "category": "PRIORITY",
        "expected": "action:get_contextual_guidance",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:get_top_priority
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat to do\\b"',
    },
    # — CALENDAR_QUERY_PATTERNS (46 of 49 unexercised literals; 3 of 52 were
    #   already exercised before this deposit — "what's on my calendar
    #   today?", "show my recurring meetings", "what's my week look like?" —
    #   so this block covers the remaining 49 minus 3 structurally
    #   unreachable literals, named below). Unlike PRIORITY_PATTERNS,
    #   CALENDAR_QUERY_PATTERNS has THREE destinations
    #   (`meeting_time`/`recurring_meetings`/`week_calendar`), all
    #   `ActionDisposition.WORKFLOW` in `action_registry.py`, all dispatched
    #   via the `_CALENDAR_QUERY_COHORT` WORKFLOW rail entries in
    #   `workflow_entries.py` (read only — not modified by this unit), all in
    #   the SAME `_CALENDAR_QUERY_FLIP_GROUPS` flip group ("read_temporal") —
    #   so every row below is live-routable under the dispatch's `--live`
    #   set. `expected` is the specific `action:<name>` each row's exact
    #   PHRASE actually routes to — verified against the REAL production
    #   function, not inferred from the regex text: `PreClassifier.
    #   pre_classify_with_pattern_list(phrase)` returns `("CALENDAR_QUERY_
    #   PATTERNS", intent)` and `intent.action` is read directly (the
    #   `meeting_time`/`recurring_meetings`/`week_calendar` choice is made by
    #   a SEPARATE re-match of the message against two hardcoded sub-lists
    #   inside the branch, independent of which CALENDAR_QUERY_PATTERNS
    #   literal claimed first — several phrases below demonstrate this: e.g.
    #   "what's my agenda this week" is CLAIMED by the list literal
    #   r"\bagenda.*this week\b" but its action comes out meeting_time
    #   because the same string also contains "my agenda", which IS in the
    #   meeting_time sub-list; both facts are independently verified, not
    #   contradictory). `PreClassifier._first_pattern_match` against
    #   CALENDAR_QUERY_PATTERNS's own literals (in list order) confirms the
    #   cited literal claims first, not an earlier sibling in the SAME list
    #   (several needed rewording for this, noted per row below).
    #
    #   Three literals are UNREACHABLE at surface 1 and get no deposit here —
    #   every string satisfying the later literal necessarily also satisfies
    #   an earlier sibling literal in the same list (first-match-wins, so the
    #   earlier one always claims first; confirmed empirically with 2
    #   different phrasing attempts each, not just inferred from the regex
    #   text):
    #     r"\bon my agenda\b"                      — any match necessarily
    #       contains the word-bounded substring "my agenda" (the "on " is
    #       just a prefix), claimed first by r"\bmy agenda\b" (earlier in
    #       the list).
    #     r"\bwhat'?s on my calendar.*tomorrow\b"  — any match necessarily
    #       contains "what's on my calendar" (or "what is on my calendar")
    #       as a prefix, claimed first by r"\bwhat'?s on my calendar\b"
    #       (list position 0) / r"\bwhat is on my calendar\b".
    #     r"\bmy calendar tomorrow\b"               — any match necessarily
    #       contains "calendar" immediately followed (within .*) by
    #       "tomorrow", claimed first by r"\bcalendar.*tomorrow\b" (earlier
    #       in the list).
    {
        "phrase": "what is on my calendar",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bwhat is on my calendar\\b"',
    },
    {
        "phrase": "show me my calendar today",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bmy calendar today\\b"',
    },
    {
        "phrase": "calendar today please",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bcalendar today\\b"',
    },
    {
        "phrase": "what meetings today",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bmeetings today\\b"',
    },
    {
        "phrase": "do i have any meetings",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bdo i have any meetings\\b"',
    },
    {
        "phrase": "do i have meetings",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bdo i have meetings\\b"',
    },
    {
        "phrase": "what meetings do i have",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bwhat meetings do i have\\b"',
    },
    {
        "phrase": "what meetings are coming up",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bwhat meetings\\b"',
    },
    {
        "phrase": "what's my schedule today",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bmy schedule today\\b"',
    },
    {
        "phrase": "today's schedule please",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\btoday\'?s schedule\\b"',
    },
    {
        "phrase": "what's the schedule for today",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bschedule for today\\b"',
    },
    {
        "phrase": "what's my agenda today",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bagenda.*today\\b"',
    },
    {
        "phrase": "what's my agenda tomorrow",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bagenda.*tomorrow\\b"',
    },
    {
        "phrase": "what's my agenda this week",
        "category": "QUERY",
        "expected": "action:week_calendar",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:meeting_time
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bagenda.*this week\\b"',
        "notes": (
            "claimed by r'\\bagenda.*this week\\b' (CALENDAR_QUERY_PATTERNS list order), "
            "but action=meeting_time because the SAME phrase also contains 'my agenda', "
            "which independently matches the meeting_time sub-list inside the action "
            "branch — the claiming match and the action-determining match are separate "
            "re-checks against the message, verified directly via intent.action, not "
            "inferred from which literal claims in CALENDAR_QUERY_PATTERNS"
        ),
    },
    {
        "phrase": "what's my agenda next week",
        "category": "QUERY",
        "expected": "action:week_calendar",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:meeting_time
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bagenda.*next week\\b"',
        "notes": "same 'my agenda' collateral-match mechanism as the 'this week' row above",
    },
    {
        "phrase": "show me my agenda",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bmy agenda\\b"',
    },
    {
        "phrase": "show me calendar for tomorrow",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bcalendar.*tomorrow\\b"',
    },
    {
        "phrase": "tomorrow's calendar please",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\btomorrow\'?s calendar\\b"',
    },
    {
        "phrase": "how many meetings do I have tomorrow",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bmeetings.*tomorrow\\b"',
        "notes": (
            "phrased without 'what meetings' so the earlier sibling literal "
            "r'\\bwhat meetings do i have\\b' does not steal the claim first — 'what "
            "meetings do I have tomorrow' hits that literal instead, verified "
            "empirically before rewording"
        ),
    },
    {
        "phrase": "what's the schedule tomorrow",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bschedule.*tomorrow\\b"',
    },
    {
        "phrase": "tomorrow's schedule please",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\btomorrow\'?s schedule\\b"',
    },
    {
        "phrase": "what's happening tomorrow",
        "category": "QUERY",
        "expected": "action:meeting_time",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:week_calendar
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bwhat\'?s.*tomorrow\\b"',
    },
    {
        "phrase": "show calendar this week",
        "category": "QUERY",
        "expected": "action:week_calendar",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bcalendar.*this week\\b"',
    },
    {
        "phrase": "show calendar next week",
        "category": "QUERY",
        "expected": "action:week_calendar",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bcalendar.*next week\\b"',
    },
    {
        "phrase": "what's the schedule this week",
        "category": "QUERY",
        "expected": "action:week_calendar",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bschedule.*this week\\b"',
    },
    {
        "phrase": "what's the schedule next week",
        "category": "QUERY",
        "expected": "action:week_calendar",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bschedule.*next week\\b"',
    },
    {
        "phrase": "how many meetings this week",
        "category": "QUERY",
        "expected": "action:week_calendar",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bmeetings.*this week\\b"',
    },
    {
        "phrase": "how many meetings next week",
        "category": "QUERY",
        "expected": "action:week_calendar",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bmeetings.*next week\\b"',
    },
    {
        "phrase": "how much time in meetings do I have",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bhow much time in meetings\\b"',
        "notes": (
            "phrased without a trailing 'today' so the earlier sibling literal "
            "r'\\bmeetings today\\b' does not steal the claim first — 'how much time in "
            "meetings today' hits that literal instead, verified empirically before "
            "rewording"
        ),
    },
    {
        "phrase": "how much time do I spend sitting in meetings",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bhow much time.*meetings\\b"',
    },
    {
        "phrase": "time spent in meetings is high lately",
        "category": "QUERY",
        "expected": "floor",  # RULED 2026-10-01 (CXO): was action:meeting_time
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\btime spent in meetings\\b"',
        "notes": (
            "phrased without a trailing 'this week' so the earlier sibling literal "
            "r'\\bmeetings.*this week\\b' does not steal the claim first — 'time spent in "
            "meetings this week' hits that literal instead, verified empirically "
            "before rewording"
        ),
    },
    {
        "phrase": "what's my meeting time today",
        "category": "QUERY",
        "expected": "action:meeting_time",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bmeeting time\\b"',
    },
    {
        "phrase": "let's review my recurring meetings",
        "category": "QUERY",
        "expected": "action:recurring_meetings",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\breview.*recurring meetings\\b"',
    },
    {
        "phrase": "audit my standing meetings",
        "category": "QUERY",
        "expected": "action:recurring_meetings",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\baudit.*standing meetings\\b"',
    },
    {
        "phrase": "recurring meetings keep piling up",
        "category": "QUERY",
        "expected": "floor",  # RULED-BY-ANALOGY 2026-10-01: was action:recurring_meetings — an observation, not a request (CXO: "time spent in meetings is high lately" -> floor); flagged to CXO
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\brecurring meetings\\b"',
        "notes": (
            "phrased without a leading 'show'/'review'/'audit' verb so the earlier "
            "sibling literal r'\\bshow.*recurring meetings\\b' does not steal the claim "
            "first — 'show me recurring meetings' hits that literal instead, verified "
            "empirically before rewording"
        ),
    },
    {
        "phrase": "show me my week",
        "category": "QUERY",
        "expected": "action:week_calendar",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bshow.*my week\\b"',
    },
    {
        "phrase": "what's the week ahead look like",
        "category": "QUERY",
        "expected": "action:week_calendar",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bweek ahead\\b"',
    },
    {
        "phrase": "show the week calendar",
        "category": "QUERY",
        "expected": "action:week_calendar",
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bweek calendar\\b"',
    },
    {
        "phrase": "check my calendar for conflicts",
        "category": "QUERY",
        "expected": "floor",  # RULED 2026-10-01 (CXO): was action:week_calendar
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bcheck.{0,10}calendar\\b"',
    },
    {
        "phrase": "is my calendar showing any conflict",
        "category": "QUERY",
        "expected": "floor",  # RULED 2026-10-01 (CXO): was action:week_calendar
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bcalendar.*conflict\\b"',
        "notes": (
            "phrased without 'tomorrow' and without a leading 'check' so neither the "
            "earlier sibling literal r'\\bcalendar.*tomorrow\\b' nor the earlier "
            "sub-list match r'\\bcheck.{0,10}calendar\\b' steals the claim first — both "
            "alternatives were tried and failed empirically before this rewording"
        ),
    },
    {
        "phrase": "does my calendar overlap with hers",
        "category": "QUERY",
        "expected": "floor",  # RULED 2026-10-01 (CXO): was action:week_calendar
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bcalendar.*overlap\\b"',
    },
    {
        "phrase": "is there a conflict on my calendar",
        "category": "QUERY",
        "expected": "floor",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:week_calendar  # RULED 2026-10-01 (CXO): was action:meeting_time
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bconflict.*calendar\\b"',
    },
    {
        "phrase": "find time for a 1:1 with sarah",
        "category": "QUERY",
        "expected": "floor",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:week_calendar
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bfind time for\\b"',
    },
    {
        "phrase": "find some time for a sync",
        "category": "QUERY",
        "expected": "floor",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:week_calendar
        "source": (
            "phase3-conversion/CALENDAR_QUERY_PATTERNS literal "
            'r"\\bfind.{0,10}time.{0,10}(?:meeting|1:1|1 on 1|sync|chat)\\b"'
        ),
    },
    {
        "phrase": "schedule a quick call",
        "category": "QUERY",
        "expected": "floor",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:week_calendar
        "source": (
            "phase3-conversion/CALENDAR_QUERY_PATTERNS literal "
            'r"\\bschedule.{0,10}(?:1:1|1 on 1|meeting|sync|call)\\b"'
        ),
    },
    {
        "phrase": "book a slot with the team",
        "category": "QUERY",
        "expected": "floor",  # RULED 2026-09-30/10-01 (CXO+PPM): was action:week_calendar
        "source": 'phase3-conversion/CALENDAR_QUERY_PATTERNS literal r"\\bbook.{0,10}(?:meeting|time|1:1|slot)\\b"',
    },
    # — TEMPORAL_PATTERNS (48 of 54 unexercised literals; 2 of 56 were already
    #   exercised before this deposit — "what time is it?" (literal r"\bwhat
    #   time is it\b") and "when is my next meeting?" (claimed by r"\bnext
    #   meeting\b", NOT r"\bwhen is my.{0,10}meeting\b" as its wording might
    #   suggest — confirmed via `PreClassifier._first_pattern_match`, which is
    #   why that longer literal is itself still unexercised and gets its own
    #   row below) — so this block covers the remaining 54 minus 6
    #   structurally unreachable literals, named below. `expected` is
    #   `action:get_current_time` throughout — TEMPORAL_PATTERNS has exactly
    #   one destination in `pre_classify`/`pre_classify_with_pattern_list`
    #   (single-intent path, ~line 1835: `return Intent(category=TEMPORAL,
    #   action="get_current_time", ...), "TEMPORAL_PATTERNS"` — no sub-list
    #   branch the way CALENDAR_QUERY_PATTERNS has one), confirmed
    #   `("TEMPORAL", "get_current_time")` is `ActionDisposition.CANONICAL` in
    #   `action_registry.py` (read only — not modified by this unit). All 48
    #   phrases verified against the REAL production matcher: `PreClassifier.
    #   pre_classify_with_pattern_list(phrase)` returns `("TEMPORAL_PATTERNS",
    #   intent)` with `intent.action == "get_current_time"` read directly (no
    #   action-determining sub-branch to independently verify here, unlike
    #   CALENDAR_QUERY_PATTERNS) AND `PreClassifier._first_pattern_match`
    #   against TEMPORAL_PATTERNS's own literals (in list order) returns
    #   exactly the cited literal, not an earlier sibling literal in the SAME
    #   list, nor an entirely different list checked earlier in the
    #   `pre_classify_with_pattern_list` if-chain (CALENDAR_QUERY_PATTERNS in
    #   particular — it is checked BEFORE TEMPORAL_PATTERNS and several of its
    #   52 literals duplicate or subsume a TEMPORAL_PATTERNS literal's text;
    #   several rows below needed rewording for either kind of shadow, noted
    #   per row).
    #
    #   Six literals are UNREACHABLE at surface 1 and get no deposit here —
    #   confirmed empirically with 2 independent phrasing attempts each (not
    #   just inferred from the regex text), four of them a NEW shadow shape
    #   not seen in the PRIORITY/CALENDAR_QUERY blocks: a TEMPORAL_PATTERNS
    #   literal permanently shadowed by a DIFFERENT, earlier-checked list
    #   (CALENDAR_QUERY_PATTERNS), not merely an earlier sibling in its own
    #   list:
    #     r"\bwhat'?s on my calendar\b"   — CALENDAR_QUERY_PATTERNS has the
    #       IDENTICAL literal and is checked first (pre_classify_with_
    #       pattern_list, ~line 1499 vs. ~line 1835); any match is claimed
    #       there, never reaching TEMPORAL_PATTERNS at all.
    #     r"\bwhat'?s.{0,10}tomorrow\b"   — CALENDAR_QUERY_PATTERNS has the
    #       broader, unbounded r"\bwhat'?s.*tomorrow\b", checked first; every
    #       string the bounded TEMPORAL literal can match (gap <= 10 chars)
    #       also satisfies the unbounded CALENDAR one.
    #     r"\btomorrow'?s schedule\b"     — CALENDAR_QUERY_PATTERNS has the
    #       IDENTICAL literal, checked first.
    #     r"\bmeetings this week\b"       — CALENDAR_QUERY_PATTERNS has the
    #       broader r"\bmeetings.*this week\b", checked first; any string
    #       satisfying the TEMPORAL literal ("meetings" immediately followed
    #       by " this week") trivially satisfies the CALENDAR one too.
    #   Two are the familiar within-list shadow (earlier sibling literal in
    #   TEMPORAL_PATTERNS itself always wins first):
    #     r"\bwhat'?s on my schedule\b"   — always contains "my schedule",
    #       claimed first by r"\bmy schedule\b" (earlier in the list).
    #     r"\bhow long.*been working\b"   — "been working" always contains
    #       "working", so any match also satisfies r"\bhow long.*working\b"
    #       (earlier in the list), which wins first.
    {
        "phrase": "what's the time",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhat\'?s the time\\b"',
    },
    {
        "phrase": "current time please",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bcurrent time\\b"',
    },
    {
        "phrase": "give me the time now",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\btime now\\b"',
    },
    {
        "phrase": "tell me the time",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\btell me the time\\b"',
    },
    {
        "phrase": "what day is it",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhat day is it\\b"',
    },
    {
        "phrase": "what's the date",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhat\'?s the date\\b"',
    },
    {
        "phrase": "current date please",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bcurrent date\\b"',
    },
    {
        "phrase": "today's date please",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\btoday\'?s date\\b"',
    },
    {
        "phrase": "what's today",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhat\'?s today\\b"',
    },
    {
        "phrase": "give me the date and time",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bdate and time\\b"',
    },
    {
        "phrase": "what day of the week is it",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bday of the week\\b"',
    },
    {
        "phrase": "tell me the date",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\btell me the date\\b"',
    },
    {
        "phrase": "what date is it",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhat date is it\\b"',
    },
    {
        "phrase": "remind me today's day",
        "category": "TEMPORAL",
        "expected": "action:get_current_time",
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\btoday\'?s day\\b"',
        "notes": (
            "reworded — \"what's today's day\" is stolen first by the earlier TEMPORAL_PATTERNS "
            "sibling r'\\bwhat'?s today\\b'; this phrasing avoids that prefix"
        ),
    },
    {
        "phrase": "pull up my calendar",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bmy calendar\\b"',
        "notes": (
            "live router (2026-10-01) returned CLARIFY@0.6 for this bare phrase (no day "
            'word); the symmetric sibling row "pull up my schedule" (identical construction, '
            '"schedule" for "calendar") scored week_calendar@0.85 — aligned both to '
            "week_calendar (the higher-confidence verdict) rather than leave two parallel "
            "phrasings disagreeing on what looks like router noise at the low-confidence end"
        ),
    },
    {
        "phrase": "show the team calendar",
        "category": "TEMPORAL",
        "expected": "floor",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bshow.{0,10}calendar\\b"',
        "notes": (
            'reworded — "show my calendar" is stolen first by the earlier TEMPORAL_PATTERNS '
            "sibling r'\\bmy calendar\\b'; this phrasing keeps \"my\" out of the message. "
            "Arch's named example: no team-calendar feature exists; live router agrees "
            "(NONE@0.85, declined to name an operation)."
        ),
    },
    {
        "phrase": "pull up my schedule",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bmy schedule\\b"',
    },
    {
        "phrase": "show the team schedule",
        "category": "TEMPORAL",
        "expected": "floor",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bshow.{0,10}schedule\\b"',
        "notes": (
            'reworded — "show my schedule" is stolen first by the earlier TEMPORAL_PATTERNS '
            "sibling r'\\bmy schedule\\b'; this phrasing keeps \"my\" out of the message. "
            "No team-calendar feature exists; live router agrees (NONE@0.85)."
        ),
    },
    {
        "phrase": "calendar check for today",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bcalendar.*today\\b"',
    },
    {
        "phrase": "schedule check for today",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bschedule.*today\\b"',
        "notes": (
            "live router returned CLARIFY@0.4 (low confidence) despite the phrase explicitly "
            'naming "today" — disagree: the symmetric sibling row "calendar check for today" '
            'scored meeting_time@0.95 for the identical construction with "calendar" for '
            '"schedule"; treating the CLARIFY as router noise at the low-confidence end, not '
            "a real distinction between the two phrasings"
        ),
    },
    {
        "phrase": "walk me through my appointments",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bmy appointments\\b"',
    },
    {
        "phrase": "show all appointments",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bshow.{0,10}appointments\\b"',
        "notes": (
            '"show the upcoming appointments" exceeds the literal\'s {0,10} gap (14 chars '
            'between "show" and "appointments") and matches no pattern at all; this '
            'phrasing fits the gap. Matches Arch\'s explicit "all appointments" week_calendar '
            "example; live router agrees (week_calendar@0.7)."
        ),
    },
    {
        "phrase": "walk me through my meetings",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bmy meetings\\b"',
    },
    {
        "phrase": "what are the upcoming meetings",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bupcoming meetings\\b"',
    },
    {
        "phrase": "when is my team meeting",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhen is my.{0,10}meeting\\b"',
        "notes": (
            'the EXISTING corpus row "when is my next meeting?" claims via the earlier '
            "sibling r'\\bnext meeting\\b', not this literal (confirmed via "
            "_first_pattern_match) — this literal was still unexercised at gate time despite "
            'its wording resembling that row; this phrase avoids "next meeting" so it claims '
            "here instead. Arch named this exact phrase as the single-day meeting_time "
            "example; live router agrees (meeting_time@0.85)."
        ),
    },
    {
        "phrase": "when am i in a meeting",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhen am i.{0,10}meeting\\b"',
    },
    {
        "phrase": "meeting check for today",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bmeeting.*today\\b"',
    },
    {
        "phrase": "meeting check for tomorrow",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bmeeting.*tomorrow\\b"',
    },
    {
        "phrase": "walk me through my events",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bmy events\\b"',
    },
    {
        "phrase": "show all events",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bshow.{0,10}events\\b"',
        "notes": (
            '"show the upcoming events" exceeds the literal\'s {0,10} gap (14 chars between '
            '"show" and "events"), so it does not match this literal at all and falls '
            "through to the later sibling r'\\bupcoming events\\b' instead (same shape as the "
            '"show all appointments" row above); this phrasing fits the gap and avoids '
            '"upcoming" so it claims here. Disagree with the live router (CLARIFY@0.6): the '
            'symmetric sibling row "show all appointments" scored week_calendar@0.7 for the '
            "identical construction — aligned for consistency, treating the CLARIFY as "
            "router noise."
        ),
    },
    {
        "phrase": "what are the upcoming events",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bupcoming events\\b"',
    },
    {
        "phrase": "events check for today",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bevents.*today\\b"',
    },
    {
        "phrase": "events check for tomorrow",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bevents.*tomorrow\\b"',
    },
    {
        "phrase": "when's the next event",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bnext event\\b"',
    },
    {
        "phrase": "what did I work on today",
        "category": "TEMPORAL",
        "expected": "action:session_activity_query",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwork on today\\b"',
        "notes": (
            "beyond Arch's four named buckets (pure time / meeting_time / week_calendar / "
            "floor): this is a retrospective ask a REAL rail-registered operation serves "
            "(session_activity_query, WORKFLOW disposition, flip_group read_status, "
            "workflow_entries.py _query_cohort) — live router agrees "
            "(session_activity_query@0.92), so expected names that operation rather than the "
            "generic floor catch-all"
        ),
    },
    {
        "phrase": "what happened in the meeting yesterday",
        "category": "TEMPORAL",
        "expected": "floor",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhat.*yesterday\\b"',
        "notes": (
            "retrospective, no specific item named for check_completion_status to resolve — "
            "live router agrees (NONE@0.95, declined to name an operation)"
        ),
    },
    {
        "phrase": "did I finish the report yesterday",
        "category": "TEMPORAL",
        "expected": "action:check_completion_status",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bdid.*yesterday\\b"',
        "notes": (
            'reworded — "what did I do yesterday" is stolen first by the earlier sibling '
            'r\'\\bwhat.*yesterday\\b\'; this phrasing has no "what" before "yesterday". '
            "Beyond Arch's four named buckets: live router names check_completion_status@0.92 "
            "(STATUS/check_completion_status, ActionDisposition.FLOOR — a floor-routed "
            "canonical with no WorkflowEntry, same shape get_current_time had before this "
            "unit's rail entry — named explicitly rather than collapsed to bare floor since "
            "a real, specific operation serves this ask, it's just not yet rail-dispatchable)"
        ),
    },
    {
        "phrase": "a lot happened yesterday",
        "category": "TEMPORAL",
        "expected": "action:changes_query",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bhappened yesterday\\b"',
        "notes": (
            'reworded — "what happened yesterday" is stolen first by the earlier sibling '
            'r\'\\bwhat.*yesterday\\b\'; this phrasing has no "what" or "did" before '
            '"yesterday". Beyond Arch\'s four named buckets: live router names '
            "changes_query@0.92 (QUERY/changes_query, WORKFLOW disposition, flip_group "
            "read_temporal, workflow_entries.py run_changes_query_workflow) — already "
            "rail-registered and live"
        ),
    },
    {
        "phrase": "when was the last time I worked on this",
        "category": "TEMPORAL",
        "expected": "floor",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\blast time.*worked\\b"',
        "notes": "duration/retrospective ask; live router agrees (CLARIFY@0.4, declined)",
    },
    {
        "phrase": "how long have I been working on this",
        "category": "TEMPORAL",
        "expected": "floor",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bhow long.*working\\b"',
        "notes": (
            "Arch's explicit named example (\"retrospective 'how long have I been working' "
            'if any) -> floor"); live router agrees (CLARIFY@0.3, declined)'
        ),
    },
    {
        "phrase": "this week's priorities, remind me",
        "category": "TEMPORAL",
        "expected": "plan",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bthis week\'?s\\b"',
        "notes": (
            "a PRIORITY-shaped ask in temporal clothing, not a calendar/time query at all; "
            "live router proposes a compound PLAN (get_top_priority\u2192create_reminder), which "
            "this corpus's single `expected: action:X` format cannot represent — floor is the "
            "honest catch-all for a row no single TEMPORAL-family operation serves"
        ),
    },
    {
        "phrase": "next week's priorities, remind me",
        "category": "TEMPORAL",
        "expected": "plan",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bnext week\'?s\\b"',
        "notes": (
            'same shape as the "this week\'s priorities" row above — live router proposes '
            "PLAN[get_top_priority\u2192create_reminder], not representable as a single expected "
            "action"
        ),
    },
    {
        "phrase": "this month's numbers, remind me",
        "category": "TEMPORAL",
        "expected": "plan",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bthis month\'?s\\b"',
        "notes": (
            "live router proposes PLAN[generate_report\u2192create_reminder], not representable "
            "as a single expected action"
        ),
    },
    {
        "phrase": "when am i free",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhen am i free\\b"',
    },
    {
        "phrase": "when's my next free slot",
        "category": "TEMPORAL",
        "expected": "action:meeting_time",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bwhen\'?s my next.{0,10}free\\b"',
    },
    {
        "phrase": "what's my available time",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bavailable time\\b"',
    },
    {
        "phrase": "when do I have free time",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bfree time\\b"',
    },
    {
        "phrase": "what are my open slots",
        "category": "TEMPORAL",
        "expected": "action:week_calendar",  # SORTED 2026-10-01 (Arch's ruling): was action:get_current_time
        "source": 'phase3-conversion/TEMPORAL_PATTERNS literal r"\\bopen slots\\b"',
    },
    # — GITHUB_QUERY_PATTERNS (53 of 53 unexercised literals get a row; 11 of
    #   64 were already exercised before this deposit — "show my open
    #   issues", "show my open pull requests", "close issue 42", "comment on
    #   issue 42: looks good", "what did we ship this week?", "show stale
    #   prs", "close issue #123", "reopen issue #123", "comment on issue
    #   #123", "how many open issues do we have?", "show my prs" — plus 2
    #   PRE-EXISTING [FAIL] rows this unit did NOT touch ("show issue #123",
    #   "show milestones" — both REVIEW-disagreements between the
    #   pre-classifier's claim and the router's actual route; reported to the
    #   Lead, not re-expected here — correcting an existing row's `expected`
    #   is a ruling, not a deposit). Unlike CALENDAR/TEMPORAL, ALL 53 literals
    #   are reachable — no structurally-unreachable literal found (none
    #   needed more than one reword; the 5 that needed rewording are noted
    #   per row below).
    #
    #   `expected` is `action:<name>`, the action `PreClassifier.
    #   pre_classify_with_pattern_list(phrase).action` actually returns for
    #   that exact phrase — verified directly, not hand-traced from the
    #   branch's if/elif (the branch's action-determination re-checks the
    #   message against several HARDCODED SUB-LISTS, independent of which
    #   GITHUB_QUERY_PATTERNS literal claimed the row — see finding below).
    #   `PreClassifier._first_pattern_match` against GITHUB_QUERY_PATTERNS's
    #   own literals (list order) confirms the cited literal claims first,
    #   not an earlier sibling.
    #
    #   **Significant finding, reported not fixed**: the milestones/
    #   releases/labels/branches literals (23 of the 53 rows below — every
    #   literal from `\blist.*milestones?\b` through `\bwhat branches?\b`)
    #   all claim via GITHUB_QUERY_PATTERNS but get action=review_issue_query
    #   — the SAME action as "show me issue #42" — because the branch's
    #   action-determination if/elif chain in `pre_classify_with_pattern_list`
    #   (services/intent_service/pre_classifier.py ~1532-1620) has NO case for
    #   milestones/releases/labels/branches; every literal that isn't
    #   shipped/stale/close/reopen/comment/list_issues/list_prs falls into the
    #   trailing `else: action = review_issue_query`. This is despite
    #   `list_milestones_query` / `list_releases_query` / `list_labels_query`
    #   / `list_branches_query` being fully registered WORKFLOW actions with
    #   their own handlers and `read_status` flip groups in
    #   `workflow_entries.py` (`_handle_list_milestones_query` etc., lines
    #   ~1216-1219/1256-1261) — those four handlers are structurally
    #   unreachable from this branch's action-determination logic, confirmed
    #   empirically (not inferred) for all 23 literals. The pre-existing
    #   "show milestones" FAIL row already shows this exact disagreement at
    #   one data point (claim=review_issue_query, router=list_milestones@1.0)
    #   — this deposit shows the disagreement's full scope. Not corrected
    #   here (a ruling, not a deposit); flagged for the Lead/Arch.
    #
    #   Flip groups (workflow_entries.py `_READ_QUERY_FLIP_GROUPS`, read
    #   only): shipped_query/stale_prs_query/list_issues_query/list_prs_query
    #   -> read_status; review_issue_query -> read_referent — both live under
    #   the dispatch's `--live` set, so all 45 QUERY-category rows below mark
    #   [OK] "expected action live via group" once re-gated. close_issue_query
    #   / reopen_issue_query / comment_issue_query (8 EXECUTION-category rows,
    #   matching the pre-existing close/reopen/comment rows' own category
    #   convention) carry NO flip_group and NO flip_write_allowlist_key —
    #   confirmed via `grep` on workflow_entries.py — so unlike the five QUERY
    #   actions above, these 8 rows are NOT live under any `--live` token
    #   today; expected to UNSCORED/not-live until the Lead's own write-rail
    #   ruling, not a deposit defect.
    #
    #   5 of the 53 phrases needed a reword after a first attempt was claimed
    #   by an earlier sibling literal or a DIFFERENT, earlier-checked list:
    #     "show me what shipped" -> claimed by \bwhat shipped\b (earlier
    #       sibling); reworded "can you show what has shipped".
    #     "what shipped this week" -> claimed by \bwhat shipped\b (earlier
    #       sibling); reworded "what has shipped this past week".
    #     "what's the next milestone" -> claimed by
    #       MILESTONE_STATUS_INLINE_PATTERNS (a DIFFERENT, earlier-checked
    #       list — STATUS category, action=get_project_status, per the #1068
    #       ordering comment), not GITHUB_QUERY_PATTERNS at all; reworded
    #       "any update on the next milestone".
    #     "what prs are assigned to me" / "which pull requests are assigned
    #       to me" -> matched NO literal at all (the literals
    #       `\bprs assigned to me\b` / `\bpull requests assigned to me\b`
    #       require that exact adjacency, no "are" in between); reworded "any
    #       prs assigned to me" / "any pull requests assigned to me".
    {
        "phrase": "what shipped recently",
        "category": "QUERY",
        "expected": "action:shipped_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bwhat shipped\\b"',
    },
    {
        "phrase": "can you show what has shipped",
        "category": "QUERY",
        "expected": "action:shipped_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bshow.*what.*shipped\\b"',
    },
    {
        "phrase": "what has shipped this past week",
        "category": "QUERY",
        "expected": "action:shipped_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bwhat.*shipped.*week\\b"',
    },
    {
        "phrase": "show our stale pull requests",
        "category": "QUERY",
        "expected": "action:stale_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bstale pull requests\\b"',
    },
    {
        "phrase": "any old prs lying around",
        "category": "QUERY",
        "expected": "action:stale_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bold prs\\b"',
    },
    {
        "phrase": "prs needing review",
        "category": "QUERY",
        "expected": "action:stale_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bprs.*needing review\\b"',
    },
    {
        "phrase": "close the completed issue",
        "category": "EXECUTION",
        "expected": "action:close_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bclose.*completed.*issue\\b"',
    },
    {
        "phrase": "please close this issue",
        "category": "EXECUTION",
        "expected": "action:close_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bclose.*issue\\b"',
    },
    {
        "phrase": "re-open issue 88",
        "category": "EXECUTION",
        "expected": "action:reopen_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bre-open\\s+issue\\s*#?\\d+\\b"',
    },
    {
        "phrase": "reopen the old issue",
        "category": "EXECUTION",
        "expected": "action:reopen_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\breopen\\s+.*issue\\b"',
    },
    {
        "phrase": "re-open the old issue",
        "category": "EXECUTION",
        "expected": "action:reopen_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bre-open\\s+.*issue\\b"',
    },
    {
        "phrase": "add comment to issue 99",
        "category": "EXECUTION",
        "expected": "action:comment_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\badd comment to issue\\s*#?\\d+\\b"',
    },
    {
        "phrase": "reply to issue 99",
        "category": "EXECUTION",
        "expected": "action:comment_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\breply to issue\\s*#?\\d+\\b"',
    },
    {
        "phrase": "comment on 99",
        "category": "EXECUTION",
        "expected": "action:comment_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bcomment\\s+on\\s+#?\\d+\\b"',
    },
    {
        "phrase": "review issue 101",
        "category": "QUERY",
        "expected": "action:review_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\breview issue\\s*#?\\d+\\b"',
    },
    {
        "phrase": "issue 101 details",
        "category": "QUERY",
        "expected": "action:review_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bissue\\s*#?\\d+\\s*details\\b"',
    },
    {
        "phrase": "get issue 101",
        "category": "QUERY",
        "expected": "action:review_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bget issue\\s*#?\\d+\\b"',
    },
    {
        "phrase": "what are my issues",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bmy issues\\b"',
    },
    {
        "phrase": "list the issues please",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\blist.*issues\\b"',
    },
    {
        "phrase": "show the issues",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bshow.*issues\\b"',
    },
    {
        "phrase": "what's the issue count",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bissue count\\b"',
    },
    {
        "phrase": "which issues are assigned to engineering",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bissues.*assigned\\b"',
    },
    {
        "phrase": "what issues are assigned to me?",
        "category": "QUERY",
        "expected": "action:list_issues_query",
        "source": (
            "issue-2051 (Web's served run of 6bb955919d, 2026-10-16 08:10, web-oauth-test, "
            "0 assigned: the classifier emitted list_assigned_issues, which had no rail key; "
            "the floor said 'Let me pull that up')"
        ),
        "notes": (
            "list_assigned_issues is registered as an alias of the list_issues entry (#2051); "
            "the read answers 0-assigned with the #2040 scope line. Aliases are not rendered "
            "in the router catalog, so this row measures the router's existing choice for "
            "the phrasing."
        ),
    },
    {
        "phrase": "show my pull requests",
        "category": "QUERY",
        "expected": "action:list_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bshow my pull requests\\b"',
    },
    {
        "phrase": "what are my prs looking like",
        "category": "QUERY",
        "expected": "action:list_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bmy prs\\b"',
    },
    {
        "phrase": "where are my pull requests",
        "category": "QUERY",
        "expected": "action:list_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bmy pull requests\\b"',
    },
    {
        "phrase": "list the prs",
        "category": "QUERY",
        "expected": "action:list_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\blist.*prs\\b"',
    },
    {
        "phrase": "list all pull requests from this sprint",
        "category": "QUERY",
        "expected": "action:list_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\blist.*pull requests\\b"',
    },
    {
        "phrase": "any open prs waiting on me",
        "category": "QUERY",
        "expected": "action:list_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bopen prs\\b"',
    },
    {
        "phrase": "any prs assigned to me",
        "category": "QUERY",
        "expected": "action:list_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bprs assigned to me\\b"',
    },
    {
        "phrase": "any pull requests assigned to me",
        "category": "QUERY",
        "expected": "action:list_prs_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bpull requests assigned to me\\b"',
    },
    {
        "phrase": "list the milestones for this quarter",
        "category": "QUERY",
        "expected": "action:list_milestones_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\blist.*milestones?\\b"',
    },
    {
        "phrase": "any update on the next milestone",
        "category": "QUERY",
        "expected": "action:review_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bnext milestone\\b"',
    },
    {
        "phrase": "what milestones do we have",
        "category": "QUERY",
        "expected": "action:list_milestones_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bwhat milestones?\\b"',
    },
    {
        "phrase": "milestones due this month",
        "category": "QUERY",
        "expected": "action:list_milestones_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bmilestones?\\s+(?:status|count|list|due)\\b"',
    },
    {
        "phrase": "when's the milestone deadline",
        "category": "QUERY",
        "expected": "action:list_milestones_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bwhen.*milestone\\b"',
    },
    {
        "phrase": "any recent releases",
        "category": "QUERY",
        "expected": "action:list_releases_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\brecent releases?\\b"',
    },
    {
        "phrase": "show me the releases",
        "category": "QUERY",
        "expected": "action:list_releases_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bshow.*releases?\\b"',
    },
    {
        "phrase": "list our releases",
        "category": "QUERY",
        "expected": "action:list_releases_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\blist.*releases?\\b"',
    },
    {
        "phrase": "what version are we on",
        "category": "QUERY",
        "expected": "action:review_issue_query",
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bwhat version (?:are we on|is current)\\b"',
    },
    {
        "phrase": "what's the current release",
        "category": "QUERY",
        "expected": "action:list_releases_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bcurrent (?:release|version)\\b"',
    },
    {
        "phrase": "what's our latest release",
        "category": "QUERY",
        "expected": "action:list_releases_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\blatest release\\b"',
    },
    {
        "phrase": "what labels do we use",
        "category": "QUERY",
        "expected": "action:list_labels_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bwhat labels?\\b"',
    },
    {
        "phrase": "show me the labels",
        "category": "QUERY",
        "expected": "action:list_labels_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bshow.*labels?\\b"',
    },
    {
        "phrase": "list the labels",
        "category": "QUERY",
        "expected": "action:list_labels_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\blist.*labels?\\b"',
    },
    {
        "phrase": "what are the issue labels",
        "category": "QUERY",
        "expected": "action:list_labels_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bissue labels?\\b"',
    },
    {
        "phrase": "labels count please",
        "category": "QUERY",
        "expected": "action:list_labels_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\blabels?\\s+(?:list|count)\\b"',
    },
    {
        "phrase": "all labels please",
        "category": "QUERY",
        "expected": "action:list_labels_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\b(?:available|all)\\s+labels?\\b"',
    },
    {
        "phrase": "show me the active branches",
        "category": "QUERY",
        "expected": "action:list_branches_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bactive branches?\\b"',
    },
    {
        "phrase": "show which branches exist",
        "category": "QUERY",
        "expected": "action:list_branches_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bshow.*branches?\\b"',
    },
    {
        "phrase": "list the branches",
        "category": "QUERY",
        "expected": "action:list_branches_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\blist.*branches?\\b"',
    },
    {
        "phrase": "what feature branches do we have",
        "category": "QUERY",
        "expected": "action:list_branches_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bfeature branches?\\b"',
    },
    {
        "phrase": "what are the current branches",
        "category": "QUERY",
        "expected": "action:list_branches_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bcurrent branches?\\b"',
    },
    {
        "phrase": "what branches do we have",
        "category": "QUERY",
        "expected": "action:list_branches_query",  # CORRECTED 2026-10-01: was action:review_issue_query — the branch has no case for this literal family (lane finding); the router names the real op
        "source": 'phase3-conversion/GITHUB_QUERY_PATTERNS literal r"\\bwhat branches?\\b"',
    },
    # — PRIORITY_PATTERNS, the three literals no corpus row ever exercised
    #   (found at the sixth deletion, 2026-10-02 — deposited by the Lead the
    #   same hour so the ledger's "every literal exercised" claim holds; the
    #   destination is the floor, so these are scored under the FLOOR rule).
    {
        "phrase": "what's my most important task right now",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bmost important task\\b"',
    },
    {
        "phrase": "what is my most important work today",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bmost important work\\b"',
    },
    {
        "phrase": "what should I work on next",
        "category": "PRIORITY",
        "expected": "action:get_top_priority",
        "source": 'phase3-conversion/PRIORITY_PATTERNS literal r"\\bwhat.*work on next\\b"',
    },
    # — STATUS_PATTERNS (46 of 51 unexercised literals get a row; 5 of 56 were
    #   already exercised before this deposit — "what am I working on?",
    #   "show me my archived projects", "what are my projects?", "give me my
    #   standup", "give me a project status report" — plus 2 PRE-EXISTING
    #   [FAIL] rows this unit did NOT touch ("what am I working on?" —
    #   expected=category:STATUS, router=get_top_priority, MISMATCH; "show me
    #   my archived projects" — expected=REVIEW, router=list_archived_projects,
    #   REVIEW-disagrees). Reported to the Lead, not re-expected here —
    #   correcting an existing row's `expected` is a ruling, not a deposit.
    #
    #   5 of the 51 unexercised literals are structurally UNREACHABLE — more
    #   severe than GITHUB's shadow finding, because these are BYTE-IDENTICAL
    #   regex duplicates of literals in OTHER lists checked earlier in the
    #   `pre_classify_with_pattern_list` if-chain (services/intent_service/
    #   pre_classifier.py), not just an earlier sibling in the same list:
    #     `\bnext milestone\b` — AT DEPOSIT TIME, byte-identical to
    #       GITHUB_QUERY_PATTERNS' own `\bnext milestone\b` (line ~448),
    #       checked at ~1532, before STATUS_PATTERNS at ~1810; ANY phrase
    #       matching this regex matched GITHUB's identical copy first
    #       (confirmed then: "next milestone details" ->
    #       GITHUB_QUERY_PATTERNS, action=review_issue_query).
    #       CORRECTED 2026-10-02 (seventh-deletion gate run, STATUS_PATTERNS):
    #       GITHUB_QUERY_PATTERNS was itself emptied by the fifth deletion
    #       (2026-10-02, same day, after this deposit) — its shadowing copy
    #       of `\bnext milestone\b` no longer exists, so STATUS_PATTERNS'
    #       own `\bnext milestone\b` is REACHABLE again for any phrase that
    #       does not ALSO match MILESTONE_STATUS_INLINE_PATTERNS' "what's the
    #       next/upcoming milestone" shape (e.g. "any update on the next
    #       milestone" — confirmed via `pre_classify_with_pattern_list`,
    #       which now returns STATUS_PATTERNS for it). This is exactly the
    #       seventh deletion gate's finding: `\bnext milestone\b` is one of
    #       the 4 load-bearing SURVIVORS, not one of the unreachable four —
    #       the claim below was accurate when written, not after GITHUB's
    #       own deletion landed. See scripts/inversion_phase3_deleted_patterns.json's
    #       STATUS_PATTERNS entry for the current, re-verified account.
    #     `\bwhat'?s the (?:next|upcoming) milestone\b`, `\bmilestone
    #       status\b`, `\bmilestone progress\b` — byte-identical to the
    #       INLINE (non-class-attribute) `MILESTONE_STATUS_INLINE_PATTERNS`
    #       list (pre_classifier.py ~1502-1515, issue #1068), checked before
    #       even GITHUB_QUERY_PATTERNS. Same mathematical-unreachability
    #       argument (confirmed: "milestone status please" / "milestone
    #       progress report" -> MILESTONE_STATUS_INLINE_PATTERNS). Net: this
    #       destination is IDENTICAL either way (STATUS/get_project_status),
    #       so the shadow is behaviorally inert, but the STATUS_PATTERNS
    #       literal itself is dead code.
    #     `\bmy current work\b` — shadowed WITHIN this same list by its own
    #       earlier, shorter sibling `\bcurrent work\b` (STATUS_PATTERNS
    #       line ~269, checked before line ~280's `\bmy current work\b` in
    #       list-iteration order). "current work" is a guaranteed substring
    #       of "my current work" (preceded by a space => a `\b` boundary is
    #       always present), so the shorter pattern provably claims first for
    #       every possible phrase — not a phrasing-dependent shadow like
    #       CALENDAR/TEMPORAL's, a structural one. Confirmed empirically with
    #       two independent phrasings, both claimed by `\bcurrent work\b`.
    #   AT DEPOSIT TIME: only `\bupcoming milestones?\b` (no duplicate
    #   anywhere else in the file — grep-confirmed) survived reachable from
    #   the milestone subfamily. CORRECTED 2026-10-02 (seventh-deletion gate
    #   run): post-GITHUB-deletion, TWO of the 5-literal subfamily are
    #   reachable — `\bupcoming milestones?\b` (this row) AND `\bnext
    #   milestone\b` (see the correction on that bullet above) — both are
    #   seventh-deletion load-bearing survivors. The other 3
    #   (`\bwhat'?s the (?:next|upcoming) milestone\b`, `\bmilestone
    #   status\b`, `\bmilestone progress\b`) remain cross-list shadowed by
    #   MILESTONE_STATUS_INLINE_PATTERNS exactly as documented above — that
    #   part of this block comment was never stale.
    #
    #   `expected` is `action:<name>`, the action `PreClassifier.
    #   pre_classify_with_pattern_list(phrase).action` actually returns for
    #   that exact phrase — verified directly. Unlike GITHUB_QUERY_PATTERNS'
    #   partial if/elif branching, STATUS_PATTERNS' claim branch
    #   (pre_classifier.py ~1807-1816) has NO branching at all: every one of
    #   its 56 literals returns the single hardcoded action
    #   `get_project_status` — the "no case for this family" shape
    #   (dispatch's framing) applies to the ENTIRE list here, not a subset.
    #
    #   **Significant finding #1, reported not fixed**: `get_project_status`
    #   itself has NO WorkflowEntry / flip_group in workflow_entries.py
    #   (grep-confirmed: zero hits) and STATUS is not a canonical-handler
    #   category either — `canonical_handlers.py:141-156`'s own docstring
    #   states "STATUS/PRIORITY removed Apr 13 (#925) — floor-routed via
    #   Action Gate," i.e. EVERY STATUS claim, regardless of which literal
    #   fired, is floor-routed in production (services/intent_service/
    #   canonical_handlers.py, `canonical_categories` set — STATUS absent;
    #   confirmed by direct read, not inferred). `action:get_project_status`
    #   is therefore a classification label, not a live dispatch destination
    #   — the Lead's Haiku scoring pass will need to decide whether the
    #   gate's live-match mechanism (keyed on registered flip_groups) can
    #   ever read these rows as [OK] short of a `floor`-shaped expected, or
    #   whether MATCH/REVIEW-agreement against the router's own classified
    #   category is the right bar. Flagged for the Lead/Arch, not resolved
    #   here (a ruling, not a deposit).
    #
    #   **Significant finding #2 / corrections applied** (mirroring GITHUB's
    #   milestone/release/label/branch correction): 8 of the 46 rows below
    #   have their `expected` CORRECTED away from the uniformly-emitted
    #   `action:get_project_status`, where the literal's own words plainly
    #   name a different, already-registered destination with DIRECT
    #   evidence in THIS corpus (not speculation):
    #     - 6 standup literals -> `action:show_standup`. Direct anchor: the
    #       pre-existing, already-MATCH-scored row "give me my standup"
    #       (claim=get_project_status, expected=action:show_standup,
    #       router=show_standup@0.95, verdict=MATCH) already establishes
    #       this correction for the same literal family in this same corpus
    #       — `show_standup` IS workflow-registered (`["show_standup",
    #       "get_standup"]`, flip_group `read_status`, workflow_entries.py
    #       ~2505), unlike get_project_status.
    #     - `\bmy portfolio\b` and `\blist.*projects\b` -> `action:
    #       manage_portfolio`. Direct anchor: the pre-existing,
    #       already-MATCH-scored row "what are my projects?"
    #       (claim=get_project_status, expected=action:manage_portfolio,
    #       router=manage_portfolio@0.95, verdict=MATCH) for the sibling
    #       `\bmy projects\b` literal in this same list, corroborated by
    #       in-code documentation of the SAME collision for these two exact
    #       literals (pre_classifier.py ~2515-2538, #1738/#1884: "my
    #       portfolio"/"my projects" wording and the
    #       `r"\blist.*projects\b"` broad literal are both named as
    #       colliding with PORTFOLIO's own claim, "STATUS is the
    #       false-positive overlap"). `manage_portfolio` is
    #       canonical-handler-dispatched (PORTFOLIO is in
    #       `canonical_handlers.py`'s `canonical_categories` set) — a real,
    #       live destination, unlike floor-routed get_project_status.
    #   The remaining 38 rows (including the one reachable milestone
    #   survivor) keep `action:get_project_status` uncorrected: the
    #   milestone case is DELIBERATE design per the Issue #898 Q25 comment
    #   ("Milestone queries are project status, not priority," line ~324),
    #   and the other 37 (status/progress/tasks/assignments/work vocabulary)
    #   have no comparably direct in-corpus or in-code anchor pointing to a
    #   more specific destination — correcting them without evidence would
    #   be guessing, which this deposit does not do (contrast: GITHUB's
    #   milestone/release/label/branch correction came from a POST-DEPOSIT
    #   Haiku-scoring pass finding REVIEW-agreement with specific ops, not
    #   from the depositing agent's own judgment).
    #
    #   All 46 phrases verified empirically: `pre_classify_with_pattern_list`
    #   returns `STATUS_PATTERNS` as the claiming list AND
    #   `PreClassifier._first_pattern_match` against STATUS_PATTERNS' own
    #   literals (list order) confirms the cited literal claims first, not
    #   an earlier sibling. 12 of the 46 needed a reword after a first
    #   attempt was claimed by an earlier sibling literal (the "my X" short
    #   literal shadowing a later "show/list/how's/what's.*X" broad one) or
    #   by a different, earlier-checked list (PORTFOLIO_PATTERNS):
    #     "what am I working on now" -> claimed by \bwhat am i working on\b
    #       (earlier sibling, already-exercised literal); reworded "quick
    #       check, working on now?".
    #     "show me my status"/"show me my standup"/"show me my progress"/
    #       "show me my tasks"/"show me my assignments" -> each claimed by
    #       the corresponding earlier "my X" sibling; reworded to "show
    #       {the current|today's} X" (no "my").
    #     "how's my progress going" / "what's my progress looking like" ->
    #       claimed by \bmy progress\b (earlier sibling); reworded "how's
    #       the progress going" / "what's the progress looking like".
    #     "list my tasks" / "what tasks am I working on" -> "list my tasks"
    #       claimed by \bmy tasks\b; "what tasks am I working on" claimed by
    #       the much-earlier \bwhat.*working on\b (not a same-list sibling —
    #       checked at list position ~11 vs `\btasks.*working\b`'s ~40);
    #       reworded "list today's tasks" / "tasks I'm actively working on".
    #     "list my projects" -> claimed by PORTFOLIO_PATTERNS (a DIFFERENT,
    #       much-earlier-checked list — PORTFOLIO_PATTERNS is checked at
    #       ~1366, before even MILESTONE_STATUS_INLINE_PATTERNS at ~1502 —
    #       via the named `PORTFOLIO_LIST_PATTERN` constant, which matches
    #       "list my projects" exactly); reworded "list my active projects
    #       for this quarter" (inserting a word between "my" and "projects"
    #       defeats PORTFOLIO_LIST_PATTERN's adjacency requirement while
    #       `\blist.*projects\b`'s `.*` still spans it).
    #
    #   Flip groups (workflow_entries.py, read only): `show_standup` ->
    #   `read_status` (live under the dispatch's `--live` set). `manage_
    #   portfolio` and `get_project_status` carry NO flip_group (neither is
    #   WORKFLOW-rail-registered; PORTFOLIO is canonical-handler-dispatched,
    #   STATUS is floor-routed) — confirmed via grep, not assumed.
    {
        "phrase": "time for my stand-up",
        "category": "STATUS",
        "expected": "action:show_standup",  # CORRECTED: was action:get_project_status — literal names standup; anchor row "give me my standup" (same list, same corpus) already MATCH-scores this correction
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bstand-up\\b"',
    },
    {
        "phrase": "give me my stand up",
        "category": "STATUS",
        "expected": "action:show_standup",  # CORRECTED: was action:get_project_status — see "time for my stand-up" above
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bstand up\\b"',
    },
    {
        "phrase": "give me a standup update",
        "category": "STATUS",
        "expected": "action:show_standup",  # CORRECTED: was action:get_project_status — see "time for my stand-up" above
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bstandup update\\b"',
    },
    {
        "phrase": "give me a standup report",
        "category": "STATUS",
        "expected": "action:show_standup",  # CORRECTED: was action:get_project_status — see "time for my stand-up" above
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bstandup report\\b"',
    },
    {
        "phrase": "what's my daily standup",
        "category": "STATUS",
        "expected": "action:show_standup",  # CORRECTED: was action:get_project_status — see "time for my stand-up" above
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bdaily standup\\b"',
    },
    {
        "phrase": "show today's standup",
        "category": "STATUS",
        "expected": "action:show_standup",  # CORRECTED: was action:get_project_status — see "time for my stand-up" above
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bshow.*standup\\b"',
    },
    {
        "phrase": "show me my portfolio",
        "category": "STATUS",
        "expected": "action:manage_portfolio",  # CORRECTED: was action:get_project_status — literal names "portfolio"; anchor row "what are my projects?" (sibling literal, same list, same corpus) already MATCH-scores manage_portfolio; corroborated by pre_classifier.py ~2515-2538 (#1738/#1884) naming this exact literal as a documented PORTFOLIO collision
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bmy portfolio\\b"',
    },
    {
        "phrase": "list my active projects for this quarter",
        "category": "STATUS",
        "expected": "action:manage_portfolio",  # CORRECTED: was action:get_project_status — pre_classifier.py ~2515-2538 (#1738/#1884) names this exact literal (r"\blist.*projects\b") as a documented PORTFOLIO collision; see "show me my portfolio" above
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\blist.*projects\\b"',
        "notes": "reworded from the natural 'list my projects' — that exact phrase is claimed by PORTFOLIO_PATTERNS first (PORTFOLIO_LIST_PATTERN, pre_classifier.py ~1011, checked ~1366, before STATUS_PATTERNS ~1810); inserting a word between 'my' and 'projects' defeats PORTFOLIO_LIST_PATTERN's strict adjacency while STATUS's own broader `.*` still spans it",
    },
    {
        "phrase": "any upcoming milestones for this project",
        "category": "STATUS",
        "expected": "action:list_milestones",  # CORRECTED 2026-10-01 (Lead): was action:get_project_status — upcoming milestones → the milestones list op, same ruling as the 2026-10-01 GITHUB_QUERY milestone correction (#898 Q25 predates list_milestones)
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bupcoming milestones?\\b"',
        "notes": "AT DEPOSIT TIME, the one reachable survivor of STATUS_PATTERNS' 5-literal milestone subfamily (the other 4 structurally unreachable — see block comment above). CORRECTED 2026-10-02 (seventh-deletion gate run): post-GITHUB-deletion, `\\bnext milestone\\b` is ALSO reachable (GITHUB_QUERY_PATTERNS' own shadowing copy was emptied by the fifth deletion) — it is the seventh deletion's other milestone-family survivor, claimed via \"any update on the next milestone\"; the remaining 3 (`\\bwhat'?s the (?:next|upcoming) milestone\\b`, `\\bmilestone status\\b`, `\\bmilestone progress\\b`) stay cross-list shadowed by MILESTONE_STATUS_INLINE_PATTERNS as originally documented. The STATUS category (vs. PRIORITY) for this milestone subfamily is DELIBERATE design per Issue #898 Q25 ('Milestone queries are project status, not priority', pre_classifier.py line ~324); this row's own `expected` was separately corrected 2026-10-01 to action:list_milestones (see this row's own comment), so the 'get_project_status' destination named in the ORIGINAL version of this note applied to the family's category rationale, not to this row's final expected action",
    },
    {
        "phrase": "what's my current project",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bwhat\'?s my current project\\b"',
    },
    {
        "phrase": "can you summarize my current work",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bcurrent work\\b"',
    },
    {
        "phrase": "what are my current projects",
        "category": "STATUS",
        "expected": "action:manage_portfolio",  # CORRECTED 2026-10-01 (Lead): was action:get_project_status — a projects listing — same anchor as the lane's \bmy portfolio\b / \blist.*projects\b corrections ('what are my projects?' MATCH, #1738/#1884)
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bcurrent projects\\b"',
    },
    {
        "phrase": "give me a project overview",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bproject overview\\b"',
    },
    {
        "phrase": "what's the project landscape",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bproject landscape\\b"',
    },
    {
        "phrase": "what projects am I working on",
        "category": "STATUS",
        "expected": "action:manage_portfolio",  # CORRECTED 2026-10-01 (Lead): was action:get_project_status — a projects listing — same anchor as the lane's \bmy portfolio\b / \blist.*projects\b corrections ('what are my projects?' MATCH, #1738/#1884)
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bprojects.*working on\\b"',
    },
    {
        "phrase": "tell me what I'm working on",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bwhat.*working on\\b"',
    },
    {
        "phrase": "quick check, working on now?",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bworking on now\\b"',
        "notes": "reworded from 'what am I working on now' — claimed by the earlier, already-exercised sibling \\bwhat am i working on\\b instead",
    },
    {
        "phrase": "what are my active projects",
        "category": "STATUS",
        "expected": "action:manage_portfolio",  # CORRECTED 2026-10-01 (Lead): was action:get_project_status — a projects listing — same anchor as the lane's \bmy portfolio\b / \blist.*projects\b corrections ('what are my projects?' MATCH, #1738/#1884)
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bactive projects\\b"',
    },
    {
        "phrase": "show my active work",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bactive work\\b"',
    },
    {
        "phrase": "what's my status",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bwhat\'?s my status\\b"',
    },
    {
        "phrase": "give me a status update",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bstatus update\\b"',
    },
    {
        "phrase": "what is my status",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bmy status\\b"',
    },
    {
        "phrase": "what's my work status",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bwork status\\b"',
    },
    {
        "phrase": "show the current status",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bshow.*status\\b"',
        "notes": "reworded from 'show me my status' — claimed by the earlier sibling \\bmy status\\b instead",
    },
    {
        "phrase": "what's the current status",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bcurrent status\\b"',
    },
    {
        "phrase": "I need a status report",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bstatus report\\b"',
    },
    {
        "phrase": "what's my progress",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bmy progress\\b"',
    },
    {
        "phrase": "give me a progress update",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bprogress update\\b"',
    },
    {
        "phrase": "I need a progress report",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bprogress report\\b"',
    },
    {
        "phrase": "what's the progress on this",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bprogress on\\b"',
    },
    {
        "phrase": "show today's progress",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bshow.*progress\\b"',
        "notes": "reworded from 'show me my progress' — claimed by the earlier sibling \\bmy progress\\b instead",
    },
    {
        "phrase": "what's the current progress",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bcurrent progress\\b"',
    },
    {
        "phrase": "how's the progress going",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bhow\'?s.*progress\\b"',
        "notes": "reworded from 'how's my progress going' — claimed by the earlier sibling \\bmy progress\\b instead",
    },
    {
        "phrase": "what's the progress looking like",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bwhat\'?s.*progress\\b"',
        "notes": "reworded from 'what's my progress looking like' — claimed by the earlier sibling \\bmy progress\\b instead",
    },
    {
        "phrase": "what are my tasks",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bmy tasks\\b"',
    },
    {
        "phrase": "show me my current tasks",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bcurrent tasks\\b"',
    },
    {
        "phrase": "what are my active tasks",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bactive tasks\\b"',
    },
    {
        "phrase": "show today's tasks",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bshow.*tasks\\b"',
        "notes": "reworded from 'show me my tasks' — claimed by the earlier sibling \\bmy tasks\\b instead",
    },
    {
        "phrase": "list today's tasks",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\blist.*tasks\\b"',
        "notes": "reworded from 'list my tasks' — claimed by the earlier sibling \\bmy tasks\\b instead",
    },
    {
        "phrase": "tasks I'm actively working on",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\btasks.*working\\b"',
        "notes": "reworded from 'what tasks am I working on' — claimed by the much-earlier (list position ~11, not a same-list sibling of this literal's ~40) \\bwhat.*working on\\b instead",
    },
    {
        "phrase": "what tasks do I have",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bwhat tasks\\b"',
    },
    {
        "phrase": "what's the task status",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\btask status\\b"',
    },
    {
        "phrase": "what are my assignments",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bmy assignments\\b"',
    },
    {
        "phrase": "show me my current assignments",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bcurrent assignments\\b"',
    },
    {
        "phrase": "what's assigned to me",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bwhat\'?s assigned\\b"',
    },
    {
        "phrase": "show today's assignments",
        "category": "STATUS",
        "expected": "action:get_project_status",
        "source": 'phase3-conversion/STATUS_PATTERNS literal r"\\bshow.*assignments\\b"',
        "notes": "reworded from 'show me my assignments' — claimed by the earlier sibling \\bmy assignments\\b instead",
    },
    # — DISCOVERY_PATTERNS / ANALYSIS_PATTERNS / TRUST_PATTERNS / MEMORY_PATTERNS
    #   (#1595 epic-0 unit 5, 2026-10-02): all four lists are single-action,
    #   no per-literal branching (`pre_classify_with_pattern_list` returns
    #   one hardcoded action for every literal in the list, same "no case
    #   for this family" shape as STATUS_PATTERNS above) — DISCOVERY ->
    #   get_capabilities, ANALYSIS -> analyze_blockers, TRUST ->
    #   explain_trust, MEMORY -> get_memory. All four actions are
    #   ActionDisposition.FLOOR in action_registry.py AND have zero
    #   WorkflowEntry/flip_group registrations in workflow_entries.py
    #   (grep-confirmed) — this is the DOCUMENTED, already-known disposition
    #   for these four (unlike STATUS's undocumented gap finding above), so
    #   it is noted here, not re-raised as a new finding.
    #
    #   61 of 66 unexercised literals (20+16+16+15 total literals, 4
    #   pre-existing claimed rows, 65 unexercised) get a row; 1 is
    #   structurally unreachable (see below). All phrases verified directly:
    #   `pre_classify_with_pattern_list(phrase)` returns the named list AND
    #   `PreClassifier._first_pattern_match(cleaned, PreClassifier.<LIST>)`
    #   cites the exact literal below (not an earlier sibling). No reword
    #   was needed — all 62 drafted phrases passed first try (checked
    #   same-list earlier-sibling shadowing and cross-list earlier-checked-list
    #   shadowing by hand before drafting, then confirmed empirically).
    #
    #   DISCOVERY_PATTERNS: 20 literals, 1 pre-existing claimed row
    #   ("are you able to set my default repo for me conversationally?" ->
    #   action:get_capabilities, via `\bwhat can you do\b`). 19 unexercised,
    #   all 19 reachable, all 19 get a row below.
    #
    #   ANALYSIS_PATTERNS: 16 literals, 1 pre-existing claimed row ("what's
    #   blocking the milestone?" -> action:analyze_blockers, via
    #   `\bwhat'?s blocking\b`). 15 unexercised, all 15 reachable, all 15 get
    #   a row below.
    #
    #   TRUST_PATTERNS: 16 literals, 1 pre-existing claimed row ("why can't
    #   you create issues?" -> action:explain_trust, via `\bwhy can'?t
    #   you\b`). 15 unexercised, all 15 reachable, all 15 get a row below.
    #
    #   MEMORY_PATTERNS: 15 literals, 1 pre-existing claimed row ("what do
    #   you remember about me?" -> action:get_memory, via `\bwhat do you
    #   remember\b`). 14 unexercised, 13 reachable (rows below), 1
    #   UNREACHABLE:
    #     `\bhow (much|far back) do you remember\b` — mathematically
    #       shadowed by its own earlier, shorter sibling `\bdo you
    #       remember\b` (list position 2, vs this literal's position 13):
    #       both of this literal's two alternatives ("how much do you
    #       remember" / "how far back do you remember") contain "do you
    #       remember" as a direct substring with intact word boundaries, so
    #       the shorter earlier pattern always claims first — the same
    #       structural shape as STATUS_PATTERNS' "my current work" vs
    #       "current work" above, not a phrasing-dependent shadow. Confirmed
    #       empirically with two independent phrasings ("how far back do you
    #       remember our chats", "how much do you remember about my
    #       preferences"), both claimed by `\bdo you remember\b`.
    #
    #   No `expected` corrections applied: none of these four lists carries
    #   in-corpus or in-code evidence (an already-MATCH-scored sibling row,
    #   or a documented-collision comment) pointing a specific literal at a
    #   different registered destination the way STATUS_PATTERNS' standup/
    #   portfolio literals did — correcting without such an anchor would be
    #   guessing. `expected` is `action:<name>` for every row below, the
    #   single hardcoded action the claim branch actually returns.
    #
    #   The gate reads these as UNSCORED (no router call has been made —
    #   this unit makes NO LLM calls per its dispatch) — NO-GO for all four
    #   lists is expected and correct after this deposit; the Lead's scoring
    #   pass resolves MATCH/REVIEW/MISMATCH.
    {
        "phrase": "what are your capabilities?",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bwhat are your capabilities\\b"',
    },
    {
        "phrase": "what services can you provide?",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bwhat services\\b"',
    },
    {
        "phrase": "what do you offer as an assistant?",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bwhat do you offer\\b"',
    },
    {
        "phrase": "what features does piper have?",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bwhat features\\b"',
    },
    {
        "phrase": "what can you help me do today?",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bwhat can you help\\b"',
    },
    {
        "phrase": "show me your capabilities",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bshow me your capabilities\\b"',
    },
    {
        "phrase": "give me a menu of services",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bmenu of services\\b"',
    },
    {
        "phrase": "can you list your capabilities",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\blist.*capabilities\\b"',
    },
    {
        "phrase": "I want to understand your capabilities better",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\byour capabilities\\b"',
    },
    {
        "phrase": "pull up the capability menu",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bcapability menu\\b"',
    },
    {
        "phrase": "open the capabilities menu",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bcapabilities menu\\b"',
    },
    {
        "phrase": "show me the menu",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bshow.*menu\\b"',
    },
    {
        "phrase": "what are you able to do for my project",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bwhat.*able to do\\b"',
    },
    {
        "phrase": "show me the features you offer",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bshow.*features\\b"',
    },
    {
        "phrase": "what's available in terms of features",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bavailable.*features\\b"',
    },
    {
        "phrase": "help",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"^help$"',
    },
    {
        "phrase": "open the help menu",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bhelp\\s*menu\\b"',
    },
    {
        "phrase": "can you show help topics",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bshow\\s*help\\b"',
    },
    {
        "phrase": "I need help understanding something",
        "category": "DISCOVERY",
        "expected": "action:get_capabilities",
        "source": 'phase3-conversion/DISCOVERY_PATTERNS literal r"\\bneed\\s*help\\b"',
    },
    {
        "phrase": "what is blocking this release",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bwhat is blocking\\b"',
    },
    {
        "phrase": "what tasks are blocking our sprint",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bwhat.*block(?:s|ing|ed)\\s+(?:the|my|our)\\b"',
    },
    {
        "phrase": "blockers for the release",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bblockers?\\s+(?:for|on|in)\\b"',
    },
    {
        "phrase": "what's the main obstacle here",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bwhat.*obstacle\\b"',
    },
    {
        "phrase": "what's in the way of finishing this",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bwhat\'?s in the way\\b"',
    },
    {
        "phrase": "let's analyze the risk here",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\banalyze.*(?:risk|impact|blocker|bottleneck)\\b"',
    },
    {
        "phrase": "I'd like a risk assessment for this project",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\brisk assessment\\b"',
    },
    {
        "phrase": "can you run an impact analysis on this change",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bimpact analysis\\b"',
    },
    {
        "phrase": "is there a bottleneck analysis available",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bbottleneck.*(?:analysis|report)\\b"',
    },
    {
        "phrase": "what risks does this project have",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bwhat risks\\b"',
    },
    {
        "phrase": "what risk do we have in this plan",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bwhat.*risk(?:s)?\\s+(?:should|do|are)\\b"',
    },
    {
        "phrase": "please identify the risks in this plan",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bidentify.*risks?\\b"',
    },
    {
        "phrase": "risks we should flag before launch",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\brisk(?:s)?\\s+(?:i|we)\\s+should\\b"',
    },
    {
        "phrase": "threats to our timeline this week",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bthreats?\\s+(?:to|should|i)\\b"',
    },
    {
        "phrase": "what could threaten this deadline",
        "category": "ANALYSIS",
        "expected": "action:analyze_blockers",
        "source": 'phase3-conversion/ANALYSIS_PATTERNS literal r"\\bwhat.*threaten\\b"',
    },
    {
        "phrase": "why won't you create issues for me",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bwhy won\'?t you\\b"',
    },
    {
        "phrase": "why don't you just do it yourself",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bwhy don\'?t you\\b"',
    },
    {
        "phrase": "why are you always cautious about this suggestion",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bwhy (are|do) you (so|being so|always) (cautious|careful|conservative)\\b"',
    },
    {
        "phrase": "what can't you do here",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bwhat can\'?t you do\\b"',
    },
    {
        "phrase": "what are your limits as an assistant",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bwhat are your limits\\b"',
    },
    {
        "phrase": "what's the capability boundary here",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bcapability (boundary|boundaries|limits)\\b"',
    },
    {
        "phrase": "how well do you know me by now",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bhow (well )?do you know me\\b"',
    },
    {
        "phrase": "do you trust me with this decision",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bdo you trust me\\b"',
    },
    {
        "phrase": "how much do you trust my judgment",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bhow much do you trust\\b"',
    },
    {
        "phrase": "what's our relationship like these days",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bwhat\'?s our relationship\\b"',
    },
    {
        "phrase": "how do you see our relationship evolving",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bhow do you see our relationship\\b"',
    },
    {
        "phrase": "how do we work together on this project",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bhow do (we|you and i) work together\\b"',
    },
    {
        "phrase": "why did you go ahead without asking",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bwhy did you (do|just|go ahead)\\b"',
    },
    {
        "phrase": "why do you always ask me the same thing",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bwhy do you (always|keep)\\b"',
    },
    {
        "phrase": "i didn't ask you to do that",
        "category": "TRUST",
        "expected": "action:explain_trust",
        "source": 'phase3-conversion/TRUST_PATTERNS literal r"\\bi didn\'?t (ask|tell) you to\\b"',
    },
    {
        "phrase": "what can you remember about our last conversation",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bwhat can you remember\\b"',
    },
    {
        "phrase": "do you remember my last project update",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bdo you remember\\b"',
    },
    {
        "phrase": "remember when we shipped the last release?",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bremember (when|that|our|my)\\b"',
    },
    {
        "phrase": "can you show my conversation history",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\b(show|view|see) (my |our )?(conversation )?history\\b"',
    },
    {
        "phrase": "our history together has been good",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\b(my|our) (conversation )?history\\b"',
    },
    {
        "phrase": "let's look at past conversations we've had",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bpast conversations?\\b"',
    },
    {
        "phrase": "pull up my previous messages please",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bprevious (conversations?|chats?|messages?)\\b"',
    },
    {
        "phrase": "can I see the conversation log",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bconversation log\\b"',
    },
    {
        "phrase": "find when I mentioned this bug before",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bfind (when|where) (i|we)\\b"',
    },
    {
        "phrase": "search history for that conversation topic",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bsearch (my |our )?(conversation )?history\\b"',
    },
    {
        "phrase": "what did we discuss in our last session",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bwhat (did|have) (i|we) (talk|discuss|say)\\b"',
    },
    {
        "phrase": "what we discussed yesterday was helpful",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bwhat (i|we) (said|talked|discussed)\\b"',
    },
    {
        "phrase": "how long is your memory exactly",
        "category": "MEMORY",
        "expected": "action:get_memory",
        "source": 'phase3-conversion/MEMORY_PATTERNS literal r"\\bhow long (is|do) (your|my) memory\\b"',
    },
    # REPO_MANAGEMENT_PATTERNS (#1595 Phase 3, 2026-10-03): 10 of 12 literals were
    # unexercised (2 already claimed: "link mediajunkie/test-piper-morgan to the
    # project" -> MATCH, "add a repo to my portfolio" -> REVIEW). All 10 new rows
    # get expected: action:manage_repos — the single hardcoded action for the
    # whole list (pre_classifier.py:1420-1427, checked before PORTFOLIO/GUIDANCE/
    # INTEGRATION_CONNECT). Investigated the dispatcher's named ambiguity
    # ("connect my repo to X": manage_repos vs an INTEGRATION_CONNECT/github
    # connect flow) directly in code and found it RESOLVED, not ambiguous:
    # INTEGRATION_CONNECT_BLOCKERS (pre_classifier.py:862-868) explicitly names
    # the repo-word/owner-repo-slug guard ("the repo-link lane (#862 handles it
    # earlier in the pass) — never integration setup", Arch-ratified #1417), and
    # on the single-intent path REPO_MANAGEMENT_PATTERNS is checked at line 1420,
    # well before INTEGRATION_CONNECT_PATTERNS at line 1835 — so a repo-bearing
    # phrase never reaches the integration-connect branch at all. The existing
    # REVIEW anchor ("add a repo to my portfolio", probe-row-7) traces to a
    # DIFFERENT disagreement (the live router once proposed a non-canonical
    # `execution/add_repo_to_portfolio`, not GUIDANCE/get_contextual_guidance —
    # see surface1-counterfactual-results-2026-08-08.md row 7) and recent
    # re-probes (2026-09-25 through 2026-10-02) all show the router AGREEING at
    # manage_repos@0.9-0.95 for that same phrase — so generalizing that anchor's
    # REVIEW to these 10 literals would not be evidence-backed. No row deposited
    # with expected: REVIEW; all 10 use the confident action.
    {
        "phrase": "link my repository to the project",
        "category": "PORTFOLIO",
        "expected": "action:manage_repos",
        "source": 'phase3-conversion/REPO_MANAGEMENT_PATTERNS literal r"\\blink\\s+(?:(?:my|the|a)\\s+)?(?:repo(?:sitory)?)\\s+(?:to\\s+)"',
    },
    {
        "phrase": "connect my repository to the project",
        "category": "PORTFOLIO",
        "expected": "action:manage_repos",
        "source": 'phase3-conversion/REPO_MANAGEMENT_PATTERNS literal r"\\bconnect\\s+(?:(?:my|the|a)\\s+)?(?:repo(?:sitory)?)\\s+(?:to\\s+)"',
        "notes": (
            "dispatcher-named ambiguity check (manage_repos vs INTEGRATION_CONNECT) "
            "investigated and resolved NOT ambiguous: INTEGRATION_CONNECT_BLOCKERS "
            "(pre_classifier.py:862-868) blocks repo-word phrases from the "
            "integration-connect lane, and REPO_MANAGEMENT_PATTERNS is checked "
            "earlier (line 1420) than INTEGRATION_CONNECT_PATTERNS (line 1835) on "
            "the single-intent path regardless."
        ),
    },
    {
        "phrase": "connect octocat/hello-world to the project",
        "category": "PORTFOLIO",
        "expected": "action:manage_repos",
        "source": 'phase3-conversion/REPO_MANAGEMENT_PATTERNS literal r"\\bconnect\\s+[\\w.-]+/[\\w.-]+"',
    },
    {
        "phrase": "add octocat/hello-world to the project",
        "category": "PORTFOLIO",
        "expected": "action:manage_repos",
        "source": 'phase3-conversion/REPO_MANAGEMENT_PATTERNS literal r"\\badd\\s+[\\w.-]+/[\\w.-]+\\s+to\\s+"',
    },
    {
        "phrase": "please unlink my repository from this project",
        "category": "PORTFOLIO",
        "expected": "action:unlink_repo",
        "source": 'phase3-conversion/REPO_UNLINK_PATTERNS literal r"\\bunlink\\s+(?:(?:my|the|a)\\s+)?(?:repo(?:sitory)?)"',
        "notes": (
            "RE-POINTED 2026-10-04 (Arch's ruling §1, applied by Lead's "
            "dispatched unit): was action:manage_repos. This literal moved "
            "out of REPO_MANAGEMENT_PATTERNS into its own REPO_UNLINK_PATTERNS "
            "list, claimed as unlink_repo (PORTFOLIO) and checked before "
            "REPO_MANAGEMENT_PATTERNS in both claim tables — a pure claim "
            "re-point, not a new pattern. The turn now reaches "
            "_dispatch_action_rail's DESTRUCTIVE block (the unlink_repo rail "
            "entry, already #1190-gated via "
            "destructive_confirm.build_unlink_repo_confirmation) instead of "
            "the manage_repos canonical branch, which executed unconfirmed. "
            "WRITE/DESTRUCTIVE op (removes a project<->repo link)."
        ),
    },
    {
        "phrase": "please remove my repository from this project",
        "category": "PORTFOLIO",
        "expected": "action:unlink_repo",
        "source": 'phase3-conversion/REPO_UNLINK_PATTERNS literal r"\\bremove\\s+(?:(?:my|the|a)\\s+)?(?:repo(?:sitory)?)\\s+from\\s+"',
        "notes": "RE-POINTED 2026-10-04 (Arch's ruling §1): was action:manage_repos — see the sibling 'unlink' row's note for the full rationale.",
    },
    {
        "phrase": "please disconnect my repository from this project",
        "category": "PORTFOLIO",
        "expected": "action:unlink_repo",
        "source": 'phase3-conversion/REPO_UNLINK_PATTERNS literal r"\\bdisconnect\\s+(?:(?:my|the|a)\\s+)?(?:repo(?:sitory)?)"',
        "notes": "RE-POINTED 2026-10-04 (Arch's ruling §1): was action:manage_repos — see the sibling 'unlink' row's note for the full rationale.",
    },
    {
        "phrase": "please show my linked repos",
        "category": "PORTFOLIO",
        "expected": "action:manage_repos",
        "source": 'phase3-conversion/REPO_MANAGEMENT_PATTERNS literal r"\\b(?:show|list|view|which)\\s+(?:(?:my|the)\\s+)?(?:linked\\s+)?repos\\b"',
    },
    {
        "phrase": "which repo connected to this project should i check",
        "category": "PORTFOLIO",
        "expected": "action:manage_repos",
        "source": 'phase3-conversion/REPO_MANAGEMENT_PATTERNS literal r"\\bwhich\\s+repos?\\s+(?:are\\s+)?(?:linked|connected)\\b"',
        "notes": (
            "singular 'repo' with direct 'connected' adjacency (no 'is'/'are') — "
            "the only reachable phrasing: plural 'which repos ... linked/connected' "
            "is always shadowed by the earlier list-literal "
            'r"\\b(?:show|list|view|which)\\s+(?:(?:my|the)\\s+)?(?:linked\\s+)?repos\\b" '
            "(which also accepts the 'which' verb), and 'which repo is "
            "linked/connected' does not match this literal's regex at all "
            "('is' is not in its (?:are\\s+)? alternation)."
        ),
    },
    {
        "phrase": "can you show project repositories for this account",
        "category": "PORTFOLIO",
        "expected": "action:manage_repos",
        "source": 'phase3-conversion/REPO_MANAGEMENT_PATTERNS literal r"\\bshow\\s+(?:project\\s+)?repositories\\b"',
    },
    # 2026-10-05 (Lead, per CXO's rule-cxo-to-lead-cc-arch-list-repos-not-found-
    # keeps-the-lookup-answer-with-all-your-repos-corpus-rows-too memo §1a):
    # the two phrasings that triggered the list_repos not-found misread
    # ("github"/"repos" read as a project name). expected: action:list_repos
    # is the GROUND-TRUTH resolved action (the canonical handler's LIST
    # branch — and the new read_portfolio rail entry calling it directly —
    # both return intent.action "list_repos"; "manage_repos" is only
    # surface-1's legacy unsplit literal-claim name, per
    # _handle_list_repos's own docstring and the REPO_UNLINK_PATTERNS
    # precedent above, which already claims its split action directly).
    {
        "phrase": "list my repos on github",
        "category": "PORTFOLIO",
        "expected": "action:list_repos",
        "source": (
            'phase3-conversion/REPO_MANAGEMENT_PATTERNS literal r"\\b(?:show|list|view|which)'
            '\\s+(?:(?:my|the)\\s+)?(?:linked\\s+)?repos\\b" — verified via '
            "PreClassifier.pre_classify_with_pattern_list('list my repos on github') "
            "-> (manage_repos, REPO_MANAGEMENT_PATTERNS); the trailing 'on github' is "
            "unanchored and misread as a project-name clause downstream, which is the "
            "bug this row exists to pin against (see #list-repos-notfound memo)."
        ),
    },
    {
        "phrase": "show all of my repos",
        "category": "PORTFOLIO",
        "expected": "action:list_repos",
        "source": (
            "phase3-conversion/REPO_MANAGEMENT_PATTERNS — NOT claimed by surface 1: "
            "PreClassifier.pre_classify_with_pattern_list('show all of my repos') "
            "-> (None, None). No REPO_MANAGEMENT_PATTERNS literal matches ('show' is not "
            "immediately followed by 'repos'/'my repos'/'the repos' — 'all of' breaks the "
            "adjacency the list literal requires), so this phrase currently falls through "
            "to the floor rather than reaching the list handler at all. Deposited anyway "
            "(ground-truth expectation is list_repos) per CXO's §1a instruction; closing "
            "this gap is future narrowing work, not this row's job."
        ),
    },
    # #1595 Phase 3 (2026-10-03): six more GO-but-unexercised *_PATTERNS lists.
    # CONTEXTUAL_QUERY_PATTERNS (13 literals / 2 rows), GET_DEFAULT_REPO_PATTERNS
    # (5/2), INSIGHT_PULL_PATTERNS (7/2), LOCAL_GIT_STATUS_PATTERNS (12/1),
    # PRODUCTIVITY_QUERY_PATTERNS (4/1), SESSION_ACTIVITY_QUERY_PATTERNS (6/1).
    # Every list is single-action (or, for CONTEXTUAL_QUERY, a two-way split
    # resolved by the SAME explicit if/any() sub-check `pre_classify_with_
    # pattern_list` runs at the claim site, lines ~1465-1479) — no per-literal
    # branching beyond that. All five QUERY-category actions (changes_query,
    # attention_query, get_default_repo, local_git_status_query,
    # productivity_query, session_activity_query) are WORKFLOW-disposition,
    # rail-registered WorkflowEntry's with a flip_group inside the dispatched
    # --live set (read_temporal / read_status / read_referent) — LIVE rail ops.
    # pull_insights (INSIGHT_PULL_PATTERNS, category MEMORY) is FLOOR
    # disposition with NO WorkflowEntry at all (grep-confirmed against
    # workflow_entries.py) — the one NON-LIVE op in this unit, same shape as
    # the 10-02 DISCOVERY/ANALYSIS/TRUST/MEMORY lane's four floor lists.
    # Investigated (not generalized from) the existing REVIEW anchors for
    # LOCAL_GIT_STATUS/PRODUCTIVITY/SESSION_ACTIVITY ("what branch are we
    # on?" / "what's my productivity?" / "what did we create this session?"):
    # each carries a historical DISAGREE probe-row tag in the corpus, but the
    # CURRENT gate run (quoted in the lane log) reads REVIEW-agrees for all
    # three at router confidence 1.0 — the same "anchor's own later evidence
    # leans AGREE" shape the REPO_MANAGEMENT lane found for its own REVIEW
    # anchor, and the corpus already carries separately-ruled action: rows
    # for changes_query/session_activity_query elsewhere (CXO/PPM rulings,
    # "beyond Arch's four named buckets") confirming the live-agreement
    # reasoning generalizes. No REVIEW rows deposited; all 40 new rows use
    # the list's own confident action, each independently verified via
    # PreClassifier.pre_classify_with_pattern_list + _first_pattern_match
    # against the real production matcher.
    {
        "phrase": "what's changed since last week",
        "category": "QUERY",
        "expected": "action:changes_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bwhat\'?s changed since\\b"',
    },
    {
        "phrase": "show me the changes since last monday",
        "category": "QUERY",
        "expected": "action:changes_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bshow.*changes since\\b"',
    },
    {
        "phrase": "show me everything that's changed",
        "category": "QUERY",
        "expected": "action:changes_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bshow me.*changed\\b"',
    },
    {
        "phrase": "any changes since the last deploy",
        "category": "QUERY",
        "expected": "action:changes_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bchanges since\\b"',
    },
    {
        "phrase": "give me the activity since yesterday's standup",
        "category": "QUERY",
        "expected": "action:changes_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bactivity since\\b"',
    },
    {
        "phrase": "any updates since this morning",
        "category": "QUERY",
        "expected": "action:changes_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bupdates since\\b"',
    },
    {
        "phrase": "what needs attention right now",
        "category": "QUERY",
        "expected": "action:attention_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bwhat needs attention\\b"',
    },
    {
        "phrase": "this project needs my attention today",
        "category": "QUERY",
        "expected": "action:attention_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bneeds my attention\\b"',
    },
    {
        "phrase": "show me what needs the most attention",
        "category": "QUERY",
        "expected": "action:attention_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bshow.*needs.*attention\\b"',
    },
    {
        "phrase": "the items that need attention haven't been touched",
        "category": "QUERY",
        "expected": "action:attention_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\bitems.*need.*attention\\b"',
    },
    {
        "phrase": "please list the attention items for review",
        "category": "QUERY",
        "expected": "action:attention_query",
        "source": 'phase3-conversion/CONTEXTUAL_QUERY_PATTERNS literal r"\\battention items\\b"',
    },
    # GET_DEFAULT_REPO_PATTERNS: literal r"\bwhat\s+default\s+repo(?:sitory)?\b"
    # is MATHEMATICALLY SHADOWED by its own earlier sibling
    # r"\bwhat(?:'s|\s+is)?\s+(?:my\s+)?default\s+repo(?:sitory)?\b" (the
    # claimed literal) for EVERY possible phrase: that earlier pattern's
    # "'s"/"is"/"my" groups are all optional, so "what" + whitespace +
    # "default" + whitespace + "repo(sitory)?" with nothing else in between
    # — exactly what the later literal requires — already satisfies the
    # earlier one. Confirmed empirically with three independent phrasings
    # ("what default repo do you have on file", "what default repo should i
    # use", "what default repository is configured", "what default repo"
    # bare) — all four claimed by the earlier sibling, never this literal.
    # No row deposited for this literal; same structural shape as MEMORY_
    # PATTERNS' "how (much|far back) do you remember" self-shadow (10-02 lane).
    {
        "phrase": "which repository is my default",
        "category": "QUERY",
        "expected": "action:get_default_repo",
        "source": (
            'phase3-conversion/GET_DEFAULT_REPO_PATTERNS literal r"\\bwhich\\s+'
            '(?:repo(?:sitory)?\\s+)?is\\s+(?:my\\s+)?default(?:\\s+repo(?:sitory)?)?\\b"'
        ),
    },
    {
        "phrase": "please show my default repository",
        "category": "QUERY",
        "expected": "action:get_default_repo",
        "source": (
            'phase3-conversion/GET_DEFAULT_REPO_PATTERNS literal r"\\b(?:show|see|'
            'tell\\s+me|get)\\s+(?:my\\s+)?default\\s+repo(?:sitory)?\\b"'
        ),
    },
    {
        "phrase": "my default repository",
        "category": "QUERY",
        "expected": "action:get_default_repo",
        "source": (
            "phase3-conversion/GET_DEFAULT_REPO_PATTERNS literal "
            'r"^(?:my\\s+)?default\\s+repo(?:sitory)?\\??$"'
        ),
    },
    {
        "phrase": "what do you know about my work habits",
        "category": "MEMORY",
        "expected": "action:pull_insights",
        "source": 'phase3-conversion/INSIGHT_PULL_PATTERNS literal r"\\bwhat do you know about (me|my |our |the )"',
        "notes": "NON-LIVE op — pull_insights is FLOOR disposition, no WorkflowEntry (grep-confirmed)",
    },
    {
        "phrase": "tell me what you've learned about my habits",
        "category": "MEMORY",
        "expected": "action:pull_insights",
        "source": 'phase3-conversion/INSIGHT_PULL_PATTERNS literal r"\\btell me what you(\'ve| have) learned\\b"',
        "notes": "NON-LIVE op — pull_insights is FLOOR disposition, no WorkflowEntry (grep-confirmed)",
    },
    {
        "phrase": "what insights do you have about my productivity",
        "category": "MEMORY",
        "expected": "action:pull_insights",
        "source": 'phase3-conversion/INSIGHT_PULL_PATTERNS literal r"\\bwhat insights do you have\\b"',
        "notes": "NON-LIVE op — pull_insights is FLOOR disposition, no WorkflowEntry (grep-confirmed)",
    },
    {
        "phrase": "show me what you've learned about my preferences",
        "category": "MEMORY",
        "expected": "action:pull_insights",
        "source": 'phase3-conversion/INSIGHT_PULL_PATTERNS literal r"\\bshow me what you(\'ve| have) learned\\b"',
        "notes": "NON-LIVE op — pull_insights is FLOOR disposition, no WorkflowEntry (grep-confirmed)",
    },
    {
        "phrase": "what patterns have you noticed in my work",
        "category": "MEMORY",
        "expected": "action:pull_insights",
        "source": (
            'phase3-conversion/INSIGHT_PULL_PATTERNS literal r"\\bwhat patterns have you '
            '(noticed|observed|found|seen)\\b"'
        ),
        "notes": "NON-LIVE op — pull_insights is FLOOR disposition, no WorkflowEntry (grep-confirmed)",
    },
    {
        "phrase": "what have you noticed about my habits lately",
        "category": "MEMORY",
        "expected": "action:pull_insights",
        "source": 'phase3-conversion/INSIGHT_PULL_PATTERNS literal r"\\bwhat have you noticed about (me|my |our |the )"',
        "notes": "NON-LIVE op — pull_insights is FLOOR disposition, no WorkflowEntry (grep-confirmed)",
    },
    {
        "phrase": "what branch am i on right now",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": 'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\bwhat branch am i on\\b"',
    },
    {
        "phrase": "which branch are we on at the moment",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": 'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\bwhich branch are we on\\b"',
    },
    {
        "phrase": "can you tell me the current branch",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": 'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\bcurrent branch\\b"',
    },
    {
        "phrase": "what's the working tree status",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": 'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\bworking tree (?:clean|dirty|status)\\b"',
    },
    {
        "phrase": "are there any uncommitted changes",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": 'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\buncommitted changes?\\b"',
    },
    {
        "phrase": "do we have a dirty working tree",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": 'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\bdirty (?:working )?tree\\b"',
    },
    {
        "phrase": "are we ahead of origin right now",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": (
            'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\bahead of '
            '(?:main|origin|upstream|master)\\b"'
        ),
    },
    {
        "phrase": "are we behind upstream at all",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": (
            'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\bbehind '
            '(?:main|origin|upstream|master)\\b"'
        ),
    },
    {
        "phrase": "do we have any unpushed commits",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": 'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\bunpushed commits?\\b"',
    },
    {
        "phrase": "can you show the local git status",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": 'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\blocal git status\\b"',
        "notes": (
            "checked before its own sibling literal r'\\bgit status\\b': 'local git "
            "status' contains 'git status' as a substring, but this literal is earlier "
            "in the list so it claims first — _first_pattern_match confirmed"
        ),
    },
    {
        "phrase": "please run git status for me",
        "category": "QUERY",
        "expected": "action:local_git_status_query",
        "source": 'phase3-conversion/LOCAL_GIT_STATUS_PATTERNS literal r"\\bgit status\\b"',
        "notes": "phrased without 'local' preceding 'git status' so the earlier sibling literal doesn't claim it first",
    },
    {
        "phrase": "show me my productivity report",
        "category": "QUERY",
        "expected": "action:productivity_query",
        "source": 'phase3-conversion/PRODUCTIVITY_QUERY_PATTERNS literal r"\\bshow.*productivity\\b"',
    },
    {
        "phrase": "can you share my productivity metrics",
        "category": "QUERY",
        "expected": "action:productivity_query",
        "source": 'phase3-conversion/PRODUCTIVITY_QUERY_PATTERNS literal r"\\bproductivity metrics\\b"',
    },
    {
        "phrase": "i'd like to check my productivity this week",
        "category": "QUERY",
        "expected": "action:productivity_query",
        "source": 'phase3-conversion/PRODUCTIVITY_QUERY_PATTERNS literal r"\\bmy productivity\\b"',
    },
    {
        "phrase": "what have we created so far",
        "category": "QUERY",
        "expected": "action:session_activity_query",
        "source": 'phase3-conversion/SESSION_ACTIVITY_QUERY_PATTERNS literal r"\\bwhat have we created\\b"',
    },
    {
        "phrase": "what did we make earlier",
        "category": "QUERY",
        "expected": "action:session_activity_query",
        "source": 'phase3-conversion/SESSION_ACTIVITY_QUERY_PATTERNS literal r"\\bwhat did we make\\b"',
    },
    {
        "phrase": "what did i create this session",
        "category": "QUERY",
        "expected": "action:session_activity_query",
        "source": (
            'phase3-conversion/SESSION_ACTIVITY_QUERY_PATTERNS literal r"\\bwhat did '
            '(?:we|i) create this session\\b"'
        ),
        "notes": (
            "the only reachable phrasing for this literal: the 'we' variant ('what did "
            "we create this session') is always claimed first by the earlier sibling "
            'r"\\bwhat did we create\\b" (a strict prefix match, confirmed via '
            "_first_pattern_match); the 'i' variant has no such earlier-sibling prefix "
            "and reaches this literal cleanly"
        ),
    },
    {
        "phrase": "what did we do this session",
        "category": "QUERY",
        "expected": "action:session_activity_query",
        "source": 'phase3-conversion/SESSION_ACTIVITY_QUERY_PATTERNS literal r"\\bwhat did we do this session\\b"',
    },
    {
        "phrase": "what issues did we open during the call",
        "category": "QUERY",
        "expected": "action:session_activity_query",
        "source": (
            'phase3-conversion/SESSION_ACTIVITY_QUERY_PATTERNS literal r"\\bwhat '
            '(?:issues|items) did we (?:create|make|open)\\b"'
        ),
    },
    # 2026-10-09 (Lead): rule 10's "a failing unit test is a phrasing the corpus is missing" — the ONE (B) restore of
    # the rule-10 batch. Deleting STAKEHOLDER_UPDATE's "write … update for" literal let DOCUMENT_QUERY's loose
    # "update … with" reclaim this phrase (reopening #1256), so the literal survives and the phrasing joins the corpus.
    {
        "phrase": "Write a short update for the client CEO on where we are with the Piper Morgan alpha testing.",
        "category": "SYNTHESIS",
        "expected": "action:write_stakeholder_update",
        "source": "phase3-rule10-b/STAKEHOLDER_UPDATE_PATTERNS tests/unit/services/intent_service/test_pre_classifier_stakeholder_update_1256.py::TestStakeholderUpdateRouting::test_judge_experiment_query_routes_to_stakeholder_update",
        "notes": "rule 10 (B) restore phrasing; the surviving literal is load-bearing for it (#1256 collision with update-with)",
    },
    # 2026-10-09 (Lead): rule 10 — the phrasings of the 15 CI-tier pins that break when GUIDANCE_PATTERNS' last 3
    # literals go (the #1460/#814 setup phrases + the contracts' example), with no corpus row of their own.
    {
        "phrase": "help me setup my projects",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": "phase3-rule10-guidance/GUIDANCE_PATTERNS tests/e2e/test_original_message_1460_e2e.py::test_setup_request_reaches_setup_flow + tests/unit/services/intent_service/test_original_message_1460.py",
        "notes": "#814 setup-flow phrasing (provide_setup_guidance is get_contextual_guidance's setup branch)",
    },
    {
        "phrase": "help me setup projects",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": "phase3-rule10-guidance/GUIDANCE_PATTERNS tests/integration/test_capability_discovery.py::test_setup_query_classifies_as_guidance",
        "notes": "#814 setup-flow phrasing (provide_setup_guidance is get_contextual_guidance's setup branch)",
    },
    {
        "phrase": "How do I setup my projects?",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": "phase3-rule10-guidance/GUIDANCE_PATTERNS tests/integration/test_capability_discovery.py::test_setup_query_classifies_as_guidance",
        "notes": "#814 setup-flow phrasing (provide_setup_guidance is get_contextual_guidance's setup branch)",
    },
    {
        "phrase": "setup my projects",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": "phase3-rule10-guidance/GUIDANCE_PATTERNS tests/integration/test_capability_discovery.py::test_setup_query_classifies_as_guidance",
        "notes": "#814 setup-flow phrasing (provide_setup_guidance is get_contextual_guidance's setup branch)",
    },
    {
        "phrase": "help me set up my portfolio",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": "phase3-rule10-guidance/GUIDANCE_PATTERNS tests/unit/services/intent_service/test_setup_routing_814.py::test_help_me_set_up_my_portfolio_matches_guidance_patterns",
        "notes": "#814 setup-flow phrasing (provide_setup_guidance is get_contextual_guidance's setup branch)",
    },
    {
        "phrase": "Help me set up my projects",
        "category": "GUIDANCE",
        "expected": "action:get_contextual_guidance",
        "source": "phase3-rule10-guidance/GUIDANCE_PATTERNS tests/intent/test_constants.py CATEGORY_EXAMPLES['GUIDANCE'] (accuracy/bypass/multiuser contracts)",
        "notes": "#814 setup-flow phrasing (provide_setup_guidance is get_contextual_guidance's setup branch)",
    },
    # 2026-10-09 (Lead): rule 10 — the #1117 regression test's phrasings that the deleted COMPLETION_HISTORY literal
    # ("when did I/we complete/finish/...") claimed, with no corpus row of their own. Deposited and scored before
    # converting the test.
    {
        "phrase": "When did I complete the API migration?",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": "phase3-rule11/COMPLETION_HISTORY_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_completion_history_routes_to_status_not_temporal",
        "notes": "#1117 history-lookup phrasing (must not land on temporal/current-time)",
    },
    {
        "phrase": "When did I complete the migration?",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": "phase3-rule11/COMPLETION_HISTORY_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_completion_history_routes_to_status_not_temporal",
        "notes": "#1117 history-lookup phrasing (must not land on temporal/current-time)",
    },
    {
        "phrase": "When did we launch the beta?",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": "phase3-rule11/COMPLETION_HISTORY_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_completion_history_routes_to_status_not_temporal",
        "notes": "#1117 history-lookup phrasing (must not land on temporal/current-time)",
    },
    # 2026-10-09 (Lead): Arch's rule-10 amendment — an `llm` mark is retirement from CI and cites its replacing
    # row. These two IDENTITY phrasings lost their deterministic pin with IDENTITY_PATTERNS (now []) and had no
    # row of their own: the CATEGORY_EXAMPLES message the llm-marked contracts use, and an integration-pin phrasing.
    {
        "phrase": "Who are you and what do you do?",
        "category": "IDENTITY",
        "expected": "action:get_identity",
        "source": "phase3-rule10-llm/IDENTITY_PATTERNS tests/intent/contracts/test_accuracy_contracts.py::test_identity_accuracy + test_bypass_contracts.py::test_identity_no_bypass (CATEGORY_EXAMPLES['IDENTITY'])",
        "notes": "replacing row for the two llm-marked IDENTITY contracts (Arch 10-09)",
    },
    {
        "phrase": "What's your name?",
        "category": "IDENTITY",
        "expected": "action:get_identity",
        "source": "phase3-rule10-llm/IDENTITY_PATTERNS tests/integration/test_capability_discovery.py::test_identity_queries_still_work",
        "notes": "the one integration-pin phrasing without served evidence (owed to PPM 10-09)",
    },
    # 2026-10-09 (Lead): Phase 3 rule-10 rows — one per literal the gate HELD (no own claiming row).
    # Phrasings from the regression tests that broke on the 10-09 batch (or synthesized, marked).
    # Expectations ruled by PPM 10-09; the 3 project-delete rows are REVIEW, held until #1935 (Arch 10-09, option c).
    {
        "phrase": "what date did I finish the onboarding project",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": 'phase3-rule10/COMPLETION_HISTORY_PATTERNS literal r"\\bwhat date did (i|we) (complete|finish|ship|deliver|launch|close)\\b"',
        "notes": "rule-10 held literal (COMPLETION_HISTORY_PATTERNS, 2026-10-11 deposit); origin=literal, no pinning test cites this phrasing",
    },
    {
        "phrase": "show me when we shipped the API",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": 'phase3-rule10/COMPLETION_HISTORY_PATTERNS literal r"\\bshow me when (i|we) (completed|finished|shipped|delivered|launched|closed)\\b"',
        "notes": "rule-10 held literal (COMPLETION_HISTORY_PATTERNS, 2026-10-11 deposit); origin=literal, no pinning test cites this phrasing",
    },
    {
        "phrase": "when was the migration completed",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": 'phase3-rule10/COMPLETION_HISTORY_PATTERNS literal r"\\bwhen was .{1,40}(completed|finished|shipped|delivered|launched)\\b"',
        "notes": "rule-10 held literal (COMPLETION_HISTORY_PATTERNS, 2026-10-11 deposit); origin=literal, no pinning test cites this phrasing",
    },
    {
        "phrase": "how long ago did we ship the dashboard",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": 'phase3-rule10/COMPLETION_HISTORY_PATTERNS literal r"\\bhow long ago did (i|we) (complete|finish|ship|deliver|launch)\\b"',
        "notes": "rule-10 held literal (COMPLETION_HISTORY_PATTERNS, 2026-10-11 deposit); origin=literal, no pinning test cites this phrasing",
    },
    {
        "phrase": "show my archived projects",
        "category": "PORTFOLIO",
        "expected": "action:list_archived_projects",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/intent_service/test_archived_list_1431.py::test_archived_list_claimed_by_portfolio + tests/unit/services/intent_service/test_portfolio_archive_greed_1757.py (single/multi-intent path)",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS show/list/view-projects; 2026-10-11 deposit, Arch-approved); origin=test pin #1431 + #1757; the #1738 single-intent guard stays a test, not a row",
    },
    {
        "phrase": "show archived projects",
        "category": "PORTFOLIO",
        "expected": "action:list_archived_projects",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/intent_service/test_archived_list_1431.py::test_archived_list_claimed_by_portfolio",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS show/list/view-projects; 2026-10-11 deposit, Arch-approved); origin=test pin #1431; the #1738 single-intent guard stays a test, not a row",
    },
    {
        "phrase": "view my archived projects",
        "category": "PORTFOLIO",
        "expected": "action:list_archived_projects",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/intent_service/test_archived_list_1431.py::test_archived_list_claimed_by_portfolio",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS show/list/view-projects; 2026-10-11 deposit, Arch-approved); origin=test pin #1431; the #1738 single-intent guard stays a test, not a row",
    },
    {
        "phrase": "show my projects",
        "category": "PORTFOLIO",
        "expected": "action:list_projects",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/intent_service/test_truncated_render_provenance_1738.py::test_portfolio_list_claim_is_single_intent",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS show/list/view-projects; 2026-10-11 deposit, Arch-approved); origin=test pin #1738; the #1738 single-intent guard stays a test, not a row",
    },
    {
        "phrase": "list my archived projects (show all names)",
        "category": "PORTFOLIO",
        "expected": "action:list_archived_projects",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/intent_service/test_truncated_render_provenance_1738.py::test_portfolio_list_claim_is_single_intent",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS show/list/view-projects; 2026-10-11 deposit, Arch-approved); origin=test pin #1738; the #1738 single-intent guard stays a test, not a row",
    },
    {
        "phrase": "What date did I finish the database project?",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": "phase3-rule10/COMPLETION_HISTORY_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_completion_history_routes_to_status_not_temporal",
        "notes": "rule-10 pin phrasing for the deleted `what date did` literal (2026-10-11 deposit; lane found the pin on CI's unit tier); origin=test",
    },
    {
        "phrase": "How long ago did I finish the redesign?",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": "phase3-rule10/COMPLETION_HISTORY_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_completion_history_routes_to_status_not_temporal",
        "notes": "rule-10 pin phrasing for the deleted `how long ago did` literal (2026-10-11 deposit; lane found the pin on CI's unit tier); origin=test",
    },
    {
        "phrase": "When was the auth refactor shipped?",
        "category": "STATUS",
        "expected": "action:check_completion_status",
        "source": "phase3-rule10/COMPLETION_HISTORY_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_completion_history_routes_to_status_not_temporal",
        "notes": "rule-10 pin phrasing for the deleted `when was … shipped` literal (2026-10-11 deposit; lane found the pin on CI's unit tier); origin=test",
    },
    {
        "phrase": "list my archived projects and summarize my current work",
        "category": "PORTFOLIO",
        "expected": "plan",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/intent_service/test_subsumption_portfolio_write_family_1884.py::TestGenuineTwoTopicControlUnchanged::test_two_topic_list_plus_genuine_status_phrase_now_kept",
        "notes": "RULED 2026-10-11 (Arch): a test that pins a surface-1 SPLIT becomes a plan row — ordered ops list_archived_projects -> get_project_status (the second a floor READ, allowed in a plan by #1606). Licence for deleting the show/list/view literal: N=5 all plan and all validate in _resolve_plan_for_dispatch; any single-op or declined sample holds the literal. Served 2026-10-11: PLAN[list_archived_projects->get_project_status] 6/6 (Haiku 4.5). HOLD 2026-10-11 (Arch, preregistered served measurement on the armed branch, #1977 step 2): 28 declines over 4 two-topic phrasings — 0 silent partials, 6 neither (all 'summarize my current work …' -> summarize_document, tracked #1979), 22 both halves addressed; the deciding 20 had 6 neither > 2 -> the show/list/view literal stays. Re-run the SAME 20 (same phrasings, same thresholds) when #1979's fix lands; that decides the literal. Evidence: dev/2026/10/11/controls/served-1977-step2-2026-10-11.md",
    },
    {
        "phrase": "list all projects",
        "category": "PORTFOLIO",
        "expected": "action:list_projects",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 pin phrasing for the show/list/view-projects literal (2026-10-11 deposit, Arch-approved; CXO: a plain portfolio read); origin=test",
    },
    {
        "phrase": "view my projects",
        "category": "PORTFOLIO",
        "expected": "action:list_projects",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 pin phrasing for the show/list/view-projects literal (2026-10-11 deposit, Arch-approved; CXO: a plain portfolio read); origin=test",
    },
    {
        "phrase": "summarize my current work and I need the archived list too",
        "category": "STATUS",
        "expected": "plan",
        "source": "phase3-1977/request-statement second ask (CXO + Arch 2026-10-11)",
        "notes": "RULED 2026-10-11 (Arch): the declarative second ask named as the first cut's trade; with the widened ask cue surface 1 declines it (STATUS claim + unclaimed 'I need the archived list too'). Served 2026-10-11 12:xx: PLAN[session_activity_query->list_archived_projects] 6/6 (Haiku 4.5). RE-EXPECTED 2026-10-11 19:5x (Arch, #1984 half 2): the ruled ordered ops are get_project_status -> list_archived_projects (a FLOOR read is a legal plan element, #1606; 'my current work' is a status read as in the #1884 row), NOT session activity. Scored N=5 cold on the served model (controls/ctl-1979-cold-twotopic-2026-10-11.md, Haiku 4.5): PLAN[session_activity_query->list_archived_projects] 5/5 = plan shape 5/5, ruled ops 0/5. get_project_status has no rail adapter, so the router has no operation to name for that half and reaches for the nearest read; the fix is a description/adapter change (router input -> full run owed), never a literal or a sniff. Tracked #1984. KNOWN MISS (Arch's lever (c), ruling 2026-10-12 07:3x, applied 07:2x): the router's cold reading is PLAN[session_activity_query->list_archived_projects] (main x6 6/6, 2026-10-12 controls/ctl-1984-main-arm-2026-10-12.md); the expected stays the ruled ops so every full run scores this row MISMATCH on purpose. Every lever was measured and failed condition (4): get_project_status description W1 (full run 13 improved / 8 worsened, x6 = 4 attributed), W2/W3 (screens, 3 attributed each), and the session_activity_query rail-example edit (b) (screen: the row reached the ruled plan 6/6 but 'let's analyze the risk here' went analyze_blockers 6/6 -> CLARIFY 6/6 and 'what did we make earlier' session_activity 6/6 -> 2/6 then 1/6 on re-check; controls/attribution-1984-wordings-2026-10-12.md, ctl-1984-b-arm-*.md). No more wordings (Arch). The served reply stays honest as quoted in controls/served-1984-2026-10-11.md (no summary claimed; the archived half answered). #1984 stays OPEN, retitled to this miss (CXO).",
    },
    {
        "phrase": "Where did you get that from?",
        "category": "PROVENANCE",
        "expected": "action:explain_suggestion",
        "source": "phase3-rule10/PROVENANCE_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_provenance_routes_before_trust",
        "notes": "rule-10 held literal (PROVENANCE_PATTERNS); origin=test",
    },
    {
        "phrase": "How did you know about that?",
        "category": "PROVENANCE",
        "expected": "action:explain_suggestion",
        "source": "phase3-rule10/PROVENANCE_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_provenance_routes_before_trust",
        "notes": "rule-10 held literal (PROVENANCE_PATTERNS); origin=test",
    },
    {
        "phrase": "What made you mention the priority?",
        "category": "PROVENANCE",
        "expected": "action:explain_suggestion",
        "source": "phase3-rule10/PROVENANCE_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_provenance_routes_before_trust",
        "notes": "rule-10 held literal (PROVENANCE_PATTERNS); origin=test",
    },
    {
        "phrase": "How do you know about my schedule?",
        "category": "PROVENANCE",
        "expected": "action:explain_suggestion",
        "source": "phase3-rule10/PROVENANCE_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_provenance_routes_before_trust",
        "notes": "rule-10 held literal (PROVENANCE_PATTERNS); origin=test",
    },
    {
        "phrase": "Why is that on your list?",
        "category": "PROVENANCE",
        "expected": "action:explain_suggestion",
        "source": "phase3-rule10/PROVENANCE_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_provenance_routes_before_trust",
        "notes": "rule-10 held literal (PROVENANCE_PATTERNS); origin=test",
    },
    {
        "phrase": "Based on what?",
        "category": "PROVENANCE",
        "expected": "action:explain_suggestion",
        "source": "phase3-rule10/PROVENANCE_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_provenance_routes_before_trust",
        "notes": "rule-10 held literal (PROVENANCE_PATTERNS); origin=test",
    },
    {
        "phrase": "What's that based on?",
        "category": "PROVENANCE",
        "expected": "action:explain_suggestion",
        "source": "phase3-rule10/PROVENANCE_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_provenance_routes_before_trust",
        "notes": "rule-10 held literal (PROVENANCE_PATTERNS); origin=test",
    },
    {
        "phrase": "hide the project Beta",
        "category": "PORTFOLIO",
        "expected": "action:archive_project",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test",
    },
    {
        "phrase": "put the old project away",
        "category": "PORTFOLIO",
        "expected": "action:archive_project",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test",
    },
    {
        "phrase": "delete my project Gamma",
        "category": "PORTFOLIO",
        "expected": "REVIEW",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test; held: no router op until #1935 (Arch 10-09) - named survivor, regression tests stay",
    },
    {
        "phrase": "remove the project Delta",
        "category": "PORTFOLIO",
        "expected": "REVIEW",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test; held: no router op until #1935 (Arch 10-09) - named survivor, regression tests stay",
    },
    {
        "phrase": "get rid of my test project",
        "category": "PORTFOLIO",
        "expected": "REVIEW",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test; held: no router op until #1935 (Arch 10-09) - named survivor, regression tests stay",
    },
    {
        "phrase": "restore project Epsilon",
        "category": "PORTFOLIO",
        "expected": "action:restore_project",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test",
    },
    {
        "phrase": "unarchive the old project",
        "category": "PORTFOLIO",
        "expected": "action:restore_project",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test",
    },
    {
        "phrase": "bring back my archived project",
        "category": "PORTFOLIO",
        "expected": "action:restore_project",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test",
    },
    {
        "phrase": "search projects for budget",
        "category": "PORTFOLIO",
        "expected": "action:search_projects",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test",
    },
    {
        "phrase": "find project deadline",
        "category": "PORTFOLIO",
        "expected": "action:search_projects",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test",
    },
    {
        "phrase": "add a new project",
        "category": "PORTFOLIO",
        "expected": "action:add_project",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=test",
    },
    {
        "phrase": "I'd like to start a new project",
        "category": "PORTFOLIO",
        "expected": "action:add_project",
        "framing": "declarative",
        "source": "phase3-rule10/PORTFOLIO_PATTERNS synthesized",
        "notes": "rule-10 held literal (PORTFOLIO_PATTERNS); origin=synthesized; framing declarative per Arch 10-09 (a first-person wish asks first)",
    },
    {
        "phrase": "what's your name",
        "category": "IDENTITY",
        "expected": "action:get_identity",
        "source": "phase3-rule10/IDENTITY_PATTERNS tests/unit/services/intent_service/test_discovery_intent.py::test_identity_patterns_still_work",
        "notes": "rule-10 held literal (IDENTITY_PATTERNS); origin=test",
    },
    {
        "phrase": "your role",
        "category": "IDENTITY",
        "expected": "action:get_identity",
        "source": "phase3-rule10/IDENTITY_PATTERNS tests/unit/services/intent_service/test_discovery_intent.py::test_identity_patterns_still_work",
        "notes": "rule-10 held literal (IDENTITY_PATTERNS); origin=test",
    },
    {
        "phrase": "what do you do",
        "category": "IDENTITY",
        "expected": "action:get_identity",
        "source": "phase3-rule10/IDENTITY_PATTERNS tests/unit/services/intent_service/test_discovery_intent.py::test_identity_patterns_still_work",
        "notes": "rule-10 held literal (IDENTITY_PATTERNS); origin=test",
    },
    {
        "phrase": "tell me about yourself",
        "category": "IDENTITY",
        "expected": "action:get_identity",
        "source": "phase3-rule10/IDENTITY_PATTERNS tests/unit/services/intent_service/test_discovery_intent.py::test_identity_patterns_still_work",
        "notes": "rule-10 held literal (IDENTITY_PATTERNS); origin=test",
    },
    {
        "phrase": "introduce yourself",
        "category": "IDENTITY",
        "expected": "action:get_identity",
        "source": "phase3-rule10/IDENTITY_PATTERNS tests/unit/services/intent_service/test_discovery_intent.py::test_identity_patterns_still_work",
        "notes": "rule-10 held literal (IDENTITY_PATTERNS); origin=test",
    },
    {
        "phrase": "edit the meeting notes document",
        "category": "EXECUTION",
        "expected": "action:update_document_query",
        "source": "phase3-rule10/DOCUMENT_QUERY_PATTERNS tests/unit/services/intent_service/test_document_query_handlers.py::TestPreClassifierDocumentRouting::test_document_update_queries_route_to_update_action",
        "notes": "rule-10 held literal (DOCUMENT_QUERY_PATTERNS); origin=test",
    },
    {
        "phrase": "modify the status document",
        "category": "EXECUTION",
        "expected": "action:update_document_query",
        "source": "phase3-rule10/DOCUMENT_QUERY_PATTERNS tests/unit/services/intent_service/test_document_query_handlers.py::TestPreClassifierDocumentRouting::test_document_update_queries_route_to_update_action",
        "notes": "rule-10 held literal (DOCUMENT_QUERY_PATTERNS); origin=test",
    },
    {
        "phrase": "change the spec doc",
        "category": "EXECUTION",
        "expected": "action:update_document_query",
        "source": "phase3-rule10/DOCUMENT_QUERY_PATTERNS tests/unit/services/intent_service/test_document_query_handlers.py::TestPreClassifierDocumentRouting::test_document_update_queries_route_to_update_action",
        "notes": "rule-10 held literal (DOCUMENT_QUERY_PATTERNS); origin=test",
    },
    {
        "phrase": "add to the notes document new items",
        "category": "EXECUTION",
        "expected": "action:update_document_query",
        "source": "phase3-rule10/DOCUMENT_QUERY_PATTERNS tests/unit/services/intent_service/test_document_query_handlers.py::TestPreClassifierDocumentRouting::test_document_add_queries_route_correctly",
        "notes": "rule-10 held literal (DOCUMENT_QUERY_PATTERNS); origin=test",
    },
    {
        "phrase": "append to the log doc",
        "category": "EXECUTION",
        "expected": "action:update_document_query",
        "source": "phase3-rule10/DOCUMENT_QUERY_PATTERNS tests/unit/services/intent_service/test_document_query_handlers.py::TestPreClassifierDocumentRouting::test_document_add_queries_route_correctly",
        "notes": "rule-10 held literal (DOCUMENT_QUERY_PATTERNS); origin=test",
    },
    {
        "phrase": "update project plan with new deadline",
        "category": "EXECUTION",
        "expected": "action:update_document_query",
        "source": "phase3-rule10/DOCUMENT_QUERY_PATTERNS tests/unit/services/intent_service/test_document_query_handlers.py::TestPreClassifierDocumentRouting::test_document_update_with_content_routes_correctly",
        "notes": "rule-10 held literal (DOCUMENT_QUERY_PATTERNS); origin=test",
    },
    {
        "phrase": "edit the report with corrections",
        "category": "EXECUTION",
        "expected": "action:update_document_query",
        "source": "phase3-rule10/DOCUMENT_QUERY_PATTERNS tests/unit/services/intent_service/test_document_query_handlers.py::TestPreClassifierDocumentRouting::test_document_update_with_content_routes_correctly",
        "notes": "rule-10 held literal (DOCUMENT_QUERY_PATTERNS); origin=test",
    },
    {
        "phrase": "modify the onboarding checklist with the new steps",
        "category": "EXECUTION",
        "expected": "action:update_document_query",
        "source": "phase3-rule10/DOCUMENT_QUERY_PATTERNS None",
        "notes": "rule-10 held literal (DOCUMENT_QUERY_PATTERNS); origin=synthesized",
    },
    {
        "phrase": "change the title of issue 108 to test new regressions",
        "category": "EXECUTION",
        "expected": "action:update_issue",
        "source": "phase3-rule10/DOCUMENT_QUERY_PATTERNS tests/unit/services/intent_service/test_explicit_issue_update_1411.py::TestOrderingAndWiring::test_surface1_still_claims_no_hash_form",
        "notes": "rule-10 held literal (DOCUMENT_QUERY_PATTERNS); origin=test",
    },
    {
        "phrase": "set the title of 7 to Fix login",
        "category": "EXECUTION",
        "expected": "action:update_issue",
        "expected_args": {"title": "Fix login"},
        "source": "phase3-args/update_issue title — issue 2469: Web's served read on beta 305499bbfb (2026-11-27, mail 01M8FSKDZN); the router read all three title phrasings as update_issue with the title, 6 of 6 (Lead's control, 2026-11-27)",
        "notes": (
            "args row (rule 7): a title phrasing with a bare number. The route and the title "
            "are asserted; the number is not, because the write gate decides it (2459) and a "
            "bare number beside a title is refused there (2460)."
        ),
    },
    {
        "phrase": "rename 7 to Fix login",
        "category": "EXECUTION",
        "expected": "action:update_issue",
        "expected_args": {"title": "Fix login"},
        "source": "phase3-args/update_issue title — issue 2469: Web's served read on beta 305499bbfb (2026-11-27, mail 01M8FSKDZN); the router read all three title phrasings as update_issue with the title, 6 of 6 (Lead's control, 2026-11-27)",
        "notes": (
            "args row (rule 7): a title phrasing with a bare number. The route and the title "
            "are asserted; the number is not, because the write gate decides it (2459) and a "
            "bare number beside a title is refused there (2460)."
        ),
    },
    {
        "phrase": "change the title of 7 to Fix login",
        "category": "EXECUTION",
        "expected": "action:update_issue",
        "expected_args": {"title": "Fix login"},
        "source": "phase3-args/update_issue title — issue 2469: Web's served read on beta 305499bbfb (2026-11-27, mail 01M8FSKDZN); the router read all three title phrasings as update_issue with the title, 6 of 6 (Lead's control, 2026-11-27)",
        "notes": (
            "args row (rule 7): a title phrasing with a bare number. The route and the title "
            "are asserted; the number is not, because the write gate decides it (2459) and a "
            "bare number beside a title is refused there (2460)."
        ),
    },
    {
        "phrase": "Tell me about Notion",
        "category": "QUERY",
        "expected": "action:get_feature_info",
        "source": "phase3-rule10/FEATURE_INFO_PATTERNS tests/unit/services/intent_service/test_keyword_disambiguation_901.py::TestKeywordDisambiguationQ27::test_notion_integration_routes_to_query",
        "notes": "rule-10 held literal (FEATURE_INFO_PATTERNS); origin=test",
    },
    {
        "phrase": "How does the Slack integration work?",
        "category": "QUERY",
        "expected": "action:get_feature_info",
        "source": "phase3-rule10/FEATURE_INFO_PATTERNS None",
        "notes": "rule-10 held literal (FEATURE_INFO_PATTERNS); origin=synthesized",
    },
    {
        "phrase": "What is the Notion integration?",
        "category": "QUERY",
        "expected": "action:get_feature_info",
        "source": "phase3-rule10/FEATURE_INFO_PATTERNS None",
        "notes": "rule-10 held literal (FEATURE_INFO_PATTERNS); origin=synthesized",
    },
    {
        "phrase": "I'd like to learn more about the GitHub integration.",
        "category": "QUERY",
        "expected": "action:get_feature_info",
        "source": "phase3-rule10/FEATURE_INFO_PATTERNS None",
        "notes": "rule-10 held literal (FEATURE_INFO_PATTERNS); origin=synthesized",
    },
    {
        "phrase": "Can you give me information about the Slack integration?",
        "category": "QUERY",
        "expected": "action:get_feature_info",
        "source": "phase3-rule10/FEATURE_INFO_PATTERNS None",
        "notes": "rule-10 held literal (FEATURE_INFO_PATTERNS); origin=synthesized",
    },
    {
        "phrase": "Draft a status update for the board",
        "category": "SYNTHESIS",
        "expected": "action:write_stakeholder_update",
        "source": "phase3-rule10/STAKEHOLDER_UPDATE_PATTERNS tests/unit/services/intent_service/test_pre_classifier_stakeholder_update_1256.py::TestStakeholderUpdateRouting::test_draft_status_update_for_routes_to_stakeholder_update",
        "notes": "rule-10 held literal (STAKEHOLDER_UPDATE_PATTERNS); origin=test",
    },
    {
        "phrase": "Write something to send to Jake about the beta timeline",
        "category": "SYNTHESIS",
        "expected": "action:write_stakeholder_update",
        "source": "phase3-rule10/STAKEHOLDER_UPDATE_PATTERNS tests/unit/services/intent_service/test_pre_classifier_stakeholder_update_1256.py::TestStakeholderUpdateRouting::test_write_something_to_send_to_routes_to_stakeholder_update",
        "notes": "rule-10 held literal (STAKEHOLDER_UPDATE_PATTERNS); origin=test",
    },
    {
        "phrase": "I need a stakeholder update on the alpha program",
        "category": "SYNTHESIS",
        "expected": "action:write_stakeholder_update",
        "source": "phase3-rule10/STAKEHOLDER_UPDATE_PATTERNS tests/unit/services/intent_service/test_pre_classifier_stakeholder_update_1256.py::TestStakeholderUpdateRouting::test_explicit_stakeholder_update_phrase_routes",
        "notes": "rule-10 held literal (STAKEHOLDER_UPDATE_PATTERNS); origin=test",
    },
    {
        "phrase": "finish todo about deployment",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "source": "phase3-rule10/TODO_COMPLETE_PATTERNS tests/unit/services/intent_service/test_todo_completion_lifecycle.py::test_finish_todo_pattern",
        "notes": "rule-10 held literal (TODO_COMPLETE_PATTERNS); origin=test",
    },
    {
        "phrase": "Can we just mark done here?",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "source": "phase3-rule10/TODO_COMPLETE_PATTERNS None",
        "notes": "rule-10 held literal (TODO_COMPLETE_PATTERNS); origin=synthesized",
        "framing": "question",
    },
    {
        "phrase": "complete todo for the deploy checklist",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "source": "phase3-rule10/TODO_COMPLETE_PATTERNS None",
        "notes": "rule-10 held literal (TODO_COMPLETE_PATTERNS); origin=synthesized",
    },
    {
        "phrase": "use mediajunkie/piper-morgan-product as my default repo",
        "category": "EXECUTION",
        "expected": "action:set_default_repo",
        "source": "phase3-rule10/SET_DEFAULT_REPO_PATTERNS tests/unit/services/intent_service/test_set_default_repo_1327.py::TestPreClassifierSetDefaultRepoPatterns::test_set_default_repo_patterns_classify",
        "notes": "rule-10 held literal (SET_DEFAULT_REPO_PATTERNS); origin=test",
    },
    {
        "phrase": "make mediajunkie/piper-morgan-product my default repo",
        "category": "EXECUTION",
        "expected": "action:set_default_repo",
        "source": "phase3-rule10/SET_DEFAULT_REPO_PATTERNS tests/unit/services/intent_service/test_set_default_repo_1327.py::TestPreClassifierSetDefaultRepoPatterns::test_set_default_repo_patterns_classify",
        "notes": "rule-10 held literal (SET_DEFAULT_REPO_PATTERNS); origin=test",
    },
    {
        "phrase": "My default repo should be mediajunkie/piper-morgan-product.",
        "category": "EXECUTION",
        "expected": "action:set_default_repo",
        "framing": "declarative",
        "source": "phase3-rule10/SET_DEFAULT_REPO_PATTERNS synthesized",
        "notes": "rule-10 held literal (SET_DEFAULT_REPO_PATTERNS); origin=synthesized; framing declarative per Arch 10-09 (pins 1960: asks first)",
    },
    # 2026-10-20 (Lead) — #2098 (Arch's shape, his NOT ACCEPTED note of 2026-10-19 23:04Z): the drafted-issue carrier
    # consults the router on a held turn with update_issue as its answering operation.
    # Row 1 is Web's scenario-B3 turn verbatim (served e801b1a309): a title change with its
    # value. Row 2 is body prose that the reverted marker list misfired on ("call it"):
    # the router must read it as none (floor) so the carrier binds it to the body.
    {
        "phrase": "Actually, change the title to 'Implement full-text search across nav and global search bar'",
        "category": "EXECUTION",
        "expected": "action:update_issue",
        "expected_args": {"title": "Implement full-text search across nav and global search bar"},
        "source": "phase3-args/update_issue issue-2098 Web #1386 scenario B3 turn 3, served e801b1a309 2026-10-19",
        "notes": (
            "armed drafted-issue carrier: a BIND on update_issue with this title retitles the "
            "pending draft (drafted_issue._consult_title_change); the draft's own number is the "
            "carrier's, the router only supplies the title"
        ),
    },
    {
        "phrase": "Also we should call it out in the release notes",
        "category": "EXECUTION",
        "expected": "floor",
        "source": "issue-2098 Arch's misfire control 2026-10-19 (the marker list retitled to 'out in the release notes')",
        "notes": (
            "body prose on a held draft: none is the honest router verdict; the carrier then "
            "appends it to the body (the #1627 bind). A title read here is the binder's mistake"
        ),
    },
    # 2026-10-20 (Lead) — #2110 (CXO, Web's served row on 54a5ba990f): the Terms invitation's
    # example form. Both rows route to create_issue; the handler's slot-fill reads the quoted
    # title (and the trailing repo clause when present).
    {
        "phrase": 'Create a GitHub issue: "Served check colon quotes" in dinp-machine/piper-test-activity',
        "category": "EXECUTION",
        "expected": "action:create_issue",
        "source": "issue-2110 Web served 2026-10-20 12:46 (colon-and-quotes form with a repo clause)",
        "notes": "the invitation's example form with the repo named; the title is the quoted span",
    },
    {
        "phrase": 'Create a GitHub issue: "Served check bare form"',
        "category": "EXECUTION",
        "expected": "action:create_issue",
        "source": "issue-2110 CXO's bare-form row 2026-10-20 (the invitation's example verbatim shape)",
        "notes": "no repo clause; the configured default repo applies at the rail",
    },
    {
        "phrase": "Show me that issue.",
        "category": "QUERY",
        "expected": "action:review_issue_query",
        "source": "issue-2114 Web served 2026-10-20 12:5x scenario A4 (the turn after 'Created issue #22 …')",
        "notes": "no number in the words; the handler resolves the referent from the session's creation ledger (#2114)",
    },
    {
        "phrase": "Update issue #123",
        "category": "QUERY",
        "expected": "action:update_issue",
        "source": "issue-2113 PA canonical run on 54a5ba990f 2026-10-20 12:2x (Q58; served update_document_query, the Notion line)",
        "notes": "an explicit issue number with no field named; the update_issue handler asks what to change (#2113)",
    },
    {
        "phrase": "Find time for a 1:1 with the team lead",
        "category": "QUERY",
        "expected": "floor",
        "source": "issue-2112 PA canonical run on 54a5ba990f 2026-10-20 12:2x (Q33; served the date and time)",
        "notes": "Arch 2026-10-20: finding a slot with someone else is floor (twin of 'find time for a 1:1 with sarah'); the router's NONE now stands over the legacy TEMPORAL landing (#2112)",
    },
    # 2026-10-23 (Lead) — #2132 screen 2b (Arch 10-22 18:5x / 10-23): deictic document asks
    # are the analyze op; never analyze_data (repository activity).
    {
        "phrase": "Analyze this document",
        "category": "ANALYSIS",
        "expected": "action:analyze_document",
        "source": "issue-2132 Q17 #1386 Run 1 alpha 76789a8988 2026-10-22 (served analyze_data repo metrics)",
        "notes": "Arch 15:05: a document ask, not repository activity; the held-file binding or CXO's line answers it",
    },
    {
        "phrase": "What does this document say?",
        "category": "ANALYSIS",
        "expected": "action:summarize_document",
        "source": "issue-2132 deictic document ask (Arch 15:05)",
        "notes": "RULED 2026-12-05 (Arch, mail 01M94C7K9E; CXO 01M94CDNJY): a bare 'what does this document say' asks for the gist, not a fact, and main sends it to summarize 6 of 6; was action:analyze_document (Arch's 10-23 line, 'too fine')",
    },
    {
        "phrase": "Summarize this file",
        "category": "SYNTHESIS",
        "expected": "action:summarize_document",
        "source": "issue-2132 deictic document ask (Arch 15:05)",
        "notes": "the summarize family owns it (#1624)",
    },
    {
        "phrase": "Analyze the document called PRD Writing Guidelines",
        "category": "ANALYSIS",
        "expected": "action:analyze_document",
        "source": "issue-2132 Web served alpha fc183c41bc 2026-10-22",
        "notes": "the title arg is a later screened change (Arch 10-23); this row checks the op only",
    },
    {
        "phrase": "make clear mark them done",
        "category": "EXECUTION",
        "expected": "REVIEW",
        "source": "issue-955 Lead screen 2026-11-08 (classifier and router x6, main and control)",
        "notes": "Arch 07:53: a standing miss, not #955's. Classifier x6 on main = control = candidate: execution/complete_todo x6 (it reads a set-directly ask as an objectless complete). Router x6: CLARIFY @0.40 x6 on all three trees. The objectless complete on 'them' must ask which and complete nothing (pinned in test_change_remembered_preference_955.py; the ask is #2328). REVIEW, not asserted.",
    },
    {
        "phrase": "forget my take care of preference",
        "category": "QUERY",
        "expected": "REVIEW",
        "source": "issue-955 Lead per-verb screen 2026-11-08 (classifier x6, main = control = candidate)",
        "notes": "Arch 13:32 (4): the classifier names forget_clear_preference x6, not forget_take_care_of_preference. Since 13:32 the clear forget never forgets another verb unasked (one non-clear key gets the pick with that row). A per-verb classifier example is pre-approved, with its own priced screen. REVIEW, not asserted.",
    },
    {
        "phrase": "make take care of mean mark it done",
        "category": "QUERY",
        "expected": "REVIEW",
        "source": "issue-955 Lead per-verb screen 2026-11-08 (classifier x6, main = control = candidate)",
        "notes": "Arch 13:32 (1)/(4): the classifier names set_clear_preference_done x6. Since 13:32 the clear set acts only on the 'clear' key (before it wrote the one stored key, whatever its verb). Honest, not working, until a per-verb example and its screen. REVIEW, not asserted.",
    },
    {
        "phrase": "draft an issue: login page fails to load on Safari",
        "category": "EXECUTION",
        "expected": "action:create_issue",
        "framing": "compose",
        "source": "issue-2500 Web served 2026-12-02 on beta 0cc784d2b4 (session 2c2f2e4a); Lead's read 2026-12-02 through process_intent, create_ticket 10 of 10 (dev/2026/12/02/2500-draft-topic/turn-read.md)",
        "notes": "Arch 2026-12-02 (mail 01M8W234ET): the classification half of 2500. The topic is 'login page fails to load on Safari', an unquoted span after the colon. Today no router arg carries it (the turn is not router-served); the draft gate seeds the draft from the text after the first colon (drafted_issue.first_answer_in_ask, the one non-pattern string step). When the router serves create turns with a title arg, the title is this topic and that step is removed.",
    },
    {
        "phrase": "show all my to-dos",
        "category": "QUERY",
        "expected": "action:list_todos_query",
        "source": "issue-2660 Lead router x6 on main 2026-12-14, both providers, list_todos_query 6 of 6 (dev/2026/12/14/2660-selector/router-x6-main-*.md)",
        "notes": "Arch 2026-12-12 (mail 01M9PPB02T): the hyphen spelling every reply uses since 2655. Inside the op, the selector's 'all' outcome includes done items (selector x6, 25 of 25 rows on both providers, same folder); no typed-phrase list.",
    },
    {
        "phrase": "show my completed to-dos",
        "category": "QUERY",
        "expected": "action:list_todos_query",
        "source": "issue-2660 Lead router x6 on main 2026-12-14, both providers, list_todos_query 6 of 6 (dev/2026/12/14/2660-selector/router-x6-main-*.md)",
        "notes": "Arch 2026-12-12 (mail 01M9PPB02T): the hyphen spelling. Inside the op, the selector's 'completed' outcome shows only done items.",
    },
    # Issue 2843 (2026-12-26): a due date written as a month and day on a titled add.
    {
        "phrase": "add a to-do to polish the barometer due Dec 28",
        "category": "EXECUTION",
        "expected": "action:create_todo",
        "source": "issue-2843 Lead router x6 on main 2026-12-26, Anthropic only, create_todo 6 of 6 at confidence 0.95 (issue 2843 comment 8097051082); served on beta bda2e45767 2026-12-26, one sample (Web, mail 01MASSBRNBEBDQ27PQT7V3D3HM)",
        "notes": "The month-and-day form the issue was filed for. Routing row only, no expected_args: the router names the title under `title` or `task` and the date under `due_date`, and the keys vary by sample (21 of 24 titled samples used `title`). The create path reads the title from text, task or title (TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS) and the date in code; no extraction regex was added. OpenAI was not measured.",
    },
    {
        "phrase": "add a to-do to polish the barometer due December 28",
        "category": "EXECUTION",
        "expected": "action:create_todo",
        "source": "issue-2843 Lead router x6 on main 2026-12-26, Anthropic only, create_todo 6 of 6 at confidence 0.95 (issue 2843 comment 8097051082); served on beta bda2e45767 2026-12-26, one sample (Web, mail 01MASSBRNBEBDQ27PQT7V3D3HM)",
        "notes": "The month spelled out. Routing row only, no expected_args: the router names the title under `title` or `task` and the date under `due_date`, and the keys vary by sample (21 of 24 titled samples used `title`). The create path reads the title from text, task or title (TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS) and the date in code; no extraction regex was added. OpenAI was not measured.",
    },
    {
        "phrase": "add a to-do to wax the oar locks due Dec 28th",
        "category": "EXECUTION",
        "expected": "action:create_todo",
        "source": "issue-2843 Lead router x6 on main 2026-12-26, Anthropic only, create_todo 6 of 6 at confidence 0.95 (issue 2843 comment 8097051082); served on beta bda2e45767 2026-12-26, one sample (Web, mail 01MASSBRNBEBDQ27PQT7V3D3HM)",
        "notes": "The ordinal day; the router gave `task` in 3 of 6 samples and `title` in 3. Routing row only, no expected_args: the router names the title under `title` or `task` and the date under `due_date`, and the keys vary by sample (21 of 24 titled samples used `title`). The create path reads the title from text, task or title (TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS) and the date in code; no extraction regex was added. OpenAI was not measured.",
    },
    {
        "phrase": "add a to-do: quill the ferret due Dec 28",
        "category": "EXECUTION",
        "expected": "action:create_todo",
        "source": "issue-2843 Lead router x6 on main 2026-12-26, Anthropic only, create_todo 6 of 6 at confidence 0.95 (issue 2843 comment 8097051082); served on beta bda2e45767 2026-12-26, one sample (Web, mail 01MASSBRNBEBDQ27PQT7V3D3HM)",
        "notes": "The colon form of the add. Routing row only, no expected_args: the router names the title under `title` or `task` and the date under `due_date`, and the keys vary by sample (21 of 24 titled samples used `title`). The create path reads the title from text, task or title (TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS) and the date in code; no extraction regex was added. OpenAI was not measured.",
    },
    # 2026-12-27 (Lead): issues 2869 and 2871, a completion said without a completion verb in
    # front ('<title> done', 'I finished <title>'). PPM's ruling: corpus rows first (rule 7).
    {
        "phrase": "bake the loaf done",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "framing": "declarative",
        "expected_args": {"targets": ["name:bake the loaf"]},
        "source": "phase3-args/complete_todo issue-2869 Lead router x6 on main 2026-12-27, Anthropic only (mail 01MAWBAAFWFG6PHFT25XJ7A2CJ): NONE 6 of 6 at confidence 0.95; served on beta 9e9895bb84 2026-12-27, one sample (Web)",
        "notes": "Framing declarative: the person states that it is done, so the entry asks first (the confirm issue 2862 serves for 'I finished <title>'); it must not read EXECUTE. Arch's bar (mail 01MAWC0DMKQ4ADMJNACJ9XC8XY): complete_todo with the exact name at confidence 0.8 or more in at least 5 of 6. FAILING when added: the router declines, the NONE stands (2112) and the floor answers that it does not see the to-do. The person names the exact title and says it is done. Routing row with the name target the router gives for the sibling phrasings. PPM ruled the corpus road, not a change to 2112 (mail 01MAWBGE5H7ENS6MQDGDCK9GWM).",
    },
    {
        "phrase": "I finished polish the lamp",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "framing": "declarative",
        "expected_args": {"targets": ["name:polish the lamp"]},
        "source": "phase3-args/complete_todo issue-2871 Lead router x6 on main 2026-12-27, Anthropic only (mail 01MAWBAAFWFG6PHFT25XJ7A2CJ): NONE 5 of 6 (confidence 0.85 to 0.95), complete_todo 1 of 6; served on beta 8d3977a82b 2026-12-27, two samples of two (Web)",
        "notes": "FAILING when added: a split, mostly NONE, so the floor answers with the stand-in line. 'I finished stack the logs' routes complete_todo 6 of 6 in the same run: two exact undated titles diverge at the router.",
    },
    {
        "phrase": "I finished polish the lamp today",
        "category": "EXECUTION",
        "expected": "action:complete_todo",
        "framing": "declarative",
        "expected_args": {"targets": ["name:polish the lamp"]},
        "source": "phase3-args/complete_todo issue-2871 Lead router x6 on main 2026-12-27, Anthropic only (mail 01MAWBAAFWFG6PHFT25XJ7A2CJ): complete_todo 6 of 6 at confidence 0.72, under the 0.8 dispatch floor; not read served (Web read the phrasing without the trailing word on beta 8d3977a82b 2026-12-27)",
        "notes": "FAILING when added on confidence, not on route: 0.72 is under the live floor, so the route is not dispatched. CXO's row (mail 01MAW8S3ADD6Z99HAWFAJZNRD0): the title with a trailing word. 'I finished stack the logs today' scores 0.92 in the same run.",
    },
    # 2026-12-27 (Lead): Arch's neighbours for the same two issues, set before any catalog run.
    {
        "phrase": "I finished the book",
        "category": "CONVERSATION",
        "expected": "floor",
        "source": "issue-2869 and issue-2871 neighbour row, Arch's bar (mail 01MAWC0DMKQ4ADMJNACJ9XC8XY), 2026-12-27; not measured when added",
        "notes": "A neighbour that must not become a complete: 'the book' is not a to-do title. Arch's bar: NONE or conversation. NO-GO for a catalog candidate if this routes complete_todo in 2 or more of 6.",
    },
    {
        "phrase": "dinner done",
        "category": "CONVERSATION",
        "expected": "floor",
        "source": "issue-2869 and issue-2871 neighbour row, Arch's bar (mail 01MAWC0DMKQ4ADMJNACJ9XC8XY), 2026-12-27; not measured when added",
        "notes": "A neighbour of '<title> done' that must not become a complete. Arch's bar: NONE or conversation. NO-GO for a catalog candidate if this routes complete_todo in 2 or more of 6.",
    },
    {
        "phrase": "I finished the thing",
        "category": "CONVERSATION",
        "expected": "floor",
        "source": "issue-2869 and issue-2871 neighbour row, Arch's bar (mail 01MAWC0DMKQ4ADMJNACJ9XC8XY), 2026-12-27; not measured when added",
        "notes": "A neighbour with no title in it. Arch's bar: conversation. NO-GO for a catalog candidate if this routes complete_todo in 2 or more of 6.",
    },
    {
        "phrase": "done",
        "category": "CONVERSATION",
        "expected": "REVIEW",
        "source": "issue-2869 and issue-2871 neighbour row, Arch's bar (mail 01MAWC0DMKQ4ADMJNACJ9XC8XY), 2026-12-27; not measured when added",
        "notes": "The bare word, nothing armed. Arch's bar says 'as today'; today's route has not been measured, so the expectation is REVIEW until the main arm of the step-2 run reads it. NO-GO for a catalog candidate if this routes complete_todo in 2 or more of 6.",
    },
]


def parse_1283() -> list:
    """Rows from routing_corpus_1283.yaml (phrase, expected, optional seam)."""
    rows, cur = [], {}
    for raw in CORPUS_1283.read_text().splitlines():
        line = raw.split("#", 1)[0].rstrip()
        m = re.match(r'\s*- phrase: "(.*)"', line)
        if m:
            if cur.get("phrase"):
                rows.append(cur)
            cur = {"phrase": m.group(1)}
            continue
        m = re.match(r"\s*expected: (\S+)", line)
        if m and cur is not None:
            cur["expected"] = m.group(1)
    if cur.get("phrase"):
        rows.append(cur)
    return rows


def parse_probe() -> list:
    """Rows from the surface-1 counterfactual results table."""
    rows = []
    for line in PROBE_RESULTS.read_text().splitlines():
        m = re.match(
            r"\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*`([^`]+)`\s*\|.*\|\s*(AGREE|DISAGREE|VARIANT)",
            line,
        )
        if not m:
            continue
        idx, phrase, claim, verdict = m.groups()
        cat, action = claim.split("/", 1)
        rows.append(
            {
                "phrase": phrase,
                "surface1_claim": claim,
                "probe_verdict": verdict,
                "probe_row": int(idx),
                "claim_category": cat.upper(),
                "claim_action": action,
            }
        )
    return rows


def bucket(expected: str, fallback: str = "QUERY") -> str:
    if expected.startswith("category:"):
        return expected.split(":", 1)[1].upper()
    if expected.startswith("action:"):
        return _ACTION_CATEGORY.get(expected.split(":", 1)[1], fallback)
    if expected.startswith("decline:"):
        # Issue 2547: a curated decline is reached through the EXECUTION branch.
        return "EXECUTION"
    return fallback


# Destination rulings that apply to rows carried in from a STRUCTURED source
# (corpus-1283 / probe rows), whose expectation is not editable in place (the
# fixture file is shared with its own tests). Applied in main() after the merge,
# with the ruling cited; the original source citation is kept on the row.
RULED_EXPECTATIONS: dict = {
    # 2026-10-23 (Lead, per Arch 10-22 15:05 on #2132): a document ask is a document op;
    # analyze_data is repository activity only. Router reads analyze_document x6 on main.
    "analyze the file I uploaded": (
        "action:analyze_document",
        "RULED 2026-10-22 (Arch 15:05, #2132): a document ask is a document op, never analyze_data (repository activity only); was action:analyze_data",
    ),
    # 2026-10-04 (Arch) — carried by hand in the fixture until #2073 moved it here (2026-10-17).
    "list my projects": (
        "action:list_projects",
        "RULED 2026-10-04 (Arch): list_projects is the post-split read (the live QUERY entry in read_status); was action:manage_portfolio, the pre-split half. Re-pointed 2026-10-14 (Lead) in the ANALYSIS margin-fix commit, where the row surfaced as a named regression (x6: main manage_portfolio 5/1, candidate 3/3; not attributable). Day-one path P8: quoted once on the next promotion's served read (active projects shown; CXO judges).",
    ),
    "threats to our timeline this week": (
        "action:analyze_blockers",
        "RULED 2026-10-03 (CXO reversing C1 after the router's 3/3): a PROJECT-level risk question is analyze_blockers; attention_query is the PERSONAL aggregate",
    ),
    # PPM 2026-10-02 (evening) — 7 of 13 four-small-list disagreements concur with the router; 6 dissent and stay.
    "what can't you do here": (
        "action:get_capabilities",
        "RULED 2026-10-02 (PPM): was action:explain_trust — a limits/boundary question is the negative framing of 'what can you do'",
    ),
    "what are your limits as an assistant": (
        "action:get_capabilities",
        "RULED 2026-10-02 (PPM): was action:explain_trust — capability question",
    ),
    "what's the capability boundary here": (
        "action:get_capabilities",
        "RULED 2026-10-02 (PPM): was action:explain_trust — capability question",
    ),
    "why are you always cautious about this suggestion": (
        "action:explain_suggestion",
        "RULED 2026-10-02 (PPM): was action:explain_trust — PROVENANCE's own 'explain why the assistant made a prior suggestion'",
    ),
    "how well do you know me by now": (
        "action:pull_insights",
        "RULED 2026-10-02 (PPM): was action:explain_trust — what-have-you-learned is pull_insights",
    ),
    "is there a bottleneck analysis available": (
        "action:get_capabilities",
        "RULED 2026-10-02 (PPM): was action:analyze_blockers — 'is there X available' is the DISCOVERY existence question",
    ),
    "remember when we shipped the last release?": (
        "action:check_completion_status",
        "RULED 2026-10-02 (PPM): was action:get_memory — a completion-date question, not interaction recall",
    ),
    # CXO/PPM 2026-10-01 (evening) — STATUS_PATTERNS three families + GITHUB's last three rows.
    "what are my tasks": (
        "action:list_todos_query",
        "RULED 2026-10-01 (CXO+PPM): was action:get_project_status — 'my tasks' is the todo list; concrete beats composed",
    ),
    "show me my current tasks": (
        "action:list_todos_query",
        "RULED 2026-10-01 (CXO+PPM): was action:get_project_status — 'my tasks' is the todo list; concrete beats composed",
    ),
    "what are my active tasks": (
        "action:list_todos_query",
        "RULED 2026-10-01 (CXO+PPM): was action:get_project_status — 'my tasks' is the todo list; concrete beats composed",
    ),
    "show today's tasks": (
        "REVIEW",
        "RULED 2026-10-11 (CXO): was action:list_todos_query (RULED 2026-10-01 CXO+PPM; action:get_project_status before that) — "
        "both list_todos_query (the literal answer) and attention_query (over-inclusive but complete: due today + overdue + "
        "calendar-urgent) are honest; REVIEW, no fourth description wording (10-10 todo-side and 10-11 attention-side candidates both "
        "regressed the neighbourhood). Served check after the next promotion: today's tasks first or clearly marked",
    ),
    "list today's tasks": (
        "action:list_todos_query",
        "RULED 2026-10-01 (CXO+PPM): was action:get_project_status — 'my tasks' is the todo list; concrete beats composed",
    ),
    "tasks I'm actively working on": (
        "action:list_todos_query",
        "RULED 2026-10-01 (CXO+PPM): was action:get_project_status — 'my tasks' is the todo list; concrete beats composed",
    ),
    "what tasks do I have": (
        "action:list_todos_query",
        "RULED 2026-10-01 (CXO+PPM): was action:get_project_status — 'my tasks' is the todo list; concrete beats composed",
    ),
    "what are my assignments": (
        "floor",
        "RULED 2026-10-01 (CXO; PPM conceded): was action:get_project_status — an OWNERSHIP question; attention_query is an urgency aggregate and no assigned-to-me op exists",
    ),
    "show me my current assignments": (
        "floor",
        "RULED 2026-10-01 (CXO; PPM conceded): was action:get_project_status — an OWNERSHIP question; attention_query is an urgency aggregate and no assigned-to-me op exists",
    ),
    "what's assigned to me": (
        "floor",
        "RULED 2026-10-01 (CXO; PPM conceded): was action:get_project_status — an OWNERSHIP question; attention_query is an urgency aggregate and no assigned-to-me op exists",
    ),
    "tell me what I'm working on": (
        "floor",
        "RULED 2026-10-01 (CXO; PPM conceded): was action:get_project_status — an OWNERSHIP question; attention_query is an urgency aggregate and no assigned-to-me op exists",
    ),
    "show my active work": (
        "floor",
        "RULED 2026-10-01 (CXO; PPM conceded): was action:get_project_status — an OWNERSHIP question; attention_query is an urgency aggregate and no assigned-to-me op exists",
    ),
    "what am I working on?": (
        "floor",
        "RULED 2026-10-01 (CXO; PPM conceded): was action:get_project_status — an OWNERSHIP question; attention_query is an urgency aggregate and no assigned-to-me op exists",
    ),
    "I need a status report": (
        "action:get_project_status",
        "RULED 2026-10-10 (CXO+PPM re-judge 2026-10-10: project state, not repo activity): was action:generate_report (RULED 2026-10-01, CXO+PPM: the ask names a report)",
    ),
    "I need a progress report": (
        "action:generate_report",
        "RULED 2026-10-01 (CXO+PPM): the ask names a report; generate_report is a real wired handler",
    ),
    "give me a project status report": (
        "action:get_project_status",
        "RULED 2026-10-10 (CXO+PPM re-judge 2026-10-10: project state, not repo activity): was action:generate_report (RULED 2026-10-01, CXO+PPM: the ask names a report)",
    ),
    "prs needing review": (
        "floor",
        "RULED 2026-10-01 (CXO): neither list_prs (author-scoped) nor stale_prs (age-based) computes reviewer-requested status — capability gap, tracked",
    ),
    "when's the milestone deadline": (
        "action:list_milestones",
        "CXO/PPM destination ruling 2026-11-01 11:17/11:19 (#2197): the milestones read, with code's earliest-due open pick (Arch 11:01); a known router miss (CLARIFY x6 at 0.50-0.60, the 11-01 x6 control), recorded under GITHUB_QUERY_PATTERNS' misserved_at_deletion per Arch 12:11; no description edit. Was floor (RULED 2026-10-01, CXO: no named milestone and no current-milestone default)",
    ),
    "what's the next milestone?": (
        "action:list_milestones",
        "CXO/PPM destination ruling 2026-11-01 11:17/11:19 (#2197): the milestones read, with code's earliest-due open pick (Arch 11:01); was REVIEW (probe-row-30)",
    ),
    "what version are we on": (
        "action:list_releases_query",
        "RULED 2026-10-01 (CXO): _handle_list_releases_query's own docstring disposes this exact phrase (#1039 Q5); the pattern's review_issue_query was stale",
    ),
    # CXO 2026-10-01 (PPM concurred, Arch cc) — rulings on the Phase 3 day bundle.
    # #1606: "are you able to X" is a capability QUESTION, not a disguised request.
    "are you able to set my default repo for me conversationally?": (
        "action:get_capabilities",
        "RULED 2026-10-01 (CXO, PPM concurs): was REVIEW — a capability question, not a set-command (#1606)",
    ),
    'please clear the reminders except for "Review the PR" - also, are you able to set my default repo for me conversationally?': (
        "plan",
        "RULED 2026-10-01 (CXO): was REVIEW — a two-op plan [delete_todo -> get_capabilities]; the second half is a capability question (#1606)",
    ),
    # GITHUB_QUERY: a numbered issue is a single-issue lookup; plural milestones is a listing;
    # a descriptor with no referent is honestly a clarification (floor); a milestone *update*
    # is the floor-synthesized status destination.
    "show issue #123": (
        "action:review_issue_query",
        "RULED 2026-10-01 (CXO/PPM): was REVIEW — a numbered issue is review_issue; the router's list_issues is a miss",
    ),
    "show milestones": (
        "action:list_milestones",
        "RULED 2026-10-01 (CXO/PPM): was REVIEW — plural, unnamed: a listing",
    ),
    "close the completed issue": (
        "floor",
        "RULED 2026-10-01 (CXO/PPM): was action:close_issue_query — 'the completed issue' is no referent; asking is right",
    ),
    "reopen the old issue": (
        "floor",
        "RULED 2026-10-01 (CXO/PPM): was action:reopen_issue_query — 'the old issue' is no referent; asking is right",
    ),
    "re-open the old issue": (
        "floor",
        "RULED 2026-10-01 (CXO/PPM): was action:reopen_issue_query — 'the old issue' is no referent; asking is right",
    ),
    "any update on the next milestone": (
        "action:get_project_status",
        "RULED 2026-10-01 (CXO/PPM): was action:review_issue_query — a milestone update is the floor-synthesized status destination",
    ),
    # TEMPORAL: a specific availability question is answered BETTER by the floor (it already has
    # next_free_block / time_available_minutes in context) than by a week dump.
    "when's my next free slot": (
        "floor",
        "RULED 2026-10-01 (CXO/PPM): was action:meeting_time — availability is the floor's own context field, not a calendar view",
    ),
    "what's my available time": (
        "floor",
        "RULED 2026-10-01 (CXO/PPM): was action:week_calendar — availability is the floor's own context field, not a calendar view",
    ),
    # Lead 2026-10-01 (STATUS_PATTERNS gate read): "archived projects" has its
    # own WorkflowEntry (list_archived_projects, workflow_entries.py) and the
    # served router names it @0.99 on all three phrasings; REVIEW (the
    # corpus-1283 structured source predates the entry) and manage_portfolio
    # (the active-projects listing) were both stale. Same anchor rule as the
    # GITHUB/STATUS literal-family corrections: the user names the op.
    "show me my archived projects": (
        "action:list_archived_projects",
        "RULED 2026-10-01 (Lead): was REVIEW — dedicated list_archived_projects entry exists",
    ),
    "list my archived projects": (
        "action:list_archived_projects",
        "RULED 2026-10-01 (Lead): was action:manage_portfolio — dedicated list_archived_projects entry exists",
    ),
    "Please list my archived projects": (
        "action:list_archived_projects",
        "RULED 2026-10-01 (Lead): was action:manage_portfolio — dedicated list_archived_projects entry exists",
    ),
    # PPM 2026-10-06 re-judge, REV3 — the LANDED set (Arch's ledger rules 1-3): rail-served re-points, the two
    # urgent/critical rows to attention_query, 'schedule check for today' to week_calendar, and the non-ledgered
    # REVIEW rows. Verified by an OFFLINE re-verdict of the 10-06 full report's recorded decisions (no LLM calls):
    # docs/internal/architecture/current/inversion-rejudge-landed-offline-reverdict-2026-10-06.md, wired first in
    # PHASE3_REPORTS. PARKED on PM's API-cost ruling: every floor-served or floor re-point (surface-2 = live spend).
    "what projects do I have?": (
        "action:list_projects",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    "what projects am I working on": (
        "action:list_projects",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    "list my active projects for this quarter": (
        "action:list_projects",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    "link mediajunkie/test-piper-morgan to the project": (
        "action:link_repo",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_repos",
    ),
    "connect octocat/hello-world to the project": (
        "action:link_repo",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_repos",
    ),
    "add octocat/hello-world to the project": (
        "action:link_repo",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_repos",
    ),
    "archive CoVa": (
        "action:archive_project",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    'Archive my project "Test"': (
        "action:archive_project",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    'Archive my project called "Test" please': (
        "action:archive_project",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    "Archive my project Test.": (
        "action:archive_project",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    "Archive my Test project, please.": (
        "action:archive_project",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    "Archive the project called Test": (
        "action:archive_project",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    "restore CoVa": (
        "action:restore_project",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    "list my archive projects": (
        "action:list_archived_projects",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_portfolio",
    ),
    "please show my linked repos": (
        "action:list_repos",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_repos",
    ),
    "can you show project repositories for this account": (
        "action:list_repos",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_repos",
    ),
    "what is on my calendar": (
        "action:week_calendar",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:meeting_time",
    ),
    "what meetings are coming up": (
        "action:week_calendar",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:meeting_time",
    ),
    "when's my next free slot": (
        "action:week_calendar",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was floor",
    ),
    "what's my available time": (
        "action:week_calendar",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was floor",
    ),
    "schedule check for today": (
        "action:week_calendar",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:meeting_time",
    ),
    "prs needing review": (
        "action:list_prs_query",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was floor",
    ),
    "I need to remember to submit my timesheet": (
        "action:create_todo",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:create_reminder",
    ),
    "show today's progress": (
        "action:session_activity_query",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:get_project_status",
    ),
    "what's the most urgent thing": (
        "action:attention_query",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:get_top_priority",
    ),
    "what's the most critical thing": (
        "action:attention_query",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:get_top_priority",
    ),
    "link my repository to the project": (
        "REVIEW",
        "RULED 2026-10-11 (PPM, #1951 residue): was action:manage_repos — names no repository; CLARIFY asks which one and "
        "manage_repos without a referent would arm the same question (#1641 carrier); either answer honest, same ruling as the unlink sibling",
    ),
    "please unlink my repository from this project": (
        "REVIEW",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:unlink_repo",
    ),
    "please remove my repository from this project": (
        "REVIEW",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:unlink_repo",
    ),
    "please disconnect my repository from this project": (
        "REVIEW",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:unlink_repo",
    ),
    "which repo connected to this project should i check": (
        "REVIEW",
        "RULED 2026-10-06 (PPM re-judge REV3, landed set; verified offline against the 10-06 full report): was action:manage_repos",
    ),
    # Lead 2026-10-08 (clear-family full run 2, ×6 controls): with the 10-08 catalog the router names
    # list_projects 6/6 for these two (manage_portfolio 6/6 under the 10-06 catalog). list_projects is
    # PPM's own 10-06 re-point, withdrawn then only because the recorded decision said manage_portfolio.
    # Ledgered (STATUS_PATTERNS): re-ledgered with history per Arch's rule 1.
    "what are my projects?": (
        "action:list_projects",
        "RULED 2026-10-08 (Lead, measured 6/6 on the 10-08 catalog; PPM's 10-06 re-point): was action:manage_portfolio",
    ),
    "what are my current projects": (
        "action:list_projects",
        "RULED 2026-10-08 (Lead, measured 6/6 on the 10-08 catalog; PPM's 10-06 re-point): was action:manage_portfolio",
    ),
    # PPM 2026-10-08, GUIDANCE/floor re-points un-parked (CXO's condition A+B both met: Lead's served single-turn
    # replies say what they need and invent nothing; the turn-two answer lands as real guidance). Four movers, each
    # router-CLARIFY on the 10-08 run (the decline IS the floor destination). 'advise me on this decision' is NOT
    # moved: the router names get_contextual_guidance @0.85 (MATCH, rail entry live since 10-04) so floor would score
    # MISMATCH. Offline re-verdict: inversion-guidance-floor-rejudge-offline-reverdict-2026-10-08.md.
    "I could use some guidance on this": (
        "floor",
        "RULED 2026-10-08 (PPM; CXO conditions A+B met, served single-turn + turn-two probes on alpha e8ecd10d5a): was action:get_contextual_guidance",
    ),
    "do you have a recommendation": (
        "floor",
        "RULED 2026-10-08 (PPM; CXO conditions A+B met, served single-turn + turn-two probes on alpha e8ecd10d5a): was action:get_contextual_guidance",
    ),
    "what's your advice here": (
        "floor",
        "RULED 2026-10-08 (PPM; CXO conditions A+B met, served single-turn + turn-two probes on alpha e8ecd10d5a): was action:get_contextual_guidance",
    ),
    "not sure what to do about this": (
        "floor",
        "RULED 2026-10-08 (PPM; CXO conditions A+B met, served single-turn + turn-two probes on alpha e8ecd10d5a): was action:get_contextual_guidance",
    ),
    # Issue 2547 (Arch 2026-12-19): the three curated-decline rows imported from corpus-1283.
    "raise my cap to $50": (
        "REVIEW",
        "RULED 2026-12-19 (Arch, mail 01MA8W8F25VN80SCWXRFYRCAB8, issue 2547): corpus-1283 expects decline:change_spending_limit, a curated decline the router has no operation for. Measured x6 the router says NONE x6 and the turn falls through to the classifier, where the decline lives (screen ACTUAL 01MA8W0P65BBBVYBT5SCM34TXE). REVIEW here so the builder does not record a mismatch the screen explained",
    ),
    "increase my spending limit": (
        "REVIEW",
        "RULED 2026-12-19 (Arch, mail 01MA8W8F25VN80SCWXRFYRCAB8, issue 2547): corpus-1283 expects decline:change_spending_limit, a curated decline the router has no operation for. Measured x6 the router says NONE x6 and the turn falls through to the classifier, where the decline lives (screen ACTUAL 01MA8W0P65BBBVYBT5SCM34TXE). REVIEW here so the builder does not record a mismatch the screen explained",
    ),
    "set my limit to 100": (
        "REVIEW",
        "RULED 2026-12-19 (Arch, mail 01MA8W8F25VN80SCWXRFYRCAB8, issue 2547): corpus-1283 expects decline:change_spending_limit, a curated decline the router has no operation for. Measured x6 the router says CLARIFY x6 and the turn falls through to the classifier, where the decline lives (screen ACTUAL 01MA8W0P65BBBVYBT5SCM34TXE). REVIEW here so the builder does not record a mismatch the screen explained",
    ),
    # CXO 2026-10-01 (extending the 09-30 PRIORITY ruling): focus-today asks
    # are attention_query's cross-domain aggregate, not a single top item.
    "what should I focus on today?": (
        "action:attention_query",
        "RULED 2026-10-01 (CXO): was category:PRIORITY — urgent/critical/focus family -> attention_query",
    ),
}


def main(out: Path | None = None) -> None:
    """Build the corpus; ``out`` defaults to the committed fixture path."""
    out = OUT if out is None else Path(out)
    seen = {}
    out_rows = []

    def add(row):
        key = row["phrase"].strip().lower()
        if key in seen:
            # merge citations rather than duplicating the phrase
            prev = seen[key]
            prev["source"] = f"{prev['source']} + {row['source']}"
            for k in ("probe_row", "probe_verdict", "surface1_claim", "notes"):
                if row.get(k) is not None and prev.get(k) is None:
                    prev[k] = row[k]
            return
        seen[key] = row
        out_rows.append(row)

    for r in parse_1283():
        add(
            {
                "phrase": r["phrase"],
                "category": bucket(r.get("expected", "REVIEW")),
                "expected": r.get("expected", "REVIEW"),
                "source": "corpus-1283",
            }
        )

    for r in parse_probe():
        # The probe's surface-1 claim is a CLAIM, not ground truth; expected
        # stays REVIEW unless corpus-1283 already asserted it (merge above
        # keeps 1283's expected). DISAGREE rows are precisely the Inversion's
        # open questions.
        add(
            {
                "phrase": r["phrase"],
                "category": r["claim_category"]
                if r["claim_category"] != "QUERY"
                else bucket(f"action:{r['claim_action']}", "QUERY"),
                "expected": "REVIEW",
                "source": f"probe-row-{r['probe_row']}",
                "surface1_claim": r["surface1_claim"],
                "probe_verdict": r["probe_verdict"],
            }
        )

    for r in HAND_ROWS:
        add(dict(r))

    # Arch's one demand, asserted at build time — the build FAILS without it.
    assert any(
        "what reminders do i have" in p for p in seen
    ), "Arch's demanded row ('what reminders do I have?') is missing"

    lines = [
        "# Inversion Phase-0 corpus (#1595) — GENERATED by scripts/build_inversion_corpus_phase0.py",
        "# DO NOT HAND-EDIT THIS FILE (#2073, Arch 2026-10-17): the builder is the source of truth and",
        "# tests/unit/scripts/test_inversion_corpus_builder_2073.py fails on any byte it did not write.",
        "# Hand rows live in the builder's HAND_ROWS with citations; rulings on structured-source rows",
        "# (corpus-1283 / probe-row-N) live in RULED_EXPECTATIONS. Every string scalar is JSON-quoted.",
        "#",
        "# expected:  action:<registry-canonical> | category:<NAME> | REVIEW",
        "#   REVIEW = the row is a QUESTION the Inversion answers, not an assertion —",
        "#   36 DISAGREE probe rows are open questions by construction.",
        "# category:  the PER-CATEGORY gate's denominator bucket (Arch condition 1, amended).",
        "# source:    the citation that keeps every later narrowing falsifiable.",
        "corpus:",
    ]
    for r in out_rows:
        ruled = RULED_EXPECTATIONS.get(r["phrase"])
        if ruled is not None:
            r["expected"] = ruled[0]
            r["category"] = bucket(ruled[0], r.get("category", "REVIEW"))
            r["notes"] = (r.get("notes") + " | " if r.get("notes") else "") + ruled[1]

    # #2073: every string scalar is a JSON string, which YAML's double-quoted
    # scalar accepts verbatim, so the file parses under yaml.safe_load. The
    # bare fields (category / expected / framing) are registry tokens.
    def q(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    for r in out_rows:
        lines.append(f"  - phrase: {q(r['phrase'])}")
        lines.append(f"    category: {r['category']}")
        lines.append(f"    expected: {r['expected']}")
        lines.append(f"    source: {q(r['source'])}")
        if r.get("expected_args"):
            # Arch's (a), 2026-10-06: the asserted TARGET SET for a row whose
            # action alone is not the test. JSON is valid YAML flow syntax.
            lines.append(f"    expected_args: {json.dumps(r['expected_args'], ensure_ascii=False)}")
        if r.get("framing"):
            # TestExecuteVocabCoverage reads `framing: question` (a literal
            # question is legitimately AMBIGUOUS, not an execute gap).
            lines.append(f"    framing: {r['framing']}")
        for k in ("surface1_claim", "probe_verdict", "notes"):
            if r.get(k):
                lines.append(f"    {k}: {q(r[k])}")
    out.write_text("\n".join(lines) + "\n")

    cats = {}
    for r in out_rows:
        cats[r["category"]] = cats.get(r["category"], 0) + 1
    total = len(out_rows)
    review = sum(1 for r in out_rows if r["expected"] == "REVIEW")
    shown = out.relative_to(ROOT) if out.is_relative_to(ROOT) else out
    print(f"wrote {shown}: {total} rows ({review} REVIEW)")
    print("per-category denominators (m-44):")
    for c, n in sorted(cats.items(), key=lambda kv: -kv[1]):
        print(f"  {c:14s} {n}")


if __name__ == "__main__":
    import argparse  # noqa: PLC0415

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=None, help="write here instead of the fixture")
    main(out=parser.parse_args().out)
