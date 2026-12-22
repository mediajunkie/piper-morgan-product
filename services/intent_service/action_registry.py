"""
Action Registry — Issue #915/#916/#919 systemic fix.

Maps every (category, action) pair emitted by the pre-classifier to its
handler disposition. Provides startup validation to prevent silent regressions
when new patterns are added without handlers.

Design principle: "Don't classify what you can't handle."
If the pre-classifier emits an action, the registry MUST have an entry for it.
If no specialized handler exists, route to the conversational floor.
"""

from enum import Enum
from typing import Optional


class ActionDisposition(Enum):
    """What should happen when this (category, action) pair is encountered."""

    CANONICAL = "canonical"  # Handled by CanonicalHandlers (fast-path/deterministic)
    FLOOR = "floor"  # Route to conversational floor with context assembly
    WORKFLOW = "workflow"  # Requires workflow creation + handler dispatch


# Complete registry of all pre-classifier (category, action) pairs.
#
# Every action string emitted by PreClassifier.pre_classify() MUST have
# an entry here. The startup validator enforces this.
#
# When adding a new pre-classifier pattern:
#   1. Add the pattern to pre_classifier.py
#   2. Add the (category, action) entry HERE
#   3. If disposition is HANDLER/WORKFLOW, implement the handler
#   4. If disposition is FLOOR, the floor will handle it conversationally
#
ACTION_REGISTRY: dict[tuple[str, str], ActionDisposition] = {
    # ---- CONVERSATION ----
    ("CONVERSATION", "greeting"): ActionDisposition.CANONICAL,
    # #1986 (Arch's ruling 2026-10-12, reversing #1754 for these two pairs):
    # farewell/thanks are CANONICAL again. The action gate
    # (_requires_canonical_handler, services/intent/intent_service.py) admits
    # CONVERSATION greeting/thanks/farewell to ConversationHandler when the
    # message is pleasantry-ONLY (#1416) and, for thanks/farewell, the turn is
    # not armed (condition 3). History: #1773 had set these to FLOOR to match
    # the post-#1754 runtime (greeting-only handler); alpha c613beabf5 then
    # served a todo briefing for a cold "thank you!" and the premise fell. The
    # #1818 spend-free ratchet lists both pairs as spend-free.
    ("CONVERSATION", "farewell"): ActionDisposition.CANONICAL,
    ("CONVERSATION", "thanks"): ActionDisposition.CANONICAL,
    # ---- IDENTITY ----
    # #1877 (same drift shape as #1773): the action gate
    # (_requires_canonical_handler, services/intent/intent_service.py ~15329-15336)
    # has an explicit `if category == "IDENTITY": return False` — ALL identity
    # queries float to the floor (Apr 8 decision, docstring: "The floor
    # generates much better responses than canned templates"). IDENTITY is
    # also absent from CanonicalHandlers.can_handle()'s canonical_categories
    # set (canonical_handlers.py ~149-155) — its #963 docstring records the
    # IDENTITY/DISCOVERY/TRUST/MEMORY handlers as REMOVED (migrated to floor
    # Apr 8-11), so there is no handler left to gate off; this is a clean
    # flip, not a canonical-but-gated-off case.
    ("IDENTITY", "get_identity"): ActionDisposition.FLOOR,
    # ---- DISCOVERY ----
    # #1877: no DISCOVERY branch in _requires_canonical_handler — falls
    # through to its final `return False`. Same #963 handler-removal history
    # as IDENTITY above; absent from can_handle()'s canonical_categories.
    ("DISCOVERY", "get_capabilities"): ActionDisposition.FLOOR,
    # ---- TRUST ----
    # #1877: same shape as DISCOVERY — no TRUST branch in
    # _requires_canonical_handler, falls through to `return False`; absent
    # from can_handle()'s canonical_categories; handler removed per #963.
    ("TRUST", "explain_trust"): ActionDisposition.FLOOR,
    # ---- MEMORY ----
    # #1877: same shape — no MEMORY branch in _requires_canonical_handler,
    # falls through to `return False`; absent from can_handle()'s
    # canonical_categories; handler removed per #963 (mirrors pull_insights,
    # already correctly FLOOR below).
    ("MEMORY", "get_memory"): ActionDisposition.FLOOR,
    # Issue #1030 INSIGHT-PULL: "What have you learned about X?" — FLOOR-routed
    # with InsightRepository context enrichment in context_assembler.
    ("MEMORY", "pull_insights"): ActionDisposition.FLOOR,
    # ---- TEMPORAL ----
    # Arch's 2026-10-04 ruling (generalizing #1926): CanonicalHandlers.can_handle
    # now declines any action with a rail entry, so get_current_time (which has
    # one, flip_group read_temporal) resolves WORKFLOW on the live runtime —
    # flipped from CANONICAL per the registry-disposition drift oracle
    # (test_registry_disposition_matches_live_runtime).
    ("TEMPORAL", "get_current_time"): ActionDisposition.WORKFLOW,
    # ---- STATUS ----
    # #1877: found by generalizing the #1773 bridge past CONVERSATION — same
    # drift shape, not named in the original #1773/#1877 filing text.
    # _requires_canonical_handler has `if category == "STATUS": return False`
    # unconditionally (services/intent/intent_service.py ~15321-15322,
    # #925 Phase 3 migration: "Canonical handlers returned templates that
    # passed via safety-net → floor roundtrip. Direct floor routing
    # eliminates the roundtrip."). STATUS is also absent from
    # can_handle()'s canonical_categories. NOTE: CanonicalHandlers
    # ._handle_status_query/._handle_status_report still exist and are
    # live-called from services/integrations/slack/webhook_router.py and
    # services/commands/definitions.py (the Slack/slash-command surface,
    # NOT the chat IntentService gate this registry describes) — so this is
    # a clean FLOOR flip for the chat surface, not a chat-canonical handler
    # silently deleted.
    ("STATUS", "get_project_status"): ActionDisposition.FLOOR,
    # #1433/F24: emitted by the single-intent COMPLETION_HISTORY path (#1117)
    # since 2026-06 but never registered — the registry's "MUST" docstring was
    # false for it. STATUS is floor-routed for completion history (#925/#1117:
    # the floor answers history honestly), hence FLOOR.
    ("STATUS", "check_completion_status"): ActionDisposition.FLOOR,
    # ---- PRIORITY ----
    # #1877: same shape as STATUS above. `if category == "PRIORITY": return
    # False` unconditionally (services/intent/intent_service.py ~15326-15327,
    # #925 Phase 3: "Same rationale as STATUS"). Absent from can_handle()'s
    # canonical_categories. CanonicalHandlers._handle_priority_query still
    # exists and is live-called from the Slack/slash-command surface
    # (services/integrations/slack/webhook_router.py,
    # services/commands/definitions.py) — not the chat gate this registry
    # describes, so this is a clean FLOOR flip for chat, no handler deleted.
    ("PRIORITY", "get_top_priority"): ActionDisposition.FLOOR,
    # ---- GUIDANCE ----
    # Arch's 2026-10-04 ruling (generalizing #1926): flipped CANONICAL ->
    # WORKFLOW — get_contextual_guidance has a rail entry (flip_group
    # read_canonical) and CanonicalHandlers.can_handle now declines any
    # action with a rail entry, so the live runtime resolves WORKFLOW
    # (test_registry_disposition_matches_live_runtime).
    ("GUIDANCE", "get_contextual_guidance"): ActionDisposition.WORKFLOW,
    # ---- PORTFOLIO ----
    # manage_portfolio / manage_repos stay CANONICAL: NEITHER is a rail key
    # (no WorkflowEntry registers under either name — they were split into
    # the per-effect-class ops below instead), so CanonicalHandlers.can_handle's
    # generalized "decline any rail key" test (Arch's 2026-10-04 ruling,
    # generalizing #1926) never triggers for them. Unaffected by this change.
    ("PORTFOLIO", "manage_portfolio"): ActionDisposition.CANONICAL,
    ("PORTFOLIO", "manage_repos"): ActionDisposition.CANONICAL,
    # Arch's 2026-10-04 ruling (generalizing #1926, mailboxes/lead/inbox/
    # rule-arch-to-lead-cc-cxo-exec-cio-canonical-must-not-claim-any-rail-key-
    # hold-read-portfolio-flip-pard-findings-2026-10-04.md §1): "the rail owns
    # every rail key" — CanonicalHandlers.can_handle now declines ANY action
    # with a rail entry, not just needs_confirm ones. list_repos HAS a rail
    # entry (workflow_entries.py, flip_group read_portfolio), so the live
    # runtime now resolves WORKFLOW for it (`_true_disposition_for_registry_row`
    # reaches step 3, normalize_action(action) in get_action_workflows()) —
    # flipped from CANONICAL, which would now fail
    # test_registry_disposition_matches_live_runtime. Nothing is lost on this
    # flip: the rail adapter returns through `_finalize_canonical_rail_result`
    # (workflow_entries.py), which runs the `_is_generic_canonical_response`
    # safety net and the #852 `offer_hint` tracking (`_track_offer_hint`) the
    # canonical path runs (Arch's 2026-10-04 adapter-parity ruling).
    ("PORTFOLIO", "list_repos"): ActionDisposition.WORKFLOW,
    # Same generalized-can_handle reasoning as list_repos above: archive_project
    # / restore_project / add_project each have a rail entry (workflow_entries.py,
    # NO flip_group — non-READ keys never carry one; each flips individually via
    # FLIP_WRITE_ALLOWLIST), so the live runtime now resolves WORKFLOW for all
    # three, flipped from CANONICAL. Their rail adapters return through
    # `_finalize_canonical_rail_result`, which calls `_track_offer_hint`
    # (Arch's 2026-10-04 adapter-parity ruling). archive_project/restore_project's
    # project-not-found branch builds NO `offer_hint` since #2024 (Arch
    # 2026-10-15): its "Say 'list my ...'" line is a directive, not an offer,
    # so there is nothing for a "yes" to bind. `list_projects` (the READ fourth) is
    # unaffected — it was never built as a PORTFOLIO rail key at all (naming
    # collision with the EXISTING QUERY-category `list_projects`; see the
    # comment there).
    ("PORTFOLIO", "archive_project"): ActionDisposition.WORKFLOW,
    ("PORTFOLIO", "restore_project"): ActionDisposition.WORKFLOW,
    ("PORTFOLIO", "add_project"): ActionDisposition.WORKFLOW,
    # Same generalized-can_handle reasoning as list_repos/archive_project above:
    # search_projects has a rail entry (flip_group read_portfolio, joining
    # list_repos), so the live runtime now resolves WORKFLOW, flipped from
    # CANONICAL. Its adapter returns through `_finalize_canonical_rail_result`,
    # same as archive_project/restore_project; its no-results branch builds no
    # `offer_hint` since #2024 (a directive is not an offer).
    ("PORTFOLIO", "search_projects"): ActionDisposition.WORKFLOW,
    # Same generalized-can_handle reasoning: link_repo has a rail entry (NO
    # flip_group — allowlisted via FLIP_WRITE_ALLOWLIST), so the live runtime
    # now resolves WORKFLOW, flipped from CANONICAL. This is also now the
    # path through which link_repo's WRITE reaches the #1509 consent gate
    # (_dispatch_action_rail's needs_consent check) on a real turn — it never
    # did before, since the canonical claim swallowed it first.
    ("PORTFOLIO", "link_repo"): ActionDisposition.WORKFLOW,
    # unlink_repo: WORKFLOW since #1926 (Lead 2026-10-04) — the narrower,
    # needs_confirm-only predecessor of this same can_handle fix. Unchanged by
    # this generalization (already correct; the DESTRUCTIVE #1190 confirm
    # block owns the turn, same as before).
    ("PORTFOLIO", "unlink_repo"): ActionDisposition.WORKFLOW,
    # ---- PROVENANCE ----
    # Issue #1030 R4: "Why did you suggest that?" — pure deterministic lookup
    # (no LLM needed). Handler reads ConversationContext.turn_provenance and
    # formats colleague-prose citation.
    #
    # Arch's 2026-10-04 ruling (generalizing #1926): flipped CANONICAL ->
    # WORKFLOW — explain_suggestion has a rail entry (flip_group
    # read_canonical) and CanonicalHandlers.can_handle now declines any
    # action with a rail entry, so the live runtime resolves WORKFLOW
    # (test_registry_disposition_matches_live_runtime).
    ("PROVENANCE", "explain_suggestion"): ActionDisposition.WORKFLOW,
    # ---- QUERY: Calendar ----
    ("QUERY", "meeting_time"): ActionDisposition.WORKFLOW,
    ("QUERY", "recurring_meetings"): ActionDisposition.WORKFLOW,
    ("QUERY", "week_calendar"): ActionDisposition.WORKFLOW,
    # ---- QUERY: GitHub ----
    ("QUERY", "shipped_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "stale_prs_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "close_issue_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "reopen_issue_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "comment_issue_query"): ActionDisposition.WORKFLOW,
    # #1411: update_issue was elif-only (surface-4, registry/rail-invisible → mode-4).
    # Registered here + on the rail so it's reachable deterministically + ratchet-covered.
    # (Category mirrors the close/reopen/comment issue-mutation siblings; canonical is the
    # bare 'update_issue' the action_mapper + handler actually use, not a _query form.)
    ("QUERY", "update_issue"): ActionDisposition.WORKFLOW,
    # #1412: create_issue — the live primary write path, same mode-4 gap as #1411
    # (elif-only, registry/rail-invisible). Migrated onto the rail+registry too.
    ("QUERY", "create_issue"): ActionDisposition.WORKFLOW,
    ("QUERY", "list_issues_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "list_prs_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "review_issue_query"): ActionDisposition.WORKFLOW,
    # RECONNECT #1327: conversational "set my default repo to owner/name" — a per-user
    # preference write (connector_configs), dispatched via the workflow rail.
    ("QUERY", "set_default_repo"): ActionDisposition.WORKFLOW,
    # RECONNECT #1327 build #2: conversational "what's my default repo" — the read
    # counterpart (connector_configs), dispatched via the workflow rail.
    ("QUERY", "get_default_repo"): ActionDisposition.WORKFLOW,
    # #1876: conversational "set my timezone to Helsinki" — a per-user preference
    # write (UserPreferenceManager.set_reminder_timezone, #1574's store), dispatched
    # via the workflow rail. Same shape as set_default_repo (#1327): a WRITE,
    # PRIVATE-outwardness preference, no OAuth/connector gate to pass.
    ("QUERY", "set_timezone"): ActionDisposition.WORKFLOW,
    # #955 (Arch 11-08 07:33): change or forget the remembered "clear" preference —
    # three aliases of one rail entry; the alias names the change (a closed code table).
    ("QUERY", "forget_clear_preference"): ActionDisposition.WORKFLOW,
    ("QUERY", "set_clear_preference_done"): ActionDisposition.WORKFLOW,
    ("QUERY", "set_clear_preference_delete"): ActionDisposition.WORKFLOW,
    ("QUERY", "set_clear_preference_ask"): ActionDisposition.WORKFLOW,  # Arch 11-08 08:16
    # #955 per-verb aliases (Arch 11-08 13:20 forget, 13:21 set): the alias names the verb.
    ("QUERY", "forget_handle_preference"): ActionDisposition.WORKFLOW,
    ("QUERY", "set_handle_preference_done"): ActionDisposition.WORKFLOW,
    ("QUERY", "set_handle_preference_delete"): ActionDisposition.WORKFLOW,
    ("QUERY", "forget_take_care_of_preference"): ActionDisposition.WORKFLOW,
    ("QUERY", "set_take_care_of_preference_done"): ActionDisposition.WORKFLOW,
    ("QUERY", "set_take_care_of_preference_delete"): ActionDisposition.WORKFLOW,
    ("QUERY", "forget_reset_preference"): ActionDisposition.WORKFLOW,
    ("QUERY", "set_reset_preference_done"): ActionDisposition.WORKFLOW,
    ("QUERY", "set_reset_preference_delete"): ActionDisposition.WORKFLOW,
    # Issue #1039: GitHub milestone + release listing
    ("QUERY", "list_milestones_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "list_releases_query"): ActionDisposition.WORKFLOW,
    # Issue #1040: GitHub label + branch listing
    ("QUERY", "list_labels_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "list_branches_query"): ActionDisposition.WORKFLOW,
    # ---- QUERY: Documents ----
    ("QUERY", "update_document_query"): ActionDisposition.WORKFLOW,
    # #1256: compose an outbound stakeholder update -- FLOOR (the floor drafts
    # the prose; gateway for the Wave-2 stakeholder-update skill when it lands)
    ("QUERY", "write_stakeholder_update"): ActionDisposition.FLOOR,
    # ---- QUERY: Contextual ----
    ("QUERY", "changes_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "attention_query"): ActionDisposition.WORKFLOW,
    # ---- QUERY: Local git (#1044) ----
    # #1433/F24: emitted by the pre-classifier + rail-registered
    # (workflow_entries: local_git_status_query/local_git_status →
    # _handle_local_git_status_query) since #1044, but never registered here.
    ("QUERY", "local_git_status_query"): ActionDisposition.WORKFLOW,
    # ---- QUERY: Productivity ----
    ("QUERY", "productivity_query"): ActionDisposition.WORKFLOW,
    # ---- QUERY: Session activity (#1394 / ADR-078 B4) ----
    ("QUERY", "session_activity_query"): ActionDisposition.WORKFLOW,
    # ---- QUERY: Todos ----
    ("QUERY", "list_todos_query"): ActionDisposition.WORKFLOW,
    ("QUERY", "list_completed_todos"): ActionDisposition.WORKFLOW,
    ("QUERY", "next_todo_query"): ActionDisposition.WORKFLOW,
    # #1521: reminder LIST query ("what reminders do I have?") — pre-classifier
    # canonical, rail-registered in workflow_entries.
    ("QUERY", "list_reminders_query"): ActionDisposition.WORKFLOW,
    # ---- QUERY: Feature Info (was stub → now floor) ----
    ("QUERY", "get_feature_info"): ActionDisposition.FLOOR,
    # ---- EXECUTION ----
    # Forward-guard cohort (Arch-ratified 2026-07-16, registry-only D4-bridge):
    # these are the ActionMapper->elif mapped_action tokens. Registry membership
    # brings them under the #1283 reachability lint (which derives the mapper
    # surface); the forward-guard test asserts no mapped_action token can exist
    # OUTSIDE this registry again.
    ("EXECUTION", "complete_todo"): ActionDisposition.WORKFLOW,
    ("EXECUTION", "create_todo"): ActionDisposition.WORKFLOW,
    ("EXECUTION", "create_reminder"): ActionDisposition.WORKFLOW,
    ("EXECUTION", "list_todos"): ActionDisposition.WORKFLOW,
    ("EXECUTION", "next_todo"): ActionDisposition.WORKFLOW,
    ("EXECUTION", "delete_todo"): ActionDisposition.WORKFLOW,
    # ---- ANALYSIS (was stub → now floor) ----
    ("ANALYSIS", "analyze_blockers"): ActionDisposition.FLOOR,
    # ---- SYNTHESIS ----
    # #1624: chat document-summarize — the first SYNTHESIS registry row. LLM-lane
    # only (the pre-classifier declines summarize phrasings, measured in the
    # 2026-08-15 forensics); reached via the Phase-4 verb shim
    # ((SUMMARIZE, "document") below) or a direct/normalized LLM emission, then
    # rail-dispatched (workflow_entries.run_summarize_document_workflow → the
    # SAME handle_summarize_document the REST route calls). Every OTHER
    # summarize source stays floor-routed per #1158 (floor-by-absence).
    ("SYNTHESIS", "summarize_document"): ActionDisposition.WORKFLOW,
}

# Example messages for each action (used by smoke tests and documentation).
# One realistic user message per (category, action) pair.
ACTION_EXAMPLES: dict[tuple[str, str], str] = {
    ("CONVERSATION", "greeting"): "Good morning!",
    ("CONVERSATION", "farewell"): "Goodbye, talk later",
    ("CONVERSATION", "thanks"): "Thanks for your help",
    ("IDENTITY", "get_identity"): "Who are you?",
    ("DISCOVERY", "get_capabilities"): "What can you do?",
    ("TRUST", "explain_trust"): "How do you handle my data?",
    ("MEMORY", "get_memory"): "What do you remember about me?",
    ("MEMORY", "pull_insights"): "What have you learned about my work style?",
    ("TEMPORAL", "get_current_time"): "What time is it?",
    ("STATUS", "get_project_status"): "What's the project status?",
    ("STATUS", "check_completion_status"): "When did I complete the login fix?",
    ("PRIORITY", "get_top_priority"): "What should I work on first?",
    ("GUIDANCE", "get_contextual_guidance"): "How should I approach this sprint?",
    ("PORTFOLIO", "manage_portfolio"): "List my projects",
    ("PORTFOLIO", "manage_repos"): "Add a GitHub repo",
    ("PORTFOLIO", "list_repos"): "Which repos are linked to my project?",
    ("PORTFOLIO", "archive_project"): "Archive my project Foo",
    ("PORTFOLIO", "restore_project"): "Restore my project Foo",
    ("PORTFOLIO", "add_project"): "Add a new project called Foo",
    ("PORTFOLIO", "search_projects"): "Search projects for Foo",
    ("PORTFOLIO", "link_repo"): "Link octocat/hello-world to Piper Morgan",
    ("PORTFOLIO", "unlink_repo"): "Unlink octocat/hello-world from Piper Morgan",
    ("PROVENANCE", "explain_suggestion"): "Why did you suggest that?",
    # 2026-10-13 (Arch's ruling on the rule-10 licence row "when am i in a
    # meeting", yaml:1350): the day-less "when" question joins the example —
    # ADDED, not swapped: dropping the time-in-meetings example moved that
    # family to week_calendar on a perturbed tree (controls mt-w5-*).
    (
        "QUERY",
        "meeting_time",
    ): "How much time do I spend in meetings today? / When am I in a meeting?",
    ("QUERY", "recurring_meetings"): "Show me my recurring meetings",
    ("QUERY", "week_calendar"): "What does my week look like?",
    ("QUERY", "shipped_query"): "What shipped this week?",
    ("QUERY", "stale_prs_query"): "Show me stale pull requests",
    ("QUERY", "close_issue_query"): "Close issue #42",
    ("QUERY", "reopen_issue_query"): "Reopen issue #42",
    ("QUERY", "comment_issue_query"): "Add a comment to issue #42",
    ("QUERY", "update_issue"): "Change the title of issue #42 to 'Fix login bug'",
    ("QUERY", "create_issue"): "Create an issue in owner/repo about the login bug",
    ("QUERY", "list_issues_query"): "List open issues",
    ("QUERY", "list_prs_query"): "Show me open pull requests",
    ("QUERY", "review_issue_query"): "Show me issue #42",
    ("QUERY", "set_default_repo"): "set my default repo to mediajunkie/piper-morgan-product",
    ("QUERY", "get_default_repo"): "what is my default repo?",
    ("QUERY", "set_timezone"): "set my timezone to Europe/Helsinki",
    ("QUERY", "forget_clear_preference"): "forget my clear preference",
    ("QUERY", "set_clear_preference_done"): "make clear mean mark it done",
    ("QUERY", "set_clear_preference_delete"): "make clear mean delete",
    ("QUERY", "set_clear_preference_ask"): "ask me each time when I clear",
    ("QUERY", "forget_handle_preference"): "forget my handle preference",
    ("QUERY", "set_handle_preference_done"): "make handle mean mark it done",
    ("QUERY", "set_handle_preference_delete"): "make handle mean delete",
    ("QUERY", "forget_take_care_of_preference"): "forget my take care of preference",
    ("QUERY", "set_take_care_of_preference_done"): "make take care of mean mark it done",
    ("QUERY", "set_take_care_of_preference_delete"): "make take care of mean delete",
    ("QUERY", "forget_reset_preference"): "forget my reset preference",
    ("QUERY", "set_reset_preference_done"): "make reset mean mark it done",
    ("QUERY", "set_reset_preference_delete"): "make reset mean delete",
    ("QUERY", "list_milestones_query"): "Show milestones",
    ("QUERY", "list_releases_query"): "Recent releases",
    ("QUERY", "list_labels_query"): "List labels",
    ("QUERY", "list_branches_query"): "Show branches",
    ("QUERY", "update_document_query"): "Update the project roadmap document",
    (
        "QUERY",
        "write_stakeholder_update",
    ): "Write a short update for the CEO on where we are with alpha testing",
    ("QUERY", "changes_query"): "What changed since yesterday?",
    ("QUERY", "attention_query"): "What needs my attention?",
    ("QUERY", "local_git_status_query"): "What branch are we on?",
    ("QUERY", "productivity_query"): "How productive was I this week?",
    ("QUERY", "session_activity_query"): "What did we create this session?",
    ("QUERY", "list_todos_query"): "Show me my todos",
    ("QUERY", "list_completed_todos"): "Show me completed todos",
    ("QUERY", "next_todo_query"): "What's my next todo?",
    ("QUERY", "list_reminders_query"): "What reminders do I have?",
    ("QUERY", "get_feature_info"): "Tell me more about the GitHub integration",
    ("EXECUTION", "complete_todo"): "Mark my first todo as done",
    ("EXECUTION", "create_todo"): "Add a todo to review the Q3 roadmap",
    # Issue 2776 (Arch 2026-12-22, mail 01MAF4SWX1FMXBPKEY3F9CJ280): the second phrase is
    # additive. A reminder ask whose clock time cannot be read is still this operation;
    # the handler checks the time and asks its own armed question. Without it the router
    # answered "none" and the floor model wrote a question nothing received.
    (
        "EXECUTION",
        "create_reminder",
    ): "Remind me tomorrow at 9am to follow up with Sam / Remind me to send the invoice at 31:75",
    # The four below are mapper-path phrasings (probe-verified pre_classify → None):
    # this cohort is reached via LLM → ActionMapper, not the pre-classifier, so the
    # examples deliberately DON'T pre-classify ("delete/get rid of … todo" phrasings
    # trip portfolio/manage_portfolio — hence "scrap").
    ("EXECUTION", "list_todos"): "Show me my open todos",
    ("EXECUTION", "next_todo"): "Pull up whichever todo you think comes next",
    ("EXECUTION", "delete_todo"): "Scrap the todo about renaming things",
    # 2026-10-14 (Lead; Arch's standing-member rule, decisions.log 10-13/10-14): the
    # ANALYSIS margin fix — an ADDITIVE example (the least-perturbing lever) for
    # the corpus row "let's analyze the risk here" (expects analyze_blockers), which
    # read CLARIFY 5/6 on main. Description unchanged. Rule 7: x6 vs same-minute
    # main + full corpus run before landing.
    (
        "ANALYSIS",
        "analyze_blockers",
    ): "What's blocking the milestone? / Let's analyze the risk here",
    # #1624: LLM-lane phrasing (pre_classify declines it — verified in the
    # forensics measurement 2026-08-15, so validate_registry_coverage's
    # pre-classifier sweep is a no-op for this row by construction).
    ("SYNTHESIS", "summarize_document"): "Summarize the document I uploaded",
}


# Routing descriptions for registry-only canonical operations (#1595 Phase 1b,
# Family-1 enrichment — Arch's registry-derived condition: the inversion
# router's grammar derives descriptions FROM registry metadata, never
# hand-written in the router). METADATA ONLY — nothing dispatches on this
# table; it changes what the constrained router's catalog SAYS about an
# operation, never what any handler does.
#
# Discipline (#1571/#1604): every line below describes what the HANDLER
# actually does, from its own code/docstring — never an invented capability
# claim. Evidence is cited per entry. Rail-registered operations don't need
# entries here (their WorkflowEntry.description already feeds the grammar);
# this table covers the ACTION_REGISTRY-only canonicals whose derived line was
# previously the uninformative "<category> action (<disposition>-handled)".
ACTION_DESCRIPTIONS: dict[tuple[str, str], str] = {
    # greeting: canonical_handlers._handle_conversation_query; pre_classifier
    # GREETING/FAREWELL/THANKS_PATTERNS (#1416 pleasantry-only precondition).
    # farewell/thanks: FLOOR-answered in practice — the action gate
    # (_requires_canonical_handler) admits CONVERSATION to the canonical
    # handler only for greeting, and ConversationHandler is greeting-only
    # since #1754 (dead branches deleted). The ACTION_REGISTRY disposition
    # rows for farewell/thanks were fixed to FLOOR in #1773 to match.
    ("CONVERSATION", "greeting"): ("Respond to a greeting when the message is only a pleasantry"),
    ("CONVERSATION", "farewell"): ("Respond to a goodbye when the message is only a pleasantry"),
    ("CONVERSATION", "thanks"): (
        "Acknowledge thanks when the message is only an expression of gratitude"
    ),
    # pre_classifier IDENTITY_PATTERNS ("who are you?", "what's your role?").
    ("IDENTITY", "get_identity"): (
        "Answer who-are-you / what-is-your-role questions about the assistant"
    ),
    # pre_classifier DISCOVERY_PATTERNS ("what can you do?").
    # #1606 (CXO 2026-10-01): "are you able to X?" / "can you X?" is a
    # capability QUESTION, not a request for X and not guidance — the
    # description names those forms so the constrained router does too.
    ("DISCOVERY", "get_capabilities"): (
        "Whether the assistant can do something — 'what can you do', 'can you "
        "X?', 'are you able to X?', 'do you support X?', 'help', 'what "
        "features / services / menu' — answered with the capability "
        "overview, never by doing X"
    ),
    # pre_classifier TRUST_PATTERNS ("how do you handle my data?").
    # #1595 read_floor (2026-10-02): the served router declined every TRUST
    # row (0/10) on the old one-line "data and privacy" text — the TRUST
    # patterns route relationship, limits and accountability questions too.
    ("TRUST", "explain_trust"): (
        "Questions about the working relationship with the assistant and its "
        "conduct — why it can't / won't / didn't do something, why it keeps "
        "asking, why it acted without asking, whether it trusts the user, how "
        "the two work together, and how it handles the user's data and "
        "privacy (NOT why it made or hedged a specific prior suggestion — that "
        "is explain_suggestion; NOT what it has learned about the user — that "
        "is pull_insights)"
    ),
    # pre_classifier MEMORY_PATTERNS ("what do you remember about me?").
    # #1595 read_floor (2026-10-02): widened from "what do you remember" to
    # the history / recall phrasings MEMORY_PATTERNS route (router 5/15).
    ("MEMORY", "get_memory"): (
        "What the assistant remembers or has stored about the user and past "
        "conversations — 'do you remember…', conversation history, past or "
        "previous chats, finding when something was said, how long its "
        "memory is"
    ),
    # #1030 INSIGHT-PULL: floor + InsightRepository enrichment (registry note above).
    ("MEMORY", "pull_insights"): (
        "Answer what-have-you-learned questions from accumulated insights "
        "about the user's patterns and work style"
    ),
    # canonical_handlers._handle_temporal_query ("what time is it?").
    ("TEMPORAL", "get_current_time"): "Answer current time and date questions",
    # #1877: FLOOR-answered on chat (#925 Phase 3). canonical_handlers
    # ._handle_status_query/._handle_status_report are unreachable from the
    # chat gate (not in can_handle()'s canonical_categories) but remain
    # live for the Slack/slash-command surface — the citation below names
    # them as that surface's handler, not chat's.
    ("STATUS", "get_project_status"): (
        "Answer project status questions (how a project is going, status reports)"
    ),
    # #1117 COMPLETION_HISTORY; floor answers history honestly (#925).
    ("STATUS", "check_completion_status"): (
        "Answer completion-history questions (when past work was completed)"
    ),
    # #1877: FLOOR-answered on chat (#925 Phase 3, same shape as STATUS
    # above). canonical_handlers._handle_priority_query is unreachable from
    # the chat gate but remains live for the Slack/slash-command surface.
    ("PRIORITY", "get_top_priority"): (
        "Answer what-should-I-work-on-first / top-priority questions"
    ),
    # canonical_handlers._handle_guidance_query: focus guidance PLUS
    # _detect_setup_request routing — set up / configure / connect for
    # integrations (github, slack, calendar, notion), projects, and
    # getting-started (#498, #814, #1547 _format_integration_setup_guidance).
    ("GUIDANCE", "get_contextual_guidance"): (
        "Contextual guidance and advice: how-do-I, what-now, next-steps, "
        "'what's the process for', recommendation/advice requests, how to "
        "approach a specific problem or bug, and getting-started questions; "
        "also requests to set up or configure projects (the onboarding "
        "walkthrough — NOT portfolio management) and to set up, configure, or "
        "connect integrations (GitHub, Slack, calendar, Notion) — the "
        "destination for connect-my-integration requests"
    ),
    # canonical_handlers._handle_portfolio_query (#675 PortfolioService wiring:
    # ARCHIVE/DELETE/RESTORE_PATTERNS + search/list/list_archived/add branches).
    ("PORTFOLIO", "manage_portfolio"): (
        "Manage the user's project portfolio: archive, restore, delete, "
        "search, add, and list projects (including archived-project listing)"
    ),
    # canonical_handlers._handle_repo_management (#862: link/unlink/list
    # repos for projects via RepositoryRepository).
    ("PORTFOLIO", "manage_repos"): (
        "Link, unlink, or list GitHub repositories for the user's projects"
    ),
    # #1595 Phase 3: the READ half of manage_repos (Arch's 2026-10-03 split).
    # canonical_handlers._handle_list_repos — hoisted from
    # _handle_repo_management's LIST branch, now the sole source of the
    # list response for both the legacy canonical dispatch and this rail op.
    ("PORTFOLIO", "list_repos"): (
        "List the GitHub repositories linked to a project (or all of the "
        "user's registered repositories if no project is named)"
    ),
    # #1595 Phase 3: the WRITE thirds of manage_portfolio (Arch's 2026-10-04
    # split, §2). canonical_handlers._handle_archive_project / _handle_
    # restore_project — hoisted from _handle_portfolio_query's ARCHIVE/
    # RESTORE branches, now the sole source of each response for both the
    # legacy canonical dispatch and these rail ops.
    ("PORTFOLIO", "archive_project"): (
        "Archive (soft-delete) a project by name — reversible via restore_project"
    ),
    ("PORTFOLIO", "restore_project"): (
        "Restore a previously archived project by name — reversible via archive_project"
    ),
    # canonical_handlers._handle_add_project (#1856: argument-consuming add —
    # creates the project in the SAME turn the utterance names it; asks once,
    # imperatively, only when the utterance carried no name).
    ("PORTFOLIO", "add_project"): (
        "Create a new project in the user's portfolio, optionally linking a "
        "named GitHub repo in the same utterance; asks once for a name if "
        "the utterance didn't carry one"
    ),
    # #1595 Phase 3: the READ fourth of manage_portfolio (Arch's 2026-10-04
    # split, §1). canonical_handlers._handle_search_projects — hoisted from
    # _handle_portfolio_query's SEARCH branch, now the sole source of the
    # response for both the legacy canonical dispatch and this rail op.
    ("PORTFOLIO", "search_projects"): ("Search the user's projects by a name substring"),
    # #1595 Phase 3: the WRITE third of manage_repos (Arch's 2026-10-03
    # split, §2). canonical_handlers._handle_link_repo — hoisted from
    # _handle_repo_management's LINK branch, now the sole source of the
    # link response for both the legacy canonical dispatch and this rail op.
    ("PORTFOLIO", "link_repo"): (
        "Link a GitHub repository (owner/repo) to a named project, "
        "creating the repository record if it doesn't exist yet"
    ),
    # #1926 / #1595 Phase 3: the DESTRUCTIVE third of manage_repos (CXO's
    # 2026-10-03 ruling, Arch's 2026-10-03 split, §2).
    # canonical_handlers._handle_unlink_repo — hoisted from
    # _handle_repo_management's UNLINK branch, now the sole source of the
    # unlink response for both the legacy canonical dispatch and this rail
    # op. Confirms first via the #1190 gate; the repository record itself
    # isn't touched.
    ("PORTFOLIO", "unlink_repo"): (
        "Unlink a GitHub repository from a project — confirms first; the "
        "repository record itself isn't touched"
    ),
    # canonical_handlers._handle_provenance_query (#1030 R4: turn_provenance
    # lookup → colleague-prose citation).
    ("PROVENANCE", "explain_suggestion"): (
        "Explain why the assistant made a prior suggestion (provenance of a " "recommendation)"
    ),
    # #1256: FLOOR drafts the prose for an outbound stakeholder update.
    ("QUERY", "write_stakeholder_update"): (
        "Draft an outbound stakeholder update on current progress for a named " "audience"
    ),
    # pre_classifier FEATURE_INFO_PATTERNS ("tell me more about the GitHub
    # integration"); FLOOR-handled.
    ("QUERY", "get_feature_info"): (
        "Provide details about a specific Piper feature or integration"
    ),
    # todo_handlers.handle_complete_todo / handle_create_todo /
    # handle_delete_todo (mapper-path cohort, Arch memo 2026-07-16 §A).
    ("EXECUTION", "complete_todo"): "Mark an existing todo as done",
    ("EXECUTION", "create_todo"): "Add a new todo to the user's list",
    ("EXECUTION", "delete_todo"): "Delete an existing todo from the user's list",
    # pre_classifier ANALYSIS_PATTERNS ("what's blocking the milestone?");
    # FLOOR-handled.
    # #1595 read_floor (2026-10-02): widened to the risk / obstacle phrasings
    # ANALYSIS_PATTERNS route (router 7/14).
    ("ANALYSIS", "analyze_blockers"): (
        "What is blocking, obstructing or putting at risk a milestone, "
        "release, sprint, plan or project — blockers, bottlenecks, obstacles "
        "and risks to analyze"
    ),
}


def get_disposition(category: str, action: str) -> ActionDisposition:
    """
    Look up the disposition for a (category, action) pair.

    Returns FLOOR as the safe default for unknown pairs — the floor
    can engage conversationally with anything. But unknown pairs
    are logged as warnings by the caller.
    """
    return ACTION_REGISTRY.get(
        (category.upper(), action),
        ActionDisposition.FLOOR,  # Safe default: floor handles the unknown
    )


def validate_registry_coverage() -> list[str]:
    """
    Validate that every pre-classifier action has a registry entry.

    Returns a list of missing (category, action) pairs. Empty list = all good.
    Called at startup and in tests.
    """
    from services.intent_service.pre_classifier import PreClassifier

    missing = []

    # Test each pattern group by running representative messages through pre_classify
    # This is more robust than inspecting pattern data structures directly
    test_messages = list(ACTION_EXAMPLES.values())

    for msg in test_messages:
        result = PreClassifier.pre_classify(msg)
        if result:
            key = (result.category.value.upper(), result.action)
            if key not in ACTION_REGISTRY:
                missing.append(f"{key[0]}/{key[1]}")

    return missing


# ============================================================================
# #1124 Phase 2 — Verb canonicalization (ADR-060 amendment; layer-then-migrate)
# ============================================================================
# Per the Architect ruling (2026-06-06, "layer-then-migrate"): the canonical
# action vocabulary is a small typed VERB enum (the *verb* dimension), kept
# separate from the `source_type` slot (the *source* dimension, in
# `intent.slots`). This block is strictly ADDITIVE — the (category, action)
# ACTION_REGISTRY keys above are UNCHANGED and still drive dispatch. The Verb
# enum + ACTION_TO_VERB bridge let the action-dispatch rail (#1124) and the
# Phase-3 boundary validator reason about verbs without remapping the registry.
# Legacy `_query`-suffixed actions are retired progressively post-#1124.
#
# Pattern-072 (6th application): typed enum + documented consumers (the rail +
# ACTION_TO_VERB) + register-time validation (validate_verb_coverage) + explicit
# default policy (unknown verb -> None -> caller floors, per ADR-060).


class Verb(Enum):
    """Canonical, closed verb vocabulary the classifier emits (verb dimension).

    Source of truth for the verb dimension. The classifier emits a Verb +
    populates `source_type`; handlers read source from `intent.slots`, never
    from the verb. Unknown verb -> floor (ADR-060 floor-default).
    """

    # ---- Conversation ----
    GREET = "greet"
    FAREWELL = "farewell"
    THANK = "thank"
    # ---- Retrieval / informational read ----
    GET = "get"  # retrieve a specific fact/value (identity, time, status, …)
    LIST = "list"  # enumerate a collection (issues, prs, todos, labels, …)
    EXPLAIN = "explain"  # explain reasoning/policy (trust, a suggestion)
    ANALYZE = "analyze"  # analytical synthesis (blockers)
    # ---- Management ----
    MANAGE = "manage"  # portfolio / repo management
    SET = "set"  # set a per-user preference/setting (default repo, …) (#1327)
    # ---- Object mutations ----
    CREATE = "create"  # create a new artifact (issue, …) (#1412)
    CLOSE = "close"
    REOPEN = "reopen"
    COMMENT = "comment"
    UPDATE = "update"
    COMPLETE = "complete"
    DELETE = "delete"  # forward-guard cohort (delete_todo) — Arch memo 2026-07-16 §A
    ARCHIVE = "archive"  # #1595 Phase 3: archive_project — reversible soft-delete
    RESTORE = "restore"  # #1595 Phase 3: restore_project — archive_project's inverse
    LINK = "link"  # #1595 Phase 3: link_repo — the WRITE third of manage_repos
    UNLINK = "unlink"  # #1926/#1595 Phase 3: unlink_repo — the DESTRUCTIVE third of manage_repos
    # ---- Cohort verbs awaiting Phase-5 migration ----
    # No legacy action maps to these yet; the #1124 cohort registers handlers
    # against these typed verbs instead of improvising collapsed names like
    # `summarize_github_issue`. SUMMARIZE is the subject of SUMMARIZE-TAXONOMY.
    SUMMARIZE = "summarize"
    PRIORITIZE = "prioritize"
    COMPOSE = "compose"  # #1256: outbound content composition (stakeholder updates)


# Bridge: every existing ACTION_REGISTRY action -> its canonical Verb.
# Phase-2 baseline; per-action verb assignment is refined in Phase 4
# (classifier-prompt canonicalization) + SUMMARIZE-TAXONOMY. Because nothing
# dispatches on Verb yet (the registry keys still drive dispatch), refining a
# mapping here carries zero runtime risk. Keyed by action string (globally
# unique across the registry).
ACTION_TO_VERB: dict[str, Verb] = {
    "greeting": Verb.GREET,
    "farewell": Verb.FAREWELL,
    "thanks": Verb.THANK,
    "get_identity": Verb.GET,
    "get_capabilities": Verb.GET,
    "explain_trust": Verb.EXPLAIN,
    "get_memory": Verb.GET,
    "pull_insights": Verb.GET,
    "get_current_time": Verb.GET,
    "get_project_status": Verb.GET,
    "check_completion_status": Verb.GET,  # #1433/F24
    "local_git_status_query": Verb.GET,  # #1433/F24
    "get_top_priority": Verb.GET,
    "get_contextual_guidance": Verb.GET,
    "manage_portfolio": Verb.MANAGE,
    "manage_repos": Verb.MANAGE,
    "list_repos": Verb.LIST,  # #1595 Phase 3: READ half of manage_repos
    "archive_project": Verb.ARCHIVE,  # #1595 Phase 3: WRITE third of manage_portfolio
    "restore_project": Verb.RESTORE,  # #1595 Phase 3: WRITE third of manage_portfolio
    "add_project": Verb.CREATE,  # #1595 Phase 3: WRITE third of manage_portfolio (terminal effect creates the Project)
    "search_projects": Verb.LIST,  # #1595 Phase 3: READ fourth of manage_portfolio (enumerates matches, same verb as list_repos)
    "link_repo": Verb.LINK,  # #1595 Phase 3: WRITE third of manage_repos
    "unlink_repo": Verb.UNLINK,  # #1926/#1595 Phase 3: DESTRUCTIVE third of manage_repos
    "explain_suggestion": Verb.EXPLAIN,
    "meeting_time": Verb.GET,
    "recurring_meetings": Verb.GET,
    "week_calendar": Verb.GET,
    "shipped_query": Verb.GET,
    "stale_prs_query": Verb.GET,
    "close_issue_query": Verb.CLOSE,
    "reopen_issue_query": Verb.REOPEN,
    "comment_issue_query": Verb.COMMENT,
    "update_issue": Verb.UPDATE,
    "create_issue": Verb.CREATE,
    "list_issues_query": Verb.LIST,
    "list_prs_query": Verb.LIST,
    "review_issue_query": Verb.GET,
    "set_default_repo": Verb.SET,  # RECONNECT #1327
    "get_default_repo": Verb.GET,  # RECONNECT #1327 build #2
    "set_timezone": Verb.SET,  # #1876
    "forget_clear_preference": Verb.SET,  # #955
    "set_clear_preference_done": Verb.SET,  # #955
    "set_clear_preference_delete": Verb.SET,  # #955
    "set_clear_preference_ask": Verb.SET,  # #955 (forget, Arch 08:16)
    "forget_handle_preference": Verb.SET,  # #955 per-verb (Arch 13:20/13:21)
    "set_handle_preference_done": Verb.SET,  # #955 per-verb (Arch 13:20/13:21)
    "set_handle_preference_delete": Verb.SET,  # #955 per-verb (Arch 13:20/13:21)
    "forget_take_care_of_preference": Verb.SET,  # #955 per-verb (Arch 13:20/13:21)
    "set_take_care_of_preference_done": Verb.SET,  # #955 per-verb (Arch 13:20/13:21)
    "set_take_care_of_preference_delete": Verb.SET,  # #955 per-verb (Arch 13:20/13:21)
    "forget_reset_preference": Verb.SET,  # #955 per-verb (Arch 13:20/13:21)
    "set_reset_preference_done": Verb.SET,  # #955 per-verb (Arch 13:20/13:21)
    "set_reset_preference_delete": Verb.SET,  # #955 per-verb (Arch 13:20/13:21)
    "list_milestones_query": Verb.LIST,
    "list_releases_query": Verb.LIST,
    "list_labels_query": Verb.LIST,
    "list_branches_query": Verb.LIST,
    "update_document_query": Verb.UPDATE,
    "write_stakeholder_update": Verb.COMPOSE,
    "changes_query": Verb.GET,
    "attention_query": Verb.GET,
    "productivity_query": Verb.GET,
    "session_activity_query": Verb.GET,
    "list_todos_query": Verb.LIST,
    "list_completed_todos": Verb.LIST,
    "list_reminders_query": Verb.LIST,
    "next_todo_query": Verb.GET,
    "get_feature_info": Verb.GET,
    "complete_todo": Verb.COMPLETE,
    "create_todo": Verb.CREATE,
    "create_reminder": Verb.CREATE,
    "list_todos": Verb.LIST,
    "next_todo": Verb.GET,
    "delete_todo": Verb.DELETE,
    "analyze_blockers": Verb.ANALYZE,
    "summarize_document": Verb.SUMMARIZE,  # #1624: first SUMMARIZE registry action
}


def get_verb(action: str) -> Optional[Verb]:
    """Return the canonical Verb for a pre-classifier action, or None.

    None means "no registered verb" -> the caller floors (ADR-060 floor-default),
    exactly as get_disposition() defaults an unknown (category, action) to FLOOR.
    """
    return ACTION_TO_VERB.get(action)


def validate_verb_coverage() -> list[str]:
    """Every (category, action) in ACTION_REGISTRY must map to a canonical Verb.

    Returns a list of "category/action" strings with no Verb mapping. Empty list
    = full coverage. Parallel to validate_registry_coverage(); enforced via the
    test suite (and available as a startup gate) so a new registry action without
    a verb fails loudly rather than silently improvising (methodology-30
    consumer-trace; #1124 Phase 2).
    """
    missing = []
    for category, action in ACTION_REGISTRY:
        if action not in ACTION_TO_VERB:
            missing.append(f"{category}/{action}")
    return missing


# ============================================================================
# #1124 Phase 4 — verb→legacy-action transition shim (Arch-ratified 2026-06-07)
# ============================================================================
# Phase 4 flips the LLM-classifier prompt to emit a canonical Verb + source_type
# instead of an improvised action name. This shim translates that back to the
# legacy action string the existing consumers already branch on, so they keep
# working unchanged during the migration (Q2 ratified: big-bang prompt +
# shim-then-migrate consumers; migrate one commit at a time, retire the shim last).
#
# SCOPE (grounded in the classifier flow): `classify()` SHORT-CIRCUITS on the
# pre-classifier (`classifier.py`: pre_classify → return *before* the LLM). So the
# 40 registry actions in ACTION_TO_VERB are pre-classifier-emitted and NEVER reach
# the verb-emitting LLM prompt — they do NOT need the shim. The shim covers only
# the LLM-fallback long-tail (the formerly-improvised actions, e.g. `summarize`,
# `prioritize`). Its COMPLETE table is therefore DATA-DRIVEN: seeded below with
# the high-confidence #1124 cohort targets + (defensively) the registry-backed
# mutation verbs, and grown from the Phase-3 `action_verb_unregistered` stream
# (which verbs/source_types the LLM actually emits) as the prompt flip lands —
# AND extended with verbs the current enum doesn't yet cover (e.g. SEARCH/CREATE).
# Unknown (verb, source_type) → None → caller floors (ADR-060 floor-default).

_VERB_SOURCE_TO_ACTION: dict[tuple["Verb", Optional[str]], str] = {
    # #1124 cohort canonicalization targets — the improvised names this replaces.
    # source_type flows separately into intent.context for the handler to read.
    #
    # SUMMARIZE-TAXONOMY (#1158, resolved 2026-06-09) + #1624 (2026-08-16):
    # per PPM's ruling a summary's OUTPUT is always conversational; sources
    # branch. (SUMMARIZE, github_issue/commit_range/text/conversation/None)
    # stays UNMAPPED → the shim returns None → intent.action keeps the LLM's
    # free-form action → SYNTHESIS category routing → #1187 fetch-augmentation
    # → floor (canonical fixtures #38/#47 assert `floor` for those summaries).
    # The ONE mapped cell is the uploaded-document source: #1624 finished the
    # #1187-deferred document branch by pointing it at the rail-registered
    # summarize_document entry (workflow_entries.run_summarize_document_workflow),
    # which calls the SAME handle_summarize_document the REST route uses — this
    # is exactly the "re-add a mapping here only when a handler exists to point
    # it at" condition the previous revision of this comment recorded.
    (Verb.SUMMARIZE, "document"): "summarize_document",
    (Verb.PRIORITIZE, None): "prioritize",
    # Registry-backed mutation verbs — defensive: if the LLM-fallback ever emits
    # one, map to the canonical `_query` action the consumers + ACTION_TO_VERB use.
    (Verb.CLOSE, None): "close_issue_query",
    (Verb.REOPEN, None): "reopen_issue_query",
    (Verb.COMMENT, None): "comment_issue_query",
    (Verb.UPDATE, None): "update_document_query",
    # #2113 (PA's canonical run on 54a5ba990f, Q58): "Update issue #123" on an
    # account with GitHub bound answered with the Notion document-update line.
    # The classifier emits verb=update with source_type github_issue (the
    # prompt's own vocabulary) and the source-agnostic cell above sent it to the
    # document path. An explicit source cell for issues points at the rail-
    # registered update_issue handler, which slot-fills the field or asks.
    (Verb.UPDATE, "github_issue"): "update_issue",
    (Verb.COMPLETE, None): "complete_todo",
    # 1527 (v70 live, 2026-09-08): the classifier DOES emit the canonical
    # DELETE verb for todo-domain deletes — PM's "delete my hydrate reminder"
    # emitted verb=delete, source_type=reminder, action=delete_reminder
    # (captured verbatim from the live LLM). With no DELETE cell the shim
    # returned None, the free-form action survived, and the turn fell past
    # the rail to the generic unwired-write decline. Todo-domain sources
    # canonicalize to the rail-registered delete_todo entry (#1666 family;
    # round-trips: get_verb("delete_todo") == Verb.DELETE). Deliberately NO
    # (DELETE, None) cell: a delete aimed at a non-todo object (file,
    # document, issue) must NOT canonicalize to a todo delete — unknown
    # sources keep the free-form action, now caught by the rail's
    # delete_reminder/remove_reminder/cancel_reminder alias keys or the
    # honest-decline default.
    (Verb.DELETE, "reminder"): "delete_todo",
    (Verb.DELETE, "todo"): "delete_todo",
    (Verb.DELETE, "task"): "delete_todo",
}


# #1124 Phase 4 RE-LANDED 2026-08-02 (#1432 condition ii discharged): the live
# consumer is now services/intent_service/classifier.py::_classify_with_reasoning
# (prompt emits verb+source_type; this shim canonicalizes at the parse boundary).
# Historical reference impl (deleted PM-034 classifier): fba6452f0.
def verb_sourcetype_to_legacy_action(
    verb: "Verb", source_type: Optional[str] = None
) -> Optional[str]:
    """Phase 4 transition shim: (verb, source_type) → legacy action string, or None.

    Tries an exact (verb, source_type) match first, then the source-agnostic
    (verb, None) entry — most verbs map to one legacy action regardless of source
    (the handler reads source_type from intent.context separately). None means no
    mapping → the caller floors (ADR-060 floor-default), exactly as get_disposition
    and get_verb default the unknown case.

    The table is seeded with the high-confidence #1124 cohort + mutation verbs and
    grows data-driven from the Phase-3 observability stream as the prompt flip
    lands (see the block comment above for scope). #1124 Phase 4.
    """
    if (verb, source_type) in _VERB_SOURCE_TO_ACTION:
        return _VERB_SOURCE_TO_ACTION[(verb, source_type)]
    return _VERB_SOURCE_TO_ACTION.get((verb, None))
