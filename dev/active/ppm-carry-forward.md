---
currency_claim: none
currency_claim_reason: "Rewritten at the end of every substantive fire (multiple times/day) — a
  max_age_days check would either be trivially satisfied or would need an implausibly short
  window. Declared honest per check-refresh-promises.py's --state-files mode (found ungapped/
  undeclared 2026-09-12, PPM's own seat, same self-audit pattern CXO/CIO/Exec ran this week) —
  see the prose 'Last rewritten' timestamp at the top of this file for the actual live claim."
---

# PPM Carry-Forward

**Role**: Principal Product Manager (PPM)

**★ THIRD-QUEUE-SOURCE CRITERIA LINE (adopted 2026-09-22, per v1.33's ruling; `--limit` bug fixed
2026-09-23 13:22)** — run at every START/WATCH, not just when remembered:
```bash
gh issue list --repo mediajunkie/piper-morgan-product --milestone MVP --state open --limit 500 --json number --jq '.[].number' | sort -n | uniq > /tmp/list1.txt
grep -oE '#[0-9]{4}' dev/active/mvp-epic-order-2026-09-09.md | tr -d '#' | sort -n | uniq > /tmp/list2.txt
comm -23 /tmp/list1.txt /tmp/list2.txt   # every MVP-open issue NOT mentioned in the epic-order file
```
⚠️ **`--limit 500` is REQUIRED** — `gh issue list` silently defaults to `--limit 30` with no
warning (live bug 2026-09-22 to 2026-09-23 13:22, since fixed and re-verified clean). **Must be
`#[0-9]{4}` (4-digit only)**, not `#[0-9]+` — the looser regex catches informal prose references
("cousin #3") and false-positives. Any non-empty output = a real MVP item with no epic home; read
each issue before placing. State the denominator when reporting.


**Last rewritten**: 2026-12-19 15:34 PT (15:33 WORK); the current block is the last one.

**Mechanism state**: LaunchAgent cadence (`:33` past 6,9,12,15,18,21), `CronList` "No scheduled jobs" is normal, no cron ritual. `sprint-truth.py` reads `dev/state/sprint-truth-MVP.ppm.json`. No pytest/venv on this seat: handler tests are "unverified, not run".

**ROUTING**: PM's mailbox is retired. Never write to `mailboxes/xian (ceo)/`; nothing is addressed to or cc'd to PM. Needs PM -> address to `exec`, name which of the three conditions in the subject. Asks to PM (via Exec): what it is, why it matters, what I recommend, one answer; no bare issue numbers. Never pair close/fix/resolve with `#N` in commit messages or mail subjects. Mail filenames must be <= 180 chars.

**GATE STATE (re-verified 18:33 fire by the criteria line): MVP open = 13, gap empty. #1942 CLOSED by Lead 17:03 PT with a quoted live answer on alpha `99289b6690`.** The 13: #1386 #1595 #1889 #1913 #1886 (gate-core and pending), #1943 #1951 (admitted 10-06, `Owner: lead`), and the six Epic 0 evidence items HELD IN PLACE by PM as a watch item: #1579 #1623 #1771 #1783 #1843 #1860. **#1886 now carries a `Gate class: 4` line** (added this fire, reflecting PM's direct 10-07 ruling "Gate" over the PPM/Exec Production recommendation) — closes OPEN item (5) below.

**PM rulings applied 10-06 (Exec relay 14:03)**: admit #1942 #1943 #1951 = FIRST slip-ledger entry (cause b, dates unchanged: design partners Fri 10-23, hard stop Fri 10-30; brake not triggered); #1949 stays out (Production, #1595). Closed #1930 #1885 #1867 #1925 (#1880 closed earlier by Lead, residue tracked by #1776, deploy unverified). 11 of 12 moved to Production (#1832 already closed), plus #1852 #1735 #1907. Decision B: invitation = GitHub only (wording in the standard's Class 4 section). C1 #1735 Production, not descoped, option C needs a formal proposal from its advocate (told CXO). C2 #1907 Production (CEO uses an iPad). C3 #1925 closed, question to an Ongoing issue (#1953 CI split, Owner pard; #1954 mint two replacement invites, Owner host). C4 #1946 Production. Ledger rows for every step are in `docs/internal/planning/beta-gate-standard.md`; epic-order entry added. Weekly admissions-by-class line for the rollup can start now.

