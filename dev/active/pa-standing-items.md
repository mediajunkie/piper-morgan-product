# PZ (Piper Zero, formerly PA) Standing Items Tracker

**Purpose**: Track PA-domain items that are pending PM input, blocked on external action, or queued for PA execution but not yet started. Persistent surface so items don't get lost to transcript / PM memory / PA context window.

**Origin**: Created 2026-05-27 at duty cycle v0.6.2 adoption Day 0 per CIO's suggested-path step 2 (reuse existing or create). PA hadn't previously maintained a standing-items tracker; created new at adoption.

**Duty Cycle role (v0.6 design ratified)**: This file IS the canonical **Task List** (Doc 2 of the three per-agent duty-cycle docs). Per the formalizing-not-proliferating principle, no parallel "task list" doc is created. Tasks added during Mail Loop step 4 land here. Task Loop reads from here. PM-injected tasks (the load-bearing (0, 1) decision-table row) also land here.

**Update cadence**: append-only ledger with status updates in-place. PA updates at session-start (review carryforward) and after each substantive session (capture new items + close completed ones). Distinct from `exec-open-items-tracker.md` (exec-owned, project-wide) — this is PA-owned, methodology-and-product-management scope.

⚠️ **PRUNED 2026-08-11 (fire 15:49 PT)** — this file had accreted ~11 weeks of items from the 2026-05-27 v0.6.2 adoption through 2026-08-01 with almost none retired on schedule (the "Resolved — preserved for one cycle then removed" rule hadn't fired since adoption). The May/June items below were checked against current state rather than assumed dead — three (marked ✅ below) had a real, checkable resolution; the rest had gone quiet with no corroborating activity across ~2 months and are pruned as abandoned/superseded, not confirmed-closed. **`pa-carry-forward.md`'s "PM Attention" section is the live surface** — it's rewritten every substantive fire and is what Exec's cohort-attention rollup reads. This file is the slower-moving Task List underneath it; if it goes quiet again, that's the tell to prune again.

---

## How to Read This

| Status | Meaning |
|---|---|
| **Pending PM** | Awaiting a decision, concurrence, or approval from PM |
| **Pending external** | Awaiting other-role action (CIO, Lead Dev, Docs, etc.) |
| **PA-queued** | Bandwidth-gated PA work; ready to execute when scheduled |
| **Watch** | Standing observation surface; trigger-bound |
| **Active** | Currently in flight |
| **Resolved** | Closed; preserved for one cycle then removed |

---

## Long-horizon topics (address over time)

_Strategic threads PM flagged to revisit — not operational/owed items; no near-term action._

_(T1 promoted to Active 2026-08-31 — see below. Nothing else currently sits in this section.)_

## Active Standing Items

### Active

| # | Item | Filed | Notes |
|---|---|---|---|
| 1 | **BYOC/MCP: PA owns the hosted MCP program (PM 09-26: "let's let Piper Alpha drive the MCP testing program").** mcp.pipermorgan.ai serves the profile, colleague-model and github-issues resources behind OAuth and the issue 2242 allowlist. | 2026-07-26, ownership handoff 09-26 | **Rewritten 2026-12-02 06:48** (the 09-26 to 09-29 text described release v5 and was two months stale; full text in `git log -p` of this file). Current state lives in the carry-forward: MCP served `c303931894`; deploy held on issue 2472's cause or issue 2471 (clears: xian via Exec); Step G finished 12-01; post-deploy checks listed on the carry-forward's MCP deploy HOLD line. Epic: issue 1462. |
| 2 | **R7, the plugin and listings: rescoped by xian 10-31** (decisions.log 2026-10-31 09:48): the plugin, available and distributed, is in 1.0; a public marketplace listing is a goal; Exec, PPM, PA and xian plan the plugin work with the next milestone. #1300 closed 11-01 (no credential in the repo; per-user OAuth). **Ready:** public repo `mediajunkie/piper-morgan-plugin` v0.1.0 (evals 1/1/1), Comms' listing copy, Smithery server card live, MCP Registry `server.json` and domain proof. **Placed:** the second Production track after the first sprint (decisions.log 10-31 21:17); issue #1282 (BYOC-DIST); the date comes from xian's sprint-cadence talk (Exec 11-06). PPM puts PA's input on #1282 or names another place. PA's input: list only after the #2242 allowlist opens (an unlisted user gets 403 today); re-check skills against MCP v20 and the privacy and support pages after #2282. The 10-11 five-item PM gate is superseded. | 2026-10-05 | Rewritten 2026-11-06 after CIO's staleness run 3 found it stale. |

### Pending external action

_(none as of this update — see Resolved below)_

### PA-queued

| # | Item | Filed | Notes |
|---|---|---|---|
| Q15 | key: 2532-self-host-first-cut. **xian said yes 12-12 16:39** (verbatim: "plan sounds good! we should be cutting subdot release for these I think" — Exec's relay `01M9PDE6MFM3R2GYJJ38NA98A5`, recorded in decisions.log). Cadence: one release per sprint close; the first as soon as ready, not waiting for the sprint; a security release of its own on HOST's say. **Numbering settled** (Arch `01M9PDFDGS`/`01M9PDJTX6`): "subdot" is the fourth digit — first self-host release is **`v0.9.0.1`**, then `v0.9.0.2` etc.; the third digit (`v0.9.1.0` and up) is reserved for a meaningful epic completion, xian's call each time (his words, `01M9PF9XX7`: "reserved for meaningful completions of epics") — not a bigger regular release. After a third-digit bump the subdots continue under it (Arch `01M9PFG0PP`: after `v0.9.1.0` the next regular release is `v0.9.1.1`, not back to `v0.9.0.n`); the script's version sort handles the jump with no change needed. **Order settled** (PPM's correction `01M9PDG80Z`, Arch's agreement `01M9PDJTX6`): the tag comes first, Docs's tag-to-tag run gates publishing the guide section, not the tag. **PZ prepares the tag and a one-line `git push origin v0.9.0.1` command; xian pushes it himself** (HOST's no-bypass ruling `01M9PB5YQG`), only after HOST has read the tag-protection ruleset. **Trigger landed 12-13 19:43:** promotion one serves `249306d235`, confirmed carrying `6346af22ce` (`git merge-base --is-ancestor`, true; Lead `01M9SABAFQGCB5QHCPN3AFKHS6`). **Checked `gh api .../rulesets` — no tag-protection ruleset exists yet** (2 rulesets, both branch-target); asked HOST directly, cc Exec/Arch (`01M9SAEYM2JZ2YZX880C5DWEVT`). **HOST confirmed 19:45** (`01M9SAG1XMGZS3Q5TPXG4CGF9X`): still open, xian's hand, not HOST's or PZ's. **Confirmed on xian's card 19:49** (Exec `01M9SAPBNK2V7BF5KRDMF3GRMM`): it had been missed off the card since 12-12 (Exec's own error on HOST's `01M9PB5YQG`), now fixed, rollup v1524 — new ruleset `v0.9 release tags`, target `v0.9.*`, Restrict updates/deletions, Block force pushes, Restrict creations OFF, no bypass. **HOST accepted the settings as written 19:58** (`01M9SB7AT6063XY71QW8JASE89`). **xian's corrected save (13:56) and HOST's custody PASS landed 12-24 14:10:35** (`01MAN1P98W6S1S0F8E2NCJYV43`: "go for PZ"). **Attempted the first cut same-fire, hit a real ambiguity, corrected by Arch same-fire (`01MAN7Y9GQG2939BY3FJH9K2FT`):** a tag must sit on a sha beta already served and Arch already validated — a version-bump commit made only for the cut (never itself served) would break that invariant even though the diff is string-only. PZ's first attempt (tag at the exact validated sha `36db3f8d3b`, no bump) and the alternative (bump, then tag at a new HEAD) were both wrong; **the right order is: bump lands as an ordinary main commit → rides the next promotion → Arch validates that promotion → tag goes on that served sha.** Local tag deleted (`git tag -d v0.9.0.1`, confirmed empty; nothing was ever pushed). `.claude/skills/cut-release/SKILL.md` updated to v1.5 (commit `c08f725162`) with this ordering, so the next self-host cut doesn't hit the same ambiguity. Exec is telling xian this slips the sprint-4-close date by a day or two (`01MAN88R8DKEE198V8JQK721DJ`). | 2026-12-12 | Trigger: the version-bump commit (not yet made) lands on main, rides a promotion, and Arch's "Promotion N validated" decisions.log entry names that sha. When it lands: prepare the `v0.9.0.1` tag on that sha and send Exec one mail with the sha, Arch's validation, beta's `/health` read and the one-line push (Exec's ask, `01MAN88R8DKEE198V8JQK721DJ`), for xian to push himself. |
| Q14 | key: stepg-username. Switch ADR-084 Step G parts 1 and 3 and the Ending from `--user-email` to `--username` (the credential file's `username:` line), and drop the /account lookup, once Lead's `mcp_allow.py --username` (issue 2445; Arch `01M8CPER7T…`) is served on beta. Interim fix `b661e3f1a7`. | 2026-11-26 | Trigger: `mcp_allow.py --username` served on beta. |
| Q12 | key: known-limits-served-reads-2355d. The 12 rows of `docs/known-limits.md` read on beta with web-seed-1386: still fails / fails differently / passes, with quotes; Docs sets `last_verified` from them. Order: #2025 both shapes, #1516, then the rest (#1164 dropped 11-13, Arch: switch hidden on beta). Plan: `dev/2026/11/13/known-limits-served-reads-plan-2355.md`. **Blocked** on xian's 1386 credential decision (same as #2328). The three browser rows hit the same wall. | 2026-11-13 | PPM `01M7APWPZV0MEVG8KA01TA3C61` (Arch-ruled lane); accepted, with the blocker, in `01M7AQ8C58YBDG6G92GWYMNHFD`. |
| Q6 | key: 2175-connect-pages-quotes. Served quotes of the three #2175 pages once Lead builds CXO's 10:24 words: the login page with a connect pending (`Sign in to continue connecting to Piper` … `No code yet? Email support@pipermorgan.ai`), setup's first step (`Beta access is invite-only…`), and setup's last step with a connect pending (`Your account is ready.` / `Continue connecting`, returning to the authorize). Script: `dev/2026/11/06/served-2175-no-account-walk.py` (browser Accept header). Whether a beta account signs in on alpha needs an account, so an invite (xian's word). | 2026-11-06 | Trigger: the alpha promotion carrying Lead's #2175 build. |

### Watch

| # | Item | Filed | Notes |
|---|---|---|---|
| 1 | **Cross-pollination signal** — Klatch (paused), Atlas, Globe sibling projects | Pre-migration carry | Per `[[project_sibling_projects]]` memory. Surfaces if any sibling-project signal reactivates. Same underlying thread as T1 (now resolved, see below); kept as "watch for a trigger" since PM's DinP/Themis discussion (see T1's resolution note) may reactivate cross-pollination specifically. |
| 2 | ~~#1911 consent-page claim re-check trigger~~ **FIRED + RESOLVED 2026-10-05**: #1458 closed; claim re-examined and holds (pinned store test + two-caller test + AST handler rule); CXO informed. | 2026-10-01 | Closed 2026-10-05. |

