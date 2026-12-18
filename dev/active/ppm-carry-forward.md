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


**Last rewritten**: 2026-12-12 21:34 PT (21:33 STOP; the current block is the last one, "Now (12-12 21:33 STOP...)").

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


## Day-close 2026-10-08 21:3x PT
Gate 14 open MVP (see log). Tomorrow first: Fri 10-09 confirm-or-move date plus roadmap fold; weekly admissions-by-class rollup line; WATCH: alpha promote and PM-provisioned OAuth-only/PAT-only accounts for #1889/#1963/#1965 served checks (CXO verifies). Freeze-detect rc=1 at 21:33 was busy-cohort suppression (108 commits), not a freeze.


## 10-09 06:37 START
Brake FIRED (second slip = #1965 admission, found and ledgered 10-09). Memo to Exec cc Lead sent: PM chooses hold 10-23/10-30 (my rec), cut scope, or later date. BLOCKED on PM's answer (filed 10-09; smallest answer: "hold" or a date); Exec escalation if no answer by Sat 10-10 06:33. Roadmap v18 fold waits on it. Owed from Lead: Phase 3 tail status (no report found). New rule for me: every MVP placement = ledger row + `Gate class:` + `Owner:` in the same fire. Weekly admissions-by-class rollup line still to do (unblocked).

### 10-09 07:05 update (mail wake: four Lead/Arch memos)
- Phase 3 tail is stated as **125 routing literals (recount 10-09: FILE_REFERENCE's 30 are a context flag, not routing; no deletion)**. Ratchet ceiling stays 155. Ledgered as a recount, NOT a slip; 0 days; the ~2-day estimate and ~110-120 band unchanged. Never present 125 as progress.
- PM's spend answer is now conditioned: the ~$1.70 scoring run uses the key in Lead's seat Keychain (masked …6wAA, unverified whether it is the capped `beta-testing` key). A useful PM answer is "yes, on key X" (cap raise first, or a different key placed via KeychainService). Lead sent this to Exec directly; no PPM memo owed. Part-run is no evidence (rule 7).
- Still blocked on PM via Exec: hold/move the dates; the spend yes. Exec escalation if no answer by Sat 10-10 06:33.

## 10-09 09:36 update
- #064 workstream review filed (dev/2026/10/09/workstream-064-ppm-2026-10-09.md, mailed to exec). Nothing else changed: gate 14 open MVP, slips 3, 0 days moved, brake fired. Still waiting on PM via Exec: hold or move 10-23/10-30, and the spend "yes, on key X" (escalate Sat 10-10 06:33). Roadmap v18 fold waits on the date answer.

## 10-09 mail-wake update
- PM ANSWERED (09:46, via Janus/Exec): HOLD 10-23/10-30, watch for slippage; scoring run approved. Ledgered. Tripwire stays: Epic 0 evidence tranche not done by Wed 10-14, or the gate grows -> bring the choice back same day. Roadmap v18 fold is unblocked (Docs's). Escalation to Exec on Sat 10-10 06:33 is no longer needed. Remaining: #1889/#1963/#1965 closure (test accounts per CXO's source read, alpha promote, CXO served check); #1966; Lead's criteria 2/4/5 sizing; #1886 (Lead's).

## 10-09 10:0x update
- Lead corrected the Phase 3 tail: ~56 deletable now, ceiling 155->~99, tail 125->~69, no spend; deleting today. Slip row annotated, NOT reversed. WHEN Lead reports the deletion landed + gate-measured: ledger a symmetry row (count stays 3, 0 days), tripwire Wed 10-14 check.
- ROADMAP v18->v19 FOLD is mine (Docs confirmed, #1644 open half). Deferred to a FRESH SESSION: first item 10-10 06:33. Inputs: dates held 10-23/10-30, gate 14 (standard), release-model.md, slip ledger, decisions.log since 07-16.

## 10-09 11:23 update (supersedes the 10:0x entry above)
- Lead's 56-literal batch WITHDRAWN (did not land, 95 regressions). Tail still 155/125, ~2-3 working days, Lead re-measures Monday 10-12. Tripwire Wed 10-14 is AT RISK. Slip 06:40 stands.
- #1969 ledgered as 4th entry (gate 15, 0 days, Gate class/Owner added). Waiting on PM via Exec: does "gate grows again" count; option to move criterion 3 to Production. When ruling arrives: ledger it, move the issue if told, update order doc.
- Still: ledger Lead's resolution row when a deletion lands and gate measures; roadmap v18->v19 fold = fresh session 10-10 06:33; #1889/#1963/#1965 closure; #1966; Lead's criteria 2/4/5; #1886 (Lead's).

## 10-09 12:52 update (supersedes the 11:23 entry where they differ)
- #1969 CLOSED 12:50 PDT (Lead, ca5eebb8d7); gate 15 → 14; close row ledgered. Slips stay 4 logged, 0 days moved. Criterion 3 moot (no Production move needed).
- Open for PM via Exec: the gate-growth question is narrower (grew to 15, back to 14 same day); the Epic 0 tail tripwire (Wed 10-14) is the live one. Phase 3 tail still 155 / routing 125; Lead is writing corpus rows now; Monday 10-12 re-measure is the number I ledger against 10-14.
- Blockers unchanged: #1889/#1963/#1965 closure, #1966, criteria 2/4/5 sizing, #1886 (Lead's), roadmap v19 fold (fresh session 10-10 06:33 START).

## 10-09 13:29 update
- Phase 3 held rows: expectations ruled (mail to Lead). Delete family = 3 named survivors until #1935 (Arch, option c); band arithmetic corrected to 155 minus 44 = 111 best case (not 113). 10-14 target NOT redefined. Waiting: Lead lands rows, runs the approved scoring run; Monday re-measure.

## 10-09 13:44 update
- Lead landed Phase 3 rows (`41da0296a2`): corpus 563, 27 literals licensed under alpha's live set, projected ceiling ~128 / routing ~98 pending the deletion lane (rule 10). Projection, not a landed number; no band change by me. Lead owes Monday 10-12 re-measure.
- #1970 (consent framing to router) placed Production + board by me 13:4x, Owner Arch design / Lead build. Gate 14, unmilestoned 0.
- Arch ruled `framing: declarative` asserted NOT-EXECUTE; both held rows land. CXO owns the consent-behavior-change reaction (five verbs).

## 10-09 15:55 update
- Lead measured the Phase 3 tail: ceiling 129 / routing 99 after 26 rule-10 deletions (quoted; I re-counted the ceiling = 129, 36 lists; 99 not re-run). Recount, not a slip; 0 days; ledgered in beta-gate-standard.md.
- LEDGER CALL: Wed 10-14 check reads the ceiling (headline) with routing beside it; band 110-120 not yet met on ceiling (129). Whether "tranche done" means ceiling/routing/other = PM's, asked via Exec 15:5x. Do NOT redefine the tripwire myself.
- Next: Mon 10-12 Lead re-measure -> resolution row; Wed 10-14 check same day to Exec if tripped.

## 10-09 16:05 update
- Red main `Tests` was Lead's IDENTITY deletion (7 pins outside tests/unit); fix 95c8a9286d; run on 75a8eb0232 in progress at 16:05. WATCH it: red -> mail Lead. Alpha promotion of the 26-deletion batch HELD until green (Lead agreed).
- Rule 10 amended by Arch: CI full tier, llm mark = retirement needing row citation. Supersedes "full tests/unit" wording.
- Tripwire reading question is on rollup v119; Exec relays PM's answer (OWED to ppm). Until then 10-14 check reads ceiling (129) with routing (99) beside.

## 10-09 16:25 update
- Main `Tests` GREEN on 75a8eb0232 (verified by me; 12 of 12 workflows). Promotion hold condition met; promotion itself is PM's. Watch item closed. Chunk 8 (6 literals) pending on amended rule 10; ceiling will drop below 129 when it lands (Lead's figure, ledger as recount).

## 10-09 16:40 update
- Ceiling 124 (my recount). Recount, not a slip; ledgered. Band 110-120 not met yet. Watch: CI `Tests` on chunk 8's commits. Routing tail after chunk 8 unknown to me.

## 10-09 17:55 update
- #1973 landed, no restores. Ceiling 121 (my recount), routing tail 91 (Lead's). Ledgered recount, slips 4, 0 days. Band 110-120 not met (121). Watch: Tests CI on f0ac5db8d0 (in progress 17:54). 10-14 check reads ceiling with tail beside; PM's reading still owed via Exec. Surface-2 credit Anthropic-only (OpenAI 429) is with Exec.

## 10-09 18:35 update
- Tests CI watch item CLOSED: green on f0ac5db8d0 (landing head). Ceiling 121, tail 91 (Lead's). Slips 4, 0 days. Nothing new in mail. Same deferrals + blockers as 17:55.

## 10-09 18:55 update
- Alpha at 4bd1a236e9 (verified), same code as f0ac5db8d0; deletion batch landed + promoted. Served checks unrun (Lead's credential question). Ceiling 121 / tail 91. Slips 4, 0 days. Tripwire reading still owed via Exec.

## 10-09 21:35 STOP
- Day closed (DAY-CLOSED marker in the session log). Tomorrow 10-10 06:33 START: fresh-session roadmap v18->v19 fold (open half of #1644); read Exec for PM's tripwire reading; Lead's served checks status; Mon 10-12 re-measure is the resolution row; Wed 10-14 tripwire check. Gate 14, slips 4, 0 days, ceiling 121 / tail 91 (Lead's).

## 10-10 05:21 update — roadmap v19 fold DONE
- ROADMAP v18->v19 fold landed (open half of #1644): v19.0, archive at historical/roadmap-v18.10-2026-10-10.md. Sections Exec Summary / MVP Sprint Status / Autonomous Ops / Distribution banner-marked HISTORICAL, not rewritten. If PM or Docs want those four rewritten rather than bannered, that is a separate pass.
- OPEN, mine: Enterprise milestone due_on mismatch (GitHub 2028-10-30 vs decisions.log 09-06 2027-10-30). Send to Exec for PM (not mine to set). Tripwire label is Wed 10-14 (my inference; xian never named a day).
- #1644 CLOSED by Docs 10-10 after its audit re-run came back clear (Docs memo filed to read/). Only the Enterprise due_on mismatch remains, with Exec for PM.
- 10-10 05:39: Exec acked Wed 10-14 (relabelled its files, row 83 closed) and put the Enterprise due_on question (2027 vs 2028) on the rollup. WHEN Exec relays PM's answer: update the roadmap Timeline Enterprise bullet (drop "unreconciled"), note it in the log. Blocker: PM's answer via Exec.
- 10-10 13:07 xian via Janus (13:06): (1) Web runs alpha's served checks (#1959, #1960, "delete the first two reminders", and Lead's list) with its existing test login; Web reports to Exec and Lead. This replaces the "Lead's credential question" blocker on served checks, and moves who runs the checks for #1889/#1963/#1965 closure evidence (watch Web's report; CXO's served-check role on those three is unchanged until Exec/Lead say otherwise). (2) Spend limit raised by xian, number not given; Lead to confirm next scoring call served; I treat the scoring blocker as lifted per xian, not measured (ledger note updated). (3) OpenAI top-up pending, do not count OpenAI legs. (4) "No Undo" crossposts done (Docs's). Still open: Enterprise due_on (PM via Exec); tripwire reading of "tranche done"; Mon 10-12 re-measure; Wed 10-14 check.
- 10-10 13:17 xian via Janus: tripwire reading ANSWERED. "Yes, take Exec's rec, leaving it as PPM set it": Wed 10-14 check reads the ratchet ceiling (headline) with the routing tail beside it. Ledgered in beta-gate-standard.md. Remove "tripwire reading" from the open list. Still open: Enterprise due_on (PM via Exec); Lead's served-scoring confirmation; Web's served-check report; OpenAI top-up; Mon 10-12 re-measure; Wed 10-14 check (state the ceiling-vs-band reading that day, via Exec).
- 10-10 18:4x Lead ask (18:28): fresh full run exposed 8 masked ledger rows; 6 restores + 2 surface-2 credits land tonight, ceiling 121->127 (Lead's). I replied: re-judge `I need a status report` -> get_project_status; `where should my focus be today` -> get_top_priority, CXO owns the 10-01 original (needs CXO yes/no). OWED: after Lead's landing commit, re-count the ceiling with `scripts/pattern_literal_counts.py` and ledger the figure; when CXO answers, ledger it. Classification of the 127 recount (rule (c) candidate) waits for Mon 10-12 + PM via Exec; I propose no date.
- 10-10 18:5x re-judges CLOSED: CXO yes on status/progress report -> get_project_status, NO on focus-today (stays attention_query; I conceded). Arch approved the 8-row disposition + freshness rule. OWED still: re-count ceiling after Lead's landing commit (Lead's figure 127); classification of the recount (rule (c) candidate) Mon 10-12 + PM via Exec. NOTE host fault: bare `gh` times out since the 10-10 reboot; use `GODEBUG=netdns=go gh ...` (Pard; fix needs xian's sudo). A bare timeout = "unverified", not red.
- 10-10 19:1x Lead landed (merge 1110c6a03a); I recounted ceiling = 127 (36 lists). CI on the merge in progress at 19:1x: re-check `GODEBUG=netdns=go gh run list --workflow Tests --branch main`. Open and not mine: Arch (two liveness evaluators disagree), CXO (progress report row). Classification of the recount waits Mon 10-12 + PM via Exec.
- 10-11 08:2x Lead's early re-measure: ceiling 127 (PPM recount 127), tail 97. Sizing in beta-gate-standard.md. My arithmetic: headline needs -7; PORTFOLIO 2 (Lead running today) + STATUS 2 (Arch liveness fix) + rule-10 bucket 20 could reach band without router work. Wed 10-14 check = "at risk", not "likely trip". I answered #1951 verdicts (link-repo REVIEW; key-tasks floor). OWED: Mon 10-12 resolution row on Lead's reconfirm; Wed 10-14 check (print ceiling + tail, via Exec). Seat note: 21:33 and 06:33 fires did not run (no heartbeat commit since 19:14); 10-10 log wrapped late 10-11.
- 10-11 08:4x Arch: evaluator split = mis-serve proof (not floor liveness); 2 of 6 restores claim the wrong op (focus-today, upcoming milestones) so restore nothing; STATUS partial (2) licensed now (127->125); focus-today literal waits on CXO; filler stays in tail = 97 (supersedes my NOT_ROUTING note). Ledgered. I advised "land the restores" on 10-10 without a claim-vs-ruled-op check: own it if asked. Wed 10-14 stays "at risk".
- 10-11 08:5x Gate reachability corrected: Lead's sequence 127->124->121->120; below 120 needs CXO's #1974 ruling (16 pleasantry literals held). Wed 10-14 most likely reads 120-124 = likely trip (supersedes "at risk"). Heads-up sent to Exec (no PM ask yet). #1951 closed by Lead. My earlier sum wrongly counted PORTFOLIO 2 (HELD): corrected. OWED: Mon 10-12 resolution row; Wed 10-14 check (print ceiling + tail 97, trip -> Exec same day); watch for CXO's #1974 ruling and Lead's landings (COMPLETION_HISTORY lane, STATUS+PRIORITY, PORTFOLIO).
- 10-11 08:5x CXO ruled #1974 KEEP: 26 pleasantry literals permanent floor; band unreachable below 120 (cheap path ends 120-122). PM-needed memo sent to Exec: what does Wed 10-14 read against (band as set / re-based / other)? Until answered the Wed check reads against the band as set, permanent floor named beside. Rule (c) classification Mon 10-12 (after Lead's reconfirm). Do NOT redefine the band myself. Wed: print ceiling + tail 97 + permanent-floor note, via Exec the same day if it trips.
- 10-11 08:5x Lead landed COMPLETION_HISTORY (merge 9cb5e45c1e): ceiling 124 (PPM recount 124), tail 94 (Lead's). Lane running STATUS 2 -> PRIORITY 1 -> PORTFOLIO 1: 124->122->121->120 = Wednesday best case (band top edge). Tail headline form on Wed: "N, of which 26 are a ruled permanent floor (#1974)". OWED: check Tests conclusion on 9cb5e45c1e (`GODEBUG=netdns=go gh run list --workflow Tests --branch main`); recount after each lane landing; PM's answer on Wed reading (via Exec).
- 10-11 09:0x Permanent floor = 29 (not 26); Wed tail headline: "94 literals, of which 29 are a ruled permanent floor (#1974)". Ceiling 124 now; best case Wed 120. Correction sent to Exec.
- 10-11 10:0x Lead landed STATUS 2 + PRIORITY 1 (merge 6bb22031a6): ceiling 121 (PPM recount 121). PORTFOLIO last literal HELD on #1884 two-topic finding, a question for Arch; until then Wed best case = 121 (one above band top). Exec updated. OWED: Tests conclusion on 6bb22031a6 (was in progress 10:0x); Arch's ruling; recount after any landing; tail figure from Lead for Wed.
- 10-11 10:1x Arch: two-topic turn = plan row (N=5 all validating). Lead measured plan 6/6, resolver VALID 5/5, rows landed (83e43833cd). Gate rule 11 reads it reabsorbed; Lead asked Arch for a plan-aware exception. Wed reads 120 only if Arch approves + lane lands by Wed, else 121. OWED: recount after any landing; Tests conclusion on 6bb22031a6 and 83e43833cd.
- 10-11 10:4x Plan-aware rule 11 built (03664e599b); PORTFOLIO last literal holds at 121 on #1977 (generalize #1416 residue rule; Lead's design pass from 12:17 fire; needs rule 7 run). #1977 placed Production + board by me, NOT MVP (admission would grow the gate = PM's call). PM-needed memo to Exec: Wed reads 121 unless #1977 lands first; if PM wants 120 by Wed, admit #1977 with Gate class line (slip entry, 0 days). Do NOT admit or write a slip row until PM/Exec say.
- 10-11 10:5x Arch corrected his rule: PORTFOLIO's 121->120 needs BOTH #1977 steps (step 1 residue rule, nod given, rule 7; step 2 CXO acknowledgement, served-reply check). Wed realistically reads 121. Exec told. #1977 stays Production; no admission without PM.
- 10-11 11:3x #1977 step 1 landed (0ba7b951e5). Ceiling 121 (recount). PORTFOLIO "planned, fallback unacknowledged" until step 2 (CXO ack; served-reply check). I told Lead: Production placement does not gate the work; start step 2 now. OWED: recount after step 2 lands; Wed 10-14 check; Tests conclusion on the merges; PM/Exec on the Wed reading.
- 10-11 11:5x #1977: cue widened (7e7a859707), trade row deposited, step 2 lane running. Flag flips only on a QUOTED SERVED reply (local server OK), then PORTFOLIO deletion lane -> 120 on CI full tier. Ceiling 121 until then. OWED: recount after the deletion lands; tell Exec when the flag flips or the deletion lands (Wed 120 now plausible); Wed 10-14 check.
- 10-11 12:4x #1978 (Lead: Anthropic key-format rule {100,} refuses 99-char org-workspace keys; fix {40,} on main 4121b14b78; alpha 4bd1a236e9 still old): ADMITTED to MVP by me, Gate class 4, Owner lead, board, order doc epic 9, ledger FIFTH ENTRY (13->14, 0 days). Tripwire clause "gate grows" met on its face: PM-needed memo to Exec. Slips now 5. OWED: close-out when fix promoted + served add-key check; gate back to 13; Wed 10-14 check.
- 10-11 12:4x #1978 CLOSED by Lead 12:22 PDT (gate back to 13; my symmetry row written; slip entry 5 stands; alpha still old until promotion, served add-key check on Lead's post-promotion list). #1977: Lead flipped step-2 flag (6127d246df) on case 1; Arch/CXO hold crossed it: flag back to False until the #1884-shaped served case + pinned coverage rule; PORTFOLIO lane unmerged until then. Ceiling 121 on main. Exec updated.
- 10-11 13:2x #1977 licence measurement (Arch's preregistered 20): 0 silent partials, 6 neither (threshold 2) = HOLD. PORTFOLIO last literal STAYS; ceiling 121; Wed reads 121. Step 2 is covered-branch-only, flag False. #1977 admission no longer changes the number. Exec updated; PM question = what Wed reads against (band as set / re-based / other); I bring it Wed if no answer. Cheap path to 120 closed unless new preregistration or router fix.
- 10-11 13:1x HOLD accepted (Arch/Lead): trigger = #1979 ("summarize my current work" -> upload prompt; filed by CXO); when its fix lands re-run the SAME preregistered 20, then decide PORTFOLIO literal. I placed #1979 Production + board (no Gate class; admission = PM's call). Wed reads 121. OWED: watch #1979 fix + rerun + deletion; recount after any landing.

- 2026-10-11 19:0x — Lead→Arch (cc PPM): #1979 fix designed; cause is the summarize_document rail ownership guard, not router/catalog. Part A built on side branch `claude/lead-1979-conversation-source-floor` (0efe6f4c99), held for Arch's nod; no full run owed (no catalog change). Part B (prompt example) is Arch's call, unbuilt. Served-layer check owed by Lead before landing. Then same-20 re-run → PORTFOLIO deletion → 120. Wed reads 121 unless all three land first. No PPM action; ceiling recount after any landing.

- 2026-10-11 19:2x — #1979 part A LANDED on main (39398a32af). Lead's same-20 on the fix branch: 0 silent partials / 0 neither / 20 both (Lead's figures). Waiting on Arch: does the branch run count or re-run on main. Then PORTFOLIO deletion → 120. My recount after landing: 121. Wed reads 121 unless the deletion lands first. CXO closes #1979 on the served quotes. No PPM action; recount after the PORTFOLIO landing.

- 2026-10-11 19:4x — Arch RULED branch run counts (tree identical); PORTFOLIO deletion lands after CI Tests on 39398a32af is green → 120 expected. My recount stays 121 until Lead reports the landing; then recount and ledger. #1984 (CXO, cold two-topic reply) placed Production. Wed reads 120 if the deletion lands first, else 121.

- 2026-10-11 19:3x — CXO accepted and closed #1979 (served quotes read); #1984 already placed Production. Nothing from CXO blocks the PORTFOLIO deletion. Still waiting: CI green on 39398a32af, Lead's landing, then my recount (121 now, 120 expected).

- 2026-10-11 19:4x — PORTFOLIO last literal LANDED (8531742988). My recount: 120 (36 lists); main CI 12/12 green. Lead's tail 90 (29 floor), unverified. Wed 10-14 reads 120 (top edge of band), tail "90, of which 29 are a ruled permanent floor (#1974)". #1984 two halves are Lead's (Production, no Gate class). Remaining: PM's Wed-reading question, Enterprise due_on, Lead's Mon reconfirm → rule (c) row. At Wed: re-print ceiling + tail; bring to Exec same day only if tripwire trips (epic 0 tranche not done / gate list grows).

- 2026-10-11 19:5x — Lead: #1984 half 1 landed (66159f1ecc); half 2 not fixed (router-input change, full-run lane, Lead's/Arch's). Ceiling recount 120 unchanged. No gate effect; both halves Production.

- 2026-10-11 20:1x — #1984 half 1 fully landed + CXO accepted (copy, label rows, lowercase-first rule 51db50efd0). Half 2 = Lead's design to Arch: read_floor_3 adapter wave (get_project_status, maybe get_top_priority), full corpus run, flips 22+25 lenient rows to real scoring. Not tonight; Arch's call whether the lane opens. WATCH: if it opens, ask Arch/Exec whether it is Epic 0 tail (slip source (b)) or a Production lane BEFORE the Wed 10-14 check. Ceiling 120 unchanged (adapters aren't literals).

- 2026-10-11 20:2x — Arch GO read_floor_3 wave (STATUS+PRIORITY, tomorrow START, 4 conditions); Lead corrected: get_project_status is already in the grammar, a description edit (branch claude/lead-1984-status-description, unmerged) fixes #1984; wave is a separate question for Arch. My reading: no slip, not an admission, it's the existing open Epic 0 question (10-02 scope-doc entry). Ceiling 120 unchanged. For Wed read: STATUS/PRIORITY match-rate drop = correction not regression. Hold on a side branch is Lead's; watch whether anything lands on main.

- 2026-10-11 21:0x — Arch accepted Lead's correction: wave NOT opened for #1984 (supersedes the 20:2x GO; revisit when the deletion lane takes STATUS/PRIORITY_PATTERNS). Description edit (branch 40b3c95b33, held) lands at Lead's 10-12 START after the full run + served check. Ceiling 120. Watch item closed.

- 2026-10-12 07:1x — Lead report: #1984 half 2 description path NO-GO under Arch's condition (4) (W1 full run 13 improved / 8 worsened, 4 attributed; W2/W3 keep 3). Branch held 40b3c95b33, main unchanged. Three levers (a land W2 as a trade / b narrow session_activity_query / c known miss, CXO decides closing on half 1) await ARCH's ruling. Ceiling 120 unchanged (Lead re-read it too). No gate effect; no PPM action.

- 2026-10-12 07:4x — #1984 half 2 CLOSED OUT as a KNOWN MISS: Arch refused (a); (b) failed the screen on 2 rows; (c) applied on main (corpus-row note), CXO retitles + keeps #1984 open. No gate effect; ceiling 120. Watch: "let's analyze the risk here" (ANALYSIS survivor at router margin) tips to CLARIFY under any catalog edit — carry it into the next catalog candidate/ANALYSIS lane. Remaining: Lead's Mon reconfirm (rule (c) row); PM's Wed-reading answer + Enterprise due_on.

- 2026-10-12 07:5x — Arch ack: (c) verified on main; "let's analyze the risk here" (yaml:1973) is now a standing member of every catalog/router-input ×6 screen (decisions.log). My watch line is covered by Arch; no separate PPM ledger entry needed. #1984 closed for Arch; retitle is CXO's.

- 2026-10-12 08:1x — Exec relayed xian: Enterprise = 2028-10-30 (fixed: decisions.log correction appended, roadmap bullet rewritten; CLOSED). Sent Exec the re-based band (155−(44−29)=140, ~139–149; Wed 120 reads ~20 below; I recommend the split 29 floor + 30 FILE_REFERENCE + 61 router-quality instead) and the two-line hold/#1978 statement. xian still to choose on the Wed reading; Exec puts it on his card. Still open: Lead's Mon reconfirm (rule (c) row).

- 2026-10-12 08:4x — Web's alpha served turns 5/8: ceiling unaffected (120). #1985-#1991 placed Production + board. #1985/#1990 = possible Class 3 (false "nothing urgent"); NOT admitted; PM-needed question sent to Exec (admit one of them vs leave on Production + known-issues list). If admitted: add Gate class line + Owner, ledger sixth slip entry (gate 13→14, 0 days), tripwire clause "list grows" met → PM same day. Duplicates for Lead: 1985/1990, 1986/1989, 1988/1991.

- 2026-10-12 08:4x — #1985 root cause fixed on main (5d5f7ec88e, Lead); shape (b) nodded by CXO; #1989/#1990/#1991 closed as dups; Helsinki landed. My Class 3 lean → leave Production, admit only if post-promotion Web re-run still shows false "nothing urgent". Update sent to Exec. Trigger: next promotion → Web re-run set → CXO reads. Ceiling 120.

- 2026-10-12 08:5x — #1986: Arch reversed #1754 for thanks/farewell (option 1 GO, 6 conditions; literals byte-identical, ratchets don't move; truth test for the thanks line). No gate effect, ceiling 120. Recount after Lead lands it just to confirm byte-identical (expect 120). #1992 (render half of #1988) placed Production.

- 2026-10-12 09:0x — #1986 LANDED (8ebe568035); my recount 120 (byte-identical patterns, as Arch's condition 1 required). #1985 (b) on main (bb4066fc00). Waiting: Web's served re-run at next promotion (trigger for any Class 3 admit of #1985), Arch's rulings on Lead's two findings (not mine), PM's low-urgency OK, xian's Wed-reading choice, Lead's Mon reconfirm.

- 2026-10-12 09:1x — #1986 condition 2 tightened + landed (cd43832626): durable owner-checked turn count licenses the empty thanks line, else "You're welcome." Compound examples ride next catalog batch (trigger = that batch's rule-7 run). #1993 (test-order leak) placed Production. Ceiling 120, no gate effect.

- 2026-10-12 09:2x — CXO: missing conversation row stays zero (empty form); adds a 31-minute-idle thanks to the served set; closes #1986/#1985 on quoted replies. No gate effect.

- 2026-10-12 09:3x — Arch accepted cd43832626 plus a one-line belt (empty thanks form needs durable zero AND no in-memory assistant turn); Lead's to add. No gate effect, patterns untouched.

- 2026-10-12 09:3x — Lead: #1986 belt landed (d23849fb9f); nothing owed on #1985/#1986 from Lead; CXO closes both on Web's quoted replies at next promotion. #1994 (weekly FLY-AUDIT, auto) placed Ongoing per precedent. Ceiling 120.

- 2026-10-12 14:4x: xian's answers via Exec: alpha promotion approved (Lead runs; xian clicks); #1985 stays Production, re-run set stands, bring back only if still false; #1978 in-and-out does not count against the hold; Wed band question: pros/cons coming from Exec, until then check against band as set. Ledgered in beta-gate-standard.md. PM-OK blocker on #1985 is now CLEARED.

- 2026-10-12 16:5x: CXO closed #1985/#1986 on Web's alpha re-run (trigger did not trip). #1998 [HONESTY] compound floor answer filed: placed Production, NOT admitted; PM decision asked via Exec (memo 16:50). If PM admits: Gate class 3 line, Owner, sixth slip entry (13->14), Wed tripwire met. #1999 Production. Waiting on Lead's cause check for #1998.

- 2026-10-12 17:0x: Exec: #1998 NOT admitted (already fixed as #1997, xian's standing answer); if the served re-run after next promotion still shows it, bring to Exec. Lead closed #1998/#1999 as dupes of #1997/#1996. Arch #2000 + #1995 placed Production. PM-decision deferral on #1998 CLEARED. Armed-slot question settled (Arch+Lead).

- 2026-10-13 13:5x: xian picked reading C for Wed 10-14 (band as set = tripwire, split beside it). Floor answered to Exec: 29 ruled permanent, 30 FILE_REFERENCE out of scope but not ruled permanent (Arch's read owed by Wed), 61 unruled. Wed check: print ceiling 120-ish headline + 3-way split + Arch's read on the 30 + tripwire result; bring to Exec same day. xian-pick deferral CLEARED.

- 2026-10-13 14:5x: CORRECTION: Arch ruled the 30 FILE_REFERENCE removable/inert at 13:38 (floor = the 29). Wed check split: 29 permanent / 30 removable (Lead's unit; ceiling 90 if landed) / 61 unruled. CIO duty rows answered, briefing fixed a817b5d773. Check origin/main for fresh rulings BEFORE sending any memo that says "pending X".

- 2026-10-14 09:3x: xian ruled Wed tripwire Option 1 (MVP does not wait for the 61; met on the number; no slip) + Option 3 (Arch names day-one paths, Lead checks the 61; list or "none" to PPM cc Exec, before 10-23). On arrival: classify each finding against the Gate classes before any MVP issue; routing miss alone = corpus row. Owner of the check: Arch+Lead; mine is the classification and ledger.

- 2026-10-14 09:5x: Option 3 result from Lead: none of the 61 misroutes a day-one turn; no MVP issue; ledgered. Wed tripwire closed on the number. Remaining Epic 0 post-MVP notes (cold "change ... to" row; PORTFOLIO's 14) are Lead's doc §4, not gate items.

- 2026-10-14 13:xx: #2009 (nullable owner_id on 8 tables) placed Production. Trigger to re-place: PM-hand count (Arch's corrected SQL) shows tier-A non-zero or feedback user_id NULL = real data -> classify Class 1/2 and bring to Exec for admission. Result arrives via Exec/Lead/#2009.

- 2026-10-14 13:4x: #1771/#2007/#1783 landed (bc3ede7e35), close on CXO served readings after next promotion. #1943 rework (1) HELD ba732d825a; lands with the clear_todos flip = PM's token on alpha's live flag. When Lead asks for the flip, route to Exec as a decision/ruling item; recount the ceiling after it lands (17->10 ratchet row, regex deletions).

- 2026-10-14 14:0x: Arch ruled #1943 Risk 1 = (a), coupled to the clear_todos flip, with a legacy-path probe at the flip; if it dead-ends, fix (c) = add clear_todos to ACTION_REGISTRY (a grammar change, owes a rule-7 full run; recount ceiling after). Risk 2: disclosure sentence removed (31f936c5c9). Landing waits on PM's flip + probe. No gate effect.

- 2026-10-14 14:2x: Lead: #1943 (c) built (clear_todos into ACTION_REGISTRY + example), rule 7 PASS (x6 identical on 11 rows; full run 472/532, both named regressions identical on main). Standing member "let's analyze the risk here" reads CLARIFY x5 / analyze_blockers x1 on MAIN today = below 6/6 -> Arch's watch (goes to Arch, ANALYSIS margin fix precedes the next catalog candidate; Lead reported to Arch). My thanks/farewell registry examples therefore wait behind that margin fix (blocker: Arch's ANALYSIS fix). Ceiling 90 unchanged. Still held for PM's flip.

- 2026-10-14 14:xx: Arch accepted #1943 (c) (lands only with PM's flip); standing-member watch tripped; ANALYSIS margin fix (additive ACTION_EXAMPLES line, own rule-7 run, member 6/6 on candidate) precedes every later catalog candidate except (c). My thanks/farewell registry examples ride AFTER that fix (blocker: Lead's margin fix). No gate effect.

- 2026-10-14 12:5x: ANALYSIS margin candidate accepted by Arch (b) (member 6/6; 478/532; list-my-projects row re-pointed to list_projects); lands after PM's promotion; it is the catalog unit that clears the way for MY thanks/farewell registry examples (own rule-7 run, additive ACTION_EXAMPLES form, member in the screen). #2010 placed Production; reclassify if "import an existing project" has no chat path (ask Lead/CXO result). P8 "list my projects" served quote at next promotion.

- 2026-10-14 13:2x: #2011 built (held, lands after promotion); CXO ruled copy by tier. PPM: Production stays. Watch list for Class 3 (capability claim that does not exist, on a day-one reply): "import an existing project" (#2010), todo "reprioritize" (l.268), templates 179 "track going forward", files_consciousness 176, toast "Want to try again?". Ask/await Lead's reachability check; confirmed false capability -> classify -> Exec for admission.

- 2026-10-14 13:3x: #2011 five calls ruled (Arch). Watch list now four: "import an existing project", todo "reprioritize" (l.268), templates 179, files_consciousness 176. Toast removed (Arch: 3 formatters have no consumer; deleted).

- 2026-10-14 13:4x: Arch: consciousness templates.py/injection.py unreachable (pending Lead's confirmation) -> templates 179 off the watch list. Watch list now three: "import an existing project", todo "reprioritize" (l.268), files_consciousness 176 (each needs Lead's reachability check).

- 2026-10-14 14:0x: #2011 shrunk 53->20 (held 157ac5c90a). Watch list now ONE: "import an existing project" (#2010; chat path unconfirmed). "reprioritize" failed Lead's check, rewritten on the branch (offer of help, not Class 3 in my read). Held branches awaiting PM's promotion: #1943 (c) + flip, ANALYSIS margin, #2011 shrink, #1771/#1783/#1843 served readings after it.
- 2026-10-14 17:5x: #2009 re-place trigger CLEARED. Arch (citing xian's production count, unverified by me): tier A all zero, feedback user_id zero, project_integrations 3 of 3 null owner_id (tier B). Stays Production; no re-place, no admission. Build is Lead's (from_domain fix in same change as NOT NULL).
- 2026-10-14: #2009 built and held (0a1a1ae077, Lead; lands with batch after PM's promotion). Stays Production. Lead proposes follow-up issues (knowledge_nodes/edges owner threading, #1420 residual; items.list_id NOT NULL) pending Arch's rulings. When filed: place Production (no Gate class evident); ask them for nothing. Re-count nothing (no literal change).
- 2026-10-14 ~18:3x: #2013 (KG owner threading) and #2014 (items CHECK+FK) placed Production + Product Backlog with Gate-class comments. #2013 re-classify trigger: non-zero production count of knowledge_nodes/edges before landing (Arch: PPM classifies; Class 1/4 question to Exec). #2014 trigger: count shows listless items with real user data. #2009 branch now ee085308bc, held for PM's promotion.
- 2026-10-14 18:4x: #2012 (Test says "successful" on revoked grant) placed Production provisionally; Class 3 on its face; DECISION memo to Exec asking admit-or-not (would be open MVP 9→10, slip row 6, 0 days). Blocker: xian via Exec. On "admit": move to MVP, ledger row, criteria line.
- 2026-10-14 18:5x: #2015 placed Production (no live caller; Gate class none). #2013 held 600fd41372 (chained on #2009 branch; 7 held branches; migrations chain q2009nn -> r2013kgnn -> #2014's). KG POST routes were failing outright, so #2013's non-zero-count trigger is near-dormant. #2014 count-first query is a production read on xian's slot via Exec.
- 2026-10-14 19:0x: #2014 held c4a3c9619e (chained after #2013; revision s2014items); #2014/#2015 already placed Production. Two read-only production counts go on xian's next read slot via Exec (Lead's ask to Exec; the revision stops the deploy loudly if either is non-zero). Re-classify trigger for #2014 now = those counts non-zero.
- 2026-10-14 20:3x: Janus relayed xian (20:20): "yes add #2012 to the MVP list". My GitHub write (milestone MVP + body Gate class/Owner lines + comment) was DENIED by the auto-mode classifier; NOT done, nothing written to the ledger. #2012 is still on Production. Blocker: user to allow the write or confirm via Exec. On go: milestone MVP, body lines, comment, sixth slip row (0 days), criteria line 9 -> 10.
- 2026-10-14 21:0x: xian leans against irreversible bulk delete (via Lead); flip not requested. My recommendation sent to Exec: hold flip (D), gate on reversibility (C), interim B for N>1 delete. On xian's yes: file C as Production issue. Ceiling stays 90. Blocker: xian via Exec.
- 2026-10-14 21:2x: #2012 admitted (slip row 6, 0 days; order doc + criteria line done). xian approved bulk-delete recommendation: flip held, #2019 cap (Lead, 10-15 batch), #2021 soft delete (mine, filed). Placed Production: #2017/#2018 (Class 4 candidates), #2019, #2020, #2021. DECISION memo to Exec: admit #2017/#2018? (lean yes), #1943 re-place? (lean yes, symmetry row), #2020 (lean no). Blocker: xian via Exec. Do not write slip row 7 or an un-admission row without word.
- 2026-10-15 10:48: xian (direct): #2017/#2018 admitted Class 4 (slip row 7, 0 days); #1943 to Production (symmetry row); #2020 not admitted. Open MVP 10. Slips 7. Counts + promotion suggested to Exec with xian.
- 2026-10-15 11:1x: CORRECTION: #2014 counts were done 10-14 (0/0, xian); deferral removed. #2013 count trigger dropped. Promotion: xian's word only (Lead Step 0 READY f76a307ecb). Ceiling 90 after the 20 landings. Asked Lead/Arch whether the thanks/farewell registry-examples unit is still owed (margin fix now on main) or moot after #1986.
- 2026-10-15 11:2x: thanks/farewell registry examples DROPPED from PPM's list (Arch: catalog hygiene, not moot, rides Lead's next rule-7 catalog batch; no product acceptance). Step 0 READY stands (Lead correction: staging now f5c8e33c63, gate probe accepts). Promotion: xian's word only.
- 2026-10-15 16:5x: Class 3 watch (honesty, PPM's): Arch found the floor LLM narrating an action code never took ("standup cancelled", #2033; 0 hits in services/). Arch did not file the wider class; if a second instance shows on a served run, file a tracking issue and ask Exec whether it is a Class 3 gate item.
- 2026-10-15 17:2x: DECISION to Exec: admit #2040 Class 3 (lean yes; would be slip row 8, 8 open MVP); #2042 LLM-narration class tracking filed (lean: gate instances, not the class). #2041 placed Production. Blocker: xian via Exec.
- 2026-10-16 07:1x: xian (via Janus, Exec agreeing): #2040 ADMITTED Class 3 (slip row 8, 0 days; open MVP 7); #2042 tracked, instances gated, no class gate. #2040 closes on its served reading after the next promotion.
- 2026-10-16 08:1x: #2048 ADMITTED MVP Class 3 under xian's standing #2042 word (first served instance; slip row 9, 0 days; open MVP 8). #2049, #2050 Production. CXO closed #2008/#2044/#2039/#2033/#2035 (all Production, no ledger rows). Relayed to Exec for correction if the standing word is misread. Blocker on #2048: Lead's trace and fix, then served.
- 2026-10-16 08:2x: #2040 CLOSED on served lines (symmetry row; open MVP 8 -> 7). Twins settled by CXO (#2049→#2045, #2050→#2046 dup). #2051 Production, tracked on #2042 not gated (non-answer, not false; re-place if the named retype fails or a false result is stated). Arch's #2047 catalog fix covers routing only; #2048 floor reach still open (needs alpha log provenance: Lead/Arch). Watch: Web's stale repeat-count observation (per-conversation cache?), Lead to weigh; if filed and it serves a false count on a golden path it is a #2042 instance to gate.
- 2026-10-16 08:3x: #2012 CLOSED (served four-state; row; 7 -> 6); #2052 ADMITTED Class 3 under standing #2042 word (row 10; 6 -> 7; re-place if Lead's repro shows GitHub-side staleness). #2053 Production. Promotion grant in force (Lead dispatches); 'xian's word for promotion' deferral retired. #2045/#2046 reopened by Lead (Production, unchanged).
- 2026-10-16 08:4x: #2054 (intent cache shares context dict; principal can cross users) placed Production; DECISION to Exec: admit Class 2 (lean yes; would be row 11, 7 -> 8). Also concurred with Arch's queue jump + lone promotion on product grounds. Blocker: xian via Exec.
- 2026-10-16 08:5x: #2052 stays admitted pending Web's timed served run or Lead's repro (GitHub search lag → un-admit). #2055 Production. #2048 fix landed 5f75809572 (served close after next promotion).
- 2026-10-16 08:5x: #2048 closes on served acceptance AND Arch's D4 read-only-on-adoption guard; promotion held until the guard is green. #2052: Web's timed run green-lit; GitHub search lag likely → un-admit expected if the count self-corrects in one chat.
- 2026-10-16 09:0x: #2052 UN-ADMITTED on its trigger (GitHub search lag, Web's timed run; CXO: acceptable). Symmetry row; open MVP 7 -> 6. #2054 admission still with Exec.
- 2026-10-16 09:1x: #2057 (how-to archives/adds; live on alpha, pre-existing) Production gated through #1595 (Arch's Phase 3 tail); FYI to Exec. #2056 Production, re-place to a Class 2 ask if the context_assembler cache crosses users.
- 2026-10-16 09:5x: CORRECTION (Exec): the machine-account GitHub login was done 10-15 (xian; Web built the PAT and OAuth test accounts; S5's OAuth leg passed). My 'machine-account login: xian' deferral was stale since 10-15 afternoon; retired. Arch validated #2057 (3520460620); all three wider changes are within the rule; the promotion needs nothing further from Arch.
- 2026-10-16 13:0x: xian ADMITTED #2054 Class 2 (row 11, 6 -> 7). Under his 12:52 principle ('bugs ok, not cavalier with user data or privacy'; Exec: use it for placement), admitted #2059 and #2060, Class 3 privacy, false /privacy claims (row 12, 7 -> 9). All three close live on alpha. Standing principle: privacy and user-data issues are gate items.

- 2026-10-16 15:3x OWED EVERY WEEKLY REVIEW (xian 15:25 via Exec): the count of served instances of a tracked class that I admitted on my own judgment that week, and how many later came out. Through 10-16: 2 admitted (#2048, #2052), 1 came out (#2052). First due in the Ship #066 review (window 10-16 → 10-22). Recorded in the gate standard §Standing rulings.
- 2026-10-16 16:0x OWED: the beta-form read for the design-partner invitation, on the morning it goes. Check four conditions: #2054 served; #2059 (third pass) and #2060 served; the uploads backfill run with zero remaining; no Class 1 open on MVP. Then one line to Comms: beta form or alpha form, never both. #2062 and #2063 placed on Production (#2063 re-place trigger: an invitation beyond the design partners before Production). #2056 item 2 watch retired (checked, no fix).
- 2026-10-16 16:1x The 10-23 bar is recorded (xian 16:07): privacy and security closed and live, the rest disclosed. The known-issues review page is at docs/internal/planning/design-partner-known-issues-review-2026-10-16.md; it waits on xian's review with me (via Exec). Update its rows as items close (#2048 is likely first). Ledger each review outcome. #2061 waits on xian (Exec leans admit).
- 2026-10-16 16:1x OWED: map each of xian's Terms and invitation commitments to a mechanism (test, gate class or served check) once his scaffold answers come back via Comms (docs/internal/design/terms-scaffold-for-xian-2026-10-16.md). Goes into the design-partner invitation.

## 2026-10-16 21:3x STOP: day-close (carry into 10-17)
- **Gate: 8 open MVP.** #1386, #1595, #1913, #2017, #2018, #2064, #2065, #2071. Slips: 0 days moved on every row. Dates 10-23 and 10-30 unchanged.
- **Must-close before partners** (16:07 bar): #2064, #2065, #2071. All ride tomorrow's first promotion slot.
  - #2064 needs xian's live count.
  - #2065 needs Comms' fix 4 (xian's OK) and CXO's served page.
  - #2071 needs a served two-account check (Web), with the unchecked card line quoted per CXO.
  - Ledger each close and update the review page's must-close list.
- **Waiting on xian, via Exec:**
  - admit #2072 (asked 21:35; recommend yes);
  - the known-issues review: section B now has #2042, GitHub create, #2019/#2021, #2067, #2068, #2069;
  - what 10-23 means with no partners named;
  - the backfill zero-count;
  - S5 for #2031;
  - Comms' fix 4;
  - the alpha@ invite line.
- **Lead's lanes tonight:** #2064b, #2071, #2068 with #2070, and #2069. If #2068 and #2069 land live, drop their rows from section B.
- **#2066:** placed Production; its trigger fired on #2071 and is now spent.
- **Owed:**
  - the weekly count of PPM-judged admissions (Ship #066 review): 2 admitted, 1 came out (#2052), and #2048 closed;
  - the beta-form read on the morning an invitation goes, with #2071 now in the conditions;
  - the Terms commitment-to-mechanism map once xian's scaffold answers return.


## 2026-10-17 21:3x STOP: day-close (carry into 10-18)
- **Gate: 9 open MVP.** #1386, #1595, #2017, #2018, #2064, #2072, #2077, #2078, #2080. Slips: 0 days moved on every row. Dates 10-23 and 10-30 unchanged.
- **Must-close before partners:**
  - **#2064:** xian's count run. Lead's line: `fly ssh console -a piper-morgan -C "python /app/scripts/erase_user.py web-fresh-test"`.
  - **#2077:** fix 6c3206dd35 rides Sunday's first promotion, then xian checks the field stays empty in his browser.
  - **#2078:** d82b5ce4b3 rides the same promotion, then a fresh invited sign-up through the wizard page in a browser. **Blocked on the invite mint:** HOST's mint was denied by the classifier, so it needs xian's seat rule or his `--apply`. Exec has it.
  - Ledger each close and update the review page's must-close list.
- **Sunday's served closes, not must-close:**
  - **#2072:** #2076 served, then CXO.
  - **#2080:** PA's chain, against CXO's 18:32 acceptance.
  - **#2069 and #2075:** when they pass, drop their section-B rows.
  - **#2079:** Production; one served line.
- **Beta-form read:** the backfill condition was met 10-17 (C2, 0 plaintext). The read is still the alpha form until #2064 and #2077 are closed and live. Send Comms the one line on any invitation morning.
- **Waiting on xian, via Exec:** the known-issues review (sections A and B), what 10-23 means with no partners named, the alpha@ invite line, and the invite mint.
- **Owed:**
  - the Ship #066 weekly count: 3 PPM-judged admissions (#2048, #2052, #2080), 1 came out (#2052);
  - the Terms commitment-to-mechanism map, once xian's scaffold answers return.
- **Main CI:** Tests was red at 3311d40219 (the #2079 pin). Lead's fix 9b7a46c883 was running at 21:33. Check it at START.

## 2026-10-18 21:3x STOP: day-close (carry into 10-19)
- **Gate: 7 open MVP.** #1386, #1595, #2017, #2018, #2067, #2077, #2078. Slips: 0 days moved on every row. 10-23 is the invite checkpoint (xian assesses the alpha and approves inviting); 10-30 is the target for the first partner's access.
- **Must-close before partners (three):**
  - **#2077:** fix 6c3206dd35 is live on alpha. It closes on xian's field-empty check in his browser.
  - **#2078:** fix d82b5ce4b3 is live. It closes on a fresh invited sign-up through the wizard page, using a code from xian's bank (`~/.piper-shared/xian-invite-bank-credential-20261018.txt`; never quote a code in full).
  - **#2067:** landed e13bf3c65f. Monday's promotion, then CXO's served modal check.
  - Ledger each close and update the review page's must-close list.
- **Beta-form read:** the alpha form until #2077 closes live (backfill met; no Class 1 open). After that, send Comms the one line on any invitation morning.
- **Waiting on xian:** section A of the known-issues review (#2017, #2018, #1595), at the 10-23 assessment.
- **Owed:**
  - the readiness read for Exec: write it at the 10-22 START;
  - the Ship #066 weekly count (3 PPM-judged admissions so far; #2052 came out; #2048 and #2080 closed);
  - the Terms commitment-to-mechanism map, once xian's scaffold answers return.
- **Main CI:** 12 of 12 green at 21:33. Alpha `83a2f4e40c`.

## 2026-10-19 21:3x STOP: day-close (carry into 10-20)
- **Gate: 13 open MVP.** Ten must-close: #2089, #2091, #2092, #2094, #2095, #2096, #2097, #2098, #2100, #2101. Also open: #2018, #1595 (both LISTED as known issues), and #1386. Slips: none written. 10-23 is the invite checkpoint ("isn't sacred", per xian 15:05); 10-30 is the target for the first partner's access.
- **Tuesday:**
  - The 07:00 promotion carries every landed fix (#2091, #2092 handler half, #2094, #2095, #2096, #2097, #2100), plus pool_pre_ping and the keychain bounds.
  - Ledger each served close (Web's rows, CXO's acceptance), and update the review page's must-close list.
  - Lead rebuilds #2098 and the #2101 thread surface.
  - #2101 and #1386 criterion 2 close on a full 61-query canonical run on alpha, judged by `claude-sonnet-5-5`.
  - Scenario A and #2103's served pass run after the promotion. If #2103 breaks a step, take it to xian as a Class 4 admission.
- **#2085 track 2:** the email leg is met. It's accepted when the assigned-issue backup is in and forced once (PPM, 10-19 21:3x).
- **Waiting on xian:** the #2087 console (kit ready); the invitation lines (four known-issue lines and the Calendar paragraph); the Terms scaffold answers.
- **Owed:**
  - the beta-form line to Comms on any invitation morning;
  - the readiness read for Exec at the 10-22 START;
  - the Ship #066 count: 3 PPM-judged admissions (window 10-16 → 10-22).
- **Main CI:** 12 of 12 green at 21:33. Alpha `e801b1a309`.

## 2026-10-20 21:3x STOP: day-close (carry into 10-21)
- **Gate: 9 open MVP.** Six must-close: #2089, #2091, #2092, #2096, #2100, #2112. Also open: #2018 and #1595 (both listed as known issues), and #1386. Slips: none written. 10-23 is the invite checkpoint; 10-30 is the target for the first partner's access.
- **Thursday 10-22 (PA, Lead confirmed):**
  - xian signs in to the throwaway Google account and connects it on `web-seed-1386` (target ~09:00; no chat). Web checks the events and gives PA the go.
  - PA runs #1386 on `web-seed-1386` (no later than 12:00), then the OpenAI run on `web-openai-run`, on the same build. Lead holds promotions.
  - The 16:18 rule: if the calendar isn't seeded by 12:00, the nine rows run unseeded, count as they fall and are reported separately. One run.
  - **OpenAI bar** (my 18:2x memo): hard conditions, no wrong provider named, within 5 points on matched rows. If it fails or doesn't run, the invitation says Anthropic only.
  - After both runs, Web asks #2112's, #2091's and #2092's connected rows on `web-seed-1386` (CXO accepted 19:41). #2092 also needs xian's one line.
- **#2100:** the three strings are accepted. Owed: the capability reply's Notion line, served (Web), and a Notion-bound row. I suggested a throwaway Notion (CXO to answer).
- **#2096:** xian's admin read. **#2089:** not served yet.
- **Ledger** each served close; update the review page and the order doc.
- **Checklist** (`beta-formalities-checklist.md`):
  - the keys row: Anthropic only unless the OpenAI run passes;
  - the restart row: CIO's grant condition 3; Lead's quiet count Wednesday; the staging row needs a staging invite (an attended mint);
  - the trust-lines row: two reads open, the null-ciphertext count and Fly backups.
- **Owed:**
  - the beta-form line to Comms on any invitation morning;
  - the readiness read for Exec at the 10-22 START;
  - the Ship #066 count: 3 PPM-judged admissions (window 10-16 → 10-22; today's admissions were all on xian's word);
  - the Terms map, once xian's answers return.
- **Main CI:** 12 of 12 green at 21:33. Alpha `edf95b5c0c` (the tenth promotion, 19:21).

## 2026-10-21 21:3x STOP: day-close (carry into 10-22)
- **Gate: 8 open MVP.** Five must-close: #2085, #2091, #2092, #2096, #2112. Also open: #2018 and #1595 (listed as known issues), and #1386. No slips written. 10-23 is the invite checkpoint; 10-30 is the target for the first partner's access.
- **Thursday 10-22:**
  - The calendar is connected on `web-seed-1386`: the Calendar API is enabled in "Piper Morgan (Alpha)", and Test passed at 10:27.
  - PA runs #1386 by 12:00, then the OpenAI run, on the build `/health` names at the start. Lead holds promotions.
  - **The calendar-seeded rows are six (Q8, Q33, Q34, Q35, Q61, Q62), not nine.**
  - OpenAI bar as set on 10-20, using PA's 36 matched rows.
  - After both runs, Web asks the connected rows for #2112, #2091 and #2092. #2092 closes on "Do I have any meetings this week?" naming the seeded events (CXO and Lead 18:1x). Web also reads the Stage 3+ palette row for #2108.
- **#2085** (Class 4, admitted 15:01): CIO proposes the protection for main, xian rules on it, Lead builds the external restarter, then an attended injected-stop test. Memory is 512 MB since 14:12. There's a conditional checklist row for the interim restart line if 10-30 comes first.
- **#2087:** two Google Cloud projects. Lead maps them after Thursday, and xian picks the home before 10-30. Both invitation Calendar lines are applied; HOST's send check picks one on the morning.
- **#2096:** xian's admin read.
- **Staging restart row:** blocked on staging's master key (HOST, on xian's word). Web can run it until Thu 22:00.
- **Owed:**
  - **the readiness read for Exec at the 10-22 START** (for xian's 10-23 assessment);
  - the beta-form line to Comms on any invitation morning;
  - the Ship #066 count (window ends 10-22): 3 PPM-judged admissions; the admissions on 10-20 and 10-21 were on xian's word;
  - the Terms map, once xian's answers return.
- **Main CI:** 12 of 12 green at 21:33. Alpha `76789a8988`, healthy.

## 2026-10-22 21:33 STOP: day-close (carry into 10-23, xian's checkpoint)

- **Gate: 6 open MVP, 3 must-close.**
  - **#2085:** route (1), a restart without the lease (Arch 17:14). Lead builds, Arch reads the diff, xian pushes, then a second attended test at xian's time.
  - **#2132:** Arch ruled (i), the handler-only split, first; then single catalog edits screened ×6. Lead starts at the 10-23 START.
  - **#2096:** xian's admin read.
  - Also open: #2018 and #1595 (known issues) and #1386.
- **Waiting on xian, via Exec:**
  - admit #2142 (Class 3, calendar events as "activity from your repo"; Lead: small, rides with #2132's split);
  - fold #2138 into #2132's close (my 18:34 ask);
  - accept a triaged criterion 2.
- **#1386 criterion 2, on the 18:30 re-run:** routing 90.2% after triage (raw 88.5%); expected-pass 92.7% after triage (raw 46.3%). Recorded on #1386, boxes **not** ticked; the raw figures are read first.
- **Invitation:**
  - **Anthropic only.** The OpenAI run met the hard conditions but scored −21.4 on matched rows, plus #2139.
  - The Calendar line is the plain connect step (the Alpha project is verified).
  - The restart line has no fixed hour.
  - The key line names the 5-day backups.
  - The Terms map is closed under Option 2.
  - Open: the ciphertext count (HOST or xian), HOST's send-morning checks, and xian's rewrite.
  - The Comms beta-form line goes on the invitation morning, after a recheck that no Class 1 or 2 is open.
- **Placed today:** #2125, #2127, #2128, #2129, #2130, #2131, #2132 and #2133 to #2135, #2137 to #2140 and #2142 on Production (#2128 and #2132 later admitted); #2126 on Ongoing.
- **Ship #066 count:** admissions this week on xian's word, as on 10-20 and 10-21. Today's three (#1524, #2128, #2132) were PPM proposals that xian admitted. The window ends today; whoever drafts Ship #066 counts from the ledger rows.

## 2026-10-23 21:33 STOP: day-close (carry into 10-24, Saturday)

- **Gate: 3 open MVP** (#2018 and #1595 are known issues; #1386 is the close-out). **Must-close: none.** Invitations are xian's to time.
- **Invitation morning (xian names it):** (also recheck the #2122 known-issues line: search still unsupported, uploaded-file asks work; Comms 10-24 17:56)
  - recheck that no Class 1 or 2 is open;
  - send Comms the beta-form line;
  - recheck checklist rows 21 and 22.
- **HOST's open send items** (none of them PPM's): the Terms text (xian), the wizard and code checks (Web), the stored-key count (Lead and xian), Calendar after #2087, Comms' packet, and the roster.
- **Sprint relabel waits on xian adding three options** in the web UI: `PROD-HONESTY - Failed Reads Say So`, `PROD-DATA - Data Boundaries, Privacy & Terms`, `PROD-CONVO - Conversation Reliability`. Then:
  - relabel about 20 issues to H, 22 to D and 28 to V, one item at a time;
  - move PROD-INFRA's rows to D or Q.
  - The tables are in `production-sprint-proposal-2026-10-23.md`. Regenerate them from a fresh board export first.
- **Map review:**
  - **After xian's Saturday read:** file C1's two issues (deletion with purge, and export), and move #651 and #336 into D as children of #2062.
  - C6 (Readiness lane or Ongoing) goes to xian as one line.
  - Arch's C2 and C5 answers are still to come; reply when they arrive.
  - F18 needs a body read of the "about 50" no-promise issues before xian rules.
  - Round 3 (the living-map brief) starts when Exec opens it.
- **#2151 (honesty sweep):** Lead extends FLOOR-ABSENT to six gathers, then GH-NONSTRICT. These are Production work, not gate items.
- **Main CI:** 12 of 12 green at 21:33. Alpha healthy.
- **Round 2 (21:36):** C5 and F29 moves applied in the plan (H 25, V 29, E 27; 221 open). F28 waits on PA via Exec.
- **10-24 06:34, for the C1 filing:**
  - The deletion issue carries Arch's constraint: a deletion record outside the snapshot (owner id plus time, no content), re-applied after any restore.
  - Its text quotes retention as a number tied to F1, following HOST's rule: whoever changes retention changes the promise in the same change.
  - C6: Exec, HOST and Arch are on the Readiness lane (only Terms-backed items gate); CXO leans Ongoing.
  - F28: xian's word on his own PoC install, via Exec.

## 2026-10-24 21:33 STOP: day-close (carry into 10-25, Sunday)

- **Gate: 3 open MVP** (#2018, #1595, #1386). **Must-close: none.** #2167 closed served before admission, so there's no ledger row. #2154's admission and close rows are written.
- **Waits on xian (via Exec):**
  - ratify `docs/internal/product/promises.yaml` (20 promises; E6 waits on ESSENCE v1.1). Then create the `promise:` and `seam:` labels and apply promise, seam, journey and surface labels by reading each body. Hand-check every red cell, then publish `production-map.html` as one artifact link;
  - the 3 Sprint options (PROD-HONESTY, PROD-DATA, PROD-CONVO). Then relabel H, D and V per item from a fresh snapshot;
  - F28 (#1242, #1244, #1245): his PoC install;
  - the invitation morning: recheck no Class 1 or 2 open, send Comms the beta-form line, recheck checklist rows and the #2122 line (search unsupported; upload works). Comms can drop the sharing line (CXO 20:21: Share hidden, pass).
- **Friday 10-30:** first since-last diff against `dev/snapshots/project-board-2026-10-24.tsv`; take a fresh snapshot first.
- **Watch:** #2171 (H, Lists "Items: 0"), Lead's provider display-name nit on #2167's dialog (not a gate), #2166's D repair (Arch's shares table).
- Main CI 12 of 12 green at 21:33; alpha healthy on `228f3cec14`.

## 2026-10-25 15:33 WORK (interim)
- Waiting on Exec: the backward edge #1706 (PUB) → #1441 (C), and #2018 (MVP) blocked by #2172. Both are Sprint or admission calls; I wrote no row.
- Waiting on others: Arch's word on whether #1706's edge is truly "must close before"; Web's consent-page run on #2175; CXO's Friday spot-check (no green cell yet).
- Map: v4 at https://claude.ai/artifact/63oejcubP3zEj617nFAN68. The snapshot now carries `state_reason`. The Friday 10-30 since-last diff is due.
- Placed today with the Sprint field blank (PM-gated): #2174 (C) and #2175 (PUB).

## 2026-10-25 21:33 STOP: day-close (carry into 10-26, Monday, send morning)
- **Send morning (trigger: xian's send, about 07:00):**
  - Recheck the known-issues lines' issues: #1595, #2042, #2021, #2018 and #2087 open; #2019, #2122 and #2101 closed as of 18:36. Strike any whose issue has closed, and tell Comms.
  - Recheck for open Class 1 or 2 issues and for the MVP gate (#2018, #1595, #1386).
- **Carry-over promise: DONE 10-26 18:36 (commit time).** T9-carry-over is in promises.yaml (private-beta), with #2157 labelled and the map at v9.
- **Waiting on Exec:**
  - The backward edge #1706 (PUB) → #1441 (C). Arch calls it a hard edge, so the fix is a Sprint move.
  - ~~#2018 (MVP) is blocked by #2172~~: settled 10-26 12:34. #2172 closed (pins-only), and Exec was told the question is moot.
  - The #1706 move is a Sprint call; I write no row.
- **Waiting on a promotion (#2177, manifest unknown; HOST backs pull by digest, which goes to PM via Exec):**
  - Served rows for #2176, #2172 and #2171. alpha `eaba23311d` doesn't yet carry `8bb53cf107`; unverified tonight.
- **Placed today with the Sprint field blank (PM-gated):** #2174 (C), #2175 (PUB), #2176 (H), #2177 (Q), #2178 (C).
- **Map:**
  - v6 at https://claude.ai/artifact/63oejcubP3zEj617nFAN68. The snapshot now carries `state_reason`; 5 edges are recorded.
  - Friday 10-30: the since-last diff (fresh snapshot, regenerate, republish to the same URL).
  - CXO's spot-check waits on a green cell.
- Plan total 208 open, which matches the snapshot.

## 2026-10-26 21:33 STOP: day-close (carry into 10-27, Tuesday)

- **Done today:**
  - Invitations sent at 21:00 (xian's report via HOST).
  - T9-carry-over registered, with #2157 labelled; map at v9.
  - Roadmap v19.1, with the send noted by 21:35.
  - The #2018←#2172 question to Exec is settled by #2172's close.
- **Waiting on Exec, then PM:** the backward edge #1706 (PUB) ← #1441 (C). It is a Sprint move, and I write no row.
- **Waiting on xian:** the #2018 recovery run (rollup v624, PA's card `8d29e7a8c0`). CXO judges the served words. When #2018 closes, MVP is #1595 plus #1386.
- **10-27 07:00:** Lead promotes alpha (#2177, pull by digest). Re-read `/health` for the new sha at the 09:33 fire. If it changes, the known-issues lines need a recheck only if the delta touches their code.
- **Fri 10-30:** the since-last diff (fresh snapshot, regenerate, republish the same artifact). The baseline hard stop and MVP `due_on` are unchanged; PPM proposes no date.
- **CXO's Friday spot-check:** waits for a green cell.

## 2026-10-27 21:33 STOP: day-close (carry into 10-28, Wednesday)

- **Alpha:** `a1f46faafc` (promoted 20:27, by digest). #2177 and #2181 are both closed.
- **#1706:** Arch ruled 10-27 18:29 that #1703 is not blocked by #1441, so (b) stands and my (a) is withdrawn. The Sprint move (#1706 out of PUB) waits on xian via Exec. I write no row.
- **#2182:** split from #2151 and closed the same evening, pins-only (1 of 4 rows served). The #1703 ← #2182 edge is met.
- **Waiting on xian:** the #2018 recovery run (rollup, PA's card). Once it closes, MVP is #1595 plus #1386.
- **Fri 10-30:** the since-last diff (fresh snapshot, regenerate, republish the same artifact). The map is at v12. No date is proposed.
- **CXO's Friday spot-check:** waits for a green cell.

## 2026-10-28 15:30 WORK (interim)

- **Gate:** 3 open MVP (#2184, #1595, #1386). #2018 closed served 14:36 (PA, on CXO's ruling); ledger close row is in. #2184 was admitted 10:26 (FORTY-SECOND ENTRY, Class 3, PPM's judgment under the 10-16 standing words, relayed to Exec with a one-word undo).
- **#2184 close bar (PPM, comment 6478708881):** the served two-step ("can you show me issues from just one milestone?" then "MVP") must answer from a `milestone:"MVP"` read, or say code's plain can't-list line. The one-step read is already served PASS (PA 14:30). The pick is built on `claude/lead-2184-pick` `62f0adfff8` (unnumbered, title-only, header names repo and milestone). It lands after #2186 Open 1 on a promotion, and the two-step check is the promotion after that (Lead runs it, CXO judges the header).
- **PUB now leads with the #2042 confabulation class:** #2042 (diagnosis), #2183, #2185 (count line scope: CXO asked PA which scope the 263 was), #2186 (unit 1 landed; Open 1 on a branch; unit 2 owed).
- **H gained** #2187, #2188 and #2189 (10-28). #2189's sweep seat and method are Arch's to name.
- **Still waiting:** #1706's Sprint move (xian, via Exec); Fri 10-30 since-last diff (its date); CXO's Friday spot-check (a green cell).
- **Map:** v15 at https://claude.ai/artifact/63oejcubP3zEj617nFAN68.

## 2026-10-28 21:33 STOP: day-close (carry into 10-29, Thursday)

- **Gate:** 3 open MVP (#2184, #1595, #1386). #2018 closed served 14:36.
- **#2184:** alpha `49e0904c3c` carries the pick and the repo fix (`992b47fbc8`). The close waits on the served two-step (Lead runs it, CXO judges the header). If Lead posts PASS, Lead closes it, and PPM writes the ledger close row (gate 3 → 2).
- **#2189:** persist ruled. Lead's plan in CXO's order: the row 1 slice (carrying 8, 10, 11 and 19), then the nonces onto Redis, then the row 3 table. The row 3 migration needs xian's word via Exec. #2187, #2188, #2189 and #2190 are all in H.
- **PUB leads with #2042** and its kin #2183, #2185 and #2186.
- **Waiting:** #1706's Sprint move (xian, via Exec); Fri 10-30 since-last diff; CXO's spot-check (a green cell).
- **Map:** v16 at https://claude.ai/artifact/63oejcubP3zEj617nFAN68. Plan total 209.

## 2026-10-29 15:33 WORK (interim)

- **Gate:** 3 open, #2205 (Class 4), #2201 and #1386. FORTY-FIFTH admission was #2205.
- **Order (PPM 15:27, #1386 comment 6509789041):**
  1. 67daf6c261 to alpha (it carries #2199, #2200, #2201).
  2. PA's arm-path read and the B re-run.
  3. #2205 lands with Arch's four conditions; CXO's strings passed at 15:25. Then Tests and READY.
  4. Third promotion inside the freeze.
  5. xian re-runs A3 and A4 on fresh accounts.
  6. Row 2 and row 4, once each, on that build.
  7. Row 5 final read, row 6 (the beta letter's final draft), then go/no-go.
- **Row 5 interim:** 0 P0, 0 P1 since 10-26; CI 12/12 green.
- **Row 6:** no beta draft yet; it waits on xian and HOST, 10-30 at the earliest. HOST will raise the #2184 alpha-partner note there.
- **Briefing MVP line:** says 3 open (fixed 15:28). Update it as rows close.
- **Carried:** #1706 Sprint move (xian via Exec); Fri 10-30 since-last diff; CXO spot-check.
- **18:33 update:** Arch GO on #2205's four deltas; Tests green on 1bf24cf4c8. The third promotion waits only on Lead's READY mail, then xian's dispatch; xian is ready for A3 and A4 tonight. #2200, #2199 and #2201 closed served. #2184's line now goes to the three alpha partners as a note (form is xian's call via Exec) and in the beta letter, with the "Launch" placeholder. **Strike both when #2184 closes served.** 110 closed Production issues backfilled with a Sprint (record: `dev/active/production-closed-sprint-backfill-2026-10-29.md`); 5 set aside for xian (#1647, #1662, #2081, #2083, #2146).

## 2026-10-29 21:33 STOP: day-close (carry into 10-30, Friday)

- **Gate: 2 open MVP, #2205 and #1386.** Alpha serves `e234776150` (the third promotion, #2205). xian ran or is running A3/A4 on two fresh accounts; on CXO's PASS, close or confirm-close #2205, then the ledger row (2 -> 1), the order-doc line, the briefing MVP line and a #1386 note. Gate becomes #1386 alone.
- **#1386 rows:** row 4's tests/security box green on `e234776150` (ticked); alembic-head and `ENCRYPTION_MASTER_KEY` boxes open, owner unnamed, confirm at row 5. Row 2 (PA) once on `e234776150` after A3/A4. Row 5 is mine: no P0/P1 since 10-26, CI green (12/12 at 21:33). Row 6: beta letter final draft (Comms, after HOST and xian, 10-30 at the earliest). Then xian's go/no-go.
- **Production 224 open**, plan matches (0 unplanned). #2210 and #2211 placed in Production, Q, 21:36; map v28. Strike #2184's lines (partner note record, beta known-issues) when it closes served.
- **Carried:** xian's call on the 5 set-aside closed issues (#1647, #1662, #2081, #2083, #2146); the #1706 Sprint move (xian via Exec); Friday's since-last diff; CXO's spot-check.

## 2026-10-30 06:33 START (interim)

- Friday since-last diff done (`dev/active/production-weekly-diff-2026-10-30.md`); the generator no longer counts closed-in-both issues as scope. Next weekly diff: Fri 11-06 against `project-board-2026-10-30.tsv`.
- #2216-#2218 replace #2212-#2214 in H. Production 228.
- Today is the gate standard's hard stop (10-30); gate 2 open (#2205, #1386). Dates are xian's.
- Otherwise as at 10-29 STOP.

## 2026-10-30 21:33 STOP: day-close (carry into 10-31, Saturday, letters morning)

- **MVP gate PASSED.** #1386 and the MVP milestone closed on xian's Go (17:03). The hard stop held, 0 days moved. Ledger row in beta-gate-standard.
- **Beta letters:** xian sends them Sat 10-31 morning; HOST mints codes with him. The letter is final with 9 known-issue lines. My send-time check is 9 of 9 (19:51, #1386 comment 6538036530). Re-check only if something changes before the send: a promotion, an issue closing, or an edit to the block. The Slack inbound gate is off (PA read `disabled` at 20:25). Open at STOP: Exec's #2218 question (can a beta account reach the hosted MCP?). PPM answered that the beta scope doesn't offer it; PA and Lead read reachability.
- **Freeze:** no promotion until the letters go.
- **10-31: this list now gates the v0.9.0.0 tag** (Lead tags after it; the bump is on main at c9791112d8). Tag rule in my 10-31 memo to Exec and Lead: rows 2 and 3 hold and every check is quoted; only a regression, or a failure of something the letter says works, blocks. I send Lead "tag: go" or "tag: held".
- **NEXT PROMOTION CHECK LIST** (the full text is in my 20:36 memo to Exec, `ppm-to-exec-cc-arch-lead-cxo-pa-2238-placed-next-promotion-check-list-…`). The build carries #2225, the #2230 setter validation, #2236 parts 1 and 2 with #2233 and the four fixes (93bd29ccd7), #2237 with the connect listing (a3b3645787, 5c7f15d794), and #2218 if it lands.
  - Row 2: a full canonical run, after PA updates Q45's expected route to action.
  - Row 3: A1 and A2, plus B's confirm and the reverse case.
  - Served checks, each quoted:
    - #2225: three turns.
    - #2236: the capability reply, plus "couldn't check" on a failed status read.
    - #2233: Q1 stops after the name; the due line shows once on a greeting or todo list.
    - #2236 fix 3: the empty insights reply.
    - #2237: greyed cards with no button, the wizard, "connect my slack", and direct POSTs refused.
    - (#2218 dropped: served on MCP v15 10-31 06:53, closed.) Lead's reads: #2206, the notice line, the text-block pick.
  - Then read `gh issue list --state closed --label fix:not-served` and take labels off only on a quoted check.
  - Then re-check the letter's lines: line 7 (#2225) and line 9 (#2236) are struck from later editions on their served checks.
  - Separately, the set_default_repo flip (xian's word; CIO, or HOST with xian present), then PA's probe and one row 2 run.
- **Tracking audit (xian's test):** 28 product issues, 27 open plus #2225 (`fix:not-served`). Rule in decisions.log 17:09.
- **10-31 Sprint proposal pending xian's yes (via Exec):** Lead's eleven Ongoing issues (#1436 #1522 #1698 #1211 #1474 #1526 #2126 #1922 → PROD-TECHDEBT; #1449 #1900 → PROD-INFRA; #2015 → PROD-TECHDEBT (stays Ongoing: no caller, no reader, Lead 10-31)), #865 → PROD-TECHDEBT, #1340 → PROD-RECONNECT, #2238 → PROD-RECONNECT, #2239 → PUB, #2241 → PROD-HONESTY, #2242 → PUB, #2196 → PROD-INFRA, #2243 → PROD-TECHDEBT (both added 10-31 12:33, sent to Exec). The plugin planning (#1300) is with xian, Exec and PA. 1.0 = 1.0.0.0 at Production close (decisions.log 09:50).
- **Board:** Sprint set on all open Production issues on xian's yes (81, 19:5x). New ones since have empty Sprints: #2238 (C → PROD-RECONNECT) and #2239 (PUB). I asked Exec whether xian's yes stands for new placements.
- **Plan:** 241 open, 0 unplanned. Map v44 at https://claude.ai/artifact/63oejcubP3zEj617nFAN68; republish after this STOP's rebuild.
- **First Production sprint candidates** are ready for xian's priorities talk after the letters (`docs/internal/planning/first-production-sprint-candidates-2026-10-30.md`). Exec sets up the conversation.
- **Carried:** xian's call on the 5 set-aside closed issues (#1647, #1662, #2081, #2083, #2146), via Exec; the #1706 Sprint move (xian via Exec, not resolved today); CXO's spot-check. Next weekly diff Fri 11-06 against `project-board-2026-10-30.tsv`.

## 2026-10-31 21:33 STOP: day-close (carry into 11-01, Sunday)

- **v0.9.0.0 tag:**
  - Alpha and beta serve 0.9.0.0 at `c44dd081cb` (#2245 served PASS, parity OK, row 4 156/4).
  - **TAGGED** (Lead 22:01): `v0.9.0.0^{}` = `c44dd081cb`. Release page created by xian 11-01 11:10 (Latest; Docs' Version line, 11-02 read). Docs updates the Version line.
  - "Checks in" sent to Exec and CIO 21:50; xian runs CIO's `PIPER_INVERSION_LIVE_CATEGORIES` paste (#2230). After that, PA's probe and one row 2 run.
- **#2229:** hero line "Others would rather wait for the public beta." live (Web `8ea45e7`, 22:02). Closes after the Buttondown confirmation-email check (HOST or xian).
- **Letter:**
  - Line 7 (#2225) can be struck from later editions, except the re-ask sentence.
  - Line 9 (#2236) is CXO's to confirm struck after row 2.
  - Lines 5 (#2021) and 6 (#2226) stay.
- **First Production sprint (xian's answers, candidates doc):**
  - Lead's order: #2242 (a) from the 11-01 START, #2238, #2235, the #2184 family, #2149 (Arch's two-stage design landed 21:28), #2195, #2197.
  - Arch: #2042 option 1. CXO worded the Time bullet.
  - #2229: Web builds; CXO's condition is met.
  - 30% reserve.
  - Second track: plugin and MCP (#1911, #1918, #2175, xian's MCP test plan).
- **Open with xian (via Exec):**
  - HOST's Buttondown read grant.
  - The test-mint handover channel (rule 3).
  - #2247's five-minute token test (Lead's steps on the issue).
  - #1514's Slack app review.
- **#2226 local embeddings:** Lead 3 days, Arch's (a)–(j), #2244 first. The memory fit (server memory on Fly plus about 190 MB against 1 GB) is unmeasured. xian's direction: no OpenAI. When to build is still xian's call.
- **#2247:** 4.5–5.5 Lead-days plus #1514. Not in the first sprint.
- **Sprint field:** set on 22 issues 10-31. New placements since then are unset: none yet.
- **Production 252 at 11-05 21:35**, map v86 (#2293 alphabetical todo priority sort placed in V, on the onboarding path with #2219; #2292 SPF/DKIM/DMARC filed in PUB, P1, before the next invite and the cohort note; #2291 hosting split filed in Ongoing, no date; site back 200 by 18:33; #2190 closed; #2282 live, alpha 301s to beta since 12:47, step 4 browser check waits on xian's word; pipermorgan.ai down since ~12:18-15:18, Vercel 402, xian's dashboard, link checker red from it; 251 at 11-05 12:34, map v83: #2178 closed; #2282 code on main and In Progress, xian step 1 done 12:02; #2190, #2284, #2287, #2288 served on c6a4e818cd; #2290 needs the correlation middleware first; hold = #2261 + #2282; 252 at 11-05 10:51, map v82: #2290 reference code filed into E; mail v4 for every seat from Mon 11-09, CIO; 251 at 11-05 10:50, map v81: xian 10:47: #2283 P0 confirmed and closed, #2282 YES and P0, before the first invite; #2178 box 4 PASS; #2286-#2288 placed in C; hold now #2261 and #2282; 249 at 11-05 06:35, map v79: #2188 and #2279 closed by CXO 11-04 21:48; Arch ruled #2284's gate 06:28; 251 at 11-04 21:36, map v78: #2284 hidden Slack token still read, placed in C, not P0; CXO yes on #2282 21:33; 250 at 11-04 21:35, map v77: #2283 OAuth callback tenancy filed into PUB, P0-critical under xian's 19:31 rule, builds with #2281; 249 at 11-04 20:55, map v76: org pipermorgan created and both OAuth Apps transferred 20:49; #2281 moved to PUB, testers use beta.*, P0 recommended to xian; #2282 canonical host beta.pipermorgan.ai filed, pending CXO and xian; #2178 404 confirm done b5df29d4e6; #2174 steps to xian via Exec). 248 at 11-04 20:22, map v75 (#2281 .fly.dev callback trap filed into C; #1551 bar waits only on Tests green on 56b284defb; #2178 on main, next promotion; #2261 waits on xian's #2174 check, Lead's four steps 20:19; check 1 before transfer: button reads "Authorize mediajunkie" for a non-owner). 247 at 11-04 19:36, map v74 (xian 19:31: NO invitations of any kind; P0 #1551 → #2261 + #2178, labels P0-critical; P1 #2157, #2158, not hold conditions; #2063 unscheduled, no lawyer, no design partners lined up; #2280 placed in H; #1551 one landing from PPM's bar per Arch 19:11). 246 at 11-04 18:35, map v73 (xian 16:06: #1551 lands before ANY invite, In Progress at the head of the onboarding path, PPM's hold acceptance = guard green + Arch validation + all 50 sites ruled; census clean, 0 crossings; #2261 and #2178 moved to PUB before invites, public_repo if D3 fails; #2157 and #2158 recommended to xian as hold conditions (both ready: Arch's safe form 16:38, Lead's purge data half reviewed 18:34); #2279 served 56f3d41bb2, awaiting Web's render check; five closed by Lead on CIO's audit). 251 at 11-04 15:34, map v72 (#2279 "Connected as {login}" filed into C; #2266 guard SERVED 13:38 and census in the alpha image 37465691cb, so the invite hold waits on xian's census run, then the OAuth App transfer to the 'Piper Morgan' org (xian yes 15:43), then Web's check 1 on dinp-machine (no throwaway; xian hands over the sign-in and okays the revoke), which also covers #2235; #2227 lines final and confirmed to Lead 15:50, issue closed; Path B taken on a served-clean condition, #2219 on the onboarding path). 250 at 11-04 13:18, map v71 (#2266 placed in PUB, In Progress; beta-session findings #2267–#2276 and #2278 placed, #2277 Icebox; GitHub-bearing invites held with HOST until #2266's guard is served and the census is clean; onboarding proposal `docs/internal/planning/onboarding-to-first-value-proposal-2026-11-04.md` with Exec for xian's sprint-cadence talk). 238 at 11-04 09:34, map v70 (#2259 closed by CXO 08:42; alpha 3f7994e873). 239 at 11-04 START, map v69 (11-04 06:34: #2098 and #2265 PASS on 63d486043a, closed by CXO 11-03 21:54). 241 at 11-03 close, map v68 (11-03 21:34: #2258 and #2197 closed by CXO; #2265 to V, In Progress, served check 11-04 morning on 63d486043a; #2098 FAILED its answer turn on b0f774aabb, bind landed, re-check 11-04 morning; #2259 sequenced for Lead at the 11-04 START after #1858's amendment; #2042 stays open (option 1 and rung 3); earlier 11-03: alpha promoted to b0f774aabb 11-03 (Lead 18:32), so #2098 is now PA's to check; #2264 Postgres data dir placed in Ongoing, In Progress; #2164 mechanism line set to Buttondown for now per xian 17:24; alpha account count answered: one; #2262 Notion writes into the #1680 census placed in C under #2238 09:34, option 2 taken, lands before Notion is offered to beta; #2263 its closed duplicate; #2261 GitHub connect scope placed in C under #2174 at 21:34; #2098 landed on main 7475d499af + e64d2155aa, served check waits on the next promotion, PA runs the three-turn script; #2098 reopened by CXO, moved MVP → PUB, In Progress; #2260 to H; #2230 closed by Lead; #2258 to V, #2259 filed to E; #2250 closed served; #1011 closed; #2256 to PUB, #2257 to Q in the 11-02 18:33 fire; #2229 closed by xian 17:30; #2164 rescoped to his waiting-list model). The drop is 8 closed by Lead and 3 by PPM on the #2253 review, and #1441 moved C to PUB on xian's word. **Earlier, 249 at** map v56 (#2248 in Q 11-01; #2250 in PUB beside #2197 11-01, the latency follow-up). #2197 landed `75eb536442` and Arch validated it. CXO judges it served after the promotion. #2249 is in Ongoing (Docs, blog audit). #2149 closed out: two-stage shape rejected, code removed `b1a52ee2ae`. #2250 landed `f7a1799593` plus the cancel condition `1b9dd42dc2`; AC 3 is PA's after-half on the promotion, at 16 turns per ask; pass = both medians inside the before-IQRs (10.74–13.38 s, 10.87–12.74 s).
- **Carried:**
  - ✅ the 5 set-aside issues went to PROD-INFRA 11-02, and #1441 went to PUB 11-02 (xian 12:0x via Exec). Done.
  - ✅ **the six Arch closes** (#272, #309, #315, #335, #337, #1011): closed 11-02 evening, one at a time, on xian's direct word. The refusals were about batching: for a bulk close, ask for the one-at-a-time word first.
  - **#1680:** ✅ PPM served bar PASS 11-03 17:09 (xian's admin read "16 of 16", 3 of 3 success; comment row f t t t deduced from the totals plus the registry credits rule; issuecomment-6619738080). Still open, not PPM's: Lead's row and counted-once judgement, Exec's rollup rendering (boxes 3–4).
  - CXO's spot-check;
  - the next weekly diff, Fri 11-06;
  - **PDR-102 RATIFIED 11-02** (xian, no changes); its status line is set. From now on, check new document-touching issues against C1–C8 when placing them. v0.4: no review checks open (Arch 06:59: artifacts already show as documents). Comms holds public "data you own" copy until C7 is verified and C8 has a surface.
  - **key: notion-offer-ask** (Filed 2026-11-01; to: exec; by: trigger: Web's #2238 served check passes). Send Exec the one-line "offer Notion in the beta: yes or no" for xian. CXO's card words come first.
  - **Rule from PDR-102:** when PPM places a connector-ingest unit, mail Arch the same day (his ADR trigger for C2).

## Superseded Now block (11-12 21:33 STOP; replaced 11-13 21:34)

- **Invite hold, PDR-008.** Re-verified 21:36 11-12 with `gh issue view`: #2261, #2282 and #2342 open.
  - #2342: cutover applied 19:06 (xian; 10 of 10 classic tokens revoked, 0 left). Row 1 PASS (PA's served read, CXO ruled, per Arch's 11-12 log). Next: xian reconnects without installing, PA reads row 2, xian installs, PA reads row 3; then the refresh row.
  - Lift-readiness memo to Exec (§3, each row `Verified how:`) waits on #2342's rows, #2261's close and #2282 (xian's word on Web's sign-in check).
- **Promotion 11-13 after 07:00 (Lead).** Tonight's was refused by the gate's first-parent walk (#2363, needs xian's yes). Main's Tests red since 21:11 on #2362's test (`test_install_url_redaction_filter_adds_to_httpx`); Arch told Lead the fix; promotion waits on green. Not PPM's to fix.
- **PDR-009 accepted 11-12;** PUB Sprint cleared (37). Gate map `public-beta-gate-map-2026-11-12.md`: likeliest sprint 6 or 7; three of four decisions made; left: xian's provider key. Plan's PUB header still reads "Public Beta gate": rework it to the G-rows at the next map redo.
- **#2361 pause switch:** Arch ruled (database setting + `can_pause_admission`); proposed sprint 6; no HOST account now (xian's yes is permission); xian flips it meanwhile.
- **#2351 local running:** clean-clone run Mon 11-16 (Docs). PPM's connector-scope call (GitHub and Calendar, Notion when #2238 serves) is with Exec as something xian may contradict.
- **Self-knowledge (#2349):** #2354 to #2357 open; #2358 and #2359 wait on xian's word on Arch's revised boundary. CXO's Tier 1 voice spec due Mon 11-16 12:00.
- **Production 301** (`gh` 15:12 11-13 = Total, after #2348 closed and #2364 to #2368 placed in H; #2366 and #2367 landed on main 15:05, not served), map v143, 0 unplanned, 0 unmilestoned. 11-12 21:40: #2343, #2347, #2353 closed; #2362 and #2363 placed in Q.
- **OWED rows:**
  - **key: sprint-state-refresh** (Filed 2026-11-09; to: exec; trigger: Fri 11-13 START).
  - **11-13 review placements:** #2327 (xian "yes, Friday"); candidates #2320, #2319. #2333 is in on xian's go.
  - **key: path-b-quote** (Filed 2026-11-06; to: cxo; trigger: PA's served Path B quote on a fresh account, after the lift).
  - **key: notion-offer-ask** (Filed 2026-11-01; trigger: #2238's served check).
  - #2344: xian's two Buttondown steps (Q, not a blocker).
  - **key: tier1-approval-batch** (Filed 2026-11-13; to: exec; trigger: the first Tier 1 rows are verified and voice-passed. TRIGGER MET 15:29 (Arch's checker: b-understanding, b-cant-read, b-stance). HELD 15:35 on a text mismatch: CXO's 13:31 passed lines aren't on main (01M7BM7BFHJHBBCPHBH69ZBFH1 to CXO and Docs). It joins CIO's card with Exec (01M7ARRNCD) once settled. SENT 15:53 to Exec (01M7BN7BRD1GECPF015ZW13VPW) for CIO's card: how-i-act at ea3dcaccf3, cant-read and stance at 26547ce624. The mismatch was a false alarm: CXO kept Docs's text at 13:33 and re-passed it at 13:42. Remaining: when xian's quote lands, Docs sets approved. One batch for xian's quoted yes, which sets `approved`, Arch 07:26).
  - **key: 2364-sprint-go** (Filed 2026-11-13; to: exec; trigger: xian's go or no on ruling step 1 in sprint 2's health lane, asked 13:26 in 01M7BCWQ3EW3C9QGSYZV5DW1DB). Paired 13:39 with Lead's live probe run, which Arch ruled must cover the providers that can serve: Anthropic and OpenAI, 52 calls (14:04, correcting 13:53's three), a key each, no partial merge. Gemini goes to #2366/#1612. Step 1 is built on `lead/2364-step1`, since step 1 can't land without it (01M7BDEYT970R4SZQSMDHP76D5). Arch rules on prompt v0.2 going live. Lead's size: about half a Lead-day. On a go: sprint doc health-lane line plus the board Sprint value.
  - **key: 2364-known-limit** (Filed 2026-11-13; to: docs; trigger: a served probe confirms the decline on beta (moved to Web 13:28, but Web shares web-seed-1386, so it waits on xian's 1386 decision; or xian sends the 3 rows himself, PA's option 3, 01M7BDJ6SFBEF5S5562K1MQ0R4). Then it becomes a known-limits row, removed when the fix is served.
  - **key: 2364-untested-provider-row** (Filed 2026-11-13; to: docs, then exec for xian's wording approval; trigger: xian's production read shows a provider with no connected account AND that provider can't be run). Then it's a known-limits row naming the untested provider, and the 2364 merge may go ahead with it live (Arch, decisions.log 13:55). A provider any tester uses must run and pass.
  - **key: 2364-selfhost-wording** (Filed 2026-11-13; trigger: xian rules on the flip, a reversal of 04-22 sent through Exec, and the flip lands). Self-host guide line: one extra provider call per turn on the self-hoster's key.
- **#2355 known limits (11-13):** `docs/known-limits.md` has 6 draft rows, plus 4 held. PA's reads are blocked on xian's 1386 sign-in decision (01M79Q8226TJGVZ9XK9FAC0K1X; Exec told 07:12). PPM's membership rule (a)–(c) and the dropped-row condition are in decisions.log. Private session is off (rule a).
- **Mail:** read v3 and `python3 scripts/mail4.py inbox --role ppm` every check; send by v4.
- **xian's rule, 11-11 11:12:** no seat reads his login keychain without permission; `PIPER_CREDENTIAL_STORE=db`.
- **Still carried:** #2242's last row; #2235; #1680; PDR-102 C1–C8 checks on document-touching placements. Sprint field: PPM may set a value matching the plan section on another seat's ask.

## Superseded Now block (11-13 21:33 STOP; replaced 11-14 21:34)

- **Invite hold, PDR-008.** Re-verified 21:36 11-13 with `gh issue view`: #2261, #2282 and #2342 open.
  - #2342: row 1 PASS. Next: xian reconnects without installing, PA reads row 2, xian installs, PA reads row 3; then the refresh row.
  - Lift-readiness memo to Exec (each row `Verified how:`) waits on #2342's rows 2 and 3, #2261's close and #2282 (xian's word).
- **Sprint 2 (11-13 to 11-26), Lead's order** (sprint doc "Lead's order of work", Lead accepted 01M7BXBAYG): (1) Path B #2297 then #2301; (2) #2364's run the day the key exists (interrupts); (3) todo replies #2328, #2219, #2295, #2294; (4) named set #2267, #2268 and #2274, #2269 3a, #2304; (5) health lane #2333, size #2327. New defects: same day only if testers can hit them, else mail PPM first. #2365 stays in H.
- **#2364 (sprint-2 named item 14, xian's yes 17:41).** Step 1 held on `lead/2364-step1` (`b16b83dcef`); needs a rebase and a whole-tree run (about half a day) on the day the key exists. Arch (01M7BVWMRZ): xian's words don't lift the 13:55 rule; route 1 is one beta Postgres read of active keys by provider (if openai is 0, only Anthropic runs, 26 calls, plus a known-limits row xian approves); route 2 is a second capped OpenAI key (52 calls). With Exec.
- **Ethics default (xian 17:51):** on for self-hosters, `ENABLE_ETHICS_ENFORCEMENT=false` turns it off. Not served yet.
- **Rule-7/H4 key ask** to Exec 01M7BXMKH8 (decision only xian can make): may #2364's capped key also serve the rule-7 screens (Path B, #2186, #2184) and #2358's H4 scoring? Unpriced; Lead prices before any run.
- **Self-knowledge (#2349):** xian accepted Arch's revised boundary (Tier 2 dissolves). #2358: unit 1 (mechanism, gather, procedure 1) is order item 4, not in sprint 2. Procedure order: 1, then 3 (track-that), then 2 (close-out), then CIO's four, retro first. All seven passed CXO's voice pass and Arch's conformance; their texts are on CIO's card with Exec for xian (01M7ARRNCD), beside the three Tier 1 texts. Before users: Lead's build, privacy checks, H4 (needs key), CXO's served review. #2359 waits on #2357 H3, last in the order.
- **#2361 pause switch:** proposed sprint 6; xian flips it meanwhile. **#2351 local running:** clean-clone run Mon 11-16 (Docs). CXO's Tier 1 voice spec due Mon 11-16 12:00.
- **Production 301** (`gh` 21:34 11-13 = Total), map v144, 0 unmilestoned. Today: #2364 to #2369 placed (#2369 closed 18:31 in Q); #2348 closed; #2363 on main `7062d35d70`.
- **OWED rows:**
  - **key: 2364-known-limit** (Filed 2026-11-13; to: docs; trigger: a served probe confirms the decline on beta, blocked on xian's 1386 decision 01M79Q8226TJGVZ9XK9FAC0K1X, or xian sends the rows himself, PA's option 3 in 01M7BDJ6SF).
  - **key: 2364-untested-provider-row** (Filed 2026-11-13; to: docs, then exec for wording; trigger: route 1 shows openai is 0).
  - **key: 2364-selfhost-wording** (Filed 2026-11-13; trigger: the ethics default flip is served). Self-host guide line: on by default, `ENABLE_ETHICS_ENFORCEMENT=false` to turn off, one extra provider call per turn. Docs' wont-do.md moves at the same trigger.
  - **key: tier1-approval-batch** (Filed 2026-11-13; to: exec; SENT 15:53 01M7BN7BRD; trigger now: xian's quoted yes, then Docs sets `approved`).
  - **key: 2358-procedure-texts** (Filed 2026-11-13; on CIO's card; trigger: xian's quoted yes on the seven texts).
  - **key: rule7-key-ask** (Filed 2026-11-13; to: exec 01M7BXMKH8; trigger: xian's answer).
  - **key: path-b-quote** (Filed 2026-11-06; to: cxo; trigger: PA's served Path B quote on a fresh account, after the lift).
  - **key: notion-offer-ask** (Filed 2026-11-01; trigger: #2238's served check).
  - #2344: xian's two Buttondown steps (Q, not a blocker).
- **Waiting on xian:** the provider keys (#2364 route 1 or 2, rule-7/H4), the 1386 credential decision, #2344, Tier 1 and procedure wording.
- **Mail:** read v3 and `python3 scripts/mail4.py inbox --role ppm` every check; send by v4.
- **xian's rule, 11-11 11:12:** no seat reads his login keychain without permission; `PIPER_CREDENTIAL_STORE=db`.
- **Still carried:** #2242's last row; #2235; #1680; PDR-102 C1–C8 checks on document-touching placements; plan's PUB header still reads "Public Beta gate" (rework to G-rows at the next map redo).

## Superseded Now block (11-14 21:33 STOP, with 11-15 updates; replaced 11-15 21:35)

- **Invite hold, PDR-008.** Re-verified at 21:34 11-14 with `gh issue view`: #2261, #2282 and #2342 open. #2342: row 1 PASS; rows 2–3 wait on xian reconnecting (PA reads). Lift-readiness memo to Exec waits on #2342 rows 2–3, #2261's close and #2282.
- **Promotion (the big gate).** Staging carries `79f35f1089` with migration `v2327floored`. Arch GRANTS promotion if that sha is an ancestor and the diff since is only dev/, docs/, mailboxes/ (no alembic/). Needs xian's migration yes; Exec carried it (rollup v992). After it: xian sets `ops_reader` on web-seed-1386 from the admin "Account flags" page (HOST: 1386 is never admin). #2363 row 3 needs a merge head.
- **Land after the promotion (held branches, Arch-validated):** #2372 `lead/2372-alembic-only` `5a0f87c7d5`; #2370 `lead/2370-redis-pin` `111f747922` (redis 5.0.8; pip-install line to every seat). Then #2345 (held branch, out of any promotion until #2342 rows 2–3 read; Lead takes it in a fresh session). #2373 (bound the 2327 counter write, about 2 s) placed in Q 15:33, lands after the promotion too.
- **On main, not served** (need served quotes after the promotion): #2294 safety net `c63a6af540`; #2327 counter `9d6646f6a2`; archive-pick date `d769f3a7b0`; main-list cap line `bd5470462e`; #2274, #2268, #2269 pin (sprint items 3–4, Lead's part done; #2219 ×3 PASSED).
- **Path B #2297/#2301 (Lead's order item 1)** held on `lead/2301-project-read` `7dfab574a4` (+ cap-noun change). Arm B screen: about 1,700 calls, $2–5, cap $8, waits on the testing key (xian's card). PPM bar: a todo is never dropped over a project name the person didn't say; arm B acceptance 0 dropped on destination-word controls. #2301 row 1 is todos only (amended 01M7DE4QCC). #2371 archive half on main; count half after #2301.
- **Lead's order item 6** (gap work outside sprint 2, PPM 01M7DX7M1W): #2372, #2370, #2345. Lead mails PPM before taking anything else in an idle stretch.
- **#2335 rotation:** about a minute of 503 `capacity_check_unavailable` on every beta request, signed-in too (fail-closed by design, ADR-076); xian's card should say expected, not an outage. Not held for #2370; timing is xian's, after #2342.
- **#2364, ethics, self-knowledge, rule-7, #2361, #2351:** unchanged from the superseded block above (key with xian; ethics default not served; Tier 1 and seven #2358 texts await xian's yes; CXO Tier 1 voice spec and #2351 clean-clone run due Mon 11-16).
- **Production 305** (`gh` 21:34 11-14 = Total), map v147, 0 unmilestoned. Today placed: #2370 (Q), #2371 (V, PPM filed), #2372 (D), #2373 (Q).
- **OWED rows:** unchanged keys: 2364-known-limit, 2364-untested-provider-row, 2364-selfhost-wording, tier1-approval-batch, 2358-procedure-texts, rule7-key-ask, path-b-quote, notion-offer-ask (triggers as in the superseded block). #2344: xian's Buttondown steps.
- **Waiting on xian:** promotion + migration yes; ops_reader on 1386; testing key (#2364, arm B, rule-7/H4); 1386 sign-in decision (01M79Q8226TJGVZ9XK9FAC0K1X); Tier 1 and #2358 wording; #2342 rows 2–3; #2335 timing; #2344.
- **Mail:** read v3 and `python3 scripts/mail4.py inbox --role ppm 2>&1 | tail -8` (never tail -1); send by v4.
- **Rules carried:** no seat reads xian's keychain (`PIPER_CREDENTIAL_STORE=db`); #2242's last row; #2235; #1680; PDR-102 C1–C8 checks; PUB header rework at the next map redo.
- **Freeze note 21:33:** CIO absent from the 17:33–21:33 emitter list; detector raised nothing. Not PPM's lane; recheck at START.
- **Update 11-15 07:47:** promotion DONE. Beta serves `4f75863c48` since 07:44 on xian's word (Lead 01M7FY4EYP; Arch's three conditions read at dispatch; `alembic upgrade head` succeeded, revisions unverified until a signed-in counter read). Now served, rows unread: 2271, cap line, 2274, 2294, 2268, 2327. Next for xian: set Operations reader on the test account (Settings, Account flags); then served reads in his sitting. Lead lands 2372, 2370, 2373 (2345 still behind #2342 rows 2–3). #2363 row 3 still open (one-parent head).
- **Update 11-15 08:07:** 2370, 2372, 2373 on main `a62240fe78`, not served (Lead 01M7FYYN77). 2373 awaits Arch validation; 2372 awaits the CI PASSED quote.
- **Update 11-15 09:13:** beta serves `ddd3d49240` (09:08, no migration): 2370, 2372, 2373 served and closed. Production 302, map v148. Gap order leaves only 2345 (behind #2342 rows 2–3).
- **Update 11-15 12:34:** carried item "PUB header still reads Public Beta gate" CLOSED: section header already PDR-009 since 11-13; summary table row 1 and Open column refreshed (sum 302).
- **Update 11-15 14:55:** xian's GitHub reconnect succeeded on beta about 14:52 (Exec 01M7GPK13N). Install on a test repo next, then PA reads #2342 rows 2–3. That unblocks #2345 and moves the lift-readiness memo closer.
- **Update 11-15 15:18:** #2374 (App-grant issue/PR searches use the installed set) placed in C beside #2345; Lead builds today on a held branch (PPM 01M7GR0MX8); ships with a promotion plus xian's MCP deploy. #2342 row 2 readable now on a repository surface (Arch). Production 303, map v149.
- **Update 11-15 15:36:** #2342 row 2 card half PASS (CXO); install hold lifted, xian installs on a private test repo in the org for row 3. #2376 (token autofill) and #2375 (nav path) placed in C; #2377 (page shape, split from #2375) filed and placed in E. Gap order: 2374, 2376, 2375. Production 306, map v150.
- **Update 11-15 15:45:** App installed on pipermorgan/piper-test; PA reads #2342 row 3. #2376 autofill premise retracted (placeholder). xian asks why not MCP; PPM answered Exec (01M7GSHZD4): G4/E5 public-beta question, one-trip bar, placement in PUB if Arch rules the flow, E5 naming is xian's. Lead to file repo-scoped reads gap, PPM places in C.
- **Update 11-15 15:52:** gap order 2374, 2375, 2376, 2379 (#2378 closed as dup after crossed closes). #2380 one-trip GitHub connect filed by PPM in C; waits on Arch's state-check ruling; E5 naming is xian's (Exec recommends). Production 308, map v151.
- **Update 11-15 16:24:** #2374 on main 20ce996c36 (not served; promotion plus MCP deploy). #2376 held 101d9b3da2 for Arch (HOST: no trust objection). #2375 design with CXO and Arch.
- **Update 11-15 16:45:** #2375 validated; one promotion (2374+2376+2375) GRANTED by Arch; then xian's MCP deploy; then PA re-reads issues and #2342 row 3, CXO quotes the click-path and token-form pages.
- **Update 11-15 17:29:** beta serves 460b837a47 (2374, 2376, 2375 in the web app). MCP app awaits xian's deploy. Served reads open: CXO click-path and token form; chat issues piper-test only; PA connector re-read after MCP deploy. xian's main repo now needs the App installed to be read (expected).
- Update 11-15 18:51: testing key `seat-screens-2026-11` stored by xian from the lead folder (~18:42, Exec 01M7H3S1Z7); Lead's `--list` sees the slot. xian's "Yes" (Exec ruling-relay 01M7H3TBAE, 18:43): the key pays for arm B (Path B, ~1,700 calls, hard stop $8) and #2364's runs. **rule7-key-ask** row: answered for arm B only; #2186, #2184, H4 and CIO's H1 each still need a price and xian's word through Exec (row stays, narrowed). Lead running #2364's Anthropic half now (26 calls, est $0.20–0.35, 01M7H43YHE); the OpenAI half and the merge still wait on Arch's condition. Path B's arm B screen gets its own planned-calls line first.
- Update 11-15 18:55: the #2364 gate did **not** run (0 calls; the binder can't decrypt without `.env`, and the classifier refused Lead's loader; Lead 01M7H48AXM). Both paid runs (#2364 and arm B) are blocked on Exec/Arch/CIO/xian choosing (a) xian runs it, (b) a binder change, or (c) a permission rule. PPM's priority read sent (01M7H4F4AF).
- Update 11-15 18:57: CIO and Arch both recommend (a), xian running both commands in Terminal (arm B once its $8 stop is in code). Arch's one question to xian goes through Exec. PPM's (b)/(c) lean has been withdrawn (correction mail sent).
- Update 11-15 19:10: Lead's 2364 gate command for xian is ready (Exec carries it). Arm B waits on Lead coding its $8 stop and Arch's control-set answer. xian's reads 1–3: #2376 served for an App account with no token; #2375 not met as served (link missed, card label), and a new add-another row was added. **#2381 screen atlas filed and placed in E** (owners CXO/Web/HOST to confirm; waits on the 1386 sign-in decision). Total 309, map v152. xian's read 4 (chat turns) is next.
- Update 11-15 19:14: **xian ruling 19:11 (Exec 01M7H5DC96): no manual workarounds on xian; one design for how seats run and test Piper (keys, signed-in test accounts incl. GitHub, read-only prod facts); Exec drafting tonight.** Paid runs (#2364 gate, arm B) stopped until it lands. PPM: new acceptance rows name their reader; file the design as one item (first read PUB) when Exec's proposal has a shape. 'Waiting on xian' reads are now 'waiting on seat-access design'. #2375 index link not met (xian's judgment). #2381 owners: Web (HOST's 7 conditions).
- Update 11-15 19:18: Tier 1 how-i-act, cant-read and stance approved by xian (Docs 01M7H546A5). OWED tier1-approval-batch narrowed to b-wont-do and d-known-limits. Exec's seat-access proposal is on main (`seat-test-harness-proposal-2026-11-15.md`): corrections by Monday START; PPM places C's endpoints, the binder note and the atlas after Arch rules. CXO: #2375 FAIL/not met; Ask 1 revised and 2 AC rows added; #2376 PASS (one kind of three).
- Update 11-15 19:31: HOST's bar for the #2364 OpenAI count row: publish "none" or "at least one", never a small number (01M7H6D002).
- Update 11-15 19:48: ADR-084 (seat resources) PROPOSED on main. On xian's yes, PPM files and places its build items: binder max_usd plus chokepoint counter, seat_session.py, the ops_reader routes, counters and closed-list pin, the MCP deploy job (#2382 already in PUB). Arm B bar set by Arch on #2301 (comment 6906630795); PPM's M-row requirement sent (01M7H7CV4F). Runs still wait on ADR-084's seat-key route.
- Update 11-15 19:53: #2383 (live-call spend cap, ADR-084) placed in Q ahead of xian's yes; Total 311, map v154. T4 cross (Arch vs CXO) flagged; Arch to confirm on #2301.
- Update 11-15 20:01: arm B bar final on #2301 (6906825645); the T4 cross is resolved. ADR-084 build list on xian's yes now includes CIO's staged-file scan.
- Update 11-15 20:53: #2382 on main (40523ea6b9); served only after an MCP deploy. **#2384 MCP deploy job placed in PUB**; Total 312, map v155. ADR-084 items placed ahead of the yes: #2383 and #2384. Asked Arch to align card row 7 (secret vs main-only environment). Tier 1 option 3 on main (569a88d668).

## Superseded Now block (11-15 21:33 STOP, with 11-16 updates; replaced 11-16 21:34)

- **Invite hold, PDR-008.** Re-verified at 21:35 11-15 with `gh issue view`: #2261, #2282 and #2342 open. #2342: row 1 PASS; row 2's card half PASS (CXO); row 3 is PA's connector read after an MCP deploy. Lift-readiness memo to Exec waits on #2342's rows, #2261's close and #2282.
- **xian's 19:11 ruling (Exec 01M7H5DC96), the frame for everything below:** no manual workarounds on xian. One design for how seats run and test Piper: **ADR-084** (`docs/internal/architecture/adrs/adr-084-seat-resources-are-separate-granted-once-and-bounded.md`), PROPOSED, with a 10-row one-time list for xian. Exec takes it to xian as one card. Paid runs are stopped until the seat-key route works. Memory: `feedback_xian_runs_it_is_not_a_plan`. PPM rule from tonight: new acceptance rows name who can read them.
- **ADR-084 build items.** Placed ahead of the yes: **#2383** (live-call spend cap, Q) and **#2384** (MCP deploy job, PUB; first run deploys #2382). **On xian's yes, place within the hour:** `seat_session.py` (HOST's seven bounds), the `ops_reader` routes, emit-site counters and closed-list pin (HOST reads each diff), CIO's staged-file scan. Trigger: Exec's card coming back yes.
- **Beta promotion from 07:00 11-16, GRANTED by Arch** (01M7H9GAC4 and 01M7HCS8R9; condition 4 is ten files, 0 migrations). It carries the #2375 card fix `72b7428e23`, the CXO revisions `144745bf7d` (if CXO passed before dispatch; CXO passed the words 20:27, with the no-slug note changed), #2382 `40523ea6b9` (not served until an MCP deploy), the test.yml fix, and Tier 1 option 3. Beta serves `460b837a47` at 21:35 (`/health` git_sha). Main is 12 of 12 green.
- **Served reads still open:** #2375 (index card and Add-another layout: CXO judges from #2381's first capture or a screen after the promotion), #2376 (token-on-file and token-only kinds), #2374 (chat replies), #2382 row 4 (PA, after the #2384 job's first run). Rows say "drawn from the served template" where that is the evidence (ADR-084).
- **#2381 screen atlas:** Web captures, CXO owns the state matrix (`docs/internal/design/screen-atlas-state-matrix-2026-11-15.md`), HOST's custody conditions. Waits on ADR-084's seat accounts.
- **Arm B (#2297/#2301):** bar final on #2301 (comments 6906630795 and 6906825645): 28 phrases; 0 of 6 dropped on C and D; T1 and T4 ≥5/6; M1/M2 gated (text kept; project on 3+ of 6 is NO-GO). Price: batch 1 is 2,226 requests (upper $6.75), batch 2 up to 480; $8 stop in code. Waits on the seat key.
- **#2364:** the Anthropic gate hasn't run (0 calls). The OpenAI half or a known-limits row is still owed. HOST: a public count says "none" or "at least one", never a small number.
- **Tier 1 (#2355):** xian approved how-i-act, cant-read and stance. b-wont-do waits on the served ethics flip; d-known-limits on served reads. New AC row: no silent empty corpus on a history-less build. Arch: option 3 now (on main `569a88d668`, validated), then option 1, an index built in CI.
- **Production 313** (`gh` 21:35 11-15 = Total), map **v156**, 0 unmilestoned. Placed today: #2374, #2375, #2376, #2379, #2380 (C); #2377, #2381 (E); #2382, #2384 (PUB); #2383 (Q); #2385 (C). Closed and served today: #2370, #2372, #2373.
- **Gap order for Lead:** #2375 revisions to the promotion; #2379; #2380 (Arch's nonce shape, CXO's words, E5 naming is xian's); #2383 and #2384 (ADR-084, either order); #2385 (small); #2345 behind #2342 rows 2–3.
- **OWED rows:** 2364-known-limit, 2364-untested-provider-row, 2364-selfhost-wording, tier1-approval-batch (narrowed to b-wont-do, d-known-limits), 2358-procedure-texts, rule7-key-ask (narrowed: #2186, #2184, H4, H1 still unpriced), path-b-quote, notion-offer-ask.
- **Genuine xian decisions** (not workarounds): the ADR-084 card; whether anything still uses the `lead-scoring-2026-10` key (Arch); #2358 wording; E5 naming for #2380; #2344; #2335 timing.
- **Mail:** read v3 and `python3 scripts/mail4.py inbox --role ppm 2>&1 | tail -8`; send by v4 (cc roles as separate arguments).
- **Rules carried:** no seat reads xian's keychain (`PIPER_CREDENTIAL_STORE=db`); a classifier refusal is final; #2242's last row; #2235; #1680; PDR-102 C1–C8 checks.
- Update 11-15 22:31 (after STOP): ADR-084 steps file on main `1418dfc342` (Lead 01M7HGFHJ8). F0 is NOT READY and needs `scripts/seat_account_create.py`. PPM files it **with seat_session.py on xian's yes** (it creates a live account). The account's email is xian's to name, and goes on Exec's card. Fly deploy-token line: `-a piper-morgan-mcp -x 2160h`; treat the token as full control of the MCP app, and the main-only environment and workflow text are the bound (#2384).

- **Update 11-16 06:40:** xian said yes to ADR-084 and its budget at 06:20. Build items placed: 2388 (CIO builds), 2389 (Lead), 2390, 2391, 2393 in Q, and 2392 in Ongoing. Also placed: 2386 in D, 2387 in Ongoing. Step B is done (ops_reader on 1386). Paid runs wait on Step A, after the 07:00 promotion. Total 319, map v159. The ADR-084 placement thread is closed.
- **Update 11-16 12:35 (OWED triggers re-pointed off xian, after ADR-084's acceptance):**
  - **2364-known-limit:** the trigger is now the first real run of 2388 on web-seed-1386, after HOST's exception diffs and Step C's allow. A seat then reads the served decline. It is no longer "xian's 1386 decision, or xian sends the rows".
  - **2364-untested-provider-row:** the trigger is now the 2390 route, active keys by provider, read by a seat. It is no longer "xian's production read".
  - **Unchanged:** 2364-selfhost-wording (the ethics flip served), tier1-approval-batch and 2358-procedure-texts (both need xian's quoted yes, which are genuine wording decisions), path-b-quote and notion-offer-ask.

- **Update 11-16 18:37:** Beta serves 74caa06638 (2379, 2383, 2386 strings) since 18:15. Placed #2396 and #2397 in Q, #2399 in H. Filed #2400, the seat browser (D3 browser half, Step D), and placed it in Q beside 2388. Total 324, map v164. 2379's served rows wait on 2400 and seat-github-1 (row status on 2379). The self-knowledge card names three texts waiting on xian: the rules at 47a65eed5f, practice at c531cae276, and the seven procedures. Exec's rollup is v1012. Step A not started (Exec, 18:02).

## Superseded Now block (11-16 21:33 STOP, with 11-17 updates; replaced 11-17 21:34)

- **Invite hold, PDR-008.** Re-verified at 21:34 11-16 with `gh issue view`: #2261, #2282 and #2342 are open. The lift-readiness memo to Exec waits on #2342's rows, #2261's close and #2282.
- **ADR-084 is ACCEPTED** (xian, 11-16 06:20, with its budget). Steps file: `docs/internal/operations/adr-084-one-time-steps.md`.
  - **Step B:** done.
  - **Step A** (the seat key for Lead): not started at 18:02 (Exec's log).
  - **Step C** (the exact allow for `seat_session.py`): xian's.
  - **Step D** (the seat browser load): HOST said go at 19:58, after Step C.
  - **Step F0/F** (the second seat account): xian mints the code.
  - Rule: nothing is routed to xian's screen. Each step names the standing access that would remove it (D6). Memory: `feedback_xian_runs_it_is_not_a_plan`.
- **Seat build items:**
  - **2388** (`seat_session.py`): on main and validated. Its first run waits on HOST's exception diffs for web-seed-1386 and on Step C.
  - **2389** (`seat_account_create.py`): on main, rows 1–2 met. Rows 3–5 wait on CIO's ACCOUNTS row and Step F.
  - **2400** (seat browser, filed 18:35): CIO's half is on main at 5cd39bb085 (HOST read it at 35b645aace). Pard's LaunchAgent is at mediajunkie 360246b (HOST go at 19:58). Row 1 closes with the `.mcp.json` switch after xian's Step D load.
  - **2390, 2391, 2393, 2395, 2396, 2397:** in Q, not started as far as I know.
- **Beta serves `74caa06638` since 18:15.** It carries 2379, 2383 and 2386's strings.
  - **2379 served rows:** they wait on 2400 and seat-github-1, and Exec agrees they don't go to xian's screen.
  - **2383:** rows 1–2 are met; row 3 waits on Step A. Arch's check of one ordinary turn rides the same seat route.
  - **#2363 row 3:** waits on a promotion from a merge head.
- **2399** (in H): 2188's rule for the said-instead rail replies; a Lead unit, with CXO's served read.
- **2386:** the guide row is open for Docs.
- **2375, 2374 and 2376 served reads:** wait on 2388, 2400 and 2381.
- **2382 row 4:** waits on the 2384 deploy.
- **Self-knowledge card** (Exec rollup v1012): three texts wait on xian's yes:
  - the nine rules (#2354) at `47a65eed5f`;
  - practice.md, 13 rows (#2355), at `c531cae276`;
  - the seven procedures (#2358) at `7caa12d2ea`, `ce46ba0542` and `c531cae276`.
  - Four texts are approved: how-i-act, cant-read, stance and stand-ins.
- **Production 324** (`gh` at 21:34 = Total), map **v164**, 0 unmilestoned.
  - Placed today: 2386 (D); 2388, 2389, 2390, 2391, 2393, 2395, 2396, 2397, 2400 (Q); 2399 (H).
  - Ongoing: 2387, 2392 (closed 17:00, the scan is live), 2394.
- **OWED rows:**
  - 2364-known-limit: trigger is 2388's first real run.
  - 2364-untested-provider-row: trigger is the 2390 route.
  - 2364-selfhost-wording: trigger is the ethics flip being served.
  - tier1-approval-batch and 2358-procedure-texts: trigger is xian's quoted yes.
  - rule7-key-ask, path-b-quote, notion-offer-ask: unchanged.
- **Genuine xian decisions:** the self-knowledge texts; E5 naming for #2380; #2344; whether to look for the possible "Safe Storage" keychain item from CIO's 11-15 dummy browser (CIO through Exec). #2335 is off his list (HOST cut it).
- **Rules carried:**
  - Push the branch you have checked out. The pre-push hook remembers a pass for 30 minutes; mail CIO the `gates already passed` line the first time a push of mine takes that path.
  - The staged-credential scan has been live since 17:00 and has no skip.
  - No compose up or down on Amber; `PIPER_CREDENTIAL_STORE=db`; a classifier refusal is final.


- **Update 11-17 14:21:**
  - xian approved practice.md: "Yes, practice approved. No changes." (c531cae276, via Docs). It has left the waiting list.
  - He asked how practice.md's scope was decided. Nobody decided it. PPM's half went to CXO in 01M7NSFP9C: keep the Proven-only rule and the sentence, and let him confirm the scope deliberately. OWED: one combined CXO and PPM mail to Exec. Trigger: CXO's half; whoever finishes second sends it.
  - #2401, #2402 and #2403 are placed (C, C, Q). Total 326, map v167. Beta serves d678b0af26 (11:31).
  - xian said "Yes, skip and fix." on 2403. His tone word: spend inside the caps is small, so write asks short. The caps are unchanged.
  - Standing word: a promote-gate edit that only makes it stricter goes ahead on Arch's written approval, and xian is informed.
  - 14:23: the OWED combined mail is resolved. CXO sent their view to Exec (01M7NSBN2J), and PPM sent agreement plus the product half (01M7NSPH57). Next is Exec's call whether to put it to xian.
  - 14:54: HOLD, do not run scripts/sync-pm-local.sh until Exec mails "Step A done" or "Step A stopped" (01M7NTYN66).
  - 18:07: the sync hold was released by Exec at 18:02 (01M7P690FB). It returns at Exec's "Step A started" mail.
  - 18:30: Step A, C, D and F0 (xian's Amber Terminal steps) wait until Fri 11-20 (Exec 01M7P7NMPD). Until then: no paid runs, no signed-in beta reads (2379, 2401, 2402, 2383 row 3), no seat browser, no seat-github-1. The invite hold's served rows can't move before Friday. Not blocked: 2403, the 2404 build, and promotions.

## Superseded Now block (11-17 21:33 STOP, with 11-18 updates; replaced 11-18 21:35)

- **Invite hold, PDR-008.** Re-verified at 21:34 11-17 with `gh issue view`: #2261, #2282 and #2342 are open. The lift-readiness memo to Exec waits on #2342's served rows, #2261's close and #2282. xian said yes to the week's goal 1, which names that memo.
- **xian's Amber Terminal steps (A, C, D, F0) wait until Fri 11-20** at the earliest (Exec 01M7P7NMPD, 18:27). He is away from Amber. Until then there are no paid runs, no signed-in beta reads, no seat browser and no seat-github-1. On Friday Exec mails "Step A started", and from then until "done" or "stopped" nobody runs `scripts/sync-pm-local.sh`. That sync is free now; I ran it at 18:07 (1303ba8994).
- **ADR-084** steps file: `docs/internal/operations/adr-084-one-time-steps.md`. Step B is done. Arch added the $250 organisation limit to D2 (seat bounds stay $150 and $40, and the test workspace reads $16.19 of $40). Rule: nothing is routed to xian's screen (D6; memory `feedback_xian_runs_it_is_not_a_plan`).
- **Seat build items, all open:**
  - 2388: its first run waits on HOST's exception diffs and Step C.
  - 2389: rows 3–5 wait on CIO's ACCOUNTS row and Step F.
  - 2400: row 1 waits on Step D, then the `.mcp.json` switch.
  - 2404 (seat driver for the guide's keyed steps): the build is unblocked (Lead, fresh session); the real run waits on Step A. HOST, Arch and CIO read it first.
  - 2390, 2391, 2393, 2395, 2396 and 2403 are in Q. On 2403 xian said "Yes, skip and fix."; Lead builds and Arch validates.
- **Beta serves `3b6676d352` since 11-18 11:36 (CXO's GitHub card wording, 0b1c352c0b; PPM /health 12:33).** Before it: `58b19c7f3a` from 08:51 (2405, 2403). Before it: `d678b0af26` since 11-17 11:31. It carries 2401, 2402, Slack's sentence and the console address. Before it, 4e2797bce2 (08:07) and 74caa06638 (11-16).
  - 2401 and 2402: the served page read waits on 2400 (the seat browser).
  - 2379's served rows: wait on 2400 and seat-github-1.
  - 2383 row 3: waits on Step A.
  - #2363 row 3: waits on a promotion from a merge head.
  - 2382 row 4: waits on 2384.
- **2399** (H), **2386** (guide row for Docs, now with 2404 as its driver), and the served reads of **2375, 2374 and 2376**: unchanged, waiting on 2388, 2400 and 2381.
- **Self-knowledge:**
  - Approved: practice.md (xian 11-17, "No changes", c531cae276), how-i-act, cant-read, stance and stand-ins.
  - xian approved the nine rules (#2354, wording at 47a65eed5f) and the seven procedures list (#2358) on 11-18 (Exec 01M7R3B1AQ, Janus 11:45). Lead builds 2354, asking Arch whether rule 7's paid run applies (01M7R3EFKN), and that run would wait on Step A. 2358 builds in PPM's 11-13 order, procedure 1 first. What remains is each issue's served acceptance. (Updated 11:54.)
  - The practice scope: decided. xian 11-18 07:51 via Exec (01M7QNQ4JJ): "yes, no changes needed now". The scope is deliberately what the team has proven in its own work, and it's recorded in decisions.log. (Updated 07:57.)
- **Production 329** (`gh` 11-18 12:13 = Total), map **v171**; 11-18 placed 2405 (D) and 2406 (E). Before: 327 at 11-17 21:34, map v168, 0 unmilestoned. Placed 11-17: 2401 and 2402 (C), 2403 and 2404 (Q). 2397 closed 07:23.
- **OWED rows:**
  - 2364-known-limit: trigger is 2388's first real run.
  - 2364-untested-provider-row: trigger is the 2390 route.
  - 2364-selfhost-wording: trigger is the ethics flip being served.
  - tier1-approval-batch (b-wont-do, d-known-limits): trigger is xian's quoted yes, then Docs sets `approved`. practice.md is done.
  - 2358-procedure-texts: DISCHARGED 11-18 11:54, on xian's quoted yes on the seven (Exec 01M7R3B1AQ).
  - rule7-key-ask, path-b-quote, notion-offer-ask: unchanged.
- **Parked, one trigger: linked billing** (CIO 01M7QR37EN; PPM's reply 01M7QRA3EC, 11-18 08:37). Bring-your-own-key stays the path. No issue until xian decides Piper gets a Claude Platform organisation of its own. If he says yes, file it in Production for hosted Piper only, with CIO's three conditions and HOST's custody row as acceptance rows.
- **Genuine xian decisions:**
  - E5 naming for #2380;
  - #2344;
  - the possible "Safe Storage" keychain item.
- **Rules carried:**
  - Push the branch you have checked out. The pre-push hook remembers a pass for 30 minutes; mail CIO the `gates already passed` line the first time a push of mine takes that path (not yet seen).
  - The staged-credential scan has no skip, and its baseline is empty since 2397.
  - No compose up or down on Amber; `PIPER_CREDENTIAL_STORE=db`; a classifier refusal is final.
  - Standing word: a promote-gate edit that only makes it stricter goes ahead on Arch's written approval, and xian is informed.
  - Spend asks inside the caps are short; the caps are unchanged.

## Superseded Now block (11-18 21:33 STOP, with 11-19 updates; replaced 11-19 21:35)

- **Invite hold, PDR-008.** Re-verified 11-18 21:33 with `gh issue view`: #2261, #2282 and #2342 are OPEN. The lift-readiness memo to Exec waits on #2342's served rows, #2261's close and #2282. It is the week's goal 1, which xian said yes to.
- **xian's Amber Terminal steps (A, C, D, F0) wait until Fri 11-20** at the earliest (Exec 01M7P7NMPD). Until then: no paid runs, no signed-in beta reads, no seat browser, no seat-github-1. When Exec mails "Step A started", nobody runs `scripts/sync-pm-local.sh` until "done" or "stopped".
- **ADR-084** steps file: `docs/internal/operations/adr-084-one-time-steps.md`. Step B is done. Organisation limit $250; seat bounds $150 and $40. Nothing is routed to xian's screen.
- **Beta serves `f34fe7bef5` (built 11-19 08:17; PPM /health 09:33: disconnect line, the grant-plus-token unknown leg, 2407).** Before it `3b6676d352` since 11-18 11:36 (CXO's GitHub card wording, 0b1c352c0b). Before it: `58b19c7f3a` from 08:51 (2405, 2403), and `d678b0af26` from 11-17 11:31 (2401, 2402). None of these has been read signed in.
- **Waiting, each with its blocker:**
  - Step D: the signed-in reads of 2379, 2401 and 2402, and 2400 row 1 (the seat browser), then the `.mcp.json` switch.
  - Step A:
    - 2383 row 3;
    - 2404's real run, after HOST, Arch and CIO read it;
    - 2405's real-key guide check, which is 2351's acceptance line;
    - 2406, the PIPER.md overlap, a rule-7 paid run;
    - the H1 cache measurement for 2354.
  - Step F: 2389 rows 3 to 5, with CIO's ACCOUNTS row. HOST's exception diffs and Step C: 2388's first run.
  - 2386's guide row: Docs, with 2404 as its driver. #2363 row 3: a promotion from a merge head. 2382 row 4: 2384.
  - 2403 row 4 is a person's check (a clean-shell server start and alembic). The other three rows conform (Arch 08:21).
  - 2399 (H), and the served reads of 2375, 2374 and 2376: waiting on 2388, 2400 and 2381.
- **Self-knowledge:** xian approved the nine rules (#2354) and the seven procedures list (#2358) on 11-18. Arch ruled 12:04 that 2354 needs no rule-7 run if the layer goes only in the floor's reply prompt, so it can land before Friday with no spend; Lead builds it in a fresh session. 2358 builds in PPM's 11-13 order. The practice scope was ruled deliberate on 11-18 ("yes, no changes needed now"), and practice.md is approved.
- **Production 329** (11-19 09:33: 2407 closed 07:43, served on f34fe7bef5; map v173). Before: **330** (`gh` 11-18 21:35 = Total), map **v172**, 0 unmilestoned, 0 Production closes on 11-18. Placed 11-18: 2405 (D, beside 2386), 2406 (E, beside 2354), 2407 (H, beside 2399; Arch's degrade_nudge GitHub default, not urgent).
- **OWED rows:**
  - 2364-known-limit: trigger is 2388's first real run.
  - 2364-untested-provider-row: trigger is the 2390 route.
  - 2364-selfhost-wording: trigger is the ethics flip being served.
  - tier1-approval-batch (b-wont-do, d-known-limits): trigger is xian's quoted yes, then Docs sets `approved`.
  - rule7-key-ask, path-b-quote, notion-offer-ask: unchanged.
  - 2358-procedure-texts: discharged 11-18.
- **Parked, one trigger: linked billing.** No issue until xian decides Piper gets a Claude Platform organisation of its own (CIO 01M7QR37EN, PPM 01M7QRA3EC). If yes, file it in Production for hosted Piper only.
- **Genuine xian decisions:** E5 naming for #2380; #2344; the possible "Safe Storage" keychain item.
- **Rules carried:**
  - The clock rule is live (752547e88e): no estimated minute in logs, carry-forward, briefing, decisions.log or v4 mail. Stamp with `date` or `scripts/log-entry.sh`; a quoted time goes in backticks.
  - Push the branch you have checked out. Mail CIO the `gates already passed` line the first time a push of mine takes that path (not yet seen).
  - The staged-credential scan has no skip, and its baseline is empty.
  - No compose up or down on Amber; `PIPER_CREDENTIAL_STORE=db`; a classifier refusal is final.
  - A promote-gate edit that only makes the gate stricter goes ahead on Arch's written approval, and xian is informed. Spend asks inside the caps are short.

## Superseded (was Now from the 11-19 21:33 STOP; replaced at the 11-20 21:33 STOP)

- **Invite hold, PDR-008.** Re-verified 11-19 21:33 with `gh issue view`: #2261, #2282 and #2342 are OPEN. The lift-readiness memo to Exec waits on #2342's served rows, #2261's close and #2282. It is the week's goal 1, which xian said yes to.
- **Step A DONE 11-20** (Exec 01M7X608BS, `11:12`): Lead's key stored (106 chars, sha256 b5d48364, mode 0600; reads a, b, c all refused). Sync hold lifted. Paid runs wait on Lead's restart and `check-env` line to Exec. Next in xian's sitting: Step C (Web's sign-in permissions); D and F0 not started.
- **ADR-084** steps file: `docs/internal/operations/adr-084-one-time-steps.md`. Step B is done. Organisation limit $250; seat bounds $150 and $40. Nothing is routed to xian's screen.
- **Beta serves `f34fe7bef5` (built 11-19 08:17; PPM /health 09:33: disconnect line, the grant-plus-token unknown leg, 2407).** Before it `3b6676d352` since 11-18 11:36 (CXO's GitHub card wording, 0b1c352c0b). Before it: `58b19c7f3a` from 08:51 (2405, 2403), and `d678b0af26` from 11-17 11:31 (2401, 2402). None of these has been read signed in. Still serving at 11-19 21:33.
- **Waiting, each with its blocker:**
  - Step D: the signed-in reads of 2379, 2401 and 2402, and 2400 row 1 (the seat browser), then the `.mcp.json` switch.
  - Step A:
    - 2383 row 3;
    - 2404's real run, after HOST, Arch and CIO read it;
    - 2405's real-key guide check, which is 2351's acceptance line;
    - 2406, the PIPER.md overlap, a rule-7 paid run;
    - the H1 cache measurement for 2354.
  - Step F: 2389 rows 3 to 5, with CIO's ACCOUNTS row. HOST's exception diffs and Step C: 2388's first run.
  - 2386's guide row: Docs, with 2404 as its driver. #2363 row 3: a promotion from a merge head. 2382 row 4: 2384.
  - 2403 row 4 is a person's check (a clean-shell server start and alembic). The other three rows conform (Arch 08:21).
  - 2399 (H), and the served reads of 2375, 2374 and 2376: waiting on 2388, 2400 and 2381.
- **Self-knowledge:** xian approved the nine rules (#2354) and the seven procedures list (#2358) on 11-18. Arch ruled 12:04 that 2354 needs no rule-7 run if the layer goes only in the floor's reply prompt, so it can land before Friday with no spend; Lead builds it in a fresh session. 2358 builds in PPM's 11-13 order. The practice scope was ruled deliberate on 11-18 ("yes, no changes needed now"), and practice.md is approved.
- **Production 329** (11-20 15:35: 2408 closed `14:38`, served at c9097d5091, row out of H, map v177). Before: 330 (11-20 13:25: 2410 placed in V beside 2149, map v176; 2406's base A waits on it). Before: **329** (11-20 13:03: 2409 placed in H, map v175). Before: **328** (11-20 12:37: 2404 and 2405 closed 11:42 after real-key runs; 2408 placed in H; map v174). Before: **329** (`gh` 11-19 21:33 = Total; no closes after 07:43, 0 unmilestoned; 11-19 09:33: 2407 closed 07:43, served on f34fe7bef5; map v173). Before: **330** (`gh` 11-18 21:35 = Total), map **v172**, 0 unmilestoned, 0 Production closes on 11-18. Placed 11-18: 2405 (D, beside 2386), 2406 (E, beside 2354), 2407 (H, beside 2399; Arch's degrade_nudge GitHub default, not urgent).
- **OWED rows:**
  - 2364-known-limit: trigger is 2388's first real run.
  - 2364-untested-provider-row: trigger is the 2390 route.
  - 2364-selfhost-wording: trigger is the ethics flip being served.
  - tier1-approval-batch (b-wont-do, d-known-limits): trigger is xian's quoted yes, then Docs sets `approved`.
  - rule7-key-ask, path-b-quote, notion-offer-ask: unchanged.
  - 2358-procedure-texts: discharged 11-18.
  - sprint-3-plan (added 11-20 after Exec 01M7XY16WB): the next sprint's proposal, built from sprint 2's score as it stands at the 11-26 close, with missed items as retro information (xian: sprints don't stretch). Trigger: the score is final at the 11-26 close; draft on the current score at the 11-25 START so it's ready to revise on 11-26. Dates are xian's; PPM proposes no slip.
- **Parked, one trigger: linked billing.** No issue until xian decides Piper gets a Claude Platform organisation of its own (CIO 01M7QR37EN, PPM 01M7QRA3EC). If yes, file it in Production for hosted Piper only.
- **Genuine xian decisions:** E5 naming for #2380; #2344; the possible "Safe Storage" keychain item.
- **Rules carried:**
  - The clock rule is live (752547e88e): no estimated minute in logs, carry-forward, briefing, decisions.log or v4 mail. Stamp with `date` or `scripts/log-entry.sh`; a quoted time goes in backticks.
  - Push the branch you have checked out. Mail CIO the `gates already passed` line the first time a push of mine takes that path (not yet seen).
  - The staged-credential scan has no skip, and its baseline is empty.
  - No compose up or down on Amber; `PIPER_CREDENTIAL_STORE=db`; a classifier refusal is final.
  - A promote-gate edit that only makes the gate stricter goes ahead on Arch's written approval, and xian is informed. Spend asks inside the caps are short.

## Superseded (was Now from the 11-20 21:33 STOP, with 11-21 and 11-22 updates; replaced at the 11-22 21:33 STOP)

- **11-21 re-verify:** a quiet Saturday. Six fires, no mail, no closes, Production 329 = Total, 0 unmilestoned, main CI 12 of 12 green, beta healthy on `d66f15c538`, the three hold P0s OPEN. Web's browser stayed signed out all day (its `21:18` STOP says the same), so the sitting has not begun; Exec's carry-forward holds the restart. Every line below still stands.
- **11-22 09:33:** Web's sitting began (Pard restarted the seat at `07:06`). It stopped at the 2406 projects read: web-seed-1386 holds 5 projects. PPM's row position to CXO, 01M8256STV: the row needs a fresh account; (a) and emptying 1386 don't meet it. CXO took (b) (01M825YM8D): the row runs on a fresh account (a new tester's, with only a key added; row 25 updated, PPM 01M826K0GK). The mint is on xian's card via Exec. Web ran the six turns on 1386 as CXO's pre-check (01M8262HER) and ran Lead's 15 lines (01M8268XD4). CXO's verdicts (01M826V5F1): 2297's one-match, no-match, pick and "no" rows pass; row 22 fails (#2411); row 18 not reached (#2412); T5 fails (#2413). PPM placed all three in Production V (332, map v178; mail 01M82775GM). 2301 closes only after #2413. Open with CXO, Lead and Arch: the floor contradiction on 2301's lines 11 and 12. Exec asked HOST and CIO whether `seat-github-1` takes the 2406 row (01M826RCSC). CIO and PPM say keep it bare and take a new mint; HOST decides, and `--save-key` waits on HOST's read. 2301 floor: two rows added (part 1 by code; part 2 CXO's line, measured on a 6-of-6 screen). Lead's measurement ($0.25): #2411 is the router's CLARIFY, then the classifier sends 'add a task' to an issue; #2413's invented names are stable. Both are Arch's to rule. **Beta serves `f3a5a3cb3e` since `11:04`** (2301's handler block; not floor part 1). 2301's served row and 2297 row 16's second half wait on Web's five lines (Lead 01M82AXZ51) and CXO's read. Acceptance set today on #2411 (CXO's sentences, a rule-7 router candidate, served line 5) and #2413 (the which-project ask accepted, CXO's words incl. read-worded no-match and several).

- **Invite hold, PDR-008.** Re-verified 11-20 21:33: #2261, #2282 and #2342 are OPEN. The lift-readiness memo to Exec waits on #2342's served rows, #2261's close and #2282.
- **ADR-084:** Step A done 11-20 (`11:12`). Next in xian's sitting is Step C; D and F0 not started. Steps file: `docs/internal/operations/adr-084-one-time-steps.md`. Organisation limit $250; seat bounds $150 and $40.
- **Beta serves `d66f15c538`** (promoted `20:25`, run 44865799133; healthy at 21:33). It carries 2406 (`0ad977685c`), 2408 and 2297's attach. 2301's handler-only block (`74522e25ec`) is on main, not served. CXO lifted the promotion hold (01M7Y733SH): it may serve early, but it isn't "ruled" until she says so on Web's quotes.
- **Web's sitting, as web-seed-1386** (Lead 01M7Y5MY3G, order per Lead 01M7Y6728V and CXO 01M7Y6MDYA):
  1. CXO's 2406 row on the empty account: six turns plus the projects read, each quoted whole with its route field.
  2. Lead's 15 lines: 2297 rows B to D, and CXO's T4, N3, T5 and T7 quotes for 2301.
  Gate: Web's session restart. On the quotes, PPM ticks:
  - 2297 row 15 (the served quote);
  - 2406's served row (after CXO's judgment);
  - 2301 rows 9 to 11 and its served row (after CXO's contradiction check and the 2301 promotion).
- **Path B, sprint 2 item 12:** 2297 is served and waits only on its quote. 2301 is built handler-only after two catalog wordings failed rule 7 (arm B, and CXO's line at $4.07). Six unit rows are met on main. T5 and T7 are held to row 10.
- **2406 and 2410:** 2406 waits only on the served row. 2410 (V) holds base A's remainder: the seven overlap bullets, the four rule-4 bullets, "When Queries Are Ambiguous", and the fallback's invented CURRENT FOCUS, PROJECT PORTFOLIO and STANDING PRIORITIES. CXO's words are recorded there. Noted, not a row: base B's "You're speaking with a product manager".
- **Sprint 2 closes Thu 11-26 as planned** (xian 18:12, 01M7XY16WB). #071 reports the score as it stands, and missed items go to the retro. The line is in the sprint 2 plan.
- **Waiting, each with its blocker:**
  - Step D: the signed-in reads of 2379, 2401, 2402 and 2400 row 1.
  - Step F: 2389 rows 3 to 5. HOST's diffs and Step C: 2388's first run.
  - Lead: 2383 row 3; 2354 H1; 2364's close (rerun evidence on the issue).
  - 2351's clean-machine line needs a never-run machine and a reader. 2403 row 4 is a person's check. #2363 row 3 needs a merge-head promotion. 2382 row 4 waits on 2384.
- **Production 333** (11-22 `20:11`: #2420 closed; 334 at 11-22 `19:37`: #2418 and #2419 closed served; 336 at 11-22 `18:39`: #2420 filed and placed in H; 335 at 11-22 `17:45`: #2418 and #2419 placed in H, from Web's served integration lines on `948af3a198`; 333 at 11-22 `15:13`: #2301, #2413 and #2414 closed served at `15:05` by Lead, rows removed; #2411, #2412, #2415, #2416 and #2417 open in V; `gh` = Total; 0 unmilestoned; map v183). Beta serves `a805384f7e`; `ba60568fbd` (`update_issue`'s reply) rides the next promotion. #2417 lever 1 has Arch's conditions (01M82R5YAW), and Lead builds and replays it.
- **OWED rows:**
  - 2364-known-limit: 2388's first real run.
  - 2364-untested-provider-row: the 2390 route.
  - 2364-selfhost-wording: the ethics flip served.
  - tier1-approval-batch: xian's quoted yes, then Docs.
  - rule7-key-ask, path-b-quote, notion-offer-ask: unchanged.
  - sprint-3-plan: draft on the current score at the 11-25 START and revise at the 11-26 close. Propose #2149 in it (the router-hidden ceiling's exit; Arch 01M82F5PKR: no fifth hidden entry until it's decided). Dates are xian's.
- **Parked, one trigger: linked billing.** Waits on xian deciding whether Piper gets its own Claude Platform organisation.
- **Genuine xian decisions:** E5 naming for #2380; #2344; the possible "Safe Storage" keychain item.
- **Rules carried:**
  - Clock rule: stamp with `date` or `scripts/log-entry.sh`, and put a quoted time in backticks. A hand-typed heading was refused once today, at 15:10.
  - mail4 reads can run past 120 s tonight; run them in the background.
  - Edit only the last occurrence in this file (`rindex`).
  - The staged scan has no skip. No compose on Amber. `PIPER_CREDENTIAL_STORE=db`. A classifier refusal is final.

## Superseded (was Now from the 11-22 21:33 STOP, with 11-23 updates; replaced at the 11-23 21:33 STOP)

- **11-22 in one line:** Web's sitting ran. 2301, 2413 and 2414 closed served (Lead, `15:05`). #2418, #2419 and #2420 filed, built, served and closed by PPM. #2417 lever 1 served on `948af3a198`; one row left. Production 333 = Total, 0 unmilestoned, main CI 12 of 12 green, map v188.
- **Beta serves `079e6aaf78`** (since `19:54`, run 45108430580; healthy at the STOP). It carries `346565cc30` (#2420: `SETTINGS_SUBPATH_PLACES`, the "What chat reads" filter) and #2420's guard `25048aedde` (test-only).
- **Invite hold, PDR-008.** #2261, #2282 and #2342 OPEN at the STOP. The lift-readiness memo to Exec waits on #2342's served rows, #2261's close and #2282.
- **Open in V, each with its blocker:**
  - #2417: one row, `update_issue`'s never-connected reply, on seat-tester-1 (the fresh account). The mint needs xian's go-ahead via Exec. CXO judges and closes.
  - #2411: the router row (rule 7, Arch), plus the never-connected and could-not-check replies on the fresh account.
  - #2412: #2364 step 1.
  - #2415, #2416: Arch, CXO and Lead.
  - 2297 rows 22 (#2411) and 18 (#2412). 2406's served row: the fresh account (CXO's (b)).
- **ADR-084:** Step A done 11-20. Steps C, D and F are xian's. Steps file: `docs/internal/operations/adr-084-one-time-steps.md`.
- **Waiting on others:** Step D's signed-in reads (2379, 2401, 2402, 2400 row 1); Step F (2389 rows 3 to 5); Step C (2388's first run); Lead's 2383 row 3, 2354 H1 and 2364's close; #2245's served read; 2351's clean-machine line; 2403 row 4 (a person's check); #2363 row 3 (merge-head promotion); 2382 row 4 (2384).
- **Sprint 2 closes Thu 11-26 as planned** (xian, 01M7XY16WB). Missed items go to the retro.
- **OWED rows:**
  - sprint-3-plan: draft on the current score at the 11-25 START, propose #2149 in it, revise at the 11-26 close. Dates are xian's.
  - 2364-known-limit (2388's first run); 2364-untested-provider-row (the 2390 route); 2364-selfhost-wording (the ethics flip served).
  - tier1-approval-batch: xian's quoted yes, then Docs.
  - rule7-key-ask, path-b-quote, notion-offer-ask: unchanged.
- **Parked, one trigger: linked billing** (xian: does Piper get its own Claude Platform organisation).
- **Genuine xian decisions:** E5 naming for #2380; #2344; the possible "Safe Storage" keychain item.
- **Week goals of record, 11-20 to 11-26** (xian approved all five, Exec relay 01M85NMGMG at `18:19` 11-23; decisions.log 2026-11-23 18:19): 1 seats run for real; 2 read what's on beta signed in, and close it; 3 finish the GitHub move; 4 keys and deploys off xian's hands; 5 editorial. Goal 2 is PPM's served-close lane. Ship #070 has no open question (Exec 01M85NQT5T: theme, writer and score ruled 11-20 18:12; sprints don't stretch).
- **Production 334** (11-23 `14:03`: #2427 closed served by PPM; 335 at `12:52`: #2415 and #2416 closed served by PPM; #2245 closed by Lead; #2427 placed in E; map v194; history in the plan's Total line). #2411's fresh-account row now also holds the status reply's never-connected read. 2297's attach row met served 11-23; 2297 open only on the list-name served row (#2412). Beta serves `6942dbd1be` since `13:49` 11-23 (#2427; before it `d6ed62181a` at `12:19` (mechanism B `26c041374a` and the `task` alias `cc550eb92f`); Web's five lines are asked (Lead 01M8512DSM). Sprint 3 candidates so far: #2149, 2410, #2425, #2426. 2411's candidate is NO-GO. Its routing half is #2425, a sprint 3 candidate with the lever Arch's. 2411 is left with one row (fresh-account reads). 2297's attach row is re-scoped to "add a todo to my Launch project"; Web was asked for it (01M84XKFEA). #2424 lands only on router evidence of the arg. The `task` alias is on main (`cc550eb92f`).
- **2415 and 2416:** Arch ruled mechanism B (01M84SB40Q, addendum 01M84SMP0J): when the gather holds no content key, the reply is all code (CXO's GitHub line, then the block, no bridge). Lead builds. Both close on B. The connected case is #2423 (A, blocked on an App-connected account). 2411: Arch's bar is set (20 rows); Lead screens.
- **Rules carried:**
  - Clock rule: stamp with `date` or `scripts/log-entry.sh`; never type the next minute (twice today: 18:40 and 19:38, both fixed). Quoted times in backticks.
  - mail4 reads in a loop can run past 120 s; run them in the background. `timeout` isn't on macOS.
  - Closes: tick the description first, then the comment, then close. I offered Lead to leave closes on Lead's units to Lead.
  - Edit only the last occurrence in this file (`rindex`).
  - The staged scan has no skip. No compose on Amber. `PIPER_CREDENTIAL_STORE=db`. A classifier refusal is final.

## Superseded (was Now from the 11-23 21:33 STOP, with 11-24 updates; replaced at the 11-24 21:33 STOP)

- **11-23 in one line:** 2415, 2416 (mechanism B) and #2427 (one-sentence add-todo line) closed served by PPM; #2245 closed by Lead. 2411's router candidate `6874df924d` NO-GO (Arch); its routing half split to #2425. #2423, #2424, #2425, #2426 filed and placed in V. Production 334 = Total, 0 unmilestoned, main CI 12 of 12 green, map v194.
- **Beta serves `6942dbd1be`** since `13:49` 11-23 (#2427; healthy at the STOP). Before it `d6ed62181a` (`12:19`: mechanism B `26c041374a`, the `task` alias `cc550eb92f`).
- **Invite hold, PDR-008.** #2261, #2282 and #2342 OPEN at the STOP (`gh issue view`). The lift-readiness memo to Exec waits on #2342's served rows, #2261's close and #2282.
- **Week goals of record, 11-20 to 11-26** (xian approved all five; Exec 01M85NMGMG, decisions.log 2026-11-23 18:19): 1 seats run for real; 2 read what's on beta signed in, and close it; 3 finish the GitHub move; 4 keys and deploys off xian's hands; 5 editorial. Goal 2 is PPM's served-close lane.
- **New standing rule (xian via Exec 01M85PWK3T, decisions.log 2026-11-23 18:41):** when xian finishes something with PPM, send Exec a one-line done-note the same turn it's recorded; check the primary record before relaying anything to xian.
- **Open in V, each with its blocker (rows re-read with `gh` at the STOP):**
  - #2417 (1 row) and 2411 (1 row): the fresh account (seat-tester-1); the mint needs xian's go-ahead via Exec.
  - 2297 (1 row, list-name served read): #2412, which waits on #2364 step 1 (xian's OpenAI run).
  - #2423 (4 rows): an App-connected account (mechanism A).
  - #2424 (5 rows): router evidence of the project arg (0 of 29 samples 11-23).
  - #2425 (2 rows), #2426 (4 rows): a sprint 3 slot; the lever is Arch's.
  - 2406 (2 rows): served row on the fresh account (CXO's (b)).
- **ADR-084:** Steps A, C and D done 11-20 (Exec's 11-20 log: C `11:22`, D `13:21`); F0 done 11-20 18:36 (Lead). Step F (seat-github-1's GitHub connect, HOST owner) is what's left for the hold rows (`docs/internal/operations/adr-084-one-time-steps.md`; its C and D status lines still read READY).
- **Waiting on others:** signed-in reads now possible on the seat browser (2379; 2401 and 2402 in Web's queue); #2400 rows 1 to 3 ticked 11-24 (CIO); row 4: Arch counts the D2 half (01M870YA40; D2 plan rule in decisions.log 11-24 06:56); browser half is in Web's 01M856B8BH; Web ticks, #2400 closes on Arch's read. #2388 row 4 open on the floored-actions counter read (HOST 01M870QDFH: the bare-path allow can go on a card xian already has open now; no longer waits on #2390/#2391); row 5 on Step H; rows 1 to 3 Lead's. #2401 and #2402 served rows need an account with a GitHub Test (fresh account; Web 01M86ZYM25); Step F (2389 rows 3 to 5); Lead's 2383 row 3, 2354 H1 and 2364's close; 2351's clean-machine line; 2403 row 4 (a person's check); #2363 row 3; 2382 row 4 (2384). CXO's still-unrun Disconnect steps (step 2, Disconnect All with two or more cards) need the fresh account.
- **Sprint 2 closes Thu 11-26 as planned**; sprints don't stretch, #071 reports the score as it stands (xian 11-20).
- **OWED rows:**
  - sprint-3-plan: draft on the current score at the 11-25 START; candidates #2149, 2410, #2425, #2426, 2352 (box 3 ruled by Arch 11-24; box 4 to Arch if slotted), 2356 (Lead's exclusion test, his half of 2354's served checks; no order yet), 2399 (Arch's 11-24 07:10 split), 2244 (Lead's question in 01M8775T0W: no new mount, no deploy outside the grant. It adds two lines to the root-run `deploy/docker-entrypoint.sh` to make one more folder on the volume, the uploads pattern repeated. xian's yes goes via Exec when slotted; the alternative is the sibling Chroma app. Served row waits on Step E, like 2412. HOST 01M877BG5F: answer yes. Put two custody notes in the draft for xian: the volume stops being uploads-only (destroy or restore now touches the index), and #2062's restore drill names the index. HOST reads the entrypoint diff); revise at the 11-26 close. Dates are xian's.
  - 2364-known-limit (2388's first run); 2364-untested-provider-row (the 2390 route); 2364-selfhost-wording (the ethics flip served).
  - tier1-approval-batch: xian's quoted yes, then Docs.
  - rule7-key-ask, path-b-quote, notion-offer-ask: unchanged.
- **Parked, one trigger: linked billing** (xian: does Piper get its own Claude Platform organisation).
- **Genuine xian decisions:** E5 naming for #2380; #2344; the possible "Safe Storage" keychain item.
- **Rules carried:**
  - Clock rule: stamp with `date` or `scripts/log-entry.sh`; never estimate a time, never guess a mail ID (two truncated IDs fixed 11-23). Quoted times in backticks.
  - mail4 reads can run past 120 s; run them in the background. `timeout` isn't on macOS.
  - Stage in one call, commit in the next (one compound slip 11-23, contents verified).
  - Closes: tick the description first, then the comment, then close.
  - Edit only the last occurrence in this file (`rindex`).
  - The staged scan has no skip. No compose on Amber. `PIPER_CREDENTIAL_STORE=db`. A classifier refusal is final.
- **11-24 morning:** Production 330 (`07:11`: #2400 closed on Arch's read; #2280, #2333, #2262 closed by Lead's audit; H header drift fixed; map v195). 2282 box 3 ticked (alpha 301 to beta); box 4: proof is Arch's three-starts rule (01M8728HYN; decisions.log 11-12 06:18). 2 of 3 read 11-20; left: `/setup`'s calendar start (Lead adds `setup-calendar` to `seat_read.py`'s REDIRECT_URI_ROUTES, HOST reads, Web runs). Names beta → xian's removal line via Exec; names alpha → host-secret fix for xian first. 2281: owner Web, trigger Step F (comment 7135679987). 2385: Lead builds today (no objection). Arch ruled 2391 A, 2174 close, 2350 and 2362 local proof, 2399 split, 2352 one writer; CXO ruled 2284 close, 2386 local render OK.
- **#2345 (connect state in Redis)** built on `lead/2345-connect-state-redis` `d732c8904f`; Arch: mechanism conforms (01M873KWAY). Before it lands: CXO's two wording answers and a green full suite. Served risk: GETDEL has never run on beta's Upstash Redis. The first promotion's served read is a full connect round trip; if it fails, roll back. Lead tells HOST and Exec before it rides, because Step F's GitHub connect is in progress. It touches the #2342 (invite-hold) connect rows: a failed GETDEL would fail every GitHub and Calendar connect.
- **Production 326** (11-24 `07:56`): #2428 placed in H (setup's 5xx lines masked; Lead building with Arch's ast guard; CXO confirms ten lines). #2284, #2174, #2403, #2350, #2362 closed by Lead on the 11-24 rulings. Map v196. 2403 row 4 is no longer a wait.
- **Production 324** (11-24 `09:03`): #2385 and #2386 closed by Lead. Map v197. On main today: 2384's job, 2385, 2390, the `setup-calendar` reader (2282 box 4's third start), 2428 (stays open on the other-route sweep). 2345 r2 built; it is promoted separately, with HOST and Exec told the hour; its served read is a full connect round trip.
- **Production 325**: #2429 placed in H (three 'couldn't be checked' lines; waits on Arch's class-location and guard-scope rulings). Map v198.
- **Production 325** (09:33 WATCH): #2428 closed by Lead; #2430 placed in C (GitHub repo list says 'Try refreshing' on a stale grant). Map v199.
- **Beta serves `b86c072755`** since `09:52` 11-24 (Lead 01M87AZYTZ): 2428, 2390, 2385, the `main.py` terminal gate; 2384's job is in the workflow. No connect change. 2345 is promoted alone after one green Health Watch; from that minute xian's F.4 connect is its served read.
- **Beta serves `009afa0f7f`** since `10:24` 11-24 (Lead 01M87CW2PH): adds only 2345 (connect state in Redis). Not yet verified: any connect. Served reads are Web's `seat_read --redirect-uri github` (start half) and xian's F.4 connect (return half, the first GETDEL on beta's Redis). If it fails, Lead rolls back first.
- **Production 326**: #2431 placed in H (Redis-outage screens: raw JSON page, untrue background lines; CXO's sentence; Arch's Accept ruling; local-render acceptance). #2429 and #2430 landed, still open. Map v200.
- **Beta serves `b2cda27b5d`** since `11:25` 11-24 (Lead 01M87GFYK7): adds 2429 and 2430 (no connect change; neither served-readable on beta). #2431 built on `lead/2431-outage-screens` `0cb0e7b21e`, all four refusal kinds rendered locally; CXO has three points, Arch reads. Wider effect: chat and sign-in now show a reply's `message` on any non-OK reply (a 503 or 429 no longer says 'Invalid username or password').
- **Production 327**: #2432 placed in H (4xx replies pass the raiser's words; pre-existing; Lead's sweep, CXO reads, Arch's mechanism). #2431 landing holds on CXO's word about the chat reader. Map v201.
- **Beta serves `f4a5baa9b6`** since `12:30` 11-24: adds #2431 (refusal pages and sentences). Web's happy-path read is asked.
- **Beta serves `6ff8197d9a`** since `13:08` 11-24: adds #2432 step 1 (six `str(e)` sites). The fifth promotion today. The rest of #2432 comes next, with local renders and a happy-path read.
- **Production 328**: #2433 placed in H (admin page by address shows raw JSON to a non-admin; pre-existing). Map v202. #2432 steps 2 to 4 are on a branch awaiting rulings.
- **Beta serves `23b1373185`** since `15:12` 11-24: all of #2432 (4xx lines vetted or fixed per status; the setup wizard's password checks). Lead read three reset refusals on beta; Web's happy-path read is asked. A 14:11 defect sat on main for 37 minutes and never reached beta.
- **Production 327**: #2432 closed by Lead (23:47Z). #2433 goes in the sprint 3 draft as a low-priority candidate. Map v203.
- **Production 328**: #2434 placed in H (the pages' 'Failed to…' toasts). #2433 and #2434 are sprint 3 draft candidates (low priority). Map v204.

## Superseded (was Now from the 11-24 21:33 STOP, with 11-25 updates; replaced at the 11-25 21:33 STOP)

- **11-24 in one line:** #2400 closed on Arch's read (D2 plan rule, decisions.log 11-24 06:56). Lead's standing-list audit closed about ten on Arch and CXO rulings. Honesty chain: #2428 and #2432 closed; #2429, #2430, #2431 landed and still open; #2433 and #2434 filed. 2345 (connect state in Redis) is on beta. Production 334 → 328 (net of closes and placements), map v195 → v204. Main CI 12 of 12 green and 0 unmilestoned at the STOP.
- **Beta serves `23b1373185`** since `15:12` 11-24 (all of #2432; 2345 since `10:24` on `009afa0f7f`). No served connect recorded yet: the 2345 return half (the first GETDEL on beta's Upstash) is xian's F.4 connect; if it fails, Lead rolls back first.
- **Invite hold, PDR-008.** #2261 (3 open boxes), #2282 (3), #2342 (7) OPEN at the STOP (`gh`). The lift memo to Exec waits on all three. 2282 box 4: Web's `/setup` calendar start read (reader on main): names beta → xian's removal line on a card via Exec; names alpha → a host-secret fix for xian first.
- **Week goals 11-20 to 11-26** (decisions.log 2026-11-23 18:19); goal 2 is PPM's served-close lane. Done-note rule (decisions.log 2026-11-23 18:41) stands.
- **Open, with blocker (box counts by `gh` at the STOP):**
  - #2417 (1), 2411 (1), 2406 (2), #2401 (5), #2402 (3): the fresh account; the mint needs xian's go-ahead via Exec.
  - 2297 (1): #2412, behind #2364 step 1.
  - #2423 (4), 2281 (3), 2345 (4): Step F (F.4, seat-github-1 connect; HOST owner).
  - #2424 (5): router evidence of the project arg.
  - #2425 (2), #2426 (4): a sprint 3 slot.
  - #2388 (3): row 4 the allow on xian's open card; row 5 Step H; rows 1 to 3 Lead's.
  - #2429 (5), #2430 (4), #2431 (5), #2433 (4), #2434 (5): Lead builds, CXO and Arch read. #2433's second link is a closed `way_out` choice (Arch 01M880KDHY). #2434 gains one low-priority sweep row: page copy that contradicts the route in fact (CXO 01M888Q5GX).
  - 2244 (3): a sprint 3 slot; then xian's yes via Exec; served row on Step E.
- **Sprint 2 closes Thu 11-26 as planned**; #071 reports the score as it stands (xian 11-20).
- **OWED rows:**
  - sprint-3-plan: DRAFTED 11-25 START (`docs/internal/planning/production-sprint-3-draft-2026-11-25.md`; to Exec 01M89J4NND as a decision request: focus, dates, 2244). Revise at the 11-26 close if sprint 2's last day changes a row; then await xian via Exec. Was: draft at the 11-25 START on the current score. Candidates #2149, 2410, #2425, #2426, 2352 (box 3), 2356, 2399, 2244 (Lead's two-line entrypoint change; HOST's two custody notes: the volume stops being uploads-only, and #2062's restore drill names the index; Arch: plain `chown`, not `-R`), #2433, #2434 (both low). Revise at the 11-26 close. Dates are xian's.
  - 2364-known-limit, 2364-untested-provider-row, 2364-selfhost-wording.
  - tier1-approval-batch: xian's quoted yes, then Docs.
  - rule7-key-ask, path-b-quote, notion-offer-ask: unchanged.
- **Parked, one trigger: linked billing.** Genuine xian decisions: E5 naming for #2380; #2344; the possible "Safe Storage" keychain item.
- **Rules carried:** stamp with `date` (never estimate; a blank time went out in Lead reply 01M87ZDT6V 11-24, logged as a slip); never guess a mail ID; mail4 reads in the background; stage then commit in separate calls; ticks before comment before close; edit only the last occurrence here (`rindex`); staged scan has no skip; no compose on Amber; `PIPER_CREDENTIAL_STORE=db`; a classifier refusal is final.
- **Production 327** (11-25 `08:21` wake): #2433 closed by Lead (`7d9da206bd`); row out of H. Map v205. 2399 and all of #2434 on main, not yet on beta; one promotion follows. Sprint 3 draft rows updated.
- **Production 326** (11-25 `08:42`): #2434 closed by Lead. Map v206. **Beta serves `aaf8d9249e`** since `08:36` 11-25 (2433, 2434, 2399, 2356's test). Web's served reads asked (Lead 01M89S7T8B); CXO judges 2399 on them.
- **Production 329** (11-25 `08:54`): #2435, #2436, #2437 placed in H beside 2399. Map v207. Web's reads on `aaf8d9249e`: 2433 and the 2434 helper pass; 2399's vague-write line served; 2399's last row (already-closed, not-found) goes to the F.4 sitting if CXO agrees.
- **Beta serves `92836ae41d`** since `10:15` 11-25 (adds #2437). Web's served read asked (Lead 01M89YVZ50).
- Production 328 (11-25 12:33 WATCH): #2437 closed by Lead on CXO's served pass; H 50; map v208.
- 2438 (11-25 13:02): Production H, Production 329. Arch: five rules in one place, unless xian loosens them. CXO: one fixed line. Exec holds the seat-tester-1 sitting until 2438's creation check is served on beta (01M8A7V37S). Lead tells Exec when it's promoted.
- Beta `cf3486389e` (11-25 13:50; 2438 promoted). Exec told the seat-tester-1 hold can lift.

## Superseded (was Now from the 11-25 21:33 STOP, with 11-26 updates; replaced at the 11-26 21:33 STOP)

- **11-25 in one line:** sprint 3 draft sent to Exec (01M89J4NND, decision request for xian). Closed: #2433, #2434, #2437. 2399, 2356's test and 2438 landed. Production 328 → 329 (net), map v204 → v208. Restart onto Claude Code 2.1.332 at 19:05; model unchanged.
- **Beta serves `cf3486389e`** since `13:50` 11-25 (2438, the one password rule set). Re-read 21:33: healthy.
- **Invite hold, PDR-008:** #2261, #2282, #2342 OPEN (`gh` 21:33). The lift memo to Exec waits on all three. 2282 box 4: Web's `/setup` read.
- **2438 stays OPEN on the wizard row** (PPM ruling 13:52, reply 01M8ABRRPG): read at the seat-tester-1 sitting. Exec's hold on that sitting can lift (Lead 01M8AB1QAT); the sitting itself needs xian's go-ahead via Exec.
- **Sprint 2 closes Thu 11-26** as planned (xian 11-20). #071 reports the score as it stands. At the 11-26 close: revise the sprint 3 draft (`docs/internal/planning/production-sprint-3-draft-2026-11-25.md`) for any row sprint 2's last day changes; then await xian's answer via Exec on 01M89J4NND. Dates are xian's.
- **Open, with blocker:** fresh-account rows (#2417, 2411, 2406, #2401, #2402) and 2438's wizard row: xian's go-ahead via Exec. #2423, 2281, 2345's return half: Step F (F.4). 2297: #2412 behind #2364 step 1. #2424: router evidence. #2425, #2426, 2244: a sprint 3 slot. #2388 rows 4 and 5: xian's card, Step H. #2429 to #2431: Lead builds. 2356: #2355's build step. 2399's last row: the F.4 sitting.
- **OWED rows:** sprint-3-plan (revise at the 11-26 close, then xian via Exec); others unchanged from the superseded block above.
- **v3 inbox:** only the Ship 070 kickoff (handled 11-20 05:16) and MANIFEST.
- **Rules carried:** unchanged from the superseded block above.

- **Production 330** (11-26 `06:37` START): #2439 (user 'what changed' note, F12) placed in Dist; not a PDR-009 row (plan, not gate); Exec told 01M8C4KBPJ, gate row is xian's if wanted. Map v210. Roadmap v19.3 (Current Position) re-folded at the 11-26 mail wake on Docs' audit #2422. Sprint 3 sits on xian's card (Exec); Thanksgiving, no new asks.
- 11-26 09:22: xian ratified the sprint 3 focus and 2244 (dates open; Exec 01M8CDTEVT); 2438 is length-only (Exec 01M8CDTHCC). Rows rewritten, and the sprint 3 draft updated.
- 11-26 09:24: sprint 3 RATIFIED, 11-27 to 12-10, with a rigid schedule rule; the file is set up. 2438 rows now carry Arch's 72-byte max. Re-check the State column at the 11-27 START.
- 11-26 14:00: OWED check. 2449 makes `/health`'s `seen` (count of GitHub App grants) readable signed out. HOST accepts it for the invite-only alpha (01M8CXFF0E). When PDR-009's volume row (G-rows; `public-beta-gate-map-2026-11-12.md`) is next read, PPM asks whether `seen` stays public. Trigger: that row's read.
- ~~11-26 19:26: OWED~~ DONE 11-26 20:27 (guide section 'What a message costs on your key'). The self-host guide's words on the extra provider call per turn when the ethics check is on (2364 ruling 3 gives PPM this). Product read sent to Arch (01M8DGJZ91): option (a), exact canned pairs answer before the gate, so greetings stay spend-free. Trigger: Arch's ruling on the 2364 flip hold (Lead 01M8DGJ4CV); (a) and (b) need different sentences.
- 11-26 19:35: Ruled (Arch 01M8DGR3P3, 01M8DGVXJV; CXO 01M8DGPKJ8; HOST 01M8DGQ82R): (a) narrowed, so a pleasantry-only message skips the gate. The words go in `docs/installation/self-host-guide.md`: the off-word is exactly `false`; when the check is on, each turn makes one detector call on the owner's key, except a bare greeting, farewell or thanks. Trigger: the pleasantry skip and the flip both land on main (before that, the sentence would be false).

## Superseded (was Now from the 11-26 21:33 STOP, with 11-27 updates; replaced at the 11-27 21:33 STOP)

- **11-26 in one line:** Sprint 2 closed. Closed today: 2406, 2417, 2446, 2399, 2441, 2448, 2297, 2412. 2364 was fixed and passed on both providers; its skip and flip are on main but not promoted. 2342's 8-hour box was ticked. The self-host cost section was written. Production 329 to 333 (net), map v210 to v226.
- **Sprint 2 final score (11-26 21:35, gh):** Paths A and B served on a fresh account: **0 of 2**. Invite-hold P0s closed: **0 of 3** (2261, 2282, 2342 OPEN). The score stands as is, per xian 11-20. Sprint 3 keeps the same scale.
- **Path B ask sent** to Web (01M8DR0G3B, cc Lead, CXO, PA). Web's 21:18 sign-off had it blocked on PPM/Lead, but the builds are closed and served and only the ask was missing. Web runs it at its first 11-27 wake: /projects, create Launch, two tasks, list, then 2411's 'how is the Launch project going?'. PPM reads whether it is served. 2425, 2424 and 2426 may bend turns 3 to 5, and that would be a finding.
- **Beta serves `039121b0fb`** (/health git_sha, read at the 21:33 STOP; healthy). The pleasantry skip `7c3fcf36b7`, 2364 box 3 `e42b460310` and the flip `0aec538aab` are on main, unpromoted. Lead promotes from 07:00 11-27 with Exec's Step G (a) line. Main CI is 12 of 12 green.
- **Plan:** Total 331 = gh 331; 0 unmilestoned; map v227. 2364 and 2454 closed by Lead on green CI (01M8DR7BQJ); rows removed, H 57 to 55.
- **11-27 START:** a one-line re-check of the sprint 3 State column. Web's morning card read on seat-github-1 (2342's second look) mails PPM.
- **Open, with blocker:** 2342's other rows (token-check script, alpha connect/refuse, cutover sitting, zero-installation card, HOST revoke); 2438's sign-up, change-password and wizard rows; 2411's project half (Path B read); 2451 (OpenAI p-2), 2453 (wording); the docs marker '(not run on an install)' on the cost section (Docs).
- **OWED:** the `seen` question at PDR-009's volume row (11-26 14:00 line above). Nothing else.
- **Rules carried:** unchanged from the superseded blocks above.
- 11-27 `06:24`: Path B was read (Web 01M8EP2677) and is NOT served (PPM 01M8EP8R57): the first add went to create_ticket (2425), and the project page says it has no items (2455, placed in V, Total 332, map v228). Rerun on a new project after both are fixed. 2411's project half is served pending CXO's word; then PPM ticks row 2 and Lead closes. 2342's second look holds (commented). Path A: asked Lead and HOST what it needs.
- 11-27 `06:25`: CXO passed 2411's project half; PPM ticked row 2, and Lead closes. Lead traces whether anything writes a work item; 2455's sprint 3 place follows that trace.
- 11-27 `06:54`: Path A read on seat-github-1, NOT served; 2458 and 2459 filed in V. 2455 accepted as built (it lands on a green suite). 2457 placed in C with option (a). Production 334, map v230. Paths A and B: 0 of 2. Reruns wait on the fixes: Path A on 2458 and 2459, Path B on 2425 and 2455.
- 11-27 `07:28`: beta serves `702cde7faf`: the skip and the flip are served. 2455 waits on a second promotion.
- 11-27 `08:28`: 2425's lever is ruled (Arch: a CLARIFY-only consult with project names). It needs xian's word via Exec after the screen passes. PPM's product read went to Exec in advance (01M8EXBYFK, yes on a pass). 2455 served and closes on CXO's word.
- 11-27 `11:35`: **xian's rulings (Exec 01M8F6RY8H):** invitations first; the GitHub move today in one sitting; Ship #071 theme "Signed In"; achievable goals over scores. **2425 GO from xian.**
  - Sprint 3's goals are re-worded in the sprint file.
  - Goal 3 (2443 with 2444, from H, the current chunk) and goal 4 (2158 deletion prep) are PROPOSED; Lead said yes to goal 3. Both await xian's yes via Exec.
  - Naming: option 2 recommended; the field rename comes later, with 5 tools updated.
  - The map's sprint panel was stale on sprint 2 and is fixed (v238).
  - Boxes re-worded on 2342, 2261 and 2282. Ticked: 2342's connect box and 2261's Settings box.
  - 2261's authorize box is half met (the permissions read is in step 8). The 2342 token check: step 8 also reads the test App's permissions.
  - Revoke: on the published App, and leave seat-github-1 disconnected today.
  - Zero-install: PPM recommends a served read (PA backs it; HOST yes with conditions; Exec put (b) to xian).

## Superseded Now block (11-27 21:33 STOP; replaced 11-28 06:34 START)

- **11-27 in one line:** Paths A and B are both served (A 13:44 on `e5d3eecce3`, B 14:44 on `424ea62f12` with 2467 named). The GitHub cutover ran (0 classic grants). 2261 is served and closed, the first invite-hold P0. Seven promotions; beta serves `8ddd08d8e0`. Closed today: 2411, 2455, 2458, 2459, 2425, 2261, 2460. Placed: 2457, 2462, 2463, 2464, 2465, 2466, 2467, 2468, 2469, 2470, 2471, 2472. Production is 341 (equal to gh 341), with 0 unmilestoned. Map v250.
- **Score (11-27 STOP, gh):** Paths 2 of 2. Invite-hold P0s closed 1 of 3 (2342 and 2282 open). Recorded in the sprint 3 draft's score line.
- **Invite hold, what's left:** 2342 has 2 open rows, the zero-install card and connector turns, and the revoke (sitting step 9; leave seat-github-1 disconnected after it). 2282 needs the Calendar consent. Both are xian's sitting via Exec. Send the invite-lift memo to Exec the day the last row is served.
- **Waiting, with blockers:**
  - **Prompt pass:** 2470's offer sentence and 2463's "pretty quiet" lead it. CXO's two instructions and the bullet change are accepted by Arch, plus a can't-do rerun case. Blocker: the first unit of Lead's next session, priced first.
  - **2469 and 2195's DOCUMENT_QUERY_PATTERNS step:** the `update_issue` flip, with the handler reading router args under Arch's seven conditions (condition 7: a confirm shows router-filled values). The deletion comes after. Blocker: Lead's fresh session. It may need a fly secret, which is xian's hand.
  - **2470:** row 19 (the offer) and the split open row (meets the decline or an honest offer) are read with the prompt pass. The decline is on beta, unserved, and not counted.
  - **2468** (the MCP connector's connect-required line): on main, not served. Blocker: 2472 (the MCP deploy hangs; the cause is xian's read of Fly).
  - **2471** (deploy time limits 20, 15 and 20 minutes; Arch accepted). Blocker: xian's yes via Exec.
  - **2466** (a stale classic grant on a non-App install points to Reconnect). Placed in C, no blocker named; Lead's build when picked.
- **Week 1 still ahead:** the MUX document discussion Tue 12-01 (PPM's read sent 01M8F9844X; Arch's comparison page is on main).
- **Rules carried:** unchanged. New today:
  - hidden markup isn't a served read;
  - ack notes take the mail ID from the send line, never a typed prefix;
  - no tested-path push during a promotion hold, so re-read the inbox before any push.

## Superseded Now block (11-28 06:34 START; replaced 11-28 15:34 WORK)

- **State at START (gh):** Production 344 open, equal to the plan Total, 0 unmilestoned. Map v253. Main CI 12 of 12 green. Paths 2 of 2. Invite-hold P0s closed 1 of 3 (2342 and 2282 open).
- **Invite hold, what's left:**
  - 2342: two rows, the zero-install card and connector turns, and the revoke (leave seat-github-1 disconnected after it). Blocker: xian's sitting via Exec.
  - 2282: row 1 ticked on xian's 11-27 Step 3. Row 2 needs GitHub's consent line ("Authorizing will redirect to https://beta.pipermorgan.ai") quoted; blocker: a look or screenshot at xian's next GitHub connect. Row 4 needs a week of no use read from logs (Lead); no date estimate.
  - Send the invite-lift memo to Exec the day the last row is served.
- **Filed or placed after the 11-27 close:**
  - 2473 (one Google project, C): Lead, Arch and PPM recommend the verified Alpha project as it stands. Blocker: xian's yes via Exec. No privacy or terms links on the consent screen; adding them is a re-review, xian's timing call.
  - 2474 (owner-first on self-host, Dist): Arch's six points are the ruling; acceptance rows for Lead, CXO, HOST 4 to 6, Docs step 8 and one browser run. CXO's corrected lines are in. Blocker: Lead's fresh session.
  - 2475 (Test All fails for every beta account, "2 of 3" counts Slack, GitHub card wording; H): Lead's root cause, Arch's yes on the one offered predicate in three places, CXO's card and dialog lines, HOST's conditions accepted; Web confirmed the failure on seat-tester-1. PPM recommends it lands before invitations. Blocker: xian's call via Exec, then Lead's build, Web's two Test All presses, CXO, then my read.
- **Self-hosted outside tester (sprint 3 goal 1 companion):** Docs' "Start here" is on main, with CXO's three edits pending at Docs; HOST's custody read conforms. The tester starts with chat, projects and GitHub by token; Calendar later. The clean-machine run is xian's choice of hands.
- **Waiting, with blockers (unchanged from 11-27 STOP):**
  - Prompt pass, led by 2470 row 19 and 2463: the first unit of Lead's next session, priced first. Read 2470's open split row with it.
  - 2469 and 2195's DOCUMENT_QUERY_PATTERNS step (update_issue flip under Arch's seven conditions, then the deletion): Lead's fresh session; may need a fly secret, xian's hand. xian likes condition 7's confirm (not a go on the flip).
  - 2468: blocked by 2472 (MCP deploy hang; the cause is xian's Fly read).
  - 2471: xian's yes via Exec.
  - 2466: Lead's build when picked.
- **Week 1 ahead:** the MUX document discussion Tue 12-01 (PPM's read 01M8F9844X; Arch's comparison and CXO's person-side page and step list are on main).
- **Rules carried:** unchanged; plus mail IDs come from the send output, never typed.

## Superseded Now block (11-28 15:34 WORK; replaced 11-28 21:33 STOP)

- **State (gh, 15:34):** Production 343 open = plan Total; 0 unmilestoned; map v259; main CI 12 of 12 green. Beta serves `5b97938242` (Lead's /health read): both floor passes and the 2479 fix.
- **Closed today:** 2443, 2444, 2475 (served); 2477 (router answers the filing ask); 2476 (not reached; served failure moved to 2478). PDR-008 3.3 now says xian sends invitations from his mailbox.
- **Invite hold:**
  - 2342: two rows; blocker: xian's Step G sitting via Exec.
  - 2282 row 2 (GitHub's consent line quoted): Step G.
  - 2282 row 4: "no use" met by construction (PPM's decision, decisions.log 11-28; Web read all three starts naming beta). Unticked until xian removes both alpha callbacks in Step G, last. Lead's /health counter dropped.
  - Then the lift memo to Exec; then the cohort note (xian sends; HOST supplies text and list).
- **Served reads released (PPM 01M8J7TXXP, CXO 01M8J7T5CC, one plan 01M8J7WSRV):** Web on beta `5b97938242`. Status and repos on seat-github-1 (2463's new acceptance row; 2470 row 19, its split row and row 21). The checklist on seat-tester-1, via the milestone wording and `help me get set up with Piper` (2479). CXO judges; PPM ticks from that. OpenAI isn't served (no seat account), so 2470's split row and 2463 stay open on OpenAI.
- **2478 ("set up a milestone" gets the checklist):**
  - Whole-word fix for `_detect_setup_request`: committed, waiting on the suite slot.
  - Decline-only catalog ops (`create_milestone`, `create_label`): Arch's yes to the shape. Lead builds, prices, sends PLANNED to Exec (day ~$14.60); token is xian's via Exec.
  - The sprint-board row must be quoted per router model and answer the ask; Haiku's focus reply fails it.
  - Close rests on the replies, and PPM decides then whether any Haiku row can stay a named survivor.
- **2469 (update_issue):** step on main (`5b97938242`), not live. Arch's GO for the entry and mirror, then xian's UPDATE_ISSUE token via Exec, then served reads. "Rename" has its own row (CXO's bar).
- **2479:** the fix is on beta; served row pending Web's read.
- **Waiting, with blockers:**
  - 2473 and 2471: xian's yes via Exec.
  - 2474: Lead's session.
  - 2468: 2472 (xian's Fly read).
  - 2466: Lead's build.
  - Self-host packet: CXO's three edits at Docs.
  - MUX document discussion: Tue 12-01.
- **Rules carried:** mail IDs only from the send output; no estimated minutes in logs (the stamp hook refuses them); row notes name rows, not numbers; split a row rather than tick half.

## Superseded Now block (11-28 21:33 STOP; replaced 11-29 21:33 STOP)

- **State (gh, 21:34 STOP):** Production 343 open = plan Total; 0 unmilestoned; map v263; main CI 12 of 12 green. Beta serves `edda6e2ba5` (Lead 01M8JJM7CB).
- **Closed 11-28:** 2443, 2444, 2475 (served). 2477 (router answers the filing ask; the router doesn't read the base, so the close stands; a correction comment notes the classifier probe was on xian's base). 2463, 2470, 2479 (served on `5b97938242`; the OpenAI halves of 2463 and 2470 are unticked and deferred to 2480).
- **The base finding (decisions.log CORRECTION, 11-28):** floor evidence counts only on the base the person is served, and must name it. Testers get NEUTRAL_DEFAULT_CONTEXT (830 characters); every 11-28 floor rerun used xian's PIPER.md (7,671).
- **One bundled paid measurement, held for xian via Exec** (Exec 01M8JMRB3A; Lead built and dry-ran it, 01M8JNATRC: expected about $0.95, ceiling $6.69; day at $23.99). On a named seeded account, base 830.
  - 2476's three arms: before the sentence, served, and served plus CXO's behavior line in `REPLY_BEHAVIOR_GUIDELINES_LINES` (Arch 01M8JMM32H). CXO's final words (01M8JN5TSN): "When asked for something you can't do from chat, say so plainly and point to where it is done. Don't ask for its details, and don't offer to do it later or once something else exists."
  - 2480's OpenAI cells.
  - Then CXO's verdict, then PPM ticks or splits.
- **2476 (reopened at the `16:55` mail wake):** the create row fails on served (3 of 3: asks for name and due date). The link remainder, label and status-no-regression rows are open. Line (b) is not ranked now (decisions.log 17:54).
- **2478:** the whole-word row is ticked (`33b32ee9af`); the router-description row is Won't do. The sprint-board served reply fails CXO's first-line bar, and PPM's known-miss call waits for the neutral-base read.
- **2481 (seeded default rows don't follow the current constant):** Arch rules it with 2410.
- **Invite hold:** 2342 (two rows) and 2282 row 2 wait on xian's Step G via Exec. 2282 row 4: "no use" is met by construction; it ticks when xian removes both alpha callbacks, last in Step G. Then the lift memo to Exec, then the cohort note (xian sends; HOST supplies text and list).
- **2469 (update_issue):** the flip `7c8fcc5f64` is on beta, not live until xian's UPDATE_ISSUE token via Exec. Then Lead says it's live and PPM releases the served reads (set and change titles, status turn, rename). PPM's product yes is with Exec.
- **Waiting, with blockers:** 2473 and 2471 (xian's yes via Exec); 2474 and 2466 (Lead); 2468 (2472, xian's Fly read); self-host packet (Docs); MUX document discussion (Tue 12-01; Arch's comparison at `docs/internal/architecture/current/document-mux-comparison.md`).
- **Rules carried:** mail IDs only from the send output; no estimated minutes in logs; row notes name rows; split a row rather than tick half. New: a "not reached" close needs the served reply, not the route; a floor substitute must name and match the served base (memory: verify-at-the-right-layer, sixth instance).

## Superseded Now block (11-29 21:33 STOP; replaced 11-30 21:33 STOP)

- **State (gh, 21:33 STOP):** Production 343 open = plan Total; 0 unmilestoned; map v265; main CI 12 of 12 green. No beta promotion on 11-29 (origin/main log), so beta still serves what it served at the 11-28 STOP.
- **Closed 11-29:** 2480 (OpenAI cells on the tester base; closes of 2463 and 2470 stand). Lead's 2483 closed as a duplicate of 2482.
- **Filed 11-29:** 2482 (router: the labels ask is CLARIFY 6 of 6 on Haiku; Production, Todo, Owner Lead).
- **Landed on main, waiting for the promotion:** D, the manifest that renders the router grammar's descriptions plus CXO's closing sentence (`48c32f2aaa`); the seam fix (`b29c5e5002`); 2474 owner-first sign-up (`cfc52fa231`, migration `w2474owner`).
- **2476:** measured on the tester base, the milestone row is 10 of 10 with D. Dependent offers are 6 of 10. The label floor row is Deferred, and reopens when a served label ask reaches the floor and offers to create it; the fix after that is the router's (2482). A served label row was added, with CXO judging. The scoped "say you CAN" bullet is not landed, because 4 against 6 of 10 is within run spread (Arch). It returns only for the dependent-offer row, on a same-session A/B of 20+ samples. 2476 spend stopped at $8.47 for the day.
- **2478:** the sprint-board served reply is still waiting for the served read after the promotion.
- **After Step G and the promotion (xian via Exec for the migration):** PPM releases the served turns to Web on seat-tester-1 (milestone, label, sprint-board asks), CXO judges, PPM ticks 2476 and 2478.
- **2469:** UPDATE_ISSUE is set (xian). The five served turns are released to Web and CXO (01M8M17Y6C), gated on Exec's sitting-done word. HOST bounds: piper-morgan-test only; quote the title before and after, and restore it. The `change the title` turn is expected to fail until 2195 removes `pre_classifier.py:975`'s document pattern.
- **Invite hold:** 2342 and 2282 rows 2 and 4 wait on Step G (Exec's 14:01 fire added the seat connector step; no sitting-done word by 21:33). Then the lift memo to Exec, then the cohort note.
- **Waiting, with blockers:** 2473 and 2471 (xian's yes via Exec); 2466 (Lead); 2468 (2472); 2481 (Arch, with 2410); 2474's last row (a person following guide step 8); MUX document discussion (Tue 12-01).
- **Rules carried:** mail IDs only from the send output; no estimated minutes in logs; split a row rather than tick half; floor evidence names the served base; a prompt line lands only on a gap larger than run spread.

## Superseded Now block (11-30 21:33 STOP, 21:34; replaced 12-01 21:33 STOP)

- **State (gh, 21:33 STOP):** Production 342 open = plan Total; 0 unmilestoned; map v266; main CI 12 of 12 green, 0 stalled. No beta promotion on 11-30 (origin/main log).
- **Closed 11-30:** 2257 (Arch's option 1, `7cc4aa7587`, Tests 46544287865 green; plan Q 36 to 35, Total 343 to 342). 2485 (Ongoing; gates restored at `209406010c`, timing test deleted at `c7e72aa423`, Tests 46569650497 and 46572461733 green).
- **Placed 11-30:** 2484 (FLY-AUDIT, Ongoing, Todo); 2485 (Ongoing, Todo, then closed).
- **Briefing:** the Invite hold line in BRIEFING-CURRENT-STATE was refreshed from live box counts (2261 closed 11-27; 2342 14 done, 3 open; 2282 2 done, 2 open; both wait on Step G (a)).
- **Landed on main, waiting for the promotion:** D (`48c32f2aaa`), the seam fix (`b29c5e5002`), 2474 owner-first sign-up (`cfc52fa231`, migration `w2474owner`), 2257, 2485. The promotion needs xian's yes on the migration via Exec. Then PPM releases the served turns to Web on seat-tester-1 (milestone, label, sprint-board asks), CXO judges, PPM ticks 2476 and 2478.
- **2469:** the read turns ran and worked (released 01M8PRB82V1PHFT8PGMZHFNN6T). Web's classifier refused the first title write. HOST's option (a): title writes on issue 1 of `pipermorgan/piper-test` only, quoting the title before and after and restoring it to "Test issue for Piper". The go is xian's, via Exec (on the rollup). Correct my 11-29 slip: the repo is `pipermorgan/piper-test` and its only issue is issue 1. Exec's 11-30 06:50 rule: work pauses only while xian is actually in a step.
- **Invite hold:** 2342 and 2282 remaining rows wait on Step G (a): xian's Connect, the seat-github-1 sign-in and Allow. Then the lift memo to Exec, then the cohort note.
- **Waiting, with blockers:** 2473 and 2471 (xian's yes via Exec); 2466 (Lead); 2468 (2472); 2481 (Arch, with 2410); 2482 (router lane); 2474's last row (a person following guide step 8).
- **Tue 12-01:** MUX document discussion with xian. PPM's read went to Exec 11-27 (01M8F9844X); Arch's comparison (`document-mux-comparison.md`) and CXO's person-side page are on main. Nothing more owed from PPM before it; after it, PPM places any issues the decisions create.
- **Rules carried:** mail IDs only from the send output; no estimated minutes in logs; split a row rather than tick half; floor evidence names the served base; a prompt line lands only on a gap larger than run spread; close only after the Tests run on the landing commit is green.

## Superseded Now block (12-01 21:33 STOP, 21:34; replaced 12-02 21:33 STOP, 21:34)

- **State (gh, 21:33):** Production 342 open = plan Total (after 2342 and 2493 closed; map v277); 0 unmilestoned; map v275; main CI 12 of 12 green. Beta serves `8dbd326617` (the "not done from chat" block). 2495's seam change (`0437bc0f7b`) is on main and reaches beta with the morning promotion.
- **Closed 12-01:** 2410 (frozen classifier prompt for every account but xian's; PIPER.md remainder split to 2494), 2469 (title phrasings, 7 of 7 served), 2481 (seeded rows follow the constant), 2488 (the six "on the way" declines).
- **Placed 12-01:** 2487, 2490 and 2491 (Fast Follow); 2488 (H, closed); 2489 (V); 2492 (V); 2493 (H); 2494 (Fast Follow); 2495 (V); 2496 (V).
- **After the reconnect (12-01 late), judged by CXO:** 2493 CLOSED. 2489's rows (a), (b), (c), source and connected-list are ticked; only row (d) is open (the status turn in zero-install; Lead's mechanism 12-02). 2476's Anthropic half of rows 28 and 29 is met served on all three states. Open: the OpenAI half, the label cell (31), the status cell (34); a run was proposed to Lead and Arch. Row 30 stays the residual, with 1c-desc held.
- **12-02 `06:34` (START):** row (d) has a mechanism. Lead's 01M8VJKMBW uses `app_install_state`; only `none` gives a fact, and the repository line is dropped on `none`. CXO asks for a second variant for the link-missing case (01M8VJRD8K). Arch rules STATUS rendering and the guard trigger. It shares a harness with 2476 row 34's STATUS cell. PPM's acceptance (01M8VJKXF1): land on pins plus the cell; the row ticks on a served zero-install read at the next natural occurrence, with no dedicated sitting unless the cell trips.
- **12-02 `07:19`:** **2495 CLOSED pins-only**, with the served row watched by Web. **2476 CLOSED**: row 34 was 0 of 30, and the residual was split to **2499** (Fast Follow). Production 340, map v279. Beta `2bf46201a0`. 2489 row (d): Arch landed both variants (the no-link miss is recorded); waiting on the full suite and architecture file, then a served zero-install read.
- **2342: CLOSED 12-01 late** (zero-install card and chat install turns served on `8dbd326617`; CXO passed). The status-turn silence is 2489 row (d). The invite-hold lift now waits only on 2282's two rows, then PPM's lift memo to Exec, then the cohort note.
- **2282:** the consent-page words (xian), and the old callbacks after a week with no use (Lead reads the logs). Then the invite-lift memo to Exec, then the cohort note.
- **2487: CLOSED 12-01 late** on the fallback (unit pins; the piper-test-2 try was refused by the installation check, before GitHub). The sentence is read at the next natural refusal.
- **Residuals recorded:** 2476's connected dependent offer is 3 of 10, with 1c-desc held (trigger: a person acting on the offer). 2489 has "track blockers against it" once, and one post-reconnect offer once.
- **Lead's queue:** 2492, 2496, 2495 (landed; beta in the morning).
- **Other:** the 2488 menu-path glance (Web); 2491's two document lines wait on xian's document discussion (not yet held); 2494 needs an arm-A screen (Fast Follow).
- **Rules carried:** mail IDs only from the send output, with the send, the capture and the log write in one Bash call; no estimated minutes; split a row rather than tick half; a floor cell is built from a `process_intent` capture (Arch 12-01); a write-ask pin includes a served-shape case; close only on a green Tests run.

## Superseded Now block (12-02 21:33 STOP, 21:34; replaced 12-03 21:33 STOP, 21:34)

- **State (gh, 21:33):** Production 338 open = plan Total; 0 unmilestoned; map v286; main CI 12 of 12 green. Beta serves `016b433cf6`.
- **Closed 12-02 (7):** 2495 (pins-only, served row watched), 2476 (row 34 0 of 30; residual split to 2499), 2496 (lever (a) `pending_offer_summary`, 10 of 10, B3 served), 2500 ("draft an issue: X" starts the draft), 2492 (repository answer is not consent: show where and what before writing), 2501 (same rule for comment, create, close; reopen pinned), 2502 (not-found asks first, then one confirm). All CXO-passed on beta.
- **Placed 12-02 (5):** 2498 and 2499 (Fast Follow); 2500, 2501, 2502 (Production V, all closed same day).
- **2471 (deploy time limits):** Arch and xian rows ticked; staging 198 s and promotion 86 s under the limits. Open: the MCP dispatch run. Blocker: xian's hand (PZ's dispatch was refused by the auto-mode classifier at 12:36; PZ asked via Exec). Ticks "verified another way" once the MCP run's duration, timestamps and /health are on the issue; then close.
- **2489 row (d):** landed on beta (`8918336258`); the no-link variant miss (6 of 10, 1 offer) is Arch's recorded amendment. Ticks only on a served zero-install read at its next natural occurrence; CXO judges; then close 2489.
- **2282 (invite hold):** both open rows are xian's Step G sitting: GitHub's consent page quoted as redirecting to beta, and removing both alpha callbacks (the "no use" half was met by construction 11-28, Web 01M8J0T8S7; no Lead log read is owed — corrected 12-03 START). Then the invite-lift memo to Exec, then the cohort note.
- **Fast Follow waiting on triggers:** 2494 (arm-A screen), 2497, 2498, 2499. 2491's two document lines wait on xian's document discussion.
- **Lead's queue:** empty of placed Production work from 12-02.
- **Product rules from 12-02:** a repository answer is not consent; when the target was in doubt (asked or defaulted), show where and what together before writing (update, comment, create, close, reopen). A direct imperative with a known repository writes with no question (1509, pinned). "With the body you wrote" appears only when the held body equals a recorded person-text. Exact repository-name matching stays; looser matching is filed only on a served block.
- **Rules carried:** mail IDs only from the send output, send/capture/log in one Bash call, and never a recalled ID in an ack note; read `mail4.py inbox` in full (never `tail`); no estimated minutes; split a row rather than tick half; close only on a green Tests run.
- **12-03 `12:33` (WORK):** 2282 both open rows on xian's 12-04 card (Exec rollup v1277). Steps 1 and 2: GitHub App "Piper Morgan" keeps one beta callback; the Google client keeps two (Settings and wizard); alpha forms deleted; row 4 wording amended. Step 3: Disconnect then Connect, screenshot of the consent line (PZ: its connector is xian's account, so no extra step). After it: Web's three no-authorize reads (I brief Web on Exec's relay), PZ's read, HOST custody rows; then I tick rows 1 and 4, and the lift memo goes to Exec. **2503** (retire the classic OAuth App) placed in Production C; Production 339, map v287.

## Superseded Now block (12-03 21:33 STOP, 21:34; replaced 12-04 21:33 STOP, 21:34)

- **State (gh, 21:33):** Production 339 open = plan Total; 0 unmilestoned; map v287; main CI 12 of 12 green. Beta serves `016b433cf6` (no promotion 12-03).
- **2282 (invite hold), xian's 12-04 card (Exec rollup v1277):**
  - Steps 1 and 2 (row 4): GitHub App "Piper Morgan" keeps one beta callback and loses the alpha one. The Google client keeps two beta lines (Settings, wizard) and loses the alpha forms. Beta lines are confirmed before any delete, and an unknown line is left and reported.
  - Step 3 (row 1): Disconnect then Connect on beta, screenshot of the consent line (address bar cropped). PZ's connector is xian's account, so no extra step.
  - After: I brief Web for three no-authorize reads when Exec relays the report. PZ does one read; HOST writes the custody rows. Then I tick rows 1 and 4 and send Exec the invite-lift memo, then the cohort note.
- **2457 (one GitHub login, two Piper accounts):** built, on main `8069ee3911` and `d37ee6dd24`, and on staging. **xian said yes to the migration** (Exec 01M8ZV9QR1, 12-03 22:23, via Janus). Lead promotes in the 07:00–21:00 window with the precheck READY. After it:
  - Beta's `/health` `id_shared_now` must read a number after the first pass (proves the column; `null` is a stop).
  - Web's served refusal row: second account refused; the toast "GitHub not connected" plus CXO's line and the unchanged card quoted together; CXO judges.
  - Then close. Not covered: token-paste bindings, which carry no id. The release note gets HOST's known-limit words. The issue body has a "Build rulings (12-03)" section.
- **2503 (retire the classic OAuth App):** placed in C. Step 1 is xian's dry run of the cutover script (`seen 0`), on his rollup as not urgent; then Lead's code step (Arch: the honest "may stay valid" Disconnect line, no network call); then xian deletes the app. Two acceptance rows added 12-03.
- **2471:** waits on xian's MCP dispatch via Exec, which now comes **after** 2457's migration promotion is validated (PZ 01M8ZSJ860, Arch 01M8ZSMAJ2, 12-03 21:50 post-close). The MCP app selects the new `connector_bindings` column. Arch's standing rule: MCP is deployed only from a main with no `alembic/versions` change since beta's served sha. The workflow guard is **2504** (filed and placed in Fast Follow by PPM, 12-03 22:01); Lead builds it at the 12-04 06:46 fire; its push needs xian's yes (Exec 01M8ZT88FG; rollup v1286, which also offers widening the 11-17 standing word). PZ re-reads main before Exec marks the line ready (rollup v1285). A failed staging deploy 12-03 showed the state-unknown note working; a real timeout is still unobserved.
- **2489 row (d):** a served zero-install read at its next natural occurrence; CXO judges.
- **2149 (added 12-04 `05:39`):** decided; ADR-085 on main (`d12852ca84`). Rows 1 to 3 ticked 12-04. The close waits on each entry meeting the bar on both providers, through 2507, 2508 and 2509, or on Arch's named ruling. compare_documents' fate is set at the document discussion.
- **2505 (Production V):** Lead runs the classifier measurement under Arch's bars, which are recorded on the issue. A miss is filed as its own served defect, and I place it. Row 13 is reported apart.
  - 12-04 `05:51`: Anthropic met the bar, 24 of 24 cells ($0.91). The OpenAI probe found 7 failed cells ($0.32): analyze_repository on both bases; the project-todos phrasings, both phrasings on both bases; and `make handle mean mark it done` on the frozen base, which lands on `complete_todo`, a visible write. Lead files each as a served defect. I place them as they come, and the write miss is read first for what a person gets.
- **Beta `19c3184628` (12-04 07:23, promoted at `07:25` read):** it carries 2457 with migration x2457extid, and 2506's R1. id_shared_now is 0. Next: Arch validates; then Web's served rows (2457 refusal; 2506 on Anthropic), then CXO. PZ clears main for 2471's MCP step. 2513's item-2 constant and the bare-yes constant are not on beta yet.
- **Sprint 4 draft (12-04 `08:46`):** `docs/internal/planning/production-sprint-4-draft-2026-12-04.md`, sent to Exec (due on xian's rollup by Mon 12-07). Fold in CXO's and Lead's inputs as they come. On ratification, update the map generator's SPRINT constant (the 11-27 miss).
- **Lift memo line on OpenAI (Arch 01M912TTJ84FMFNS267QQ86RRD, HOST):** "at least three accounts hold an OpenAI key; whether their chats run on OpenAI is not read." Nothing more about who.
- **INVITE LIFT (12-04 `17:44`): memo sent to Exec** (`docs/internal/planning/invite-lift-memo-2026-12-04.md`). 2282 closed, so all three P0s are done; 2513 closed. The five-try bracketed check is MET (18:51, CXO). **Only 2457's served refusal is left** (xian's next card step). After xian's word: the cohort note.
- **Lift condition 2 (12-04 `11:20`): served on beta `1804c804d2`** (Web 01M917CSVVTEQV1BPWKXD1CCXA; Arch validated the promotion). **CXO passed it (01M917Z2T6FB3HMYSD5S2HW5TP). Condition 2 is MET.** Condition 1, 2282, still waits on xian's sitting.
- **Invite-lift memo conditions (12-04 `07:36`):** 2282 closed, **and** Web's served read of 2513's turn 3 on beta (a partial-name confirm, then `show my todos`, then `yes`, giving the bare-yes constant with the todo pending). Since 2506 every tester can reach it. Arch validated 19c3184628; 2457's served refusal (`08:11`) can't run inside custody today (2283 plus HOST's F.2). If xian mints one code for his own second account (I recommended yes), it runs before the lift. Otherwise the memo carries it as not served, with the reason, and it runs as the first step after the lift, before any invitation. It is not a hard condition, so there's no loop (Exec 01M90X4E7B1WPK08TKMGFNH9Z8).
- **2506 (added 12-04 `06:08`; Production V, high):** on OpenAI, 'make handle mean mark it done' completes a todo (3 of 3 locally; beta's live set has COMPLETE_TODO). Arch's R1 (partial-match writes confirm, all providers) is built today. The diff goes to Arch, then the local OpenAI end-to-end, then CXO's served pair. R4(b), whether any beta account is on OpenAI, is on xian's rollup v1291. If yes, Exec brings the live-set stopgap. My read to Exec: not an invite-hold item unless the write ops are live and the invitation doesn't steer to Anthropic. **2507 to 2509** (condition 5 defects) follow, each lever going to Arch. **2510** is the OpenAI write screen (R3).
- **Fast Follow on triggers:** 2494, 2497, 2498, 2499; 2491 waits on xian's document discussion.
- **Rules carried:** mail IDs only from send output (send, capture and log in one call); read `mail4.py inbox` in full; retry on mail4 "cannot lock ref" (three times 12-03); no estimated minutes; when mails cross, send one line saying which ruling governs.

## Superseded Now block (12-04 21:33 STOP, with the 12-05 WORK update; replaced 12-05 21:34)

- **State (gh, 21:33):** Production 349 open = plan Total; 0 unmilestoned; 0 Production issues without an owner label; map v303; main CI 12 of 12 green. Beta serves `58cc5e7f9d`, id_shared_now 0. No promotion tonight (Lead 01M923RDQ2); the push hold is lifted.
- **INVITE LIFT:** memo sent (`docs/internal/planning/invite-lift-memo-2026-12-04.md`). All three P0s closed (2282 closed 12-04 on xian's three steps). Condition 2 (the bracketed dropped-confirm variant) MET 18:51 (CXO 01M921JYFB). **Only 2457's served refusal is left.** xian paused at his setup step 2 (the API key); the test-workspace key `second-account-2457` is deleted after. Before-read: passes 1, id_shared_now 0.
  - On Exec's relay of xian's result (with HOST's and Web's reads): tick 2457's served-refusal row, close it with close-issue-properly, tell Exec the lift memo is complete. Lead asks Exec before the morning promotion if 2457's check is still open (beta must stay on `58cc5e7f9d` for it).
  - After xian's lift word: the cohort note. CXO writes the known-issues lines; I hand CXO the facts list (the memo's "Known issues" section is the start).
  - The memo's two stale "not served yet" lines (the bracketed variant; `tomorrow call mom`) were corrected at this STOP: both are served on `58cc5e7f9d`.
- **2467 (owner:lead):** on main `9eb946dd65`; promotes in the morning window (Exec 01M923GB58). After it, Web runs both turns (a project with no repo; a repo with no GitHub connection) and types the `link <repo> to Harbor` hint; CXO judges; then I tick and close.
- **2524 (owner:lead):** interim served; the real fix (todos store the lifted due date) is sprint 4 goal 1. Lead's shape goes to Arch.
- **2521 (owner:lead):** plural pair and the OpenAI served reads.
- **OpenAI gap:** 2510 (whole corpus, 635 rows, on gpt-4o-mini, with 2512's ten probe titles) and 2507 to 2509 run on the next spend allowance ($4 a day, $20 a month). 2506 is owner:exec (R4(b), xian's read of who's on OpenAI). 2516 row 3 waits on xian's `fly secrets list`. 2149 closes when the hidden entries meet condition 5 on both providers or on Arch's ruling.
- **2465:** two "now" rows met; the gated fix (owner plus sha256 anchor) comes before 2226 or 2158's engine.
- **2503:** xian's dry run (step 1), then Lead's code step, then xian deletes the app. 2471 closed 12-04 (the MCP run took 103 s).
- **Sprint 4 draft** (`docs/internal/planning/production-sprint-4-draft-2026-12-04.md`): on xian's rollup by Mon 12-07. Fold in his answers, and CXO's and Lead's inputs. On ratification, update the map generator's SPRINT constant. Sprint 3's item 4b (clean-machine run) DONE 12-04 on Linux; xian revokes the key `clean-run-2026-12-04`.
- **Projects vision step 1:** my half-page read is in (`docs/internal/product/projects-vision-read-ppm-2026-12-04.md`). Value-proposition read is in. Next: compare with Arch's and CXO's reads when Exec opens step 2.
- **2158:** my two calls are in decisions.log (no trash window, no completion email). Owed before the words ship: xian's log-retention N, and Terms and `/privacy` matching.
- **Owner labels (12-04, 2457 retro):** a label names the next step's owner. Every placement sets it in the same call and names a trigger in the mail; hazard items get a dated trigger. Memory `feedback_placement_is_not_handoff`.
- **Fast Follow on triggers:** 2491, 2494, 2497, 2498, 2499, 2504, 2514.
- **Rules carried:** mail IDs only from send output; read `mail4.py inbox` in full; retry on "cannot lock ref"; no estimated minutes (mail4 and the commit stamp-check both refuse them); re-read no-milestone in the same call as `gh issue create` (the 2511 duplicate); log commits batched with real work or about hourly.

### 12-05 WORK update (`12:34`)

- **The invite hold LIFTED** (xian, 07:52). Lift memo marked LIFTED; sprint 3 goal 1 DONE; briefing line refreshed.
- **Closed 12-05:** 2457, 2467, 2525. **Filed and placed 12-05:** 2526, 2528, 2529, 2531, 2532, 2533, 2534, 2536, 2537, 2538, 2539, plus 2535 in Dot Releases. Production 358 = gh.
- **xian in conversation today:**
  - value-proposition v2 "speaks to me";
  - learning and trust are "100%" the next value work;
  - the correction log is loved;
  - "spend on what reaches users, save on process" is his own principle;
  - Pimento comes later;
  - the self-hosted beta is the goal, not hosted-for-teams;
  - his document answers are recorded;
  - he'll narrate the projects sketch as the vision of record.
- **Waiting on xian:**
  - the planning session on `production-epics-proposal-2026-12-05.md` (sprint 4: (a) the documents pass or (b) V1 first; PPM recommends (b));
  - the sketch narration (it unlocks P1 to P3);
  - the cohort note's edit and send;
  - the self-host notes' send and candidate B's code;
  - the 2526 flip (two Fly commands, after promotion 10);
  - the 2533 run with a second device;
  - the `fly secrets list` read (2519 and 2516 row 3);
  - the D3 memory read;
  - the Anthropic day line number.
- **In build:**
  - 2539 (look up on CONFIRM, re-ask capped at two);
  - 2534 (levers accepted, wait line; CXO judges a summary);
  - 2536 landed on main, promotion pending; close after it's served;
  - 2538 built, quoted in the 2533 run.
- **After the session:** create the ratified epics on GitHub, rewrite the roadmap to the spine, update the sprint 4 draft and the map generator's SPRINT constant.

## Superseded Now block (12-05 21:33 STOP, 21:34; replaced 12-06 21:34)

- **State (gh, 21:33):** Production 369 open = plan Total; 0 unmilestoned; 0 Production issues without an owner label; map v326; main CI 12 of 12 green. Beta serves `3708a7b334` (promotion 14) and holds no model key (16 secrets).
- **The invite hold is LIFTED** (xian, 12-05 07:52). Cohort note send-ready (`docs/internal/planning/comms/cohort-note-send-ready-2026-12-05.md`) with xian's "What Piper is for" and CXO's edits; the send is xian's. My facts list (`cohort-note-facts-2026-12-05.md`): re-read every issue at send and strike closed-and-served lines.
- **Sprint 4 = V1 first** (xian 16:48). Epics 2549 to 2561 created (P1 to P3 wait on his sketch). Proposal: `docs/internal/planning/production-epics-proposal-2026-12-05.md`.
  - **V1 (2549, owner:cxo for words):** the branch is ready (Lead 01M94RB9V1, `df9d4b5ea3`); it waits only on xian's word for the promotion carrying `y2135grants` (Exec). Then Web's served read and CXO, then close the V1 children. Before the build ships: xian's count of accounts with "acting without asking" on. 2563 (chat_invisible ceiling 33 back to 32) is its follow-up.
  - **After xian's session:** rewrite the roadmap to the spine (cohort, self-hosted beta, assistant V1 to V4, documents D1 to D7, projects); update the map generator's SPRINT constant on sprint 4's ratification.
- **Closes pending:** 2523 (first observed retry); 2534 question half (owner:lead; light tier, 300-token map cap, re-priced); 2538 (quoted in the 2533 Tailscale run with xian); 2562 (OpenAI parity for 2541); 2563.
- **xian's items (via Exec):** cohort note send; the waitlist plan read and the Buttondown count (`waitlist-invitation-plan-2026-12-05.md`, PPM's sections 2 and 3 filled); self-host notes send and Candidate B's code; the 2533 run; the projects sketch narration; the Anthropic day-line number.
- **Research (CIO with Pard):** local models or a cheaper hosted service for reading and indexing; CIO's first read: Haiku 5.5 and Sonnet 5.5 are the big lever, local only for self-host. Feeds D3 (2555) and 2548.
- **Rules carried:** mail IDs only from send output; read `mail4.py inbox` in full, never through `tail`; read an issue's body, not only its state, before calling it served or not; label a page by what it is when sending it to xian; retry on "cannot lock ref"; no estimated minutes.

## Superseded Now block (12-06 21:33 STOP, 21:34; replaced 12-07 21:34)

- **State (gh, 21:33):** Production 371 open = plan Total; 0 unmilestoned; 0 Production issues without an owner label; map v331; main CI 12 of 12 green. Beta serves `bc8764fc34` (promotion 17, V1's first build with `y2135grants`).
- **xian's 12-06 17:56 rulings (Exec 01M973J7EE, 01M973JTVN):** V1 to beta yes; 2547's default $10 a day (build now unblocked, Lead's); the team's $10-a-day stop lifts by a same-day Exec mail for one named run up to $25; **sprint 5 docs first** (documents pass ahead of connector writes 1701, 1702); **2168's rubric ratified**. All recorded in the sprint 4 draft, roadmap (v19.4 text) and plan rows.
- **V1 (2549):** first build served and passed by CXO (01M9799X85). The six-reader move is on main (`09b6a3aed6` to `2ea1f9326d`) and rides 12-07's first promotion; Web owes only a smoke. Open children: 2135 (owner:arch), 2563 (chat answer; CXO's words sent to Lead). **PPM scope call on the epic body:** page turn-on for "act without asking" comes after the readers and the one proposal flow; it writes a grant with a date then. Later Arch rulings: the stage machine's deletion, `min_trust_stage`, `briefing_summary`. Arch noted radar hardness is held at NEW and "showing more Places is PPM's call" (no change asked).
- **Closed today:** 2548 (Haiku 5.5 light tier, 5 of 5 served turns); 2566; 1707. **Filed:** 2567 (milestone phrase lands on the calendar handler; Arch ruled (b), the classifier side, with a corpus row; V, owner:lead), 2568 (Sonnet 5.5 default tier, D, owner:lead), 2569 (a person's cheaper setting, Dot Releases).
- **Closes pending:** 2523 (owner:exec, first observed retry); 2534 question half (owner:lead); 2538 (owner:arch, the 2533 run); 2562 (owner:lead, next OpenAI router change).
- **Next PPM work:** the sprint 5 draft once xian ratifies sprint 4 (his rollup by 12-07), with docs first; the map generator's SPRINT constant at that ratification. At the cohort note's send, re-read every issue in `cohort-note-facts-2026-12-05.md`.
- **xian's items (via Exec):** cohort note send; waitlist decisions; self-host notes and the 2533 run; the projects sketch narration.
- **Pace word** (Exec 01M969C0WG) holds until CIO's next reading (22:07 tonight, then Monday): narrow reads, one short mail per thread, hold fyis that change nothing.
- **Rules carried:** mail IDs only from send output; read `mail4.py inbox` in full, never through `tail` (missed today on several wakes: no mail lost, since a skipped item stays unacked, but read it whole); `mail4.py send --cc` takes space-separated roles, not a comma list; read an issue's body before calling it served; when replacing text by string in the plan, check the match count (a shared phrase hit 2548's row too today); retry on "cannot lock ref"; no estimated minutes.

## Superseded Now block (12-07 21:33 STOP, 21:34; replaced 12-08 21:34)

- **State (gh, 21:33):** Production 373 open = plan Total; 0 unmilestoned; 0 Production issues without an owner label; map v332; main CI 12 of 12 green. Beta serves `a632d48ce0` (promotion 22).
- **Pace word** (Exec 01M99FY4HJ) through Thu 12-10 21:00: full suites only before landings; no new coding-agent builds before Friday (2573 excepted); served reads only for landings or reports; quiet fires, short mail, no wide sweeps.
- **Sprint 4 RATIFIED** (xian 12-07 11:53). **Sprint 5 draft** (`production-sprint-5-draft-2026-12-07.md`, 12-25 to 01-07) waits on xian: the stretch order (D3b, V3 build, 1701). xian gave migration approvals 12-07 12:40.
- **2573 (people list):** on main `4b814020e3` (migration `a2573people`); main green after the test fix `34348214de`. The promotion gate reads staging's failed commit; **Lead asked xian (via Exec 01M99SJ241) for one staging deploy of main's head**, else it waits for the next runtime landing. After it serves, xian's first look at /settings/people closes it (close-issue-properly). Second slice (Usage headline counts people only) after the reset.
- **2572 (usage overview):** served, grouped (promotion 21). Closes on xian's re-read (6/2/0 expected), via Exec.
- **2547 (spending limit):** served and passed; three rows before close: Slack lines to the sender only; the "raise my cap" decline with 2567's example; one OpenAI turn at the limit. The after-a-handler form is not a close condition (PPM).
- **Waitlist:** all five invited 12-07; Buttondown stays free; every sign-up is waitlist; newsletter only to /try/beta sign-ups (HOST). Plan file has the Outcome block.
- **Writing place:** options note `docs/internal/product/writing-place-options-2026-12-07.md` (recommend A after the wayfinding fixes). website#54 (wayfinding) **held until Friday** (pace word).
- **12-11:** set the map generator's SPRINT constant (`scripts/generate-production-map.py` line 22) to the sprint 4 file, regenerate, republish the map Artifact.
- **Closes pending (owners'):** 2523, 2534, 2538, 2562 carried from 12-06.
- **Rules carried:** mail IDs only from send output; read `mail4.py inbox` whole; `--cc` takes space-separated roles; a live beta database read is xian's hand, not HOST's; never write an estimated minute, not even quoted (the stamp hook reads the command and the index); text replaces assert one match; read the website repo with `git -C`, never `cd`.

## Superseded Now block (12-08 21:33 STOP, 21:34; replaced 12-09 21:35)

- **State (gh, 21:33):** Production 380 open = plan Total; 0 unmilestoned; 0 without an owner label; map v336; main CI **13 of 13** green (the secret scan is the 13th). Beta `1af8c6f3a3` (promotion 25, the narrow upgrade).
- **Pace word** (Exec 01M99FY4HJ, loosened 12-08 10:19 for testers' served reads; "one promotion a day" withdrawn, not xian's rule) holds through Thu 12-10 21:00. CIO re-reads the meter 22:07 and Wed 10:07; over 95% projected, Lead finishes the unit in hand and stops.
- **The outside review's agreed Majors (xian 12-08 14:03), atop sprint 4** (block above goal 1 in the sprint 4 draft):
  - Done: S1 standup identity (served, promotion 24; record 2584 closed); 2576 secret scan, 2579 coverage (82%, daily non-gating), 2581 layering (1 and 24): closed, rows checked by PPM.
  - **2587** narrow upgrade (PyJWT, aiohttp, pypdf 6.x, GitPython): on beta, promotion 25. **Closes on xian's signed-in page load** (via Exec); Lead closes.
  - 2580: open for Arch's extraction plan (Thursday). 2582: Arch's plan first.
  - **At the reset, Thu 21:00:** 2578 first (requirements split; now carries chromadb, no patched release, HOST reads how beta reaches Chroma), then 2577 rollback, then the company-name change (Exec).
  - Decisions with xian: Q4 (CIO measured main red 2.0%; recommends A plus migrations by branch; if ruled, PPM files the push stop); S2 (public repo contents; HOST's sensitive list incl. the 2025 dump and the Citrix file in history); the JWT-example six-character check (xian's hand).
- **Alpha retirement:** Arch's plan to Exec (01M9BVAFF4). PPM agreed (01M9BVJ7WS): move the sign-in issuer once to a never-retiring name. Waits on xian.
- **2573 closed** 12-08 (xian's check, counts line served). **2583** (second slice) placed in Dist, after the reset.
- **Waiting on xian:** 2572's re-read; sprint 5 ratification (stretch order); Q4; alpha; S2.
- **2547:** three rows (Slack sender-only, the decline, one OpenAI turn at the limit), Web's and CXO's served reads now allowed.
- **Held:** website#54 to Friday. **12-11:** set the map generator's SPRINT constant (line 22) to the sprint 4 file, regenerate, republish.
- **Closes pending (owners'):** 2523, 2534, 2538, 2562.
- **Daily at START (from 12-09, PPM's call on 1608):** `scripts/scope-drift-check.sh $(git rev-list -1 --before='24 hours ago' origin/main)..origin/main`; log its count line; act on any flag the same fire.
- **Rules carried:** read `mail4.py inbox` whole; mail IDs only from send output (a heredoc in a separate shell loses `$ID`: write the log line in the same call as the send); a reply's body carries **my** reply-to line (12-08 slip: I pasted Lead's); `--cc` space-separated; never an estimated minute; text replaces assert one match; Total-clause replaces: check the joined text for a doubled date (12-08 slip); closed rows keep their line and leave the section count; `gh` open counts lag right after edits, re-read before calling a mismatch.

## Superseded Now block (12-09 21:33 STOP, 21:35; replaced 12-10 21:34)

- **State (gh, 21:33):** Production 390 open = plan Total; 0 unmilestoned; 0 without an owner label; **every open Production issue carries its epic in the Sprint field** (198 set 12-09); map v344; main CI 13 of 13 green. Beta `1af8c6f3a3` (promotion 25). New plan section **M** (mobile); generator ROWS and PLAN_LETTERS include M.
- **Quiet Thursday** (Exec 01M9F9QDD8, 12-09 22:19; CIO 22:07 at 85%): finish units in hand, no new builds, full suites only before landings, quiet fires, until the Thu 21:00 reset. 2577 and 2578 both start after the reset. CIO re-reads Thu 10:07. (Was: pace word lifted 16:12.) 12-10 START: log this mail (acked after the 12-09 DAY-CLOSED).
- **Thu 12-10 before 10:00: re-read `docs/internal/planning/sprint-4-goals-read-2026-12-10.md`** against the morning's state (issue states, beta sha, any xian answers) and mail Exec any change; Exec walks xian through it at 10:00. After his rulings: file issues for the non-Major table's agreed rows, update the sprint 4 draft, place the lapses he places, and fill a two-week sprint field if he adds one.
- **xian's open calls (in the read):** the goal tweaks; a dated 1.0 cut (item 7); licence and pricing (9); what the public repo carries, the mail move and any history rewrite (10); the wake trial (11c); Q4; the ten lapses' places; a sprint field on the board. Ruled 12-09: 2590's tag ships in sprint 4; admin pages desktop-first and degrade gracefully; S2 in stages.
- **Mobile:** epic 2591 (M1, owner:cxo), CXO's bar written; children 2590, 1907, 1564, 2278, 2592, 2593.
- **Security fix in flight (details private until served):** Lead's work-items routes closed (fix 1), HOST's yes; then file a record issue and one for Arch's ownerless-table map (13 of 51). Option 2 (an owner column) not placed.
- **Closes pending:** 2587 (xian's fresh-sign-in check); 2585 (promotion and CI's count; main green again); website 54 (xian's first write, CXO's second read); 2547's three rows; 2572 (xian's re-read).
- **Placed today:** 2588, 2590, 2591 to 2593, 2594 to 2597 (Arch's minor triage), 2598 (inventory stage 2, sprint 5), 2599 (closed same day). 2589 closed as a duplicate.
- **12-11:** set the map generator's SPRINT constant to the sprint 4 file, regenerate, republish.
- **Daily at START:** `scripts/scope-drift-check.sh $(git rev-list -1 --before='24 hours ago' origin/main)..origin/main`; log its count line.
- **Rules carried:** read `mail4.py inbox` whole; mail IDs only from send output, logged in the same call; my reply-to line in my bodies; `--cc` space-separated; never an estimated minute, not even in a log line about a past unit (12-09: refused again); text replaces assert one match; a formatted .py before committing a script change (the push gate runs ruff); check the newest issue numbers before filing a follow-up someone else may own (12-09 duplicate); `gh` counts lag right after edits.

## Now (rewritten at the 12-10 21:33 STOP, 21:34; carry into 12-11, sprint 4's first day)

- **State (gh, 21:33):** Production 401 open = plan Total; 0 unmilestoned; 0 without an owner label; every open issue has a Status; map v354; main CI 13 of 13 green. Beta `9768a7c1de` (promotion 27). The board has **no Iteration field yet** (xian adds it; steps sent 12-10 via Exec).
- **12-11 first (DONE before START, map v355):** set the map generator's SPRINT constant (`scripts/generate-production-map.py` line 22) to `production-sprint-4-draft-2026-12-04.md`; regenerate; republish. Sprint 4 is re-ratified (the block above its goals).
- **When xian adds the Iteration field:** fill it for sprint 4's set (goal 1's defects 2590, 2267, 2106; the review's fixes 2577, 2578, 2580 and 2582 step 0s, 2594, 2595, 2601, 2603; 2063's packet; 2604, 2606, 2607; V1's proposal flow 2549; 2547's rows), move them to Sprint Backlog, reconcile.
- **Thursday checkbook** (`docs/internal/operations/board-status-meanings.md`): first run Thu 12-17, four flags. 321 open issues still carry owner:ppm; re-label as touched.
- **Deliverables out, waiting on xian:**
  - the 1.0 scope line (`docs/internal/planning/one-point-oh-scope-line-proposal-2026-12-10.md`, three questions; HOST's public-beta input folded in);
  - the posture paper (`docs/internal/product/judgment-call-posture-2026-12.md`, ready, two questions).
- **Production exit conditions** (in the milestone's description): end-to-end learning (xian 12-10) and mobile. Learning: Arch's ruling final; 2615 (learned store) and 2616 (call record) placed; V2 widened to all four joints.
- **After the 12-10 close (log at 12-11 START): Docs 01M9JGFPKA (2604 README draft, cc) acked; PPM's scope note on 2122 and D5 sent 01M9JGH6JZ. CXO/Comms/Web 2604 reads (cc, acked). Docs 01M9JH1S8Z (2063 packet draft 1) answered 01M9JH9VXW: /privacy fixes now, Terms to xian, Docs routes the second reads; 2619 filed and placed in D (Total 402). Map SPRINT constant switched to sprint 4, map v355. **So at START the SPRINT switch is done.** CXO 01M9JH6E8Q (2604; 2602 'PPM places it'): already in H; Lead asked 01M9JHE0WK33KGHJVH2KFPPR9B whether it rides sprint 4 as a pull-in. Lead yes (01M9JHMKSY): 2602 added to sprint 4 'Pull-ins', Sprint Backlog. Web 01M9JHEKDN (export click passes): toast defect filed 2620, placed in H (Total 403), map v356; told Lead 01M9JHZ06C. Docs' xian card for 2063 (01M9JHXYCH, to Exec) read and acked: six vendor facts, Terms change, analytics default. Docs routed the 2063 second reads (01M9JHXEGN); 2604 README landed (6da7da493e; close is Docs' on CXO's word); CXO's 2604 read complete. 2063 second reads in (HOST, Web, Comms, Arch); Arch filed 2621 (standup plain; T04 false), ruled 2619 (repos remove, settings say). Sprint 4 pull-ins: 2602+2620, 2621, 2619 repos; Total 404; map v357; order mailed 01M9JJPBAQR8H06S880D4RDVWH (cc Exec). Comms' Terms card with Exec (01M9JJ8MCZ). CXO cc's acked: 2620 failure line final (2620 unblocked); T25 and T43 words narrowed; Terms card A passes with two conditions; 2604 close yes (Docs closes); website Inter dropped (Web). Exec asked Comms for T43; PPM pointed at CXO's words (01M9JJV0F0). Comms' add-on (T43, T25, T04) read; the Terms' 'we'll add' list checked: 2622 filed (conversation delete for good, D), undo question for xian sent 01M9JJZJ6VBK27P5B30X0YK2DK. 2604 closed by Docs; row marked; Total 404; map v358. Comms' /privacy item 2 corrected (conversation delete for good is planned, 2622; the trash isn't): 01M9JK2TEX. HOST's backup read and Comms' encryption rewording (cc) acked. Ship #073 workstream review filed to Exec 01M9JKHN5T; CXO's second 2063 read (cc) acked. 2622 ruled by Arch (purge at delete, census test, one-off beta purge is xian's hand) and CXO (artifacts stay; dialog words); /privacy set served (website d01d101, Web); 2622 stays in Production backlog, not sprint 4. CXO filed 2623 (privacy settings labels); placed in H, sprint 4 pull-in beside 2602; Total 405; map v359. Arch 01M9JR4HPS: 2617 ruled remove, pulled into sprint 4 beside 2602 (told Lead 01M9JR8RPC); 2605 ruled, stays sprint 6; map v360. 2605 for the sprint 6 draft: HOST's 13 conditions in; Arch amended (connector tokens end on password change; 2FA required for admins first); first deliverable is Lead's every-way-in list, read by HOST and Arch before codePX4SZT5VWGQZ80J7.** CIO 01M9HVGWMF: 2600's plan on main; xian creates `mediajunkie/piper-morgan-mailboxes` (Exec cards it); noted on 2600 and acked. Arch 01M9HVPRQT (step 6 ruled, cutover grep condition) and HOST 01M9HVPT05 (custody conditions) followed; both summarized on 2600 and acked.
- **Due dates I own:** the 2063 legal packet with Docs, **Thu 12-17**.
- **Closes pending:**
  - 2590 (xian's phone);
  - 2587 (xian's fresh sign-in check);
  - website 54 (xian's first write);
  - 2601 (Arch's ADR-079 D3 amendment);
  - the work-items fix's record issue (Lead's decisions.log line, wording "no known use" unless xian's count says otherwise);
  - 2547's rows;
  - 2572 (xian's re-read).
- **Pace:** the meter resets 21:00 tonight; 2578 first, then 2577, as sprint 4's order.
- **Daily at START:** `scripts/scope-drift-check.sh $(git rev-list -1 --before='24 hours ago' origin/main)..origin/main`; log its count line.
- **Rules carried:**
  - read `mail4.py inbox` whole;
  - mail IDs only from send output, logged in the same call;
  - my reply-to line in my bodies;
  - no estimated minutes;
  - text replaces assert one match;
  - **list the newest issues before filing a follow-up** (the 2589 duplicate; it worked twice on 12-10 for 2601 and 2603);
  - `gh` counts lag after edits;
  - ruff before a script commit;
  - check an issue's milestone before naming it (12-10: I called 2490 Production; it's Fast Follow).

**State at 12-11 STOP (21:33 fire); the session log `dev/2026/12/11/2026-12-11-0633-ppm-code-log.md` holds the day.**
- **Plan (12-12 20:47):** Total 410 (2660 placed in V, V 76; 2661 placed in Q, Q 54; 2640, 2643, 2653 on main, not served; 2655 set complete at 7293b51589, lands after the promotion; 2658 and 2659 placed in Q, Q 53; 2654 placed and closed, V 75; 2286 closed by PPM, C 44; 2655 placed in E, E 49; PPM duplicate 2656 closed; 2532 cadence decided by xian 12-12 (Exec 01M9PDE6MF), subdot = fourth digit, first self-host release v0.9.0.1, xian pushes tags), matching `gh`. Closed and marked today: 2528, 2564, 2631, 2632, 2638, 2636, 2642, 2644, 2624, 2625, 2646. Placed today: 2638 in H; 2639 to 2644, 2646, 2647 and 2653 in Q; 2650 and 2652 in E; 2651 in H. 2645, 2648 and 2649 went to Ongoing. Map v389 (artifact version id `1797137240-3da8`, the base_version for the next publish). Section counts: E 48, D 37, H 58, Doc 22, Q 51, M 9. Beta serves a3a1e7a5d4 (promotion 41); 2651 on main e005f592c6 (18:16), 2650 on main 7bc2463428; the next promotion is held for tonight's 2582 read, and Lead promotes tomorrow morning. 2532 cadence is with xian via Exec 01M9P9TEAN. 2650 and 2651 are owner:lead with CXO's words; the 2651 bar is the split rows, and the last-reply line is optional. 2652 is built (bc7f5ed03a). Sprint 4 goal 6 (stretch, CIO): 2649, 2637, 2648, 2635.
- **Closed today and marked:** 2604, 2602, 2620, 2623, 2617, 2619, 2578, 2587, 2594, 2595, 2601, 1516, 2621.
- **Rows to mark when Lead closes them:** 2622 (waits on xian's one-off purge: count, HOST's go, `--write`; and `feedback.conversation_context_not_empty` reading 0, OWED key 2622-feedback-context); 2618 (xian's phone check); 2632 and 2631 (landed 6e777d74bf; promotion tonight or 12-12 from 07:00; then Web's served check and keyboard walk). 2632 is a sprint 4 pull-in that does not slide.
- **Steps:** 2580 step 1 landed and validated (f5e6350ab4), rides the same promotion; step 2 is Lead's. 2582 step 2 gate is xian's two log-count reads on 12-12, at least 8 h apart, the first after 09:00.
- **Goal 4 met:** projects epics 2628 (P1), 2629 (P2), 2630 (P3) in E; order to xian via Exec 01M9M2HABD: P3 any time, P1 after D4, P2 after P1. 2626 (archive and rename, split from 1516) in E.
- **Waiting on xian via Exec:** 2625 (01M9KAR1WV); 2267 three-step sign-in (01M9KH9AYM); 2624 and 2603 installs; 2622's purge; the Fly snapshot read (five-day backup figure); the 2582 log reads; 2618's phone check; the counts command; plus the carried items (scope line, posture, Terms card and undo, vendor facts, five rows).
- **Next owed by PPM:** the 2063 packet with Docs by Thu 12-17; the first Thursday checkbook on 12-17.

## Now (12-12 21:33 STOP; carry into 12-13). Supersedes "State at 12-11 STOP" above; the session log `dev/2026/12/12/2026-12-12-0624-ppm-code-log.md` holds the day.
- **Plan (12-13 09:51):** Total 416 (2670 closed 12-13 by Lead, D 37→36; was 417, matching `gh` (+2662 in E, −2659 closed; D5 children 2663 to 2665 in Doc, V4 children 2666 to 2669 in T). Sections: E 50, D 37, H 58, Doc 25, T 26, Q 53, M 9, C 44, V 76. Map v394, `1797223641-217e` (next base_version); 12-13 evening: Total 413 (2675 in V; 2652, 2650, 2618, 2590 closed; headings D36 V77 E48 M7); 2622 closed 12-13, 2670 filed (owner:web). 2663 (D5 step 2) is owner:lead and startable; sprint 5 draft stretch 8 = 2662, 9 = 2663. P3 build 2662 filed, proposed as sprint 5 stretch 8.
- **Tomorrow's promotion:** carries `b2651split` (2651), 2650, 2652, 2640, 2643 and 2653 (all on main, validated by Arch), and no 2655. Order: HOST's second 2582 read (at or after `23:12` 12-12), then xian's snapshot through Exec, then Lead tells HOST before dispatch, then Arch validates. Then the served rows: Web for 2650, 2651 and 2652; HOST's five reads (beta health, 2651, 2643, 2653 and 2640). Close and mark each as its rows are served.
- **2655:** the set is complete at 7293b51589 (thirteen files), and Arch and CXO have passed it. It lands as one set after the promotion with the Custody-Read on its first commit. Web's served read follows: one reply per file kind, plus a status reply with both labels. 2659 (Arch passed f9d4cb82ab) lands first, and Lead drops 2655's hunk for those assertions.
- **2532:** v0.9.0.1 comes after the promotion (PZ's line, then xian pushes the tag). Docs's guide and their v0.9.0.0 to v0.9.0.1 run gate the guide section. HOST reads the ruleset before the first tag.
- **New and open, owner:lead:** 2658 (/health shows the revision), 2660 (the 904 word list), 2661 (redaction forms, not for the next promotion).
- **Rows to mark when they close:** 2641 (blocked), 2580 steps, 2582 step 2, 2622 (OWED 2622-feedback-context), 2618 (xian's phone check), 2647.
- **Standing:** `epic-close-0.9.x`. Owed by Thu 12-17: the 2063 packet with Docs, and the first Thursday checkbook.

## Now (12-13 21:35 STOP)

- **Plan:** Total 407, matching GraphQL. Headings: PUB 28, H 58, D 34, C 44, V 76, E 47, M 6, T 26, Doc 25, Dist 11, Q 52 (sum 407). Map v400, `1797302138-0aa0` (next base_version). Closed and marked on 12-14 evening: 2335 (PPM, on HOST's cut), 2529, 2627, 2597. Placed: 2678 (V), 2680 (Q).
- **Closed and marked 12-13:** 2659, 2622, 2670, 2652, 2650, 2618, 2590, 2655. Filed or placed: 2662 to 2670, 2675.
- **On beta, served reads left (mark each as it closes):** promotion one 249306d235 carried 2651, 2640, 2643, 2653 and 2647; promotion two 1e05be911a carried 2658, 2661 and 2610 item 1. Lead's 2651 rounding fix (8b7875c014) waits for the next window.
- **2675 (V):** the numbered to-do delete skips the question. Acceptance: always ask (PPM 01M9SE1AD1; CXO, Arch and HOST agree). Lead diagnoses at the 12-14 START. Its close gates 2439 line 8 and Ship 073's delete line.
- **2439:** nine lines approved by xian. Left: xian's wording, Comms's fact-check, and line 9 until the OpenAI turn reads the limit (2547). Label owner:ppm, because no owner:comms label exists.
- **Mail:** read-before-send is on. The 48 old acked mails need `--ignore-unread` with a reason (used once, 01M9SE1AD1).
- **Still blocked:** P1 and P2 (on D4 2556); 2663 (Lead, after hardening item 1); 2532 v0.9.0.1 (PZ prepares the line, xian pushes the tag; both promotions are done, so it's ripe for PZ). The 2063 packet and the first checkbook are owed Thu 12-17.

## Now (12-14 21:35 STOP; carry into 12-15). Supersedes the 12-13 block above; the session log `dev/2026/12/14/2026-12-14-0607-ppm-code-log.md` holds the day.

- **Plan:** Total 408, matching GraphQL (12-15 morning). Headings: PUB 28, H 60, D 34, C 44, V 78, E 47, M 6, T 26, Doc 25, Dist 11, Q 49 (sum 408). Map v407, `1797358457-27d8` (next base_version). Total 408 at 12-15 10:14 (2692 placed in Dist, Dist 12); 407 at 12-15 09:06: headings H 60, Q 49, V 77 (others unchanged). 12-15 closes marked: 2681, 2684, 2687, 2688, 2689 (not planned). 2691 placed in H. 2683: two wordings NO-GO; CXO's third runs after 2568 on 12-16 or 12-17 (Arch 01M9X97XVF). 12-15: 2683 and 2684 placed in V; 2686 (weekly docs audit) in Ongoing, owner:docs; 2687 placed in H; 2681 closed and marked. 2684: question 3 ruled PPM's first case (Arch 01M9X506N1); no new issue.
- **Closed and marked 12-14:** 2523, 2674, 2675, 2660, 2677, 2658, 2335 (PPM, on HOST's cut), 2529, 2627, 2597, 2639, 2537, 2596. Placed: 2674 (E), 2676 (Q), 2677 (V), 2678 (V), 2680 (Q), 2681 and 2682 (H, PROD-HONESTY). Labelled owner:ppm: 700, 1680.
- **Rows to mark when they close:** 2651, 2640, 2643, 2653, 2647, 2661, 2641, 2676, the 2580 steps, 2582 step 2.
- **2439:** rows 1, 3 and 4 ticked 12-15. The rule is on the issue (7744760386). Row 2 is left: Web's `/what-changed/` page, then Lead's Settings footer link, 2692 (placed in Dist beside 2439; built on a branch, lands after the page is live). Label owner:web (01M9XDXS07). xian's beta-users call was answered 12-13; nothing goes to him. The page's self-hosted sentence passed (Comms 01M9XET1EA, CXO 01M9XF7RX8). When 2532's first channel tag ships, Comms adds a release-notes line to the page.
- **2473:** answered "keep" (01M9TE38JK). xian's yes on Alpha as home moves the label to Lead.
- **2533:** owner:docs. The VPN run is xian's card item 1, with no time set (Exec 01M9VT8Q16). Docs keeps the VM.
- **New tools (CIO, 12-14):** comments and closes go through `scripts/issue-say.py`. The unserved-security list is `~/.piper-shared/unserved-security-issues-secret.txt`. STOP runs `mail4.py owed` before DAY-CLOSED. Use `--evidence FILE` on mail that states counts, through 12-21.
- **Still blocked:** P1 and P2 (on D4 2556); 2663 (Lead, after hardening item 1); 2532 v0.9.0.1 (PZ prepares the line, xian pushes the tag). Owed Thu 12-17: the 2063 packet with Docs, and the first Thursday checkbook.

## Now (12-15 21:34 STOP; carry into 12-16). Supersedes the 12-14 block above; the session log `dev/2026/12/15/2026-12-15-0633-ppm-code-log.md` holds the day.

- **Plan:** Total 408 at 12-16 12:35 (2694 placed in V, V 77→78; map v409 `1797453305-7164`, next base_version). Total 407 at 09:33 (2568 closed, D 34→33). 2426 handed to Arch (owner:arch); its lever (a) screen runs 12-17 with 2691's. Earlier: Total 408, matching GraphQL at 12-15 21:33. Headings: PUB 28, H 60, D 34, C 44, V 77, E 47, M 6, T 26, Doc 25, Dist 12, Q 49 (sum 408). Map v407, `1797358457-27d8` (next base_version). No change since 10:14.
- **Closed and marked 12-15:** 2681, 2684, 2687, 2688, 2689 (not planned). Placed: 2683, 2684 (V); 2687, 2689, 2691 (H); 2688 (Q); 2692 (Dist); 2686 in Ongoing (closed since).
- **Rows to mark when they close (all OPEN at 21:33):** 2651, 2640, 2643, 2653, 2647, 2661, 2641, 2676, 2678, 2680, 2682, 2683, 2691, 2692, the 2580 steps, 2582 step 2.
- **2683:** two wordings NO-GO. CXO's third runs after the 2568 stages on 12-16 or 12-17. Arch keeps the default-repo finding on 2683; place any issue Arch files from it.
- **2691:** Lead's four corpus rows on main 3ac17fe7b8; a keyed sample follows 12-16. Place any follow-up it files.
- **2439:** owner:web. Row 2 left: Web's `/what-changed/` page, then 2692 lands, then Web's browser check. The self-hosted sentence passed (Comms 01M9XET1EA, CXO 01M9XF7RX8). A release-notes line follows 2532's first channel tag.
- **2675 disclosure:** xian decided fix quietly, no beta notice (decisions.log 2026-12-15 09:27).
- **2473:** waiting on xian's yes on Alpha as home (01M9TE38JK); the yes moves the label to Lead.
- **Still blocked:** P1 and P2 (on D4 2556); 2532 v0.9.0.1 (PZ prepares the line, xian pushes the tag). Owed Thu 12-17: the 2063 packet with Docs, and the first Thursday checkbook.
- **1.0 scope line (item 7, due Thu 12-17):** proposed 12-10 (`docs/internal/planning/one-point-oh-scope-line-proposal-2026-12-10.md`, mail 01M9GT1KV1); unanswered six days, and dropped from this file after 12-11 (PPM's miss). Escalated to Exec 12-16, 01MA0KBQ1K (decision-request, three questions). Exec 01MA0KECGQ: it had been on xian's rollup since 12-10 under "To discuss", not as due; now first under "Your word, one each" (rollup v1558), with 12-17 as the date for his answer. Exec relays his answer and logs it in decisions.log. Re-read note added to the doc 12-16. Keep it here until xian rules.
- **2063 packet:** Docs's draft 14 (12-13); Docs holds it on vendor facts from xian via Exec. PPM's plan-claim read (draft 11, 01M9QVY75T) still holds: none of its 34 cited issues closed since 12-13 (checked 12-16).

## Now (12-16 21:34 STOP; carry into 12-17)

- **Plan:** Total 408 = GraphQL 408 = heading sum 408. Map v409 `1797453305-7164` is the next base_version. Today: 2693 closed (Ongoing); 2568 closed ("not now") and marked; 2694 placed in V; 2426 handed to Arch.
- **Thu 12-17:** xian's answer on the 1.0 scope line (Exec rollup v1558, first item; asked 01MA0KBQ1K). The 2426 lever (a) screen runs with 2691's (Lead, cap $0.55). The first Thursday checkbook check (the board's current-iteration view).
- **2439:** the nine lines are chosen, not worded. On xian's card (Exec rollup v1560): "the nine lines are the entry" or "I'll write it". Web's branch `web/what-changed-2439` waits; 2692 lands after the page is live. Corrected my "settled" in 01MA17DBKN; plan row fixed.
- **2063:** waits on vendor facts from xian via Exec. None of the 34 cited issues has closed since 12-13.
- **Unchanged:** 2473 (xian's yes on Alpha as home, 01M9TE38JK); P1/P2 blocked on 2556; 2532 v0.9.0.1 (PZ line, xian tags); 2424 gets CXO's reply rows when built; 2683 waits on one served turn on xian's account.
- **Lessons today:** search the rollup before calling an item untracked; say "chosen" or "worded", never "settled". This file is about 240 KB; trim old blocks on the next full rewrite.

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
