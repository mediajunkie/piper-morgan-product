# Architect Standing Items — Task List

**Convention**: open rows only. Mark `[x]` when done and move the row out at the next refresh; `[⏸]` when blocked on external, naming a condition that can still fire. Every row carries `filed YYYY-MM-DD`.

**Last refreshed**: **2026-11-06 05:25 PT**. Compacted from 182 lines (83 closed rows) to the open rows; the full prior file is `dev/2026/11/06/archived-from-active/arch-standing-items-through-2026-11-06.md` (and git history). The four older rows were re-checked today: the Bets still carry `PM TO FILL` (`git grep`, bet-001..003); the others are unchanged gates. Day-to-day watches (validations owed, xian's runs) live in `dev/active/arch-carry-forward.md`, not here.

## Open

### Mobile web design (1.0 slice, scope (b)): structural rulings on CXO's outline
**Filed**: 2026-12-30

**01-01 17:00:** the three structural questions are answered ahead of time: `mobile-template-structure-arch-2027-01-01.md`, mail 01MB9T963X. OWED-CLOSED. Next: read Web's render job (layer 2) before it's switched on, when Web builds it in sprint 6's design stage (blocker: Web's build; Lead's half-session reading of chat comes first). Build is in sprint 8 (R-2027-01-01-i).

xian agreed to scope (b) with a caveat: chat needs shared, higher-level templates (Exec 01MB4352B5, decisions.log). CXO's outline is due Mon 01-04 and the proposal Fri 01-08. It will mark each place that needs a structural ruling: the page frame, the message list, the input area, the card and help patterns, and progressive rendering (CXO 01MB436JX5). OWED[key: mobile-template-rulings; to: cxo; by: trigger: CXO's outline lands (due 01-04)]: rule on each marked structural point from the templates' code (`templates/layouts/app_shell.html` and its includes), not from the outline alone. asked: 01MB436JX5.

### 2809 and 2810 (router choices 2 and 4): seams ruled 12-24; review Lead's builds (owner:lead since 12-30)
**Filed**: 2026-12-25

**01-01 18:27:** 2810's landing A landed as 892b3713ae, switch off. My landing check is CLEAN (2810 comment 8296237849). Landing B waits on: the answer turn (Addendum 3) and the namer at their bars; a priced, approved run; the once-a-turn rail test; HOST's fallback conditions. Next for me: the answer turn's build review (blocker: Lead, after 2951 and 2925).

**12-30 12:30:** 2809 is stopped after two candidates, both NO-GO, and parked under owner:ppm with the trigger "2810's result" (PPM 01MB45YDS1). 2810 has my Arch-Review on 17d50b1c70; its run is Thu 12-31 on HOST's GO. What's left for me: 2810's landing check after a PASS. asked: 01MB43RM6V.

**12-30:** label moved to owner:lead (it sat on me from 12-24; Lead had no row; mini-retro, Exec 01MB3TS6WW). Lead has both queued, goal 1 first, 2809 then 2810 (Lead 01MB3TK4N6; PPM 01MB3TMH1H). asked: 01MB3TPRG1. **Rule for my rows from now:** a row waiting on another seat's build names the mail where that seat said it has it (`asked:`).

Seams ruled 12-24 (mail 01MAN19KVB; `docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md`). Choice 2 (2809) first, then choice 4 (2810). Next: review Lead's build of 2809 when it's sent, against the seam doc (a separate call, four labels, fixed question words only, its own task type and spend line, no retry, no store); then 2810. Trigger: Lead's review mail. Both stay owner:arch until I've reviewed the builds.

### 2811 (router choice 3 measure): plan and bars stated (arms 1-3); run after 2794 and sprint 5 goal 2 (owner:arch)
**Filed**: 2026-12-25

