"""
Workflow Dispatcher — registry-based routing for offer acceptance.

ADR-059: Replaces the if/elif switch in soft offer acceptance with a
registry lookup. New workflow types are added by registering an entry,
not modifying a switch statement.

Design principle (from OpenClaw Gateway pattern): this is dumb plumbing.
Maps workflow_type → entry_point. No business logic in the dispatch layer.
Unknown workflow types route to the conversational floor (safe default).

Issue #922: Fixes dead-end acceptances where workflow types were added
to the offer map but never wired to real handlers.
"""

from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Coroutine, Dict, Optional

import structlog

from services.shared_types import EffectClass, Outwardness

logger = structlog.get_logger(__name__)


# ─── #1667 flip groups — the inversion flip UNIT (Lead decision 2026-08-20) ──
# The measurement that forced this: 70 of 93 rail READ keys have NO
# ACTION_REGISTRY category, so a flip flag keyed on registry categories
# addressed 23 of 93 READ operations and silently covered nothing for the rest.
# The thing being flipped is *routing for an operation*, and the operation's
# identity lives HERE, on the rail — so the flip unit is declared here too
# (the #1509 precedent: declare on the entry, derive everything else).
#
# The vocabulary is CLOSED and validated at construction (see
# WorkflowEntry.__post_init__). A typo'd group would otherwise be doubly
# silent: the op becomes unaddressable by any wave AND the flag token that
# names the intended group matches nothing. Adding a wave-2 group means
# editing this set — the deliberate opt-in the decision asked for.
#
#   read_status    — status / listing / identity reads. The zero-armed-state
#                    class: the answer needs no referent resolution and no
#                    temporal-expression parsing. Lowest risk, highest volume.
#   read_referent  — reads that resolve a referent (an issue/PR/document/repo
#                    the user named or implied), plus the analysis family.
#                    This is the group that exercises the snapshot's recent-
#                    referent fields.
#   read_synthesis — the summarize/generate family: output is generated prose
#                    over source material, nothing is written anywhere.
#   read_temporal  — reads whose answer is a time window the user expressed
#                    or implied: what changed since X, my week, meeting load,
#                    recurring meetings. Held out of wave 1 because time faces
#                    were unowned (kickoff §2.2 puts the temporal class last
#                    among queries, pending the clock work); #1887 (2026-09-24)
#                    gave the product one timezone resolver, which is what
#                    changed — wave 2 (Lead decision, #1595 epic-0 scope doc,
#                    2026-09-25).
#   read_strategic — reads that produce a plan, a priority ordering, a
#                    pattern, or generated content over the user's own
#                    material (strategic_planning/create_plan, prioritize/
#                    set_priorities, learn_pattern/detect_pattern,
#                    generate_content/create_content). Deliberately not
#                    folded into wave 1's three classes when #1667 built
#                    them — grouping them then would have redefined what
#                    those names mean (each op's own entry comment says so).
#                    They get their own group now, wave 3 (#1595 epic-0 scope
#                    doc, 2026-09-25), so the ungrouped READ list reaches
#                    zero — the honest "reads done" line for epic 0. Nothing
#                    is written anywhere by any of these four ops; each was
#                    re-verified READ before grouping (flip_group is
#                    unconstructible on a non-READ entry).
#
# Ops with NO group are unaddressable by any WAVE flip, by design, until
# someone assigns one. `scripts/inversion_phase2_gate.py --audit` lists them
# by name with denominators so "unassigned" is never a silent remainder.
# read_floor (#1595 Phase 3, Arch's ruling 2026-10-02): FLOOR-disposition ops
# whose only surface-1 path was a pattern list the gate found LOAD-BEARING
# because the LLM classifier never produces their category (DISCOVERY /
# TRUST / MEMORY: 0 of 620 probe samples) while the Inversion router names
# them correctly (DISCOVERY 18/19). Each member is a rail ADAPTER around the
# existing floor (`_handle_floor_with_context`), never a disposition change;
# membership is EXPLICIT and starts with the measured ops — never "every
# FLOOR op" (IDENTITY / CONVERSATION / STATUS / PRIORITY / GUIDANCE route
# fine today and are not in it).
# read_floor_2 (#1595 Phase 3 wave 2, Arch's ruling 2026-10-03, rule-arch-to-
# lead-cc-cxo-exec-phase3-rail-shapes-...-2026-10-03.md): a SECOND, separate
# FLOOR-adapter group — not a widening of read_floor — because read_floor is
# already LIVE on alpha; adding members to it would make them live on the
# next deploy with no PM token. Members: `get_feature_info` (QUERY),
# `check_completion_status` (STATUS), `write_stakeholder_update` (QUERY,
# verb COMPOSE — verified its floor path persists nothing, see the entry's
# own comment in workflow_entries.py), and `get_identity` (IDENTITY — the
# deletion gate's own `--list IDENTITY_PATTERNS` run does NOT credit its
# row via surface-2 evidence: no WorkflowEntry exists yet and no probe
# covers "who are you?", so it stays a live behaviour change, not a
# same-destination deletion). Same adapter shape as read_floor (one factory,
# explicit membership, Phase-2-gated, NOT flipped).
# read_canonical (#1595 Phase 3, Arch's ruling 2026-10-03, section 3: "Two
# 'CANONICAL writes' are reads"): READ rail adapters for two CANONICAL-
# disposition ops whose verb only LOOKS like a write — `explain_suggestion`
# (PROVENANCE, verb EXPLAIN) and `get_contextual_guidance` (GUIDANCE, verb
# GET). Each entry wraps the EXISTING canonical handler
# (CanonicalHandlers._handle_provenance_query / _handle_guidance_query),
# the same get_current_time precedent as read_temporal above — a routing
# adapter, never a disposition change; ACTION_REGISTRY stays CANONICAL for
# both. Explicit per-op membership in this NAMED group, never a raw
# category token: GUIDANCE is a WHOLE category
# (CanonicalHandlers.can_handle claims it unconditionally), so a bare
# "GUIDANCE" flip token would be a category-wide live change with no
# individual-op review. Each handler was read end to end before grouping
# (workflow_entries.py, this group's own comment carries the file:line
# citations) and confirmed READ: no DB write, no external write, no
# persisted state change in either call graph.
# read_portfolio (#1595 Phase 3, Arch's ruling 2026-10-03, section 2:
# manage_repos splits into list [READ] / link [WRITE] / unlink
# [DESTRUCTIVE] by effect class). This group held the LIST half only —
# `list_repos` — until 2026-10-04 (Arch's ruling, same file §1), which
# added `search_projects` — the READ fourth of manage_portfolio's OWN
# split (a different CANONICAL action, same PORTFOLIO category) — to
# THIS group rather than a new one ("reuse the LIVE QUERY entry [for the
# active list] and add search_projects to read_portfolio, with no
# re-home"). Same get_current_time precedent as read_canonical above: a
# routing adapter around the EXISTING canonical handler
# (CanonicalHandlers._handle_list_repos / _handle_search_projects,
# hoisted from _handle_repo_management's LIST branch and
# _handle_portfolio_query's SEARCH branch respectively), never a
# disposition change — ACTION_REGISTRY stays CANONICAL (PORTFOLIO is a
# WHOLE category CanonicalHandlers.can_handle claims unconditionally,
# same as TEMPORAL/GUIDANCE/PROVENANCE, verified via
# test_registry_disposition_matches_live_runtime's oracle). The future
# link (WRITE) and unlink (DESTRUCTIVE) manage_repos ops, and
# manage_portfolio's active-list READ (`list_projects`, deliberately left
# on its existing QUERY-category rail key, not re-homed), are NOT members
# of this group — explicit named membership, same discipline as
# read_canonical's GUIDANCE note above. Widening an EXISTING live
# flip_group (vs. opening a new one) means its PM token must be re-sent
# naming both members before it is flipped — the prior token's gate
# evidence covered list_repos alone.
FLIP_GROUPS: frozenset[str] = frozenset(
    {
        "read_status",
        "read_referent",
        "read_synthesis",
        "read_temporal",
        "read_strategic",
        "read_portfolio",
        "read_floor",
        "read_floor_2",
        "read_canonical",
    }
)