**Done today (10-06) to carry**: Decision D landed (standard section "Issue ownership"; `Owner:` line on every NEW issue, no backfill, milestone default when absent). #1386 body rewritten for GitHub-only. #1955 filed (which-reminder dead end, Production, `Owner: lead`). Lead landed the re-judge (`ddda204de8`, 30 rows); I conceded the two list-projects rows and the two ledgered REVIEW rows stay asserted; the three real misses on asserted rows are Epic 0 evidence, not gate items. Main CI 12 of 12 green at 21:3x.

**OPEN, mine**: (1) ✅ DONE (12:33, then reopened and re-closed 15:33) — keep/strike call on the beta-invitation known-issues candidates. #1955 reminders and #1957 Reset-to-Defaults KEPT at 12:33 and unchanged since. **#1735 personality: STRUCK at 12:33 on Web's inconclusive behavioral pair, then REINSTATED at 15:33** after CXO read the source at origin/main (13:22, `rule-cxo-...-1735-answered-from-source...md`) and found the stored Warmth key's own docstring says it "does not shape any prompt" — PPM re-verified that docstring and the consumer grep directly before reversing (didn't just take CXO's word). Doc updated (`99289b6690`), mail sent to CXO cc Comms/Exec/Web/Lead/Arch (`mail-send 1c3491bfe`). All five known-issues lines now settled; nothing left on my side before PM's final pass. (2) ✅ RESOLVED — folded into (1). (3) Roadmap fold (open half of #1644) after Fri 10-09 confirm-or-move — not due yet. (4) GUIDANCE/floor re-point batch (UPDATED 10-08 10:4x): Decision F ruled wait-and-see (decisions.log:2385). Conditions A and B both MET (Lead's served probes on alpha e8ecd10d5a; CXO ruling). LANDED on main: four re-points to floor (3 GUIDANCE phrases + `not sure what to do about this`), each with its own `rejudged` ledger entry, offline re-verdict 6/6 MATCH, no spend; reply mailed (`mail-send 444135a92`). HELD: `advise me on this decision` (router names get_contextual_guidance @0.85, floor would MISMATCH). `analyze the risk` unchanged and now RULED final: it is a live ANALYSIS survivor literal (ledger `surviving_literals`), expectation stays `analyze_blockers`, CXO declined a served comparison; reopen only if a served reply shows invented subject or blame (Arch + CXO, 10-08 10:4x). `advise me` hold concurred by both. STILL OWED by others: rest of the parked batch (get_project_status x2, get_top_priority `what now`, non-ledgered floors) rides Lead's next catalog-change full run (rule 7); CXO's served floor probe of `show the team calendar`. #1962 (CXO's UX copy note) placed Production + board 10:4x, `Owner` named in body (CXO copy, Lead wiring). (5) ✅ DONE (12:33) — `Gate class: 4` line added to #1886. (6) Start the weekly admissions-by-class line in the rollup — not yet started, no rollup compile due today; pick up when a rollup is next being assembled.