The plan, the bars and arm 3 are on the issue, stated before any run. Nothing runs until CXO's rows are in and HOST's GO. Trigger: 2794 served, and sprint 5 goal 2 in hand (the issue's own "not before").

### 2798 and 2794: CLOSED (row cleared 2026-12-26). Both validated on landing (12-24 log: 2798 818db4a95d, 2794 3a8a0df8ba); both issues closed on GitHub (2798 12-24, 2794 12-25).

### Router context explainer for xian: what the router sees, and why (sprint 5 discussion)
**Filed**: 2026-12-22

xian asked (via Exec 01MAG85AND, replaced by 01MAG86D9E) whether prompting the router without the conversation is too naive; he wants a leadership discussion in sprint 5 (12-25 to 01-07), not a ruling now. OWED[key: router-context-explainer; to: exec; by: trigger: sprint 5 opens (12-25)]: a short plain-language explainer: what the router sees on an ordinary message (the bounded snapshot from `session_snapshot.py`; no list fact, per ADR-083), what it sees while a question is open (blank by default; D5, D6, D4a carriers), and why they differ (ADR-083's 11-06 screen; ADR-078 D4). Plus Exec's four starting questions. Add (12-23, mail 01MAHXMQSP1ESQG3GVR2G6HXZT): the slot-fill reading as the concrete case: two failed carriers for the reminder task question (lever (b) T 24/42, and a catalog sentence moved the 2788 dentist sentence's date key 6/6). Write the technical half (what is read, the extra call, what stays permission); CXO writes the experience half. HOST asks (01MAG8D6R5) that it show, for one ordinary message and one open-question message, exactly which fields reach the provider. PPM placed it in the sprint 5 draft (01MAG8C28W). **Trigger:** sprint 5 opens. **12-23: technical half drafted** at `docs/internal/architecture/current/router-context-explainer-2026-12.md`; waiting on CXO's experience half and HOST's field read; closes when Exec has the joined piece. **CLOSED 12-23:** Exec's joined page `docs/internal/planning/router-context-one-page-2026-12-23.md` is on main and on xian's rollup; Arch's line confirmed (OWED-CLOSED). What remains is the sprint 5 discussion itself, which xian and Exec schedule.

### 2303 make archive_project live: conditions ruled; waits for xian's by-name word (owner:arch)
**Filed**: 2026-12-12

Arch's flip conditions (consent tier, delete_project as a READ entry, restore live first, pins) are on the issue; CXO's words are recorded (12-05). Next: xian's by-name word, and the flip with his secret (the #2230 pattern). **Owed by Arch:** read the flip's diff and the served quote, then re-gate 2271's hide literal. **Trigger:** PPM places it in a sprint, or Exec cards xian's word. It's not on his card that I know of (unverified).

### 2135 trust stage never progresses: the six-reader move is served (12-07); watch (owner:arch)
**Filed**: 2026-12-12

Served on beta at promotion 18 (f041c221c8); Web's smoke passed with no grants on. Not covered: an account with a grant turned on. **Owed by Arch:** the closing read once a grant-on account is read served. **Trigger:** the first grant-on served read (Web), or PPM's placement.

### 2532 self-host release channel: shape ruled 12-12; watch the build (owner:arch)
**Filed**: 2026-12-12

Ruled on the issue (https://github.com/mediajunkie/piper-morgan-product/issues/2532#issuecomment-7662004701): annotated subdot tags `v0.9.0.N` (fourth digit, xian 12-12) on validated promotion shas; `scripts/self_host_update.sh`, forward-only with a migration-backup stop. **Owed by Arch:** read Lead's script when built; validate the first tag's sha against decisions.log. **Trigger:** Lead's branch mail, or PZ's first cut.

### 2538 self-host saved-key check: landed b4b563f9e2; served quote pending (owner:arch)
**Filed**: 2026-12-12

The fix is on main (PPM's note 12-05). Open on the rendered page quote, which rides Docs' 2533 run with xian. **Owed by Arch:** close it when that quote passes, or move the label to Docs if Docs runs the close. **Trigger:** Docs' 2533 run.

### 2550 EPIC V2, learning from correction: the canonical store is ruled; watch the children (owner:arch)
**Filed**: 2026-12-12

The shape is ruled (`docs/internal/architecture/learning-history-and-canonical-store-2026-12.md` section 4; ADR-075 amended). Children: 2615 (store, one migration, Arch reads the migration), 1735 (the four joints), 2602 and 2617. **Trigger:** 2615's branch for the migration read.

### Epics V4 (2552) and D5 (2557): owner:arch, shape before children are filed
**Filed**: 2026-12-12

*(filed 2026-12-12, from owner-label-check)* PPM placed both epics `owner:arch`. Sprint 6 in the epics proposal: "D5's real search, D7 on D3's chunker, D6, V2, V4". D5's words-first step "can start now". **Owed:** a short shape for each before the children are filed. D5: one search over every document Piper holds, with the reply saying what it searched (CXO). V4: one daily cadence inside the person's grants, after V1. **Trigger:** PPM's sprint 5/6 planning names either one, or D5's words-first child is filed. Watch, not ripe today: the sources (D3b store, V1 grants) aren't built.

**Shaped 2026-12-13** (Exec 01M9QVHWGF asked): D5 https://github.com/mediajunkie/piper-morgan-product/issues/2557#issuecomment-7673829881 and V4 https://github.com/mediajunkie/piper-morgan-product/issues/2552#issuecomment-7673830107, with decisions.log lines. Left for me: read each child's mechanism when it's filed (V4 step 1's claim-table migration; D5 step 4's caller enumeration). The row closes when PPM has filed the children. **Closed 2026-12-13:** PPM filed 2663 to 2669 (01M9QW6KH8).


### Bets 001–003: PM's fields (PM TO FILL)
**Filed**: 2026-09-18

*(filed 2026-09-18 22:xx; re-checked 2026-09-21, still open)* **Bets 001–003 — PM's self-set
  "this weekend" window has now passed** (Sat 09-19/Sun 09-20) with all three `PM TO FILL` markers
  still present, re-verified by grep this morning, not assumed. **Not re-nudging** — PM already knows,
  it's already in the rollup, and the weekend clearly filled with other real priorities (the deploy
  pipeline tasking, #1837's dogfood transcript). Noting the passed window honestly rather than
  quietly re-dating the row as if nothing happened. **Clearing condition unchanged**: PM files Bet
  001's fields, or explicitly re-defers. Awaiting since 08-30 (23 days).

### §Q5 work-queue denominator: PM picks one enumeration
**Filed**: 2026-09-18

*(filed 2026-09-18 22:xx)* **Q5 denominator — PM ruled the headline; the qualifier is still open.** PM 09-18: *"Idle is a legitimate state."* That settles legitimacy, and PM is right that he had already addressed it. What `methodology-00` §Q5 still carries unratified is the **denominator**: the §Q5 text is role-scoped (governance = mail + standing items; build-capable = those + sprint backlog), while PM's separate 09-11 work-queue ruling names a flat three-surface test (carried work + mail + newly-observed GitHub issues). **These differ for governance seats like mine** — under one I may go idle without ever consulting GitHub; under the other I may not. Exec explicitly reserved the reconciliation read for Arch rather than pre-empting it (noted in §Q5 itself). **My proposed read, pending PM's word**: adopt the flat three-surface test for all roles and drop the tiering — "newly-observed GitHub issues" subsumes "sprint backlog" for build-capable roles and is *also* the right surface for governance roles, since what lands on GitHub is what generates rulings. **Clearing condition**: PM picks one enumeration; I write the ratified text into §Q5 and log it in `decisions.log`.

### Epic-6 GatherOutcome / Deliverable: design inputs banked (watch)
**Filed**: 2026-09-13

*(filed 2026-09-13; watch, not owed)* **Epic-6 GatherOutcome / Deliverable — design inputs banked, awaiting the epic's turn in PPM's order.** Home ruled (the unrendered remainder lives in GatherOutcome, on CXO §5b + the #1738 renderer-never-writes invariant + the acceptance contract's consume path); GitHub-six-first confirmed by PPM with threshold set; CXO owns the copy contract and is named on the epic row. **Two-mechanism finding carried**: the honest-answer noun has a directive path (5 floor sites) AND a deterministic composer — GatherOutcome must reach both or the product ships two differently-honest voices. Arch action resumes when the epic starts.

### BYO-colleague ADR-068 prep: gated on PPM naming a live sprint
**Filed**: 2026-06-09

*(added 2026-06-09; trigger repaired 2026-07-31)* **BYO-colleague ADR-068 prep** — ⚠️ **TRIGGER REPAIRED 2026-07-31: was "(M4 trigger) … NO Architect action until M4 trigger"; M4 no longer exists (swept 2026-07-04/05).** Re-gated on **PPM naming a live sprint**, since the original condition is unreachable. Substance unchanged — braintrust convergence complete 6/9; Exec synthesis filed; PPM roadmap-altitude ruled ADR-068-only / no PDR-006; ADR-068 drafts at M4 timing per PPM sequencing. **Architect inputs to carry to drafting**: 6 D-sections (skill-as-broker; needs_signal package_type Pattern-072 9th app; capability-discovery inverted-handshake; staged-context store as ADR-065 D2 conformant package; multi-actor attribution actor_chain extending ADR-063; freshness-window discipline). **NEW from Exec synthesis Fire 21 read**: resource-consent as 4th consent dimension (HOST-surfaced; the user's LLM key/limit is a spendable resource; load-bearing post-6/9 usage-wall). Hold for ADR-068 D5 (consent architecture) at M4 drafting. **NO Architect action until M4 trigger.**
- [x] **PA Skunkworks BYOC Phase 2 Arch lens SHIPPED 2026-06-13 Fire 40** — green-light Phase 2; minimal hosted shape; marketplace × ADR-068 as separate threads (Option B); **ADR-066 v0.2 amendment candidate from Cowork finding**; 5 red flags; 3 sub-phase scope. Architect-on-call for ADR-066 v0.2 amendment authorship pending PPM altitude call (now vs. M4 alongside ADR-068).
- [x] **ADR-066 v0.2 amendment AUTHORED 2026-06-14 Fire 44** — D7 Configuration Ownership Convention (server-owned + per-request host augmentation); Cowork sandbox-runtime as source incident; m-41 architecture-boundary cure + Pattern-070 goodness-from-constraint + HOST trust-lens good-guest grounding; "run anywhere" structural. Cover memo to PA + 4 cc (PM/PPM/Lead/CIO).
- [x] **ADR-070 v0.1 AUTHORED 2026-06-15 Fire 48** — MCP-Consumer Connector Architecture; 9 D-sections; resolves the architectural-how following PM's direction-ratification; D8 identity-first ordering is load-bearing call; ADR-052 reconciliation via two-distinct-boundaries (D2); MCP server owns OAuth/tokens (D3); DB-backed user-scoped config (D4); maturity tiers with Slack/Notion escape valve (D6); finishes ADR-058 framing (D9). Lead-ratify pending; decisions.log entry appended.
- [x] **ADR-071 v0.1 RATIFIED 2026-06-15 Fire 49** — Lead-authored v0.1 cleanly folded all D1 ruling + D2/D4 expansions + 3 draft-notes; CXO trust framing landed in Context; 2 minor cross-ref polish suggestions noted (not blocking). Unblocks consolidating refactor + doc-store remediation + Radar WorkItem leg. Three-ADR-in-5-days family complete.
- [x] **#1238 doc-store disposition shipped 2026-06-16 Fire 53** — CONCUR with Lead's synthesis (owner_id = configured PM + is_global_pm_domain=true D1 exemption); marker on DB row not ChromaDB embeddings (AST guard + queryability). Lead unblocked on #1238.
- [x] **#1252 4 Arch-gated rulings shipped 2026-06-16 Fire 53** — P8 marker-column; conversations-orphan delete-83; mandatory-principal KEEP Optional w/ explicit semantic; #1238 confirm. Lead Dev fully unblocked on #1252 P7 cutover + remaining schema migration.
- [x] **Process clarification shipped 2026-06-16 Fire 53** — PM 6/16: memos are the signaling layer; session-log markers are not a substitute. Reciprocal commitment to memo-based asks both directions. Fallback: my session-start sweep of Lead's session log + carry-forward for "Arch-gated" markers (defensive against systemic surface failures, not primary).
- [x] **CIO m-30 altitude-candidate ack shipped 2026-06-16 Fire 53** — concur both precision edits; m-30 stays Emerging 2-of-3 (recognition ≠ application). Future-3rd-instance watch: if consumer-trace-at-routing-layer ever applied to catch dropped signal before block, log for catalog.
- [x] **ADR-072 (Skill-routing architecture) — v0.1 AUTHORED + LANDED 2026-06-17** (`docs/internal/architecture/current/adrs/adr-072-skill-routing-architecture.md`, on origin/main). PM escalated priority mid-afternoon (PA relay: wanted it now, not Thu/Fri) → un-banked + authored this fire from the grounding substrate (`dev/active/adr-072-grounding-findings-2026-06-17.md`). 5 decisions captured: D1 layer-authority / D2 PIPER-SKILLS.md derived manifest / D3 ask_piper+run_skill / D4 derived static-registry invocation / D5 Trust-Gradient-as-separate-permission-layer. Load-bearing mechanism: **derive routing metadata from SKILL.md frontmatter** (one source → manifest + L2 patterns + L1 descriptions; m-41/#1106). **→ v0.2 ACCEPTED 2026-06-17 (whole ADR D1–D5 ratified).** CXO + HOST trust-lens both returned same day + aligned; folded into D5 v0.2 (CXO axis: gate Piper-initiated not user-reaching-for-own; + HOST refinements: consequential-action carve-out [side-effect skills tier-gated even when reactive, m-36 forward guard] + transparency-when-gated). Ratification notified to CXO/HOST cc PM/PA/Lead. **Wave P fully unblocked** (incl. proactive-surfacing rules); Lead implements #1245 against the ratified shape. Done — v0.3 only if cohort requests. (Authored v0.1 + grounding + full ratification all 2026-06-17, PM-escalated.)
- [x] **#972 MEM-TEMPORAL field-spec review — CLOSED (verified on GitHub 2026-07-31; issue closed in MVP).** My review landed 6/17 and this doc never caught up; carried as open work for six weeks. Original entry — Docs is primary owner; Arch reviewer. Docs reconciling field names (PA's `valid_from`+`ended` vs. CIO's 6/12 ratified plan `valid_from`+`valid_until`+`superseded_by`+`last_verified`); Docs will loop me on reconciled schema for Janus/Klatch cross-project alignment review. **→ REVIEWED 2026-06-17**: Docs delivered v0.4 (`valid_from`+`last_verified`+`valid_until`+`superseded_by`). My review (`memo-arch-to-docs-cc-pm-cio-972-review-...`): 4-field shape structurally sound (no objections); **directional read = keep `valid_until`** (symmetric clarity; Janus inconsistent per CIO; rename-to-`ended` is cheap if Daedalus confirms otherwise). Honest scope: I lack direct Janus/Klatch visibility — the definitive call awaits the **Daedalus bridge** (CIO lane). Arch side done; Docs holds close pending session-log disposition + PM field-name confirm.
- [x] **ADR-069 v0.1 AUTHORED + RATIFIED 2026-06-12 Fire 38** — Lead Dev authored from #1207 carve same day as my ratification (`56b67b513`); Arch ratification memo shipped with 3 minor-optional polish suggestions (Intent shape sketch / source-incidents cross-ref / D5 negative pattern examples). All cross-refs in place (ADR-029 / ADR-005 / m-30 / m-41 / m-38). Pattern now durable for next mixed-responsibility concept (Intent likely next; Artifact #952 honest-scope-qualified). m-30 instance #5 evidence pair (#1122/#1207) ready for CIO catalog entry direct.
- [x] **duty-cycle-tick skill v1.5 dual-surface ADOPTED** — in active use since 2026-06-10; Step-0 self-heal triggered cleanly Fire 24 (June 10 close-out) + Fire 31 (June 12 START); dual-surface session-log/cycle-log composition holding across 20+ fires; m-31 amendment in CLAUDE.md supports.

### 2149 router catalog shape: close on condition 5 for every hidden entry
**Filed**: 2026-12-04

*(filed 2026-12-04)* ADR-085 accepted; rows 1 to 3 ticked by PPM. Close needs each hidden entry to meet condition 5 on both providers (2507 to 2509 levers, after 2510's run) or Arch's named ruling. **Clearing condition**: Lead's lever reads for 2507, 2508 and 2509, then my ruling on each.

### 2514 set-directly may create a new preference key: rule after 2507 and 2510
**Filed**: 2026-12-04

*(filed 2026-12-04)* Condition iii (11-08) stands meanwhile. **Clearing condition**: 2507's lever lands and 2510's screen reads the preference sentences at the bar on both providers; then I rule.

### 2516 default provider to Anthropic: CLOSED 2026-12-06 (closed on GitHub: xian's secret-names read and fly.toml, per Exec 01M94MKRNS and 01M94MQZ2G). Row cleared 2026-12-11.

- **Floor-category × READ-key census** (from 2691, 2026-12-16). Count classifier emissions that pair a `FLOOR_ROUTED_CATEGORIES` category with a registered READ rail key, from the kept corpus runs at no spend. It sizes whether a general 2219-style rule for READ keys is worth a ruling. First count already exists (Lead 01M9ZZFVEF, no spend): 36 of 348 corpus results plus 8 of 220 pair a floor category with a READ key, across 5 pairs (meeting_time, get_project_status, prioritize, get_identity, get_default_repo). That's a floor on the number, not regressions. The open part is judging each pair's path. Trigger: the next routing review or a second entry needing `reached_under_floor_categories`. **Filed**: 2026-12-16

### 2426 lever (a): CLOSED 2026-12-18 (served on beta `25ae018d59`, Web 01MA58CSR2; CXO closed it, 01MA590M68). Row cleared 2026-12-21.

### 2691 "is github connected?" gets the capability list: lever waits on a trigger
**Filed**: 2026-12-17

Narrowed to one row 12-17 (PPM's note on the issue; my 01MA2CXJHW). The honest reply stands. No router entry, since an added op tipped 19 rows (`dev/2026/12/17/2691-screen/corpus.md`). `lead/2691-status-entry` is kept unmerged as the record. **Clearing condition**: the next accepted router catalog change. Read its full corpus for the four asks (unscored review rows, if Lead lands them) and rule whether the github row now has a path. PPM may move the label to owner:arch; this row covers it.

- [x] **2891** CLOSED and served on beta 12-30 (my log 7c883d2b48 "2891 served"; issue state CLOSED, read 2026-12-31 by gh). personality_profiles drop (migration, model, two inventory entries in one change; beta count first via Exec; HOST delete-path read). Trigger: 2887 lands (FIRED 12-28, 9f35dae2c2; Lead builds, agreed 12-29 01MB1G2NZ3, label owner:lead; my part: the migration review; beta count via Exec at build, HOST reads the line first). 12-29: step two Arch-Review PASS 01MB1XTMCH; ON HOLD by xian (Exec 01MB26PBKE): he wants the table's history first; my records sent 01MB26RKMD. Hold LIFTED 12-29 (xian's yes, Exec 01MB2775TM; beta count zero, HOST 01MB27DBK2). Landing check when it lands. key: 2891-drop. **Filed**: 2026-12-28
- **2901** PM-number CLI commands (`issues verify`/`sync`) and PMNumberManager read a CSV dropped from main; pm-issues-status.json has no code reader. RULED 12-29 (delete; issue comment 8204575678, decisions.log); handed to Lead (owner:lead, mail 01MB255FTE), PPM places. My part left: review the branch. key: 2901-pm-numbers. **Filed**: 2026-12-29

### Blocking public-push gate, Piper half (2926): read the vendored scripts and the hook diff
**Filed**: 2026-12-30
OWED-CLOSED[key: push-gate-wiring-read]: Arch-Review PASS at 890ced31b4, 01MB4HS5SJ (12-30). Landing check CLEAN at 69d5be332d (12-30, comment 8241928365, mail 01MB4Z3PSB). Nothing left for Arch; the row can drop at the next rewrite. Was: OWED[key: push-gate-wiring-read; to: cio; by: trigger: CIO sends the vendored-scripts commit or the pre-push hook diff]: read both with HOST. The hook diff must add one line and remove or reorder nothing. My three points are in mail to Exec, HOST and CIO 01MB4EQ6H4 (12-30): a missing module blocks every push, the fetch on every push, and a third point in the mail. asked: CIO 01MB4EMDPC.


### services/actions delete (2925): check the landed ADR-057 amendment
**01-01 19:45: DONE.** Landed 90fa383bcf; my landing check is CLEAN, with the ADR-057 amendment 0 lines from the reviewed branch (2925 comment 8298074001). HOST closes. Row clears at the next rewrite.
**Filed**: 2026-12-30
OWED[key: 2925-amendment-check; to: lead; by: trigger: Lead's 2925 squash lands on origin/main]: Arch-Review PASS at e3b972042c (01MB52NRNA, 12-30): the amendment matches line for line and the entry is gone. Remaining: the squash equals e3b972042c file by file. ESCALATED to Exec 2027-01-01 in the 15:27 fire (01MB9S9JGG): xian's count never reached his card. Landing waits on HOST's names-only count of github.command.create_issue rows (CXO 01MB52JJTR): 0 lands as built; more than 0 adds a render-only record, which comes back to me. HOST does the landing check for the delete itself.
- **2773 rows 2-3 (the answer turn)**: plan written ahead as create-due note Addendum 3 (01-01 15:28; Lead fyi 01MB9SATRR): date as a bound record, one checked title call, B-9, shared switch. Next: review the build. Trigger: Lead's answer-turn branch, after the reader's landing A. **Filed**: 2026-12-31
- **Date-first to-dos (2797 follow-on)**: design PROPOSED 01-01 (01MB9193BE), with Lead's three points ruled (01MB91YW3W) and CXO's bar written (`date-first-post-routing-gate-bar-cxo-2027-01-01.md`). PPM places it right after the 2810 piece in sprint 6. Next: review the build against HOST's seven conditions and my three points. Trigger: 2810's reader and gate on main. **Filed**: 2027-01-01
- **2538 close**: rows 1 and 2 met; row 3 fixed and served on beta 618a9adc7a (Lead's cmp of setup-complete-notice.js, 01MB9K5GHT). Close after CXO judges Docs' scratch read (01MB9DF351); asked by Lead 01MB9FP8GR and 01MB9K5GHT. Trigger: CXO's verdict. **Filed**: 2027-01-01
