---
retired: 2026-08-31
retirement_reason: "Superseded by dev/active/ppm-carry-forward.md, which has done this file's job for the entire Model-A/Amber era — every fire this whole period read/wrote the carry-forward, never this file. PPM already made this exact finding in the Agent 360 v0.4 response (2026-08-15, §PPM-specific section): 'this file doesn't currently exist for me in practice — the carry-forward absorbed that function.' Confirmed 2026-08-31 while triaging CIO's cohort broadcast on standing-items dating conventions (`c3ab42f12`, `scripts/aging-standing-items.sh`) — HOST retired their own identical file 2026-08-30 citing the same prior PPM finding. Content below preserved as history, not current status — last touched 2026-07-13, everything on it either resolved weeks/months ago (sprint-history recovery, #1386 criterion 3, entity-model deliverables) or was silently absorbed into carry-forward tracking. carry-forward.md already dates every section header (e.g. '## ✅ ... (2026-08-31 10:22)'), so the spirit of CIO's dating convention is already satisfied there. Do not resurrect without a fresh reason; if PPM ever needs a distinct task-queue surface again, start clean rather than un-stale this one."
---

# PPM Standing Items — Carry-Forward (RETIRED 2026-08-31 — see frontmatter)

**Role**: Principal Product Manager (PPM)
**Last rewritten**: 2026-07-13 (~7:15 AM PT)
**Purpose**: duty-cycle carry-forward; rewritten each fire to reflect current queue

---

## Sprint-history recovery (2026-07-05 field wipe) — ✅ FULLY COMPLETE