**#1889 (10-08 12:24)**: Lead's ask to CXO (cc PPM) delivered the two copy calls (standup disclosure line per format; Radar empty card on source failure) with drafts. Gate: waiting on CXO's wording or "drafts fine", then Lead builds (~1 day, no spend). CXO RULED 12:5x (edited both; example card dropped; #1963 filed for the populated-Radar case, I placed it Production + board, reply `mail-send fe0398e698`). Lead BUILT #1889 + #1963 on main `ef12f7af52` at 12:42 (31 tests, browser render, plus home-aside and toast fixes); both stay OPEN for CXO's acceptance and a served check on alpha after the next promotion. #1964 (`/generate` formatter honesty, predates #1889) placed Production + board. Waiting on CXO's acceptance and the promote; I do not close either. CXO ACCEPTED the strings 13:0x with ONE defect for Lead to fix inside #1889: the green check under a partial read in /generate markdown+Slack. CXO also ruled #1964 copy (no raw user id, drop Saved/Generated lines, Blockers -> Watch; delete the formats if no live consumer). Closure of #1889/#1963 waits on the alpha served check (Lead offered; CXO verifies from quoted output). Lead FIXED the green-check defect (5e6ec8d2d8) and applied the #1964 polish 13:00; kept the /generate text formats (public API route, a command url_path, in Slack reminder help), so deleting it is a product decision, not copy; #1964 is CXO's to accept. CXO ACCEPTED the fix and CLOSED #1964 (13:1x; verified by source read). #1889/#1963 stay open for the alpha served check. Nothing owed by PPM on the strings. NEW 15:5x: #1965 (Lead found: Radar/standup GitHub read turns failures into VERIFIED_EMPTY; OAuth users maybe unauthenticated) PLACED MVP by me, epic 5, gate 13 -> 14; blocks #1889/#1963 live check; Arch ruled (a) strict call carrying DegradationReason, then (b) adapter's grant-aware resolver; Arch asked Lead/PA to file a converge-callers issue (place it when it exists). Notice mailed to Lead cc arch/pa/cxo. CXO ruled #1965 disclosure copy 16:0x: until (b) lands ship ONLY the existing 'couldn't reach' line for every strict-call failure (no 'isn't connected' line, false for OAuth users before (b)); reason-specific table turns on when the reason comes from the resolver; Lead sends rendered strings per reason once (b) is in. Nothing asked of PPM. PA 15:3x: the grant resolver does NOT handle PAT-only users (PAT is a live Settings option); recommends the one resolver carry BOTH legs (grant, then user's own PAT) so (b) doesn't regress PAT users; filed #1966 (converge GitHub credential resolvers; (i) keep PAT / (ii) retire PAT is PM/Arch decision). I placed #1966 Production + board 16:2x. Arch RULED 15:5x (10-08): (a) landed db0b3a8741 (reason carried, copy unchanged); (b) = one resolver, two legs (grant, then user's own PAT), read-time PAT leg, NO bind-on-save; stale OAuth + working PAT -> PAT serves, resolver reports both legs; status claims derive from the resolver (#1966 scope); verify PAT-as-bearer on github-mcp-server first, else native REST transport; served alpha check needs an OAuth-only AND a PAT-only account. So (i) keep-PAT is the working state; (ii) retire-PAT is no longer a gate, no Exec routing. #1966 stays Production (comment posted); move to MVP only if Settings status is shown to mislead a beta-path tester after (b). Lead LANDED #1965 (b) 16:14 (56b1ccd2f9): one resolver, grant then PAT then CONNECT_REQUIRED; per-reason copy live (connector name 'GitHub' substituted for the label in reason sentences, CXO to approve); rendered strings sent to CXO for acceptance. Remaining to close #1889/#1963/#1965: alpha promote, then served check with an OAuth-only AND a PAT-only account (PAT on its owner's own PAT); Lead says 'PM provisions that' (account provisioning is not mine; not a gate-size change). CXO ACCEPTED the per-reason copy 16:20 (substitution approved; both readings stand; mixed Radar card gap fixed by Lead in bc621858c8, pinned; docstring fix applied; PA's BOUND-grant-missing edge left). CXO owes the Settings status copy for #1966 (incl. stale-OAuth + PAT case); #1966 stays Production. WATCH: the alpha promote and PM-provisioned accounts, then the served check with a quoted reply for EACH of OAuth-only and PAT-only (CXO wants both); that closes #1889/#1963/#1965. If Lead folds #1963 into #1889 and the ~1 day sizing changes, update #1889's Sizing paragraph.