# ─── #1677 named-WRITE flip allowlist (Arch ruling 2026-08-25; PM chose this ──
# option 2026-08-28) — the ONE way a non-READ operation may route via the
# inversion, and it is a NAMED LIST, never a class-wide relaxation.
#
# Why not just relax the guard to `READ or WRITE`: the effect guard caught
# something real. ACTION_REGISTRY files `create_issue` under QUERY (a rail-
# migration artifact, Arch's #1663 find), so a category flag alone is not a
# READ guarantee — the guard reads the entry's TRUE EffectClass and refuses.
# Relaxing the class removes that protection for every future write at once.
# An allowlist keeps it for all of them and spends it on exactly the ops
# someone has looked at.
#
# ⚠️ ADDING AN ENTRY IS NOT A CONFIG CHANGE. Every name below must have had
# ALL THREE of Arch's conditions RE-RUN — not cited from a previous memo:
#
#   1. CONFIRMED REGISTERED on the #1124 action-dispatch rail
#      (`get_action_workflows()[name]` exists, `action_triggered=True`).
#      An unregistered op never reaches the rail at all, so "it's fine, the
#      rail gates it" would be vacuous.
#   2. CONFIRMED the declared EffectClass is CORRECT by READING THE HANDLER'S
#      BEHAVIOR — never a docstring, a name, or a previous reviewer's claim.
#      The whole point of the guard is catching an operation that LIES about
#      its own class; an allowlist entry taken on trust re-opens that hole.
#   3. CONFIRMED it reaches `consent_gate.evaluate_consent` on the shared
#      rail (`entry.needs_consent` derives True and the rail's consent block
#      actually evaluates it) — i.e. the write is COVERED, not merely
#      uncontroversial. "Nothing evaluated it" and "something evaluated it
#      and proceeded" are indistinguishable from a transcript (m-44); only
#      the second one licenses a flip.
#
# Both enforcement points consult THIS constant — `flip_write_allowed()`
# below is used by `WorkflowEntry.__post_init__` (structural) and by
# `inversion_live`'s dispatch check (runtime). They move together on purpose:
# relaxing one and not the other leaves a gap between what is checked and
# what is enforced (Arch, verbatim).
#
#   create_todo — verified 2026-08-28 for #1677 (all three re-run, evidence in
#                 the #1677 commit message and tests/…/test_inversion_write_
#                 allowlist_1677.py). Registered by #1685 (WRITE, PRIVATE,
#                 action_triggered); `todo_handlers.handle_create_todo`
#                 persists one row via `todo_service.create_todo` and deletes
#                 nothing → WRITE, never DESTRUCTIVE; `needs_consent` derives
#                 True and the rail evaluates it (PRIVATE x WRITE x execute
#                 framing = PROCEED, so evaluation without ceremony).
#   create_reminder — verified 2026-09-25 for #1595 unit 3 (all three re-run,
#                 not cited from create_todo's or #1560's ruling; evidence in
#                 the entry's own comment in workflow_entries.py and tests/…/
#                 test_inversion_write_allowlist_create_reminder_1559.py — the
#                 corpus row this closes). Registered by #1560 (WRITE, PRIVATE,
#                 action_triggered; alias family create_reminder/set_reminder/
#                 add_reminder, all canonicalizing to "create_reminder" —
#                 matches this key); `todo_handlers.handle_create_reminder`
#                 (todo_handlers.py:530-656) persists one row via
#                 `todo_service.create_todo` at line 624 and deletes nothing →
#                 WRITE, never DESTRUCTIVE; `needs_consent` derives True and
#                 the SAME entry-agnostic rail block create_todo uses
#                 (intent_service.py ~L2894-2937) evaluates it (PRIVATE x
#                 WRITE x execute framing = PROCEED). No flip_group — carries
#                 registry category EXECUTION, so flipping that category
#                 sweeps this write in too, same consequence as create_todo.
#   delete_todo — verified 2026-09-25 for #1595 unit 3b (Arch's Q1 floor
#                 ruling, 2026-09-25: "WRITE" was never a ceiling — a
#                 DESTRUCTIVE op may enter this allowlist, individually
#                 verified, exactly like a WRITE). The first DESTRUCTIVE
#                 entry on this list; all three of Arch's conditions RE-RUN
#                 (not cited from #1666's or #1677's ruling), plus Arch's
#                 ONE ADDITIONAL build-time condition for a DESTRUCTIVE
#                 flip: the rendered confirm prompt under the inversion
#                 path must pull its identifying detail from the SAME
#                 slot-extraction path the legacy dispatch uses — proven in
#                 tests/…/test_inversion_write_allowlist_delete_todo_1606.py
#                 (provenance-equality class). This is the operation the
#                 live router actually draws for #1606's corpus phrasing
#                 ("please clear the reminders except for 'Review the PR'"
#                 → `delete_todo` @0.9, and "delete my hydrate reminder" →
#                 `delete_todo` @0.9 — 2026-09-25 shadow score).
#                 1. registered — get_action_workflows()["delete_todo"]
#                    exists, action_triggered=True (delete_todo_entry,
#                    #1666). Alias family (ActionMapper): delete_todo /
#                    remove_todo / cancel_todo / delete_reminder /
#                    remove_reminder / cancel_reminder, all canonicalizing
#                    to "delete_todo" — the ACTION_REGISTRY name
#                    (EXECUTION, action_registry.py:202/390) and the name
#                    derive_routing_grammar() emits as canonical. The
#                    allowlist key below is "delete_todo" — the registry
#                    canonical, not an alias.
#                 2. effect correct BY BEHAVIOR — todo_handlers.py's
#                    handle_delete_todo calls
#                    `self.todo_service.delete_todo(todo_id=…, user_id=…)`
#                    on BOTH its confirmed-binding leg (line ~964) and its
#                    legacy positional leg (line ~1002): the row is GONE, no
#                    recovery path. DESTRUCTIVE, not WRITE, not READ.
#                 3. reaches consent AND confirm — needs_consent derives
#                    True (DESTRUCTIVE >= WRITE) and needs_confirm ALSO
#                    derives True (== DESTRUCTIVE); the SAME entry-agnostic
#                    #1190 gate (intent_service.py process_intent, the
#                    consent block feeding build_todo_delete_confirmation)
#                    evaluates it identically regardless of which router
#                    produced the Intent — `inversion_live.
#                    consult_inversion_live` REPLACES the classifier draw
#                    for this turn (the same `intent` variable flows into
#                    the rail below), it does not create a parallel
#                    dispatch path. A flipped delete_todo turn therefore
#                    ARMS THE SAME TITLE-BOUND CONFIRM a legacy-classified
#                    one does — never an unconfirmed delete.
#                 No flip_group — carries registry category EXECUTION, so
#                 (as with create_todo/create_reminder) flipping that
#                 category sweeps this write in too.
#   set_default_repo — verified 2026-09-27 for #1595 unit 3c (for #1606's
#                 set-default-repo half). All three conditions RE-RUN (not
#                 cited from #1327's original ruling), evidence in the
#                 entry's own comment in workflow_entries.py and
#                 tests/…/test_inversion_write_allowlist_set_default_repo_
#                 1606.py. Registered by #1327 (WRITE, PRIVATE,
#                 action_triggered; no alias family — the only rail key
#                 that canonicalizes to it is its own name);
#                 `_handle_set_default_repo` (intent_service.py
#                 ~L7305-7406) calls `ConnectorConfigService.
#                 set_default_repo`, which upserts one key
#                 (`default_repository`) into the owner's github config
#                 blob, preserving other keys, and deletes nothing → WRITE,
#                 never DESTRUCTIVE; `needs_consent` derives True and the
#                 SAME entry-agnostic rail block the other three named
#                 writes use evaluates it (PRIVATE x WRITE x execute framing
#                 = PROCEED). ⚠️ No flip_group — but UNLIKE the other three,
#                 this entry's ACTION_REGISTRY category is QUERY, not
#                 EXECUTION (action_registry.py:150), so naming the raw
#                 category token `QUERY` — flip-1's own original, broadest
#                 unit — sweeps this write in too, not only the operation
#                 name. The read_* wave groups never sweep a write (no
#                 write carries a flip_group); only the raw category-name
#                 surface does, for whichever category an allowlisted op
#                 happens to be filed under.
#   complete_todo — verified 2026-10-04 for #1595 Phase 3 (Arch's ruling,
#                 2026-10-03, §4: "rail entry + allowlist, three conditions
#                 ... decide WRITE vs DESTRUCTIVE from the handler"). All
#                 three conditions RE-RUN (not cited from any prior ruling);
#                 full evidence in the entry's own comment in
#                 workflow_entries.py. Registered THIS unit (WRITE, PRIVATE,
#                 action_triggered; alias family finish_todo / mark_complete
#                 / mark_done, all canonicalizing to "complete_todo" —
#                 action_mapper.py:93-96 — matches the registry canonical,
#                 action_registry.py:210/437); `todo_handlers.
#                 handle_complete_todo` (todo_handlers.py:1102) calls
#                 `self.todo_service.complete_todo(todo_id=…, user_id=…)` →
#                 `TodoManagementService.complete_todo` →
#                 `TodoRepository.complete_todo` (todo_repository.py:330-354),
#                 which sets status=COMPLETED / completed=True /
#                 completed_at=now() on the EXISTING row — nothing deleted,
#                 and `TodoRepository.reopen_todo` (:356-378) reverses the
#                 same three fields. Reversible status flip → WRITE, never
#                 DESTRUCTIVE. `needs_consent` derives True and the SAME
#                 entry-agnostic rail block the other named writes use
#                 evaluates it (PRIVATE x WRITE x execute framing = PROCEED).
#                 No flip_group — carries registry category EXECUTION, so (as
#                 with create_todo/create_reminder/delete_todo) flipping that
#                 category sweeps this write in too; this unit does not flip
#                 it (no live-category or flag change).
#   archive_project / restore_project / add_project — verified 2026-10-04 for
#                 #1595 Phase 3 (Arch's ruling, 2026-10-04, §2: manage_portfolio
#                 splits into list_projects [READ, BLOCKED on a naming
#                 collision — not built] / list_archived_projects [existing
#                 READ] / archive_project [WRITE] / restore_project [WRITE] /
#                 add_project [WRITE]). All three conditions RE-RUN per entry
#                 (not cited from any prior ruling); full evidence in each
#                 entry's own comment in workflow_entries.py.
#                 1. registered — get_action_workflows()["archive_project"],
#                    ["restore_project"], ["add_project"] all exist,
#                    action_triggered=True (this unit's three new entries, no
#                    alias families — each is a single, alias-free key, same
#                    shape as set_default_repo).
#                 2. effect correct BY BEHAVIOR —
#                    `CanonicalHandlers._handle_archive_project` calls
#                    `PortfolioService.archive_project`
#                    (portfolio_service.py:269-273), which sets
#                    `is_archived=True` on the EXISTING row — an UPDATE,
#                    nothing deleted; `_handle_restore_project` /
#                    `PortfolioService.restore_project`
#                    (portfolio_service.py:328-331) sets `is_archived=False`,
#                    the exact inverse. `_handle_add_project` /
#                    `ProjectRepository.create` persists ONE new row; its
#                    no-name/already-asked turns only transition
#                    `PortfolioOnboardingManager` session state (ephemeral
#                    conversation state, not a domain-table write — Arch's
#                    ruling §2 question 2). All three: reversible or
#                    additive, never DESTRUCTIVE.
#                 3. reaches consent — `needs_consent` derives True (WRITE)
#                    for all three, and the SAME entry-agnostic rail block
#                    create_todo/create_reminder/delete_todo/complete_todo use
#                    (intent_service.py `_dispatch_action_rail`) evaluates
#                    each one via `consent_gate.evaluate_consent` (PRIVATE x
#                    WRITE x execute framing = PROCEED — "archive"/"restore"
#                    added to `collaboration_gate._EXECUTE_RE` THIS unit;
#                    "add" was already covered).
#                 No flip_group on any of the three — all carry registry
#                 category PORTFOLIO (CANONICAL-disposition, same as
#                 list_repos directly above), so flipping that category
#                 could never sweep a write in by construction (PORTFOLIO is
#                 claimed whole by `canonical_handlers.can_handle()` before
#                 the rail is ever reached — there is no live PORTFOLIO flip
#                 token for these to ride). This unit does not flip any of
#                 them (no live-category or flag change). #1920 cross-family
#                 note: all three carry registry category PORTFOLIO, which
#                 DIFFERS from the reminder/todo carriers' own EXECUTION
#                 family — so (unlike complete_todo/delete_todo, same-family
#                 declines) a router-named archive_project/restore_project/
#                 add_project now becomes ELIGIBLE to cross-family-release an
#                 armed EXECUTION carrier turn (Arch's intended consequence
#                 of the split; pinned in
#                 test_inversion_cross_family_release_1920.py).
#   link_repo — verified 2026-10-04 for #1595 Phase 3 (Arch's ruling,
#                 2026-10-03, §2: manage_repos splits into list_repos [READ,
#                 built 2026-10-04] / link_repo [WRITE, THIS entry] / unlink
#                 [DESTRUCTIVE, separate unit — not built here]). All three
#                 conditions RE-RUN (not cited from any prior ruling); full
#                 evidence in the entry's own comment in workflow_entries.py.
#                 1. registered — get_action_workflows()["link_repo"] exists,
#                    action_triggered=True (this unit's new entry, no alias
#                    family — the only rail key that canonicalizes to it is
#                    its own name, same shape as set_default_repo/
#                    archive_project/restore_project/add_project).
#                 2. effect correct BY BEHAVIOR —
#                    `CanonicalHandlers._handle_link_repo` calls
#                    `RepositoryRepository.link_to_project`
#                    (repositories.py:946-964), which INSERTS one new
#                    ProjectRepositoryLinkDB row — additive, nothing
#                    deleted, nothing overwritten. A soft-validated repo
#                    CREATE (`create_repository`, #867) may also run first
#                    when the repo isn't already registered — also
#                    additive. WRITE, never DESTRUCTIVE.
#                 3. reaches consent — `needs_consent` derives True (WRITE)
#                    and the SAME entry-agnostic rail block
#                    create_todo/create_reminder/delete_todo/complete_todo/
#                    archive_project/restore_project/add_project use
#                    (intent_service.py `_dispatch_action_rail`) evaluates
#                    it via `consent_gate.evaluate_consent` (PRIVATE x
#                    WRITE x execute framing = PROCEED — "link" added to
#                    `collaboration_gate._EXECUTE_RE` THIS unit).
#                 No flip_group — carries registry category PORTFOLIO
#                 (CANONICAL-disposition, same as the three portfolio
#                 writes directly above), so flipping that category could
#                 never sweep a write in by construction (PORTFOLIO is
#                 claimed whole by `canonical_handlers.can_handle()` before
#                 the rail is ever reached — there is no live PORTFOLIO
#                 flip token for this to ride). This unit does not flip it
#                 (no live-category or flag change). #1920 cross-family
#                 note: carries registry category PORTFOLIO, DIFFERENT from
#                 the reminder/todo carriers' own EXECUTION family — so
#                 (same as archive_project/restore_project/add_project) a
#                 router-named link_repo turn is ELIGIBLE to cross-family-
#                 release an armed EXECUTION carrier, pinned alongside the
#                 other three in test_inversion_cross_family_release_1920.py.
#   unlink_repo — verified 2026-10-04 for #1926 / #1595 Phase 3 (CXO's
#                 2026-10-03 ruling on #1926, Arch's 2026-10-03 ruling §2:
#                 manage_repos splits into list_repos [READ, built
#                 2026-10-04] / link_repo [WRITE, built 2026-10-04, directly
#                 above] / unlink_repo [DESTRUCTIVE, THIS entry]). The
#                 SECOND DESTRUCTIVE entry on this list after delete_todo —
#                 all three of Arch's conditions RE-RUN (not cited from
#                 delete_todo's or link_repo's ruling), plus Arch's ONE
#                 ADDITIONAL build-time condition for a DESTRUCTIVE flip
#                 (first applied to delete_todo above): the rendered confirm
#                 prompt must pull its identifying detail from the SAME
#                 slot-extraction path the legacy dispatch uses — proven,
#                 not assumed, in tests/…/
#                 test_inversion_write_allowlist_unlink_repo_1926.py (both
#                 the confirm gate and the legacy UNLINK branch call
#                 CanonicalHandlers._resolve_unlink_repo_target, the SAME
#                 hoisted method).
#                 1. registered — get_action_workflows()["unlink_repo"]
#                    exists, action_triggered=True (unlink_repo_entry, THIS
#                    unit). No alias family — the only rail key that
#                    canonicalizes to it is its own name, same shape as
#                    link_repo/set_default_repo/archive_project/
#                    restore_project/add_project.
#                 2. effect correct BY BEHAVIOR —
#                    `CanonicalHandlers._handle_unlink_repo` calls
#                    `RepositoryRepository.unlink_from_project`
#                    (repositories.py:966-981), which DELETES the
#                    ProjectRepositoryLinkDB row outright — no recovery
#                    path, no soft-delete flag. DESTRUCTIVE, not WRITE: CXO's
#                    #1926 ruling additionally establishes this is not even a
#                    clean round-trip (a chat re-link always writes
#                    is_primary=False, so "unlink then re-link" silently
#                    drops a primary designation chat cannot restore) — the
#                    reasoning the DESTRUCTIVE classification itself rests
#                    on, verified by CXO against repositories.py:966,
#                    models.py:1515-1537, and both chat link_to_project call
#                    sites (canonical_handlers.py).
#                 3. reaches consent AND confirm — `needs_consent` derives
#                    True (DESTRUCTIVE >= WRITE) and `needs_confirm` ALSO
#                    derives True (== DESTRUCTIVE); the SAME entry-agnostic
#                    #1190 gate (intent_service.py `_dispatch_action_rail`,
#                    the consent block feeding a dedicated
#                    `is_unlink_repo_action` branch — mirroring delete_todo's
#                    own `is_delete_todo_action` branch — that calls
#                    `destructive_confirm.build_unlink_repo_confirmation`)
#                    evaluates it identically regardless of which router
#                    produced the Intent. That builder resolves repo +
#                    project + link-existence BEFORE arming (CXO's
#                    constraint 2 — "resolve before arming, never after the
#                    yes": missing slots / project not found / repo not
#                    found / not linked all return the honest copy directly,
#                    NOTHING armed) via
#                    `CanonicalHandlers._resolve_unlink_repo_confirmation`,
#                    which itself delegates slot/project/repo resolution to
#                    `_resolve_unlink_repo_target` — the SAME method
#                    `_handle_unlink_repo` calls at execute time. A flipped
#                    unlink_repo turn therefore ARMS THE SAME NAME-BOUND
#                    CONFIRM a legacy-classified one would, never an
#                    unconfirmed delete-the-link.
#                 No flip_group — carries registry category PORTFOLIO
#                 (CANONICAL-disposition, same as link_repo directly above),
#                 so flipping that category could never sweep a write in by
#                 construction (PORTFOLIO is claimed whole by
#                 `canonical_handlers.can_handle()` before the rail is ever
#                 reached — there is no live PORTFOLIO flip token for this to
#                 ride). This unit does not flip it (no live-category or
#                 flag change — the rail entry + confirm machinery are built
#                 as inert infrastructure, per #1926's own framing: CXO's
#                 ruling governs what this entry must do once reachable, not
#                 a retroactive gate on the still-live, still-unconfirmed
#                 "manage_repos" canonical dispatch). #1920 cross-family
#                 note: carries registry category PORTFOLIO, DIFFERENT from
#                 the reminder/todo carriers' own EXECUTION family — so
#                 (same as archive_project/restore_project/add_project/
#                 link_repo) a router-named unlink_repo turn is ELIGIBLE to
#                 cross-family-release an armed EXECUTION carrier, pinned
#                 alongside the other four in
#                 test_inversion_cross_family_release_1920.py.
# #955 (Arch 11-08 08:05, decisions.log): actions whose ONLY effect narrows what Piper
# does unasked (forget deletes the person's own stored preference, so Piper asks more,
# never acts more). For these the rail proceeds where the #1509 matrix says COLLABORATE;
# it never overrides CONFIRM, and decide_consent stays untouched. A second name here
# needs Arch's ruling: an entry declaring one outside this set fails at construction.
CONSENT_NARROWING_ALLOWLIST: frozenset[str] = frozenset(
    {
        "forget_clear_preference",  # Arch 08:05
        "set_clear_preference_ask",  # Arch 08:16
        "forget_handle_preference",  # Arch 13:20 (per-verb forget)
        "forget_take_care_of_preference",
        "forget_reset_preference",
    }
)