### Resolved (preserved for one cycle)

| # | Item | Resolved | Notes |
|---|---|---|---|
| Q4 | ✅ **#2250 after-half PASS on 3297ea797b** | 2026-11-02 | 18:35–18:42: status 10.90 s (IQR 10.46–11.56), going 11.00 s (10.56–11.59); both inside the before-IQRs; issuecomment-6594080761; PPM mailed. |
| Q3 | ✅ **#2230 part 2 and #2235 line 1 (chat half) served on 3297ea797b** | 2026-11-02 | 18:32–18:34: the card reads "Connected with your GitHub account."; P1 writes on the first ask, with no confirm; P2 unchanged (by design). #2230 issuecomment-6593983792 (ready to close; Lead or Arch closes); #2235 issuecomment-6593987524 (the wizard half needs a browser seat). |
| Q1 | ✅ **#2042 served checks on 3297ea797b** | 2026-11-02 | Replay 0/19 relations not in context; Ba1 and B1 reminder asides for CXO; row 2 57/61 routing, 19/42 expected-pass raw. Memo to CXO; artifacts d199e04f24. |
| T2 | ✅ **T-own-surface — CLOSED 09-25, folded into rubric v0.8.2 §6e + `decisions.log`** | 2026-09-25 | PM "spend the tokens"; PPM split ruling 07:24; four independently pre-registered rounds, each scored exactly as written, each delivered within the hour. **Cumulative: GPT-4o 0/8 across every design tried (metadata/counted-member/uncounted-member/sibling-shaped-member); Claude 5/6 across all member-form rounds, 0/2 on metadata** — member-vs-metadata is the variable that mattered, only on Claude. T-MCP-surface stays `UNMEASURED`. CXO closed the series 09-25 ("nothing further needed"), verified folded into both the rubric and `decisions.log`. Results: `dev/active/probes/RESULTS-t-own-surface-preregistered-2026-09-24.md`, `-h1-mitigation-2026-09-24.md`, `-h1-round3-2026-09-24.md`, `-h1-round4-2026-09-24.md`. |
| U1 | ✅ **Usage-per-account capture — BUILT AND CLOSED (#1862)** | 2026-09-23 | Blocked for 3 days on two unknowns; Pard's one direct answer (11:2x) closed both; spec written, Sonnet subagent built it, PA reviewed/restructured/tested, closed with evidence 13:15 — same day. Surface: `dev/heartbeats/usage-per-account.tsv` (2 real rows). Writer/lookup/tests in `scripts/usage-*.sh`. **Open follow-up, Pard's**: install the crontab driver from a dedicated checkout (mailed direct 09-23). **Next for PA**: the correlation model (`usage-correlation-model-overview-2026-09-22.md`) is now calibratable — once ~a week of rows exist, pair them with the proxy dimensions and run the first calibrated pass. Lead deliberately not mailed (protect-Lead-attention; the issue + rollup carry it). |
| T1 | ✅ **Cross-Piper synthesis — PM RESPONDED 2026-09-19, endorsed** | Delivered 2026-09-03, PM responded 2026-09-19 (16 days) | PM read it, verbatim: *"I read PA's analysis and it's excellent as usual... I support the observations and recommendations,"* with an unprompted apology for the delay (relayed by Exec, `mailboxes/pa/sent/deliver-pa-to-pm-t1-piper-alpha-piper-open-comparison-2026-09-03.md` was the delivery). The one outstanding question (draft-then-review vs. review-then-draft) was already answered by PM 09-02 and recorded in the doc's own divergence section — nothing re-litigated. **Now in wider circulation**: Exec asked CIO/PPM/CXO to read it against their own current thinking (not as an FYI), and shared it with Themis at Design in Product per PM's explicit request, for both DinP OS and the Pimento skunkworks. Nothing further owed by PA on this thread — the "convergent lessons" finding is doing real work elsewhere now. Full loop: `dev/active/t1-cross-piper-comparison-2026-08-31.md` (the document), `mailboxes/pa/inbox/relay-exec-to-pa-cc-pm-xian-read-t1-supports-it-and-apologises-for-the-delay-2026-09-19.md` (PM's response, relayed). |
| R5 | **ALPHA_FEATURE_GUIDE refresh — PA's part done** | 2026-08-13 | Docs confirmed: correction folded (all tags now cite `origin/main`), all 7 code-level findings incorporated, PA's "Email or User ID" nuance kept, the #4 dispatch-layer grep Docs ran independently confirmed PA's standup-only read. PM picked up the 4-item live click-through directly. Nothing further for PA — Docs folds PM's results and ships. Full trail: this session's 08-13 log, three sent memos in `mailboxes/pa/sent/`. |
| Q2 | ✅ **#2242 MCP deploy, both rows — DONE 2026-12-01** | 2026-12-01 | v19 deploy 11-03 (xian's account PASS, web-seed-1386 refused 403); held-token row ran as ADR-084 Step G part 3 on seat-github-1, PASS 12-01 12:06 (Exec `01M8SKCV1X…`). Full text in `git log -p` of this file. |
| Q5 | ✅ **#2219 ordinal rerun — DONE 2026-11-06** | 2026-11-06 | On `765a2bc4f1`: complete/delete asks serve over shown lines; grouped pick asks; no-list line holds (`served-765a2bc4f1-lead-batch-2026-11-06.txt`). Full text in `git log -p` of this file. |
| Q7 | ✅ **Path B build quotes — CLOSED 2026-11-28 (overtaken)** | 2026-11-28 | Both halves done: #2267 by PZ 11-06; Path B served by Web on seat-tester-1 11-27 (PPM `77d8cbcd21`; #2297/#2301 closed). #2299/#2300 are Lead's, own served rows. Full text in `git log -p` of this file. |
| Q8 | ✅ **fresh-account-run-adds — DONE 2026-12-12 16:14** | 2026-12-12 | Both parts PASS on `pz-q8-fresh`: delete-guard held (nothing written); #2286's GitHub note relocated to `/settings/integrations/github`, quoted word for word. Full quotes: mail `01M9PC1V5Y13HTSFCVSSEXY2CZ`. Full text in `git log -p` of this file. |
| Q9 | ✅ **2219 gate-numbering rerun — Done, reported 2026-11-08** | 2026-11-08 | #2321 row 5 no-list rerun PASSES 2 of 2 on `973e970660`. Long multi-round history (11-06 through 11-08) in `git log -p` of this file. |

---

## Pruned 2026-08-11 — disposition of everything removed

**Confirmed resolved, with evidence:**
- **check-branch.sh Model-A mailbox blocker** (filed 05-28, "awaiting Lead Dev fix-choice") — resolved, but not by either option this item proposed. #1259 (2026-06-19) retired the main-worktree-bridge approach entirely in favor of push-to-ref (`mail-send.sh`, `commit-tree` — never trips `check-branch.sh` because it isn't `git commit`). The hook itself was separately found to have an invalid matcher (dead on every host/account, root-caused by HOST 2026-07-25) — also moot now that mail doesn't route through it.
- **Cron-shape experiment (PA lane)** — the Day-7 recommendation (windowed `42 6,9,12,15,18,21 * * *`, dropping the two overnight no-op fires) is exactly the cron PA runs today. Recommendation adopted; nothing left to watch.
- **Roadmap v17 §M5/BYOC review** — delivered 5/31, already marked resolved in two places in the prior version of this file. Duplicate bookkeeping, not a live item.
- **HOST Agent-360 v0.3 response**, **#358 ADR-058 scope**, **Year-anniversary MVP-date update** — each already marked DONE/executed in the prior version; had sat past their "one cycle" retention since May/June.

**No corroborating evidence found; pruned as abandoned, not confirmed-closed** (if any of these turn out to still matter, they'll resurface from a fresher source — PM, a mailbox thread, or a GitHub issue — rather than from this stale row):
- Skunkworks writeup PM signoff + fan-out, and the dependent thin-full-stack-PoC proposal + sub-pass 4.b dispatch (filed 05-21/05-27) — three months quiet, no fan-out ever landed, no reference in any carry-forward since.
- Outcomes smoke test scope (filed 05-27, gated on a CIO synthesis that would have landed ~05-31) — gate window closed 10 weeks ago with no follow-up.
- Discovered-work tiered "buried" bar concur, MEM-975 Week-2 slot, memory pin draft on discovered-work discipline (all filed 05-27) — the memory pin was never created (checked the live memory index directly — no `feedback_discovered_work*` entry exists); MEM-975's Week 2 window (~06-01) is long past.
- Discovered-work weekly sweep cadence (last ran 06-12, "Next: Fri 6/19") — never continued past that one entry.
- methodology-34 refresh review, PDR-005 line-376 MCPB stale ref, §M5 PoC line-128 sharpen, Attention Dashboard v0.2 co-shape — all filed early-to-mid June against a PDR-005/v18 process that PDR-006's 2026-07-31 ratification has since moved past.
- Duty-cycle-on-Model-A emeritus handoff (filed 05-31) — the migration it describes completed long ago; Model A is now the documented default on Amber (CLAUDE.md, 2026-07-25).