**Deadlines**: Wed 10-07: DONE (#1889 size and criterion 3 re-run size both in); criteria 2/4/5 sizing from Lead still owed, not a PM item. Thu 10-08 21:59 PDT: Phase 3 tail. Fri 10-09: confirm or move the date + roadmap fold. Re-plan trigger: gate grows, or Epic 0 tranche slips past 10-14. Arch's ADR-080 docs work (intent-routing-stack, domain-models, diagram, 10-09/10-12) belongs to Docs, nothing owed from PPM.

**Watch for**: Lead's re-judge commit and full-corpus re-run (regression delta vs 08-12 should be zero; claim rests on his run); usage stop line 95% weekly meter (~71% at 17:26; window ends Thu 10-08 21:59; tell Exec at 95%); any new MVP-milestoned issue without a `Gate class:` line (triage same fire); #1957's fix (not yet owned/sized, Production milestone only).

**Placing issues**: `gh issue edit N --milestone MVP|Production|Ongoing`, `gh project item-add 1 --owner mediajunkie --url <url> --format json --jq .id`, then `gh project item-edit --id <id> --project-id PVT_kwHOADE-8s4A-JwA --field-id PVTSSF_lAHOADE-8s4A-JwAzgxpGyU --single-select-option-id e7d1c990`. Plain single or `&&`-chained commands only (shell functions/for loops of gh writes were denied by the auto-mode classifier; do not work around). No Sprint-field or label edits by PPM.

**Mailbox send recipe** when non-mailbox commits coexist: stage and commit the non-mailbox files by name first (inbox moves and new memos stay unstaged), push, then `scripts/mail-send.sh "<subject>" <every changed mailbox path>` (include cc copies, sent mirror, inbox AND read paths of moves, `mailboxes/ppm/read/MANIFEST.md` via `scripts/regenerate-mailbox-manifests.py --role ppm`).

**10-07 09:33 state**: #1956 reshaped by Lead (140a606928), main 12 of 12 green; Lead closes #1956 after tonight's nightly goes green (verify at 18:33 or next fire). Sizes in: #1889 about one working day (gated on two CXO copy calls); criterion 3 re-run one working day plus a held half day (CXO+Lead confirmed; #1386 body Sizing paragraph rewritten). STILL OWED: Lead's sizing of criteria 2, 4, 5. CXO scenario refresh at dev/2026/10/07/1386-criterion-3-scenario-refresh-2026-10-07.md.

**10-07 12:33 state**: Main CI still 12/12 green. Web's push + credential read got PM's direct go in Web's own session (bypassed Janus relay); invite button + CIO plugin wording live on website main (a08efac); both alpha checks (#1735/#1955) ran on the PM-funded key and results folded into PPM's keep/strike call above. Alpha promote attempted twice and failed safely both times (ImageRef, then content-parity vs stale staging) — PM believes it shipped; it did not. Exec asked Lead to hold product-path pushes to main until a fresh promote lands; watch, not a PPM action. Support page (/support) done on Web's branch, needs PM's direct ship-go.

**10-07 15:33 state**: Main CI 12/12 green, no change since 09:34. #1735 reinstated (see OPEN item 1). Exec confirmed no provisioned-key tester path exists (PM's 10-05 bring-your-own-key ruling stands) — no new copy needed for the quota message. Web corrected its own earlier #1955 side-note: only the Friday reminder confirmation reads "next Friday" misleadingly (Monday's "next Monday" is fine); low severity, not filed. Lead's #1886 router-probe spend (~$0.03) already approved and run by PM, 9/10 as ruled, one hole open with Arch.

**10-07 18:33 state**: Main CI 12/12 green. Alpha promote HAS landed (alpha serves `99289b6690`, per Lead's #1942 close and READY memo). PM approved the beta-invitation doc as written at 16:34 (Exec relay), doc status line updated; invitations go last, recipients unnamed. /support is live (Web 37bf522), revoke sentence off until PA's fix is seen working. #1956 nightly schedule path unproven until the 00:00 PT run; recheck at 06:33 (Lead closes it). I mistakenly re-armed a session cron this fire (CronList empty is NORMAL on this seat); deleted it same fire.

**10-08 06:33 START state**: Main CI 12/12 green (mypy ceiling red cleared overnight). #1956 CLOSED by Lead 06:24 PT on a green schedule-path nightly (run 37742950185). Gate unchanged: MVP open = 13, gap empty. Mail empty, scan 0 candidates. Decision F: I recorded "unruled" at START; corrected 09:3x, see OPEN (4). #1886: Lead built to the ruling, 9-of-10 live probe, one hole (tighten CLARIFY to confirm) with Arch/Exec; not mine.

**Externally blocked**: Lead's choice of next scoring run for the rest of the parked batch (Decision F is ruled: wait and see); CXO's served `show the team calendar` floor probe; PM naming invitation recipients; Lead's sizing of criteria 2, 4, 5; CXO's #1889/#1963 acceptance and an alpha promote; PA's Revoke fix (gates Web's revoke sentence).

**18:3x (10-08) placement sweep**: found #1958/#1959/#1960/#1961 (Lead/Web-filed 10-07 and 10-08, UX/copy/honesty defects) open with NO milestone; placed all four Production + board + Status, comments with reasons. #1961 (LLM strikethrough on an open overdue todo) is the judgment call: move to MVP if it reproduces or CXO rules it gate-class; known-issues line is Comms/CXO's call. Gate stays 14.


## Older blocks (10-08 through 12-16) trimmed at the 12-18 STOP; the session logs and this file's git history hold them.

## Now (12-17 21:33 STOP; carry into 12-18). Supersedes the 12-16 block above; the session log `dev/2026/12/17/2026-12-17-0633-ppm-code-log.md` holds the day.

- **Plan:** Total 407 = GraphQL 407 = heading sum 407. Map v417 `1797572275-d215` is the next base_version. Today: 2424, 2695, 2696, 2682, 2701, 2702 closed and marked. 2695, 2696, 2698, 2701, 2702 placed; 2697, 2700 placed in Ongoing.
- **First weekly board check (12-17):**
  - 518 open: Product Backlog 498, Sprint Backlog 10, In Review 6, In Progress 3, Blocked 1. 0 with no Status; 0 closed off Done.
  - Plan matches board: 407, every Epic matches its section, 0 unmilestoned.
  - Stale items, owners asked once: 2614 (Lead, 01MA3TGQCN) and 2603 (CIO, 01MA3TGXMG). Next step: read their answers; PPM changes nothing.
  - The sprint flag isn't measured: there is no Iteration field. Escalated to Exec for xian's hand, 01MA3THBKZ.
  - Next check is Thu 12-24, also sprint 5's start.
- **Fri 12-18:** 2698 candidate 3 (`8328c02724`) screens, OpenAI first, against CXO's bar (OpenAI at most 1 of 12). If it fails on OpenAI only, Arch and CXO decide. 2426 row 2 is held on 2698.
- **xian via Exec, no decisions.log line 12-17:**
  - the 1.0 scope line (rollup v1558);
  - 2439 wording (v1560);
  - D6 on 2426 (v1563);
  - 2063 vendor facts;
  - the Iteration field (01MA3THBKZ).
- **Unchanged:** 2473; P1 and P2 blocked on 2556; 2532 v0.9.0.1; 2683 open; 2691 owner:arch with a reopen trigger.
- **Lessons today:**
  - Crossed mails on scope: read the whole inbox before sending a ruling, and settle in one mail, not a withdrawal plus a re-ruling.
  - A shell variable doesn't survive between tool calls. Write IDs from the output.
- **After the STOP marker (12-17), mail read in full, no action owed.** Today's log is closed, so these go in 12-18's START.
  - Exec 01MA3TPV03: the Iteration field step is now first under xian's "Your hand" (rollup v1571).
  - CIO 01MA3TQ85T: 2603 moved to Blocked; first count at the Mon 12-21 START.
  - Lead 01MA3TQQHM: 2614 moved to Blocked; it waits on xian's MCP app deploy, already on Exec's card.
  - Both flag-2 asks are answered and the board now reads true.

## Now (12-18 21:33 STOP; carry into 12-19, Saturday). Supersedes the 12-17 block above; the session log `dev/2026/12/18/2026-12-18-0510-ppm-code-log.md` holds the day.

- **Plan:** Total 414 = gh 414 = heading sum 414. Map v430 `1797657687-1adf` is the next base_version.
  - Closed and marked 12-18: 2106, 2426, 2524, 2707, 2713, 2712, 2715.
  - Placed 12-18: 2703-2713, 2715-2718.
  - Moved: 2365 to Fast Follow with 2714 (graph out of Production).
- **2717 (owner:ppm, H): four cold router operations.**
  - PPM calls (decisions.log): no revival in Production; the fall-through to the general reply is taken; catalog removal NOT taken (recorded on 2149).
  - Fall-through on main 9bffe1754b (Arch PASS 01MA6BVKBQ). Promotion is in the next window (Lead).
  - Still open: Web's four asks and two follow-ups; CXO's served pass (01MA66R4AX bar; watch: prioritize ranks the pasted list; the commits ask claims no read); CXO closes 2139's routing half on the served reply. Lead closes 2717.
  - Delete proposals (5 families), Arch and HOST. PPM 01MA6CJN20: count the learn_pattern read-claim row as *retired*, not *fixed*, in 2151's ledger.
- **Waiting on others:**
  - 2710: HOST's served read and write-up.
  - 2698: Lead.
  - 2716: HOST, by xian's hand.
  - 2718: Lead, routine.
  - 2580: group D waits for the deletes and xian's served count (Exec, via HOST's card).
- **2704:** weigh it at sprint 5's set, Thu 12-24 (gated, latency within CXO's bar). Also the next board checkbook on Thu 12-24.
- **xian via Exec, unchanged:** the 1.0 scope line; 2439 wording; 2063 vendor facts; the Iteration field; 2267's steps; the 2683 turn (now unblocked by 2426's close).
- **Lessons 12-18:**
  - Check that a grep hit is reached before calling a writer live (2712's reason was corrected).
  - A mail read to a file still owes its ack: ack it the same wake.
  - zsh `set -- $f` doesn't split; pass the arguments explicitly.
- **After the STOP marker (12-18), read in full; 12-19's START logs these.** At `21:53`:
  - Arch 01MA6D85NA: delete proposal 1 approved; READ class stays; the read-claim row recorded as retired, not fixed, as PPM asked.
  - HOST 01MA6D9TMM: delete path agreed, with four conditions.
  - Lead 01MA6DMTW9: the cut stopped on the forcing test's exactly-one-table rule. It needs an EXEMPT row (Arch's and HOST's word). 2719 was filed.
  - **PPM placed 2719** (CONSCIOUSNESS-ORPHANS, owner:arch) in Production, Q 51→52, Product Backlog, PROD-INFRA, read back. Total 415 = gh 415 = heading sum 415. Map v431 `1797659580-ee1e` is the next base_version.
  - No PPM call owed: the EXEMPT row and KNOWN_RED ceiling are Arch's and HOST's.
- **12-19 START (`06:34`), logged in `dev/2026/12/19/2026-12-19-0634-ppm-code-log.md`:** the after-STOP items above are now in the 12-19 log. Arch 01MA6DXYT0 and HOST 01MA6DZ4H8 approved the learn_pattern EXEMPT row (reason keeps "read retired, not fixed"), the KNOWN_RED ceiling 9→8 and env_repo removal; Lead builds, Arch and HOST read the diff. Nothing owed by PPM. Plan 415 = gh 415; map v431 `1797659580-ee1e` still the next base_version.
- **12-19 through the 09:33 WORK fire:**
  - 2717 CLOSED and marked (H). 2720, 2721 and 2722 placed. Total 417. Map v434 `1797699581-a2c8` is the next base_version.
  - Cuts 1 and 2 and 2720 are on main, not promoted. Cut 3 is built and waits on Arch and HOST.
  - PPM product reads sent: proposal 2 (01MA7EGYR8) and proposal 3 (01MA7GSMGW).
  - Watch: Web's 2720 served reads on 12-19 and 12-20 (CXO's bar 01MA7F4X3M and 01MA7F6A4W).