FLIP_WRITE_ALLOWLIST: frozenset[str] = frozenset(
    {
        "create_todo",
        "create_reminder",
        "delete_todo",
        "set_default_repo",
        "complete_todo",
        "archive_project",
        "restore_project",
        "add_project",
        "link_repo",
        "unlink_repo",
        # Issue 2469 (Arch's GO, mail 01M8J5WVGG, 2026-11-28): the eleventh named
        # write. The 10-14 standing condition (no write that depends on Stage 0's
        # referent) is superseded by 2459's gate, which decides the number at every
        # issue write; evidence in the entry's own comment in workflow_entries.py.
        "update_issue",
    }
)


def flip_write_allowed(entry: "WorkflowEntry") -> bool:
    """Is this entry's effect flip-eligible at all? (#1677)

    READ — always, unchanged (flip-1's contract). Non-READ — only if the entry
    DECLARES an allowlist key that is in ``FLIP_WRITE_ALLOWLIST``. The entry
    declaring its own key is the reviewable act: the constructor cannot see
    the registry key it will be filed under (one entry object serves a whole
    alias family), so the name has to be said at the construction site, beside
    ``effect``, where the #1509 precedent puts every other consent-relevant
    declaration.
    """
    if entry.effect == EffectClass.READ:
        return True
    key = entry.flip_write_allowlist_key
    return key is not None and key in FLIP_WRITE_ALLOWLIST