Full record: `docs/internal/planning/sprint-recovery-decisions-log.md`. HIGH (433) + MEDIUM (93) + LOW (218) + S2→A12 correction (19) + Group 3 (19, from PM's memory) all applied and verified. Production milestone separately reached full triage (99/99) on 7/12. Backup/restore infrastructure built and tested (`scripts/restore-sprint-field-from-snapshot.py`, wired into CLAUDE.md). Nothing owed here — this whole lane is closed.

## Beta-gate (#1386) / Fly cutover (#1278) / #1394

| Item | Status | Gate |
|---|---|---|
| **#1386 criterion 3 (scenarios)** | ✅ Fully closed — C 3/3, re-scoped B 4/4, both PASS live beta (7/12) | None |
| **#1386 overall gate** | Criteria 1/2/4/5/6 still open | Arch + PM/Lead own what's left — watch only |
| **#1278 Fly cutover** | PM executing DNS cutover per Lead's 7/12 memo | Watch for completion + criterion-2 Run 15 |
| **#1394 (continuity gap)** | Arch determined ARCHITECTURAL GAP (7/12): one missing primitive (session-activity ledger), two seams (B3 routing, B4 retrieval). ADR-078 PROPOSED, gated on Lead's feasibility read | CXO's TESTER-QUICKSTART disclosure draft delivered 7/12 evening, PPM acked on-issue (7/13) — Lead's to integrate. Watch only otherwise |
| **#1397 (duty-cycle tooling gap)** | Filed 7/12 | No PPM action — flagged for a maintainer |

## Docs-tree audit
Memo sent 2026-07-12 per PM directive (audit + cleanup plan). Watching for Docs' response — not PPM's to execute.

---

## Prior lane (pre-7/5 crisis) — MOSTLY STILL UNVERIFIED, two items updated 7/13

Below was frozen from 2026-06-18 for 25 days. Two stranded June-18 memos from CXO surfaced 2026-07-13 (a late-triage sweep found them) and update exactly two rows; everything else remains unverified — revalidate before acting.

### Entity-model lane (PPM was designated owner, 6/15)

Canonical spec: `docs/internal/product/pdr/ppm-spec-radar-layer2-entity-model-2026-06-15.md`

| Item | Status | Gate |
|---|---|---|
| #1237 4-type Radar (3-of-4 for M5) | Awaiting Lead build (unverified since 6/18) | ADR-071 anchoring path |
| #1240 PeopleEntitySource | Deferred post-beta (unverified since 6/18) | #1281 filed under Dot Releases |
| **#1269 standup skill** | **Both halves now delivered** (PPM data model + CXO experience design, CXO's half only just reached this inbox 7/13 via late-triage) — no dedicated nav route, morning-proactive card, prose narrative | **Still needs a PM milestone call before Lead builds** — unchanged gate, just confirmed both inputs are actually in hand now |
| **#1270 ArtifactSourceType reconcile** | Mapping table delivered to Lead (unverified since 6/18) | Lead to build |
| **Trust-model sweep** | **CXO-ratified** (confirmed 7/13 via the same late-triage memo) — boundary table + the Piper-initiated-language corollary both endorsed | Lead implementing — unverified whether this has actually happened since 6/18 |
| People UI treatment | CXO decided: silent omission (unverified since 6/18) | Recorded on #1237 + #1281 |

### Blocked / waiting-on-external (unverified since 6/18)

| Item | Blocked on |
|---|---|
| #683 | Lead Dev operational-check recipe |
| #967 | No trigger yet |
| #1185 M5 | Not in sprint yet |
| #5 Multi-Agent | Lane unclear |
| PDR-005 | Docs swap |
| ADR-071 anchoring | Lead's lane |

### Roadmap v18.1/v19 fold
Owed since 6/15 — superseded by roadmap v18.6 (2026-07-12), which folded in everything that's happened since. This specific line item is stale; the roadmap itself is current.

### Ship #048
No Comms kickoff memo as of last check — status unknown, unverified.

---

*Duty-cycle: drain in priority order until blocked or empty. Rewrite this file each fire.*

- ~~**key: 2622-feedback-context**~~ **CLOSED 2026-12-13** (the counts line read 0; 2622 comment of 12-12; log 12-13) · **Filed**: 2026-12-11 · Trigger: xian's `beta_counts_names_only` output (Exec card, Lead 01M9KY5VSD). If `feedback.conversation_context_not_empty` > 0, place a plan line for that column before 2622 closes.
- **key: goal-miss-early-warning** · **Filed**: 2026-12-19 · Standing, recurring (xian via Exec 01MA8DG2JN). Trigger: any read showing a sprint goal heading for a miss (every board check, and any fire that sees it). Action: tell Exec the same hour (the goal, why, what would change it); don't wait for the weekly review. First read 12-19: asked Lead 01MA8DRSVF about 2547, 2572, 2577 and 2582; 2159 is moving.
- **key: epic-close-0.9.x** · **Filed**: 2026-12-12 · Standing, recurring. Trigger: a Production epic closes (all its acceptance met, the epic issue closed). Action: mail Exec, labelled a decision for xian, asking whether this completion merits a third-digit release (v0.9.1.0 and up). The regular cadence stays v0.9.0.n at each sprint close (xian 12-12, Exec 01M9PF9XX7, 01M9PDE6MF).

| graph-writer-or-retire | DONE 12-18: out of Production, 2714 in Fast Follow; OWED-CLOSED. PPM decides whether the knowledge graph gets a designed writer or its read routes retire (key: graph-writer-or-retire) | trigger: Arch's learning plan arrives | 2026-12-18 |
- **key: 2916-d9-epic** · **Filed**: 2026-12-31 · EPIC D9 (documents created and edited through connectors), Dot Releases, owner:ppm, named on the roadmap with no date (v19.6, v19.7). Trigger: D8 and D3 close, then D9 opens for scoping. Action: PPM scopes it then; nothing before.
- **key: 2933-warmth-later** · **Filed**: 2026-12-31 · Warmth shapes replies (Fast Follow, owner:ppm): the rows moved from 2905 after 2904's NO-GO. Trigger: Fast Follow opens, or CXO proposes a new warmth test. Action: ask CXO for the bar, HOST for the price, then Exec for xian's yes. (The lost-saves caution on HOST's 1735 counts was withdrawn 12-31, Exec 01MB6DB0KS.)
- **key: 2426-consult-recheck** · **Filed**: 2026-12-31 · 2683's run (Lead 01MB6CBYKB): 2426's own sentence got 'none' from the consult 6 of 6 in whole turns, against 6 of 6 named on 2426's 12-17 screen. Either a regression of a served fix or a screen that never predicted whole turns. Arch ruled 12-31 (01MB6CEREZ): Lead files it as its own issue (owner:lead, bug); diagnose first (free render diff e0405ad06d vs main, then a priced re-run of the 12-17 screen when it takes nothing from 2810); the narrow project-namer is approved in shape, build waits. Filed as 2934 and placed 12-31 (2935 closed into it). DONE 12-31: cause told to Exec (01MB6ECFA8): the stored names decide it, not a router change; the namer is ruled, behind goal 1.
| key: 2773-rows-2-3-sprint6 | DONE 01-01: on the sprint 6 page as goal 1 (R-2027-01-01-e, Exec 01MB98ZX6Z); OWED-CLOSED. 2810's reader plus 2773's answer turn plus 2939's create namer, one item, onto the sprint 6 page (design Arch 01MB71PKPV; size Lead 01MB71VWCE: 2-3 sessions) | sprint 6 page draft, by 01-08; xian's new 2810 question (Exec) | **Filed**: 2026-12-31 |
- **key: sprint6-order** · DONE 01-01: sent early, 01MB9TX5Z2; order on the sprint 6 page; OWED-CLOSED · **Filed**: 2027-01-01 · For Exec by Thu 2027-01-07 (Exec 01MB90RF25): the sprint 6 order, placing the 2810 piece (three to four sessions, if xian says yes on Mon 01-04) against 2910, 2911 and 2913 (about 9 to 10 units) and 2161 (the banner, xian's aim); they won't all fit. It goes on the sprint 6 page draft. Inputs: xian's 2810 answer (Mon 01-04), CXO's mobile outline (Mon 01-04) and the 1.0 slice size (Lead). **01-01 update:** CXO's mobile outline is in (01MB9SJX2G; `docs/internal/design/mobile-web-design-process-outline-cxo-2027-01-01.md`; 1.0 slice = sign-in, create account, chat; proposal Fri 01-08). Step 0 landed e938e832b9. Still waiting on Lead's 1.0 slice size (Mon 01-04).
- **key: learning-counting-plan** · DONE 01-01: sent early, 01MB9CY7X4, page `docs/internal/planning/learning-counting-plan-2027-01-01.md`; OWED-CLOSED · **Filed**: 2027-01-01 · For Exec by Thu 2027-01-07, with the sprint 6 order (Exec 01MB9BJTKE; xian: "I'd like a plan for wiring it back in too."): a card-length plan for real counting on the Learning page. Inputs in hand: CXO 01MB9BNA1N (signal), Arch 01MB9BNAZR, 01MB9BRM15 and 01MB9C53QK (where, fit, way 1), Lead 01MB9C2ANP (size). Owed: HOST item 5 (storage, retention, erase), asked 01MB9C6NBP, by Wed 01-06.
- **key: progress-measures** · **Filed**: 2027-01-01 · For Exec's joined study by Wed 2027-01-06 (Exec 01MB9CV4SZ), with CXO: five measures that tell progress from moving the mess, taken now and again on 01-15. Proposed to CXO 01MB9D2H28 with baselines for 1, 3 and 4. Measure 3 baseline: 42 row-resolving functions, 4 date routes, largest 556 code lines (654 in all; corrected from 428 in 01MB9FHS4S; definition set to code lines to match 2945's check, Arch 01MB9G875X). Measure 5 baseline: 13 of 20 first turn, 16 of 20 with CXO's Addendum 1 (01MB9GAQAN). Measure 2's baseline DONE 01-01 (`docs/internal/planning/progress-measure-2-cause-class-2026-12-25.tsv`: caused 6, refix 27, new 43, notfault 24; 27 unsure); from 01-01 every placement carries that class. Owed by CXO: measure 5's everyday-sentence set.
- **key: sprint7-shape** · DONE 01-01: sent in the same mail, 01MB9TX5Z2; OWED-CLOSED · **Filed**: 2027-01-01 · For Exec by Thu 2027-01-07, in one mail with sprint6-order (Exec 01MB9DS7KT; xian's suggestion "sprint 7 to be dedicated to other analogous refactors"): sprint 7 as refactors, from Arch's list (decided in too many places, evidence, rough size), ordered by what people feel first; plus the Learning plan's final timing (2615 as a sprint 7 candidate, writer and counting after). Input: Arch's list, in 01-01 (01MB9DY8QT); the draft shape is on the sprint 6 page. Left: firm it with the order on 01-07.
- **key: sessions-count** · **Filed**: 2027-01-01 · For Exec, before sprint 7's order (by Thu 2027-01-21, sprint 6's close) (Exec 01MB9V26Z3): count Lead's planned and found sessions through sprint 6, from Fri 01-08, so sprint 7 is sized on a measured figure, not PPM's 7 to 8. Method to fix on 01-08: from Lead's log clock lines and commit subjects, each session keyed to a planned item on the sprint 6 page or to found work.
- **key: sprint6-fields-carry** · **Filed**: 2027-01-01 · Trigger: sprint 5's close, Thu 2027-01-07 (the iteration ends), on xian's R-2027-01-01-i: move 2810, 2773 and 2591 from Sprint 5 to Sprint 6 (iteration `235839f9`), one item at a time (skill assign-sprint-safely), if each is still open. Set 01-01: 2939, 2797 and 2161.
- **key: sprint8-card** · **Filed**: 2027-01-01 · Trigger: sprint 7's close (Exec 01MBA0ECGD): one card for xian through Exec, with what's left of refactors 2 to 4 and 2615, what waiting costs, what mobile's build needs, and where Learning counting lands (not before sprint 9).