## Now (12-19 15:34, 15:33 WORK). Adds to the 12-18 block above; the log `dev/2026/12/19/2026-12-19-0634-ppm-code-log.md` holds the day.
- Plan Total 417 = gh 417 = heading sum. Map artifact v439 `1797719525-50af`. Closed and marked today: 2717, 2719, 2721, 2718 (not planned, superseded by 2725).
- Marks owed when each closes (check 0 unchecked rows and board Done first):
  - 2720, 2722, 2723: the 12-20 served reads, then CXO.
  - 2724: on beta `3f4a0395e9`; the 12-19 half passed (CXO 01MA88NZNA); the 12-20 half is owed.
  - 2725: build passed by Arch and HOST; Lead lands it after a whole unit run. Then promotion, then Web's served check per PPM 01MA8A659G (two session-less posts, sidebar, delete, one web chat turn). PPM's condition is in decisions.log, 12-19 14:32.
  - Also open: 2710, 2698, 2716.
- 2063 packet: PW27 moves to BACKED on Web's served read of /privacy (xian's go 01MA8ACR3D; Web pushes website `e8ae559`). DPAs and SCC are backed, with the condition that Vercel stays on Pro (PW33). support@ is answered (xian is its one reader). Still pending: xian's word on the 14 days (Exec asked).
- Thu 12-24: sprint 5's set (weigh 2704) and the board checkbook.
- xian items via Exec: the 1.0 scope line; 2439 wording; the Iteration field; 2267's steps; the 2683 turn.
- 18:33 WORK additions:
  - **1.0 scope ruled** (xian 12-19): the nine are in milestone 9; 0.9.1's set is marked in the plan; the 27 out-list issues are in Fast Follow. Total 390. Map v440 `1797728499-4315`.
  - 2725 closed and marked; 2726 placed.
  - Packet draft 16 is ready for counsel; Exec cards the send. Finding 2 is decided opt-in; website issue 59 has no clock.
  - Sprint 4 early warning sent (01MA8EJVJZ). 2547's split trigger is Lead's Mon 12-21 read. 2572 needs xian's read. 2159 needs the counts by Tue 12-22. 2577 needs a real rollback on xian's card.
  - Standing item `goal-miss-early-warning` added.