@dataclass
class WorkflowEntry:
    """
    Registry entry for a dispatchable workflow.

    Attributes:
        entry_point: Async callable that starts the workflow.
            Signature: (session_id, user_id, context) -> IntentProcessingResult
        effect: REQUIRED, DEFAULTLESS (Arch ruling 2026-08-09 / PDR-006
            condition 2, ruled 2026-08-04). What the workflow's operation does
            in the world: EffectClass.READ / WRITE / DESTRUCTIVE (ordered;
            destructive ⊂ write). Not computable from the entry point or
            description — classify by READING the handler, never by its name.
            Defaultless is load-bearing: every other optional field here is
            defaulted, and a defaulted effect would let future entries
            silently inherit a mutation-semantics value nobody chose. The
            construction-site break IS THE FEATURE — you cannot register a
            handler without saying whether it writes. Consumers derive their
            predicates from the properties below; they never re-infer.
        resume_point: Optional async callable for resuming a suspended workflow.
            If None, resume falls back to entry_point with existing session context.
        requires_context: List of context keys the workflow expects.
        description: Human-readable description for logging.
        action_triggered: If True, this workflow may be dispatched directly by a
            classified ``intent.action`` (#1124 pre-floor handler migration), in
            addition to / instead of offer-acceptance. Offer-only workflows (e.g.
            ``meeting``) leave this False so the action-dispatch rail never picks
            them up by an accidental key/action collision.
        flip_group: #1667 inversion flip unit — which wave this operation flips
            with (see FLIP_GROUPS above). DEFAULTS TO None and that default is
            the safe direction: an ungrouped op is unaddressable by any wave
            flip, so a forgotten assignment can only ever under-flip. READ-ONLY
            BY CONSTRUCTION, ONE NAMED EXCEPTION ASIDE — a non-READ entry
            carrying a flip_group raises at construction (__post_init__)
            unless it declares an allowlisted ``flip_write_allowlist_key``
            (#1677), so "a write flipped live" stays unrepresentable except
            for individually reviewed operations. Declared beside effect
            and outwardness, with each assignment's reasoning in the comment
            above it (workflow_entries.py), per the #1509 precedent.
        flip_write_allowlist_key: #1677 named-WRITE flip. The name this entry
            claims in ``FLIP_WRITE_ALLOWLIST`` (see that constant for the three
            verification conditions every entry owes). None for every READ
            entry — READ needs no exception — and None is the safe default: an
            undeclared write cannot flip by any flag configuration. It is a
            NAME, not a boolean, because the inversion's dispatch check also
            requires the ROUTED operation name to be this key: one entry object
            serves an alias family (create_todo/add_todo/new_todo), and the
            declaration alone would not say which of those names was reviewed.
    """

    entry_point: Callable[..., Coroutine[Any, Any, Any]]
    effect: EffectClass
    # #1509 outwardness axis (ratified PM+CXO+PPM 2026-08-15): who else
    # witnesses the action — orthogonal to effect, declared HERE so the two
    # ride together (one declaration site, per the effect precedent). The
    # scope boundary lives on the Outwardness enum (shared_types.py): OUTWARD
    # = the action IS a communication act, nothing broader.
    #
    # DEFAULTED (unlike effect — a deliberate, flagged asymmetry): the
    # default direction is safe in the consent-tier sense. PRIVATE reproduces
    # today's behavior exactly — a mis-defaulted PRIVATE on a future outward
    # action can never skip a gate or weaken a tier (the WRITE consent check
    # and the DESTRUCTIVE confirm are outwardness-independent); the only loss
    # is the TRUST-mode disclosure line, a transparency add-on. Every entry
    # whose effect is WRITE-or-above still declares outwardness EXPLICITLY
    # with evidence (see workflow_entries.py) — the default exists for READ
    # entries, where outwardness cannot alter any consent cell.
    outwardness: Outwardness = Outwardness.PRIVATE
    resume_point: Optional[Callable[..., Coroutine[Any, Any, Any]]] = None
    requires_context: list[str] = field(default_factory=list)
    description: str = ""
    # Issue 2796 step 1 (Arch 01MAJ46X1PVP8Q2QWKDSYP0D1M, 2026-12-23): the router's own
    # line for this operation, when it must say more than a person should be told
    # (routing rules, argument names). ROUTER-ONLY: when set, the router's catalog
    # renders it in place of ``description``; when None, the router renders
    # ``description`` as before. ``description`` is what a person may be told: the
    # floor's capability list and the capabilities listing read it and never this
    # field. One meaning per operation, written twice, so keep the two in step.
    router_description: Optional[str] = None
    action_triggered: bool = False
    # #1667 flip unit (Lead decision 2026-08-20): the wave this operation
    # flips with, or None = not addressable by any wave flip. Vocabulary +
    # rationale in the FLIP_GROUPS block above; the READ-only invariant is
    # enforced in __post_init__ below, not by convention.
    flip_group: Optional[str] = None
    # #1677 named-WRITE flip allowlist key (Arch ruling 2026-08-25). See the
    # FLIP_WRITE_ALLOWLIST block above; validated in __post_init__ below.
    flip_write_allowlist_key: Optional[str] = None
    # EXIT: #2149 (catalog size). This is a bounded exception, not a second routing
    # surface: test_router_hidden_entries_are_ratcheted caps it at ONE (compare), and
    # the direction is still to shrink the legacy chain (#1595).
    # #2132 (Lead's option (b), 2026-10-23): False keeps this entry OFF the router's
    # grammar (derive_routing_grammar skips it and its aliases), so it adds no catalog
    # text; the legacy classifier's action still dispatches to it on the rail. The
    # alias principle (input-side only) applied to a whole entry. A hidden entry
    # cannot hold a flip group: a flip group means the ROUTER may dispatch it.
    router_visible: bool = True
    # #2304 (Arch 11-06 11:38): the words a write's yes/no says, built from this
    # op's own args (write_confirm_words.WriteAskBuilder). Read by the #1509 consent
    # check and the #1190 generic confirm through write_confirm_words.
    # resolve_write_ask. None, or a builder whose args name nothing, gets CXO's
    # "not sure" statement with nothing armed: an op name is never shown.
    write_ask: Optional[Callable[..., Awaitable[Any]]] = None
    # #955 (Arch 11-08 08:05): this entry's aliases that narrow what Piper does
    # unasked; each must be on CONSENT_NARROWING_ALLOWLIST (checked below).
    consent_narrowing_actions: frozenset = frozenset()
    # #955 (Arch 11-08 13:56): this entry's aliases that always get the consent check,
    # in every framing (PROCEED becomes COLLABORATE). Tightening only adds a check, so
    # no allowlist; it is declared on the entry, never inferred.
    consent_tightening_actions: frozenset = frozenset()
    # Issue 2469 (Arch 2026-12-01, mail 01M8SBB58J): a predicate over the turn's intent
    # that is true when the values this op would write include one the ROUTER filled
    # (not the person's own words). On such a turn PROCEED becomes COLLABORATE, so the
    # entry's write_ask shows the values before anything is written. It reads the same
    # inputs as that write_ask, so the two cannot disagree. Like tightening it only
    # ever adds a check. None (the default) leaves every verdict as it was.
    # The slot has TWO uses, and its name describes only the first:
    #   1. issue 2469, ``update_issue``: a value to be written came only from the router.
    #   2. issue 2851 (Arch 2026-12-26), ``create_todo``: the router answered under its
    #      confidence floor, so the turn is on the older road (``below_floor_create``).
    # What the slot does in both: on this turn, show the values and ask first.
    router_filled_values: Optional[Callable[[Any], bool]] = None
    # Issue 2786 (Arch, mail 01MAG4Y2FD1AS7Z4KYVPCY0X4N): for a QUESTION entry, the
    # effect of the operation its answer leads to, when that differs from ``effect``.
    # The clear verb question's own ``effect`` is READ (a bare "yes" re-asks; nothing is
    # written on that path), but answering it completes or deletes. Read by ONE thing:
    # the release line (``released_question``), which falls back to ``effect`` when
    # this is None. Acceptance, the generic seam and the principal check read
    # ``effect`` and never this, so it changes no bar and no drop.
    answer_leads_to: Optional[EffectClass] = None
    # Issue 2856 (CXO 01MAT9D2C9ZHMYC3KAX7YQ0498, PPM 01MAT9E6XNC75JACXA2PA93C9A): for
    # a QUESTION entry registered READ whose answer turn can write. ``"yes"``: a bare
    # "yes" writes (a yes/no confirm), so a person who changed the subject is told the
    # question is off. ``"choice"``: the answer names a row, a name, a time or an option
    # and that writes; a stray "yes" cannot land on it, so its drop for a read says
    # nothing (issue 2755). Either value makes a question about state restate it. Read
    # by ``released_question`` only; acceptance, the generic seam and the principal
    # check never read it.
    answer_writes_on: Optional[str] = None

    def __post_init__(self) -> None:
        """Reject an unrepresentable flip declaration LOUDLY, at construction.

        Three rejections, all at the earliest possible moment (import of
        ``workflow_entries``, i.e. app startup and every test that registers
        the rail) so a bad declaration can never reach a live consult:

        1. **Unknown allowlist key** (#1677) — a typo'd key fails SAFE at
           dispatch (the write simply never flips) and is therefore silent;
           raise instead, so a name that was meant to be reviewed can't sit
           there looking reviewed while naming nothing. Checked before the
           flip_group early-return: the key is meaningful on its own.
        2. **Unknown group name** — a typo would be doubly silent (the op is
           unaddressable AND the flag token names nothing).
        3. **Non-READ entry with a flip_group and NO allowlisted key** — the
           inversion flip is READ-only by contract (#1663 addendum) with the
           one #1677 exception. ``inversion_live`` also checks the effect at
           dispatch time; that check is the belt, THIS is the structural
           guarantee: a WRITE/DESTRUCTIVE entry that nobody put on the
           allowlist cannot be constructed with a group, so no configuration
           of any flag can produce an unreviewed flipped write.
        """
        if self.answer_writes_on not in (None, "yes", "choice"):
            # Issue 2856: a typo here would fail quiet (no release line, no restate).
            raise ValueError(
                f"answer_writes_on must be 'yes', 'choice' or None, not {self.answer_writes_on!r}"
            )
        if not self.router_visible and self.flip_group is not None:
            raise ValueError(
                "a router-hidden WorkflowEntry cannot hold a flip_group "
                f"({self.flip_group!r}): the router never sees it, so it can never flip"
            )
        _unlisted = set(self.consent_narrowing_actions) - CONSENT_NARROWING_ALLOWLIST
        if _unlisted:
            raise ValueError(
                f"consent_narrowing_actions {sorted(_unlisted)} on "
                f"{self.description or 'unnamed'} are not on CONSENT_NARROWING_ALLOWLIST "
                f"(#955, Arch 11-08 08:05): a second consent-narrowing action needs his ruling."
            )
        if (
            self.flip_write_allowlist_key is not None
            and self.flip_write_allowlist_key not in FLIP_WRITE_ALLOWLIST
        ):
            raise ValueError(
                f"Unknown flip_write_allowlist_key "
                f"{self.flip_write_allowlist_key!r} (#1677) on "
                f"{self.description or 'unnamed'}. Allowlisted: "
                f"{sorted(FLIP_WRITE_ALLOWLIST)}. Adding a name to "
                f"FLIP_WRITE_ALLOWLIST owes all three verification conditions "
                f"in that constant's comment — it is not a config change."
            )
        if self.flip_group is None:
            return
        if self.flip_group not in FLIP_GROUPS:
            raise ValueError(
                f"Unknown flip_group {self.flip_group!r} (#1667). Known groups: "
                f"{sorted(FLIP_GROUPS)}. Add a new wave's group to FLIP_GROUPS "
                f"deliberately — a typo here silently unaddresses the operation."
            )
        if not flip_write_allowed(self):
            raise ValueError(
                f"flip_group {self.flip_group!r} declared on a "
                f"{self.effect.name} entry ({self.description or 'unnamed'}) — "
                f"#1667/#1663: the inversion flip is READ-only, with the one "
                f"#1677 exception of an individually verified named write. A "
                f"write must never be flippable by any flag configuration "
                f"unless it declares a flip_write_allowlist_key in "
                f"FLIP_WRITE_ALLOWLIST ({sorted(FLIP_WRITE_ALLOWLIST)}) — and "
                f"adding a name there owes all three verification conditions "
                f"in that constant's comment. Otherwise: remove the "
                f"flip_group, or re-classify the effect if the handler truly "
                f"only reads."
            )

    # ── Derivations (Arch ruling 2026-08-09): one declaration, four ─────────
    # predicates. Each consumer reads ITS property; none re-derives effect
    # from names, descriptions, or write sets.

    @property
    def read_only_hint(self) -> bool:
        """MCP ``readOnlyHint`` annotation (PDR-006 §30, PA's spec)."""
        return self.effect == EffectClass.READ

    @property
    def destructive_hint(self) -> bool:
        """MCP ``destructiveHint`` annotation (PDR-006 §30, PA's spec)."""
        return self.effect == EffectClass.DESTRUCTIVE

    @property
    def needs_consent(self) -> bool:
        """#1509 consent gate: any write (destructive included) needs consent."""
        return self.effect >= EffectClass.WRITE

    @property
    def needs_confirm(self) -> bool:
        """#1190 destructive-mutation gate: destructive writes need explicit
        confirmation on top of consent."""
        return self.effect == EffectClass.DESTRUCTIVE


# ─── Workflow Registry ───────────────────────────────────────────────
# Each entry maps a workflow_type string to its WorkflowEntry.
# To add a new workflow: add an entry here and implement the entry_point.
# The dispatcher handles the routing — no switch statement needed.

WORKFLOW_REGISTRY: Dict[str, WorkflowEntry] = {}


def register_workflow(workflow_type: str, entry: WorkflowEntry) -> None:
    """
    Register a workflow entry point.

    Raises ValueError if workflow_type is already registered
    (prevents silent overwrites).
    """
    if workflow_type in WORKFLOW_REGISTRY:
        raise ValueError(
            f"Workflow type '{workflow_type}' is already registered. "
            f"Existing: {WORKFLOW_REGISTRY[workflow_type].description}"
        )
    WORKFLOW_REGISTRY[workflow_type] = entry
    logger.info(
        "workflow_registered",
        workflow_type=workflow_type,
        description=entry.description,
    )


def get_registered_workflows() -> Dict[str, WorkflowEntry]:
    """Return a copy of the workflow registry for inspection."""
    return dict(WORKFLOW_REGISTRY)


def get_action_workflows() -> Dict[str, WorkflowEntry]:
    """Return only the workflows that may be dispatched by a classified
    ``intent.action`` (#1124). Offer-only workflows (action_triggered=False)
    are excluded so the action-dispatch rail can't pick them up by accident.
    """
    return {k: v for k, v in WORKFLOW_REGISTRY.items() if v.action_triggered}


#: #2233 (Arch/CXO 2026-10-30): the ops whose turn is about the user's own work. Only on
#: these may code place the due-reminder line after the answer. The router's verdict
#: decides the op (never a reading of the message); the exclusions (identity,
#: capability, declines, errors, anonymous turns) win and live in due_reminder_line.py.
DUE_REMINDER_LINE_OPS = frozenset(
    {"get_standup", "list_todos_query", "list_reminders_query", "greeting"}
)

#: Of those, the ops whose OWN answer already shows the due reminders: they record the
#: ids as surfaced and add no line. Also the only ops whose handler may see
#: ``due_reminders`` in its context (the reminder list needs them for its answer).
#: ``get_standup`` is NOT here (Arch 2026-10-30): the standup renders no due-reminder
#: section (no reminder/``reminder_date`` reference under services/standup or in its
#: handler), so the line follows its answer.
DUE_REMINDER_SELF_RENDERING_OPS = frozenset({"list_reminders_query"})


async def dispatch_workflow(
    workflow_type: str,
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
    resume: bool = False,
    raise_errors: bool = False,
) -> Optional[Any]:
    """
    Dispatch a workflow by type.

    ``raise_errors`` (#2151): the chat rail passes True so a handler exception
    reaches it as a FAILED read instead of None ("not mine", which fell through
    to the floor as if the read never ran). Other callers keep the None default.

    Args:
        workflow_type: The type of workflow to start (e.g., "meeting").
        session_id: Current session ID.
        user_id: Current user ID.
        context: Additional context (trigger_message, formality_baseline, etc.).
        resume: If True, use resume_point instead of entry_point.

    Returns:
        IntentProcessingResult from the workflow entry point, or None if
        the workflow type is unknown (caller should route to floor).
    """
    entry = WORKFLOW_REGISTRY.get(workflow_type)

    if entry is None:
        # ADR-059: Unknown workflow type → log as wiring bug, return None.
        # Caller routes to conversational floor.
        logger.warning(
            "workflow_dispatch_unknown_type",
            workflow_type=workflow_type,
            registered_types=list(WORKFLOW_REGISTRY.keys()),
            reason="no_registered_entry_point",
        )
        return None

    # Choose entry point or resume point
    if resume and entry.resume_point is not None:
        handler = entry.resume_point
        logger.info(
            "workflow_dispatch_resume",
            workflow_type=workflow_type,
            description=entry.description,
        )
    else:
        handler = entry.entry_point
        logger.info(
            "workflow_dispatch_start",
            workflow_type=workflow_type,
            description=entry.description,
            resume_fallback=resume and entry.resume_point is None,
        )

    try:
        return await handler(
            session_id=session_id,
            user_id=user_id,
            context=context or {},
        )
    except Exception as e:
        logger.error(
            "workflow_dispatch_error",
            workflow_type=workflow_type,
            error=str(e),
            exc_info=True,
        )
        if raise_errors:
            raise
        return None


def validate_registry() -> list[str]:
    """
    Validate that all registered workflows have callable entry points.

    Returns list of error messages (empty = valid).
    Called at startup to catch wiring bugs early.
    """
    errors = []
    for workflow_type, entry in WORKFLOW_REGISTRY.items():
        if not callable(entry.entry_point):
            errors.append(
                f"Workflow '{workflow_type}' entry_point is not callable: {entry.entry_point}"
            )
        if entry.resume_point is not None and not callable(entry.resume_point):
            errors.append(
                f"Workflow '{workflow_type}' resume_point is not callable: {entry.resume_point}"
            )
    return errors


# ---------------------------------------------------------------------------
# #1283 AC-4 (b): near-miss emission normalization — Arch-ratified 2026-07-08.
#
# The live probe proved the LLM emits paraphrase VARIANTS of canonical action
# names that slip past hand-maintained alias lists (run 1: list_stale_prs past
# four stale aliases; analyze_productivity past four productivity aliases;
# run 2: get_pull_requests, a third stale-family variant). This shim is the
# ruled second net UNDER the aliases (additive — never a reason to prune
# them): a conservative prefix-strip that maps an unknown emission to a rail
# key only on an EXACT post-strip match — unambiguous by construction. No
# fuzzy scoring: a wrong confident map is worse than a pass-through (the
# pass-through still lands in category handling, and the structured log line
# feeds the alias/vocabulary loop).
# ---------------------------------------------------------------------------

_NORMALIZE_PREFIXES = ("list_", "get_", "show_", "analyze_", "fetch_", "display_")


def normalize_action(action: str) -> str:
    """Map a near-miss LLM action emission onto its rail key, conservatively.

    Known action (already a rail key) → unchanged. Unknown action whose
    prefix-stripped form IS a rail key → that key (logged). Anything else →
    unchanged (falls through to category routing exactly as before this shim).
    """
    if not action:
        return action
    workflows = get_action_workflows()
    if action in workflows:
        return action
    for prefix in _NORMALIZE_PREFIXES:
        if action.startswith(prefix):
            stripped = action[len(prefix) :]
            if stripped in workflows:
                logger.info("action_normalized", emitted=action, rail_key=stripped)
                return stripped
    logger.debug("action_unnormalized", emitted=action)
    return action


# ---------------------------------------------------------------------------
# #1517 wired-capability derivation — the capability-gaslighting fix's source.
#
# Incident (PM live, 2026-08-08): a floor turn DENIED a wired capability
# ("I can't actually set reminders from chat") and fabricated a retraction of
# a real prior create_reminder success. The floor had no manifest of what IS
# wired, so it improvised — and improvised a lie. The manifest source below is
# DERIVED, never hand-maintained (a hand list would drift exactly like the
# UNWIRED_WRITE_ACTIONS list #1333 retired):
#
#   1. The workflow registry's action_triggered entries (this module) — the
#      #1124 rail, effect-classified WorkflowEntries (PDR-006). Canonical
#      name = first-registered key per unique entry (aliases follow their
#      canonical in every _default_entries cohort).
#   2. The legacy _handle_execution_intent elif chain, enumerated by
#      ActionMapper.ACTION_MAPPING's TARGET names (#284) — the mapper's
#      values are exactly the handler tokens that chain dispatches (e.g.
#      create_reminder, the incident capability, which is NOT rail-registered).
#      The "unknown_intent" fallback sentinel is excluded: it is a routing
#      outcome, not a capability.
# ---------------------------------------------------------------------------


def wired_chat_actions() -> list[str]:
    """Canonical action names genuinely wired for chat dispatch, sorted.

    Derived at call time from the two dispatch surfaces above — see the
    block comment. Consumers: the conversational floor's capability
    manifest (#1517) and its tests.
    """
    # Lazy imports: workflow_entries imports this module at module level,
    # and ActionMapper is EXECUTION-legacy plumbing this module otherwise
    # doesn't need.
    from services.intent_service.action_mapper import ActionMapper
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()  # idempotent; no-op when already registered

    wired: set[str] = set()

    # 1. Registry rail — one canonical name per unique action-triggered entry.
    seen_entries: set[int] = set()
    for key, entry in WORKFLOW_REGISTRY.items():
        if not entry.action_triggered:
            continue  # offer-only (e.g. "meeting") — never action-dispatched
        if id(entry) in seen_entries:
            continue  # alias of an already-named entry
        seen_entries.add(id(entry))
        wired.add(key)

    # 2. Legacy EXECUTION elif chain, via the mapper's target names.
    wired |= set(ActionMapper.ACTION_MAPPING.values()) - {"unknown_intent"}

    return sorted(wired)
