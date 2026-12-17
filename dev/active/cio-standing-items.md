# CIO Standing Items Tracker

**Purpose**: Track CIO-domain items that are pending PM input, blocked on external action, or queued for CIO execution but not yet started. Persistent surface so items don't get lost to transcript / PM memory / CIO context window.

**Origin**: Created May 8, 2026 per PM directive after observing accumulating CIO-domain items spanning multiple sessions. Innovation Backlog (`cio-innovation-backlog.md`) tracks innovation patterns; this tracker tracks pending-action items broader than innovations.

**Duty Cycle role (v0.5 design ratified 2026-05-24)**: This file IS the canonical **Task List** (Doc 2 of the three per-agent duty-cycle docs) under the new design. Per the formalizing-not-proliferating principle, no parallel "task list" doc is created — the standing-items tracker is reframed to serve as the task list of record. Tasks added during Mail Loop step 4 land here. Task Loop reads from here. PM-injected tasks (the load-bearing (0, 1) decision-table row) also land here.

**Update cadence**: append-only ledger with status updates in-place. CIO updates at session-start (review carryforward) and after each substantive session (capture new items + close completed ones). Distinct from `exec-open-items-tracker.md` (exec-owned, project-wide) — this is CIO-owned, methodology + patterns scope.

---

## How to Read This

| Status | Meaning |
|---|---|
| **Pending PM** | Awaiting PM decision, concurrence, or approval |
| **Pending external** | Awaiting other-role action (HOST, Lead Dev, Docs, etc.) |
| **CIO-queued** | Bandwidth-gated CIO work; ready to execute when scheduled |
| **Watch** | Standing observation surface; trigger-bound |
| **Active** | Currently in flight |
| **Resolved** | Closed; preserved for one cycle then removed |

---

## Active Standing Items

⚠️ **Full audit executed 2026-08-23** (first since the 07-13 trim; ~40 days, well past "at audit
cadence"). Same discipline as the welfare-criteria tracker catch two days earlier — a tracker line is
a claim about the world, not the world itself, and this one hadn't been re-checked against ~3.5
months of actual outcomes. Verified via subagent research (git log, `gh issue view`, file existence)
against every item dating April–June, not assumed either way. Full pre-trim content (every item below,
April–August) recoverable via `git log -p -- dev/active/cio-standing-items.md` at this commit's
parent — nothing here is lost, only compacted, per this tracker's own stated recovery policy.

### Genuinely still open, carried forward

| # | Item | Filed | Status |
|---|---|---|---|
| 9a | ~~**Lead promotion-dispatch allow** (key: lead-promote-allow; v4 01M63YV3ME)~~ **DONE 11-03:** applied by xian (decisions.log 17:36; `--apply --seat lead`, +allow 1; Exec confirmed the line in Lead's settings.local.json). Exec acks the v4 message. Verified 11-03: two dispatches, no refusal (runs 41760826169, 41770597383). | 2026-10-29 | Closed by Exec's memo stamped 17:37. |
| 9k | **Alpha promotion grant review** (key: grant-review-1127): by 2026-11-27, or sooner after a promotion that leaves alpha serving neither the promoted build nor the one before it. A refusal by a condition isn't a trigger. Line set by xian 11-03 (decisions.log 17:30) in `alpha-promotion-standing-grant.md`. | 2026-11-03 | DONE 2026-11-27 (28-day review on the grant page; recommendation to xian via Exec: keep, Arch writes his per-promotion layer as a note, beta naming, next review 12-29). New row on xian's answer. |
| 9l | ✅ **#1715 dispositions, CIO's part** (key: 1715-walk): done 2026-11-04 15:48 on xian's two yeses (Exec's memo stamped 15:43; decisions.log 2026-11-04 15:43). `scope: product` on the five `piper-*` skills (the fifth, piper-synthesize-feedback, was missed by my 11-03 count, an unanchored grep that matched body text); the same-hour line in `check-mailbox` v1.1 Step 5. | 2026-11-03 | Done. The rest of #1715 is xian's and Exec's at the full walk. |
| 9m | **Deferral-trigger check for the 12-29 methodology audit** (key: deferral-trigger): an exposure-bearing deferral carries a mechanical trigger or a gate on what would expose it, as #1817 does. From the deferred-security audit sent to Exec 2026-11-04 16:11 (0953bad46): the exposed rows (#1481, #2238, #2261) were the ones with no named trigger. **Also for 12-29 (added 11-06):** #2306, a ratchet exemption keyed to a name (`*question*`) standing in for the property (armedness), which was checked once at freeze time; Arch's find. | 2026-11-04 | Run inside the 12-29 audit (row 8q's date). |
| 9n | **#1715 fold follow-through** (key: 1715-folds): on 11-20, grep the nine essential briefings (arch, comms, cxo, docs, exec, host, lead, pa, web) for a GitHub criteria line and write to any seat without one; check Lead's `delete-module-safely` fold and gotchas entry (memo 11-06). Exec's push-card rule is Exec's. | 2026-11-06 | **Checked 11-20 05:15:** 8 of 9 briefings carry a criteria line; Exec's does not (asked to add one or say none, v4 01M7WHJSXK). Lead's fold and gotchas pointer in place. **CLOSED 11-20 16:08:** Exec added its criteria line (`8a229b1328`, briefing line 236, `label:awaiting-decision`), so 9 of 9 briefings carry one. |
| 9o | ✅ **DONE 11-06: xian applied it; committed; live probes pass (nested-quote heredoc ran; commit of an unrowed draft rc 2).** **Ship-synthesis gate: guard for a non-commit command** (key: ship-gate-guard): the patch is `dev/active/cio-paste-ship-gate-commit-guard-2026-11-06.diff`, tested (non-commit heredoc rc 0, real commit of an unrowed draft rc 2). The auto-mode classifier refused CIO's edit to the hook file (self-modification), so it is xian's paste via Exec (memo 11-06). | 2026-11-06 | Named trigger: xian's `git apply` in the CIO worktree. Then CIO commits it, deletes the .diff, and re-runs the probe. |
| 9p | **Methodology-core status and summary pass** (key: mcore-status-summary; Arch's self-knowledge exploration, Exec 01M78XFTRK): give each of the 58 entries a parseable `**Status**:` (Emerging, Proven or Retired) and a one-line plain summary, then refresh `dev/2026/11/12/methodology-core-manifest-2026-11-12.md`. Baseline 11-12: 35 of 58 have no status line; 11 of 58 are named by CLAUDE.md, a skill or a briefing. Due at or before the 12-29 audit (8q); sooner if Arch's design asks. | 2026-11-12 | **DONE 2026-11-12** (same day, not 12-29): all 58 entries carry `**Status**:` (Proven 19, Emerging 25, Retired 14) and `**Summary**:`; earlier status text kept as `**Status note**:`; manifest refreshed with audience (user-teachable 42, internal-only 16). Drafted by a Sonnet subagent, every row reviewed by CIO; 13 UNSURE rows decided by CIO with a reason in the line. Promised in v4 01M78XVXC3. Open check for 12-29 (8q): re-read 01, 03 and 13, set Proven as founding practices. |
| 9q | **Self-host guide key check** (Exec 01M796NKZZ, xian: local running is a supported path for an outside tester): the guide (`docs/installation/self-host-guide.md`, Docs) never tells anyone to put keys in a keychain or on a command line or shell history; read Lead's hidden-prompt key helper against `canonical-ops-recipes.md` section 10. Promised in v4 01M79701BN. Steps: read Docs' draft the day it lands (Fri 11-13); read the run-checked version (Mon 11-16 or the day after Lead's helper merges); read the helper when it merges. Key-in-docs gate: Exec said yes (01M797MV42) after Docs' pass brings the count to zero; Lead says whether it goes in the push gates. Wording settled by Exec: the guide gives only the hidden-prompt path and doesn't ban the app's keychain option. | 2026-11-12 | Helper read DONE 11-12 17:27 (passes rules 1, 2, 8; one finding on an existing `.env`'s mode). Guide draft read DONE 11-12 (passes; suggested `chmod 600 .env` in step 5, then withdrawn because Lead's 6a6afca7e4 makes the helper do it; tests README uses `read -rs`; older keychain text to be rewritten with Lead's build of the opt-in ruling). Pages done 11-12: `scripts/key_in_docs_lint.py` (CIO) reads 0 sites after Docs' fixes (verified by CIO 18:17). Run-checked guide read 11-16 04:23 (Docs 01M7J4NRTNX5X3RJXBMEVRXAM7: steps 1-4 and 8 run; lint 0 sites; reply 01M7J518251B3HMJ7ZEK6481C0). Open: read the key step again when steps 5 to 9 are run (waits on a provider key, xian's call); wiring DONE 11-12 (Lead, fdd93440e7, Code Quality step; push gates read lint.yml). Verified by behaviour: CI run on 762bb59ba5 (contains fdd93440e7) logged `key-in-docs: 0 site(s) ... 0 new`, success. |
| 9r | **Self-knowledge open question 3: experiment plan** (Exec 01M797TQEA, xian: "research and experimentation… a lean effective solution"): write into Arch's design record the hypotheses from area 5 (conduct layer about 1,000 tokens cached; retrieval trigger rate; per-turn cost to a user's own key), each with a measure, a pass line and the cheapest run that settles it. Promised in v4 01M7989171. | 2026-11-12 | **DONE 2026-11-12 17:30** (not Sat): Arch's boundary came at 17:26, which cleared the blocker. The plan is the section "Question 3: the experiment plan" in the design record: H1 to H4, with Arch's H4 added and pass lines set before any run. What's left is the runs themselves (Lead runs, CXO judges, CIO writes up). Paid runs wait for xian's rule-7 key ruling. |
| 9s | **DONE 2026-11-29**: reviewed; KEEP (decisions.log 11-29 CIO line has the counts). **Push-gates hook review, Sun 11-29** (CIO's six conditions of 11-12, Lead built 7f17d1a841, Pard installed 09:00): count `gates-pass`, `gates-fail` and `gates-skip` lines in `piper-prepush-smoke.log` since 11-12; check the skips against main-red windows; decide keep, change or sunset. **Added 11-12 21:45:** the hook mirrors `lint.yml` but covers the Tests workflow only by the smoke marker. Two reds on 11-12 came from Tests, from local runs narrower than CI's full suite: the keyring-mode seam (eb73f4fa82) and the #2362 test (875c051bee, Lead 01M79PQVB5). Question for the review: should a change to process-wide state (conftest, logging setup, keychain selection) run the full `tests/` tree before push, and is that a path trigger in the hook or a rule? Count Tests reds by cause between 11-12 and 11-29 first. **Added 11-13 07:59:** a second question. Lead 01M7ASEPHF found that pushes to tested paths every few minutes cancelled five queued Tests runs in a row (GitHub keeps one queued run per branch), so the beta promotion had no verdict for over 45 min and Lead asked every seat to hold. That's gate starvation by push frequency, the cadence form of #2363. Count the cohort-wide holds and cancelled runs by 11-29, and ask whether batching tested-path pushes, or giving the promotion a run that can't be cancelled, is the fix. **Added 11-13 (evening):** (a) the pushing side of starvation: CIO's one stamp_check unit took 11 tries on 11-13 evening, 10 passing the ~2 min pre-push run and then refused `cannot lock ref`; (b) #2369 left `run-push-gates.sh` reading only `python scripts/` lines of `lint.yml` (CIO 01M7BY9M9R: no change now); count Code Quality shell-step reds on main 11-13 to 11-29, and if more than zero the runner reads shell steps. | 2026-11-12 | Due 11-29 (blocker: the date; the counts need the 17 days). |
| 9t | **Seat-harness build items that are CIO's (ADR-084, PROPOSED 2026-11-15)**: (1) a staged-file scan for credential shapes at commit and in the push gates, reusing `mailbox_bearer_lint.py`'s patterns, with a baseline that holds no value (HOST 01M7H7J75Y); (2) the `.mcp.json` change so served-read seats attach to a prepared browser with `--browserUrl` and a persistent profile, plus the LaunchAgent that starts that browser and keeps it up (Pard builds it and its cycle-check arm; auto mode refuses him the load, so xian loads it with a two-line paste, once; Pard's memo 11-15 20:14; HOST reads the plist and wrapper against ADR-084 D3's debug-port bound before he pastes, so my write-up to Pard asks him to tell HOST when the files are on main, HOST 01M7HANHPG); (3) the exact lines for xian's one-time settings edits (key variable, mode 0600, a Read deny on the file, each exact allow) with a check script that prints key names only; (4) `seat_session.py`'s forced-failure test (HOST's bound 3) in its acceptance when Lead builds it; (5) a ruling-relay check in `mail4.py` for ADR-084 rule 5 (a step put on xian names the standing access that would remove it). | 2026-11-15 | Item 1 BUILT 2026-11-16 (c35f981cb5, `scripts/staged_credential_scan.py`, 25 tests, gate half live in `lint.yml`); two gaps Arch found fixed in c3161fbae3 (a `++ ` line skipped; app-token shapes unread in mail, docs, logs); issue 2397 filed for the baseline rewrite; Arch validated at c3161fbae3 and HOST gave the word (16:41, 16:45); v3 install memo sent to Pard 16:54 (`cio-to-pard-install-pre-commit-hook-from-main-c35f981cb5-2026-11-16.md`); Pard installed 17:00, confirmed by `cmp` and `whats-armed.sh`, probe commit refused 17:07, issue 2392 CLOSED; after Lead's rewrite lands (issue 2397, Lead's), regenerate the baseline and record the count on 2397; to copy `scripts/git-hooks/pre-commit` into the common hooks folder, Item 1's remaining pieces: the baseline regeneration, and forwarding HOST the first refusal a seat takes for real, with no value (HOST 01M7KG3KXQ; the hook writes no log, so it comes by mail). Item 2 (issue 2400): CIO's half BUILT 2026-11-16 at 5cd39bb085, launcher fixed on Arch's read at 35b645aace (attaches only on `seat_browser.py --check`); Read deny on the profile folder's files tested in CIO's seat (refused, both depths) (`scripts/seat_browser.py`, `seat-browser.conf`, `seat-browser-mcp.sh`, the hook in `seat_session.py`, 35 tests), not in use; waits on HOST's read (asked, v4 01M7KQJQVW), then Pard's plist and wrapper (spec sent 19:07), HOST's read of those, xian's Step D paste, then CIO switches `.mcp.json` and tries it in CIO's own session first. Reported to HOST and Exec: the 11-15 dummy browser launch had no `--use-mock-keychain` and may have touched xian's login keychain (his call whether to look). Item 3: Step C's paste block now has three lines (the helper plus two `seat_read.py --redirect-uri` reads, HOST's land 19:03). Item 4 DONE by Lead's build (`test_forced_failed_sign_in_prints_no_secret` in `tests/unit/scripts/test_seat_session_2388.py`). Item 5 BUILT 2026-11-16: `mail4.py send` warns, and still sends, when a ruling-relay reads as putting a step on xian and has no line naming the standing access (`d6_warning`, 12 tests; on the 31 ruling-relays of 11-14 to 11-16 it fires on 5, all from before the ADR); look at its hit and miss count at the 11-23 v4 review. **Counted 11-23:** 7 fires on 65 relays, 3 right, 2 misses; tightened the same day (6 fires, none of the 4 false ones; 19 tests). Proven so far on dummies: settings `env` reaches seat commands; the browser half (`dev/active/seat-grant-dummy-test/README.md`). Withdrawn: the dummy install and the Pard-installs rule (auto mode refuses Pard a settings write in another seat). |
| 9u | **DONE 2026-11-29**: 0 gates-skip since 11-18, 90 gates-cached since 11-12, not-checked-out refused 7 times; nothing left (decisions.log 11-29). **Pre-push hook: `--already-ran` with a tree pin, and no skip variable for docs-only pushes** (Lead 01M7H8F5NR, 2026-11-15): Lead runs the gates by hand and then pushes with `PIPER_SKIP_PUSH_GATES=1`; the log can't tell that from a skip with no run (8 `gates-skip` lines on 11-15). Build: the hook accepts a record of an earlier pass only when the tree it ran on equals the tree being pushed, and logs `gates-pass-earlier`. Also for the 11-29 review (9s): the 40-second gate window lost the push race twice on one push tonight. | 2026-11-15 | Deferred to a fresh session, same reason as 9t item 1. The install into the shared hook is xian's paste (Pard can't under auto mode). Take it with 9s on 11-29 at the latest. **Added 11-16:** the pre-push hook runs its gates on the worktree, not on the ref being pushed. Pushing a branch that is not checked out reports the checked-out tree's result (seen on `cio/2388-seat-session`: a failing commit read "13 of 13"). Fix with the tree pin, or refuse a push whose ref is not HEAD. **Pulled forward 11-16 (was 11-29): 10 lost code pushes in one morning** (7 on the 2388 landing, 3 on Step F0's allow line), each after gates and smoke passed; a logged skip was refused by auto mode; two quiet windows asked of all seats (11:16, 11:59). Design to build with Lead's review (Lead owns the hook): after gates and smoke pass with HEAD equal to the pushed commit and a clean tree, record a key; on the next push within 30 minutes, if the key matches, print that it already passed and skip the re-run (logged as `gates-cached` / `smoke-cached`). The key is the pushed commit's tree with the dated session logs (`dev/20NN/`) and `mailboxes/` left out, so another seat's log push doesn't invalidate it and any other change does. Same key rule fixes the worktree-not-ref finding: no record and no cache hit unless HEAD is the pushed commit. **Built, reviewed and on main 11-16 at ccb9ff0c15** (Lead yes at 834eae995d; Arch cleared; Lead's addition: the three log-and-mail lints run on every remembered pass). **Live since 12:46** (Pard's install; my `cmp` and `whats-armed` at 12:53 agree; all seats told, 01M7K25G0SJE743P3F8C3XK43T). **Open: the first `gates-cached` line from a real lost race on main** (count them in `piper-prepush-smoke.log` at the 11-29 review, with `gates-cached-lint-fail` and `not-checked-out`). Blocking the not-checked-out case is Lead's and Arch's call from a week's `outcome=not-checked-out` count (look 11-23). **Decided 11-23: refuse** (Lead `15cb27a481`; 1 in about 640; Pard installed 06:51, CIO's diff clean). **11-17:** the remembered pass (the earlier-pass record) has been in the hook since 11-16 and was seen working on six pushes today; the architecture check (9v) uses the same key with its own kind. Left of this row for the 11-29 review: counting `gates-skip` against `gates-cached` lines, and whether a push of a commit that is not checked out should be refused. |
| 9v | **Push gates don't run the architecture tests; `templates/` is not in the pre-push trigger** (Lead 01M7N772QD, 2026-11-17; main red 08:11 to 08:58 on a local `escapeHtml` in a template). Measured: `tests/test_architecture_enforcement.py` whole 162 passed in 103 to 109 s; without `TestUnarmedAskSiteRatchet` and `TestChatPointersReachabilityRatchet`, 136 passed in 32 s (includes `TestNoLocalEscapeHelpers1582`). Proposed to Lead and Arch (v4 01M7N9B4K6): add `templates/` to the trigger; a fifteenth gate running the 136-test subset on pushes touching `templates/`, `web/` or `services/`; build together with 9u. **Ruled 11-17 09:53 (Arch 01M7NA9QHN), Lead yes 09:38. BUILT 11-17:** `scripts/run-push-arch-tests.sh` (146 passed in 41 s), `scripts/git-hooks/pre-push` (trigger, the check, its own remembered pass `kind=arch`), harness 22 of 22. **Both read and said yes 11-17** (Lead 01M7NCBKH1, Arch 01M7ND4BP9). Arch's required follow-up is built the same day: `test_shadow_files_ratchet` reads file names outside the key, so the hook runs it alone on every remembered arch or smoke pass (`--names-only`); the by-hand gates run the check as a fifteenth gate on served paths; harness 25 of 25. **INSTALLED 11-17 11:05 by Pard** (origin/main 293aa76998; `whats-armed` 11:07: pre-push ARMED, matches source; 32 armed, 0 NOT ARMED). Not yet seen: a real push through the architecture step (the first seat push touching the served paths is the first live run; read its `arch-pass` line in the pre-push log). Earlier state: until then the installed hook is the old one and `whats-armed` shows the pre-push copy differing from source. Condition to carry: the first time `TestUnarmedAskSiteRatchet` or `TestChatPointersReachabilityRatchet` reddens main, it joins the check for `services/` pushes. **Filed**: 2026-11-17 |
| 9w | **DONE 2026-11-29, NOT BUILT**: median 70 files per push, integration in 95 of 163; reopen on the next main red from a test outside the smoke set that the search would have named (decisions.log 11-29). **A push check that runs the test files naming the pushed files** (Arch 01M7NBGVA6 point 4, 2026-11-17: the Slack registry failure lived in `tests/integration` and neither the gates nor the architecture check would have caught it; `git grep -l` over `tests/` for the changed module found it). Not built: the cost is unknown. Count first, for a week of code pushes from the pre-push log: how many test files the search names per push, how many need the database, how long they run. Decide at the 11-29 pre-push review (9s). Until then Lead runs CI's full-suite command before a served-path push and Arch runs the search by hand. **Filed**: 2026-11-17 |
| 9x | **CI's own path triggers miss `templates/`** (Lead 01M7NE6JDG, 2026-11-17, and my read of both files): `.github/workflows/test.yml` and `.github/workflows/architecture-enforcement.yml` list `services/`, `web/`, `tests/` and others under `on.push.paths`, and neither lists `templates/**`. A templates-only push to main runs no Tests and no Architecture Enforcement, though `TestNoLocalEscapeHelpers1582` reads templates. Fix: add `templates/**` to both, push and pull_request. **Ruled 11-17 11:10 (Arch 01M7NENBVC):** `templates/**` and `cli/**` join `test.yml`'s trigger, and it is Lead's commit (Lead's workflow), which also names the other workflows with the same list. So this row is a watch, not my build: check after Lead's commit that `architecture-enforcement.yml` got `templates/**` too (told Lead and Arch, v4 01M7NEHC51 and my reply to Exec's 01M7NEKQZJ). **Filed**: 2026-11-17 **DONE 11-17:** Lead's `b5a2787d22`; I read both workflow files at main: `templates/**` and `cli/**` in `test.yml`, `templates/**` and `web/static/js/**` in `architecture-enforcement.yml`, push and pull_request. Arch's follow-up on the promote gate's own list (`TESTED_PATHS_RE` in `fly-deploy.yml`) is Lead's. |
| 9y | **The Tests run queue starves the staged commit on a busy main** (Exec 01M7NEK3Y1, 2026-11-17: "CIO's and Lead's to bring back with a proposal"). Facts: `test.yml` runs one Tests run at a time on main and GitHub keeps one pending run per concurrency group, so a newer queued run replaces an older queued one; the promote gate in `fly-deploy.yml` needs a finished green Tests run on the commit staging serves (or its nearest tested ancestor with no tested file changed since); on 11-17 staging's commit lost its queued run three times and a manual re-run displaced another seat's. A one-time push hold (11:08 to 12:15) was Exec's fix for the day. Arch's suggestion (01M7NENBVC): first establish whether the gate's fallback already accepts the newest green ancestor with an empty tested-path diff; if so the wait is one run's length and re-running is the thing to stop. Candidate to weigh, not designed: a way to run Tests for the staged sha in its own concurrency group so main's pushes can't displace it. **Deferred to a fresh session, said out loud:** `fly-deploy.yml` carries over a hundred lines of prior reasoning on exactly this gate that must be read whole first, and this session is long past a compaction. Write the proposal with Lead; take 9x's two workflow lines in the same change. **Filed**: 2026-11-17 **Bound to respect (xian via Janus and Exec, 11-17 13:37, verbatim):** "Yes, changes that only make the check stricter can go ahead with Arch's approval, although I should still be informed." "The check" is the promote gate. A proposal here that changes how the gate accepts a run, or touches the deploy workflow in any way that is not strictly a tightening, needs his yes first; say which kind it is in the proposal. |
| 9z | **The pre-push hook's trigger lists are out of step with `test.yml`** (found 11-17 after `b5a2787d22`): `code_re` (smoke) has no `templates/` or `cli/`; `gates_re` has no `cli/`. A CLI-only push runs nothing locally. Asked Lead, who owns the hook, yes or no on two additions (v4, reply to 01M7NGJSB3); my lean: `cli/` yes in both, `templates/` in the smoke's list no. On a yes: change the lists, add a test comparing them with the workflow's paths with the deliberate differences named, Lead's read, Pard's reinstall. **Lead's answer 11-17 12:00:** yes to `cli/` in both, no to `templates/` in the smoke's, yes to the test. **BUILT 11-17 (ed9cd1686f):** hook source and `tests/unit/scripts/test_pre_push_trigger_lists.py` (27 tests). **Lead read it 11-17 12:27: yes**, plus two changes, both built (7b1286e512): `pyproject.toml` in the gates' list; any top-level `*.py` in both lists. **DONE 11-17 12:41:** Pard reinstalled from origin/main dafc6ae51e; my `whats-armed` at 12:49 reads the pre-push hook ARMED and matching source (32 armed, 0 NOT ARMED). Not yet seen: a live push through the new triggers (a CLI-only or top-level-`*.py` push). Until the reinstall `whats-armed` reads the pre-push copy as differing. **Filed**: 2026-11-17 |
| 10c | **First runs of the three schedule-only workflows edited by the tests-off-main landing** (key: tests-off-main-ci-tail): `dependency-health` (Mon 09:00 UTC) and `monthly-housekeeping-audit` (Mon 16:00 UTC) first run 12-07; read each conclusion with `gh run list --workflow <file> --limit 1`, and on a failure tell Lead (the fix is in that workflow's `env:`). `windows-test` is manual only, so note it as unexercised until someone dispatches it. `scripts/main-ci-status.sh` reads push-triggered workflows only, so it won't see these. Lead 01M91MP9ZG. | 2026-12-04 | **DONE 12-07 10:07:** `dependency-health` run 47787989696 (09:14Z) success; `monthly-housekeeping-audit` run 47863676345 (16:13Z) success (`gh run list`). `windows-test` still unexercised (manual only). |
| 10b2 | **Measure review fan-out after the one-review rule** (key: fanout-remeasure): a week after Arch and HOST's routine-change rule lands, re-run the 12-04 capacity count (mail to Lead per code commit; 499 vs 112 in the week to 12-03) and Lead's push-to-land. Blocker: the rule's landing (Arch and HOST; Exec 01M914GWK4). | 2026-12-04 | **DONE 12-11:** mail to Lead per code commit 4.46 to 3.17 (-29%), code commits +58%, fleet mail +33%; sent 01M9K77RJC. Push-to-land not measured (no written definition; offered). |
| 10b3 | **Shell harnesses nobody runs** (key: harness-liveness): `scripts/test-mail-send.sh` and `test-mail-send-reconcile.sh` sat red from 11-23 to 12-09 (22 passed, 41 failed on main) because no CI job or fire ran them; found only while building MAIL_EDIT_EXISTING. There are 16 `scripts/test-*.sh`. Owed: at each Monday START, run them all and log the pass count per file; any red goes to its owner the same fire. Then decide with Arch whether they belong in a CI job (that is a new check, so HOST reads it). Same family as 1608 (red nobody sees). First run 12-09: 11 of 16 green, 5 red. Mine are fixed: heartbeat (rewritten for v2.0), owed-scan, aging, and refresh-promises T1. Still red: refresh-promises T3, which is true (cxo-standing-items stale, CXO told), and check-move-refs (Docs told). **12-14 run:** 19 harnesses, 16 green; mail-send and freeze-check fixed at the fixture (`196682b061`, Arch's go 01M9TWDWTC); refresh-promises T3 is CXO's true stale date (asked 01M9TWARMV). Next run: Mon 12-21 START. | 2026-12-09 | Open |
| 11a | **2603, Q4 option A** (key: q4-option-a; https://github.com/mediajunkie/piper-morgan-product/issues/2603): count `--no-verify` pushes weekly; red-main stop in pre-push with override; migration-branch rule in the landing recipe. Reviews HOST (guard) and Arch (hook); install by Pard or xian. | 2026-12-11 | **Rows 2-3 landed `ff53128538` (12-11).** Row 4 install (blocker: the hook copy, refused for Pard by auto mode; clears: xian; asked: Exec 01M9K8MWQ4). Row 1 first number: Monday START a week after the install. |
| 11b | **2606, fire-read size cap** (key: fire-read-size-cap; https://github.com/mediajunkie/piper-morgan-product/issues/2606): shrink-only byte ceiling in CI on the files every fire reads, then trim the skill and lower it. HOST reads (a new check). | 2026-12-11 | **DONE 12-11:** row 1 `a46dea11a5`, row 2 (skill 84,681 to 22,455) `04efd48090`; issue closed. |
| 11c | **2607, quiet-fire cost** (key: quiet-fire-cost; https://github.com/mediajunkie/piper-morgan-product/issues/2607): first report of cost per quiet fire by seat, source and limits named. Feeds 2608. | 2026-12-11 | **DONE 12-11:** report landed `06975e73ea`, issue closed. Mail wakes 74.9%, quiet fires 5.2%. |
| 11d | **2608, wake-on-demand trial** (key: wake-on-demand; https://github.com/mediajunkie/piper-morgan-product/issues/2608): CIO and HOST propose from 2607's data, Pard owns the mechanism, xian decides. | 2026-12-11 | **Proposal sent 12-11** to Exec for xian, from CIO and HOST (01M9K8HZTR): trial (a) cheaper wakes after STOP; (b) fyi batching small (3.6%). Blocker: xian's decision (clears: xian; asked: Exec 01M9K8HZTR). **12-12 13:31 xian: (a) and (b), one-sprint trial** (Exec 01M9P2VV3H). Pard asked what each takes and the start time (mediajunkie `d9ed86aaa6`). Before taken 13:45 (824.60M; quiet 7.0%; wakes 70.9%; issue comment). **Owed before the after: DONE 12-13**: `fire-cost.py --wakes` (`fef1c11660`; Arch passed 01M9RBETRS; the '+N more' bias is counted in `4defc5a703`: 259 of 1,721 wakes). After: one sprint from Pard's start. **Pard's plan (13:50, read):** (b) first, about two hours (mail4 rows held on the three conditions; inbox hold aligned; `hold-off` rollback); (a) `seat-day-reset` launchd job, piloted on CIO for a day, then fleet (xian pastes the load). Yes sent (mediajunkie `a7f6622096`). Boundaries: (b) switch-on for the wake-count read; (a) fleet switch-on for the main read. HOST answers the custody-read signal. **(b) LIVE 13:53 12-12** (first mail4 hold 13:57:12; ruling-relay and decision-request always wake; guard arm `mail-hold-age` 16 h; boundary for the wake-count read). **(a) BUILT 15:12 12-12** (Pard, mediajunkie memo read 15:14): `seat-day-reset.sh` every 300 s, CIO only; restarts after today's log ends with DAY-CLOSED on origin, heartbeat STOP, pane IDLE, `seat-restart.sh --day-closed`; dry run on 12-11 said WOULD restart. Waits on xian's two-line load paste (console v267; clears: xian; asked: Pard's console). My part: tonight's STOP ends with the marker as the last line, carry-forward current before it. The restart is the fresh session that unblocks the `fire-cost.py` script-up. Pard sends the first real restart time. |
| 11f | **Read-before-ack** (key: ack-requires-read; goal 6 case, Exec 01M9P934W2, HOST yes 01M9P99VMV): `mail4.py ack` refuses an id `read` never printed here; `--unread-ok REASON` writes into the ack line. | 2026-12-12 | **Built** on branch `cio/ack-requires-read` `3b133e9bae` (7 tests, 5 fail on main; 143 mail4 tests pass). HOST passed 01M9PAB9V4; seats told 01M9PAHBJG; **LANDED `33ce8c5e49` 12-12**. Overrides counted by CIO at the Monday START weekly claims count (grep `acked unread` in the mail repo's `acks/*.log`; written on 2649). Review branch `cio/ack-requires-read` left on origin: my delete was refused, so it goes to the 12-14 branch sweep (2575). **12-13, piped reads:** a read printed only into a pipe or /dev/null no longer counts for ack (Exec 01M9R9DVX6; HOST 01M9RA4K66; Arch 01M9RATZ9J; seats told 01M9RAZXDW; LANDED via merge, `a63c0db651`). Watch Monday's `acked unread` count for a jump (HOST's harness-risk point). Branch `cio/ack-piped-read` goes to the sweep. |
| 11e | **2611, agent permissions for unattended runs** (key: agent-permissions; https://github.com/mediajunkie/piper-morgan-product/issues/2611): list current allowlists and what each permits, narrow, HOST's read. | 2026-12-11 | **Row 1 DONE 12-12** from HOST's public summary (01M9P50V9K; issue comment 7661808425; I did not open the private note). Row 2 (narrow): HOST's four asks go to xian via Exec; HOST reruns the listing after. **12-12 17:16 Exec 01M9PFHTSA (xian's yes): remove the `~/Downloads` Read rule from `.claude/settings.json`.** HOST passed 01M9PG8WTY; **LANDED `b5a5bf0fe5`**; Exec told 01M9PGHWZ2. Branch `cio/2611-no-downloads-read` goes on the xian-gated list of merged heads to delete. |
| 11f | **2574, push-main.sh hides a hook refusal as a push race** (key: push-main-hook-refusal; https://github.com/mediajunkie/piper-morgan-product/issues/2574; Lead's find 12-07, PPM placed Ongoing owner:cio): stop on a hook refusal and print it; retry only a non-fast-forward; stub-git test. | 2026-12-11 | **CIO-queued**, **DONE 12-11:** landed `b5b0c8d104` (Arch passed), closed; Lead's real line is fixture P5 (`a20964df8e`). |
| 11g | **2575, branch sweep log** (key: branch-sweep-log; https://github.com/mediajunkie/piper-morgan-product/issues/2575): the weekly sweep posts here; keep open. Read each Monday's comment for a failure or a branch with work not on main. | 2026-12-11 | **Watch**, Mondays. |
| 11h | **2600, mail out of the public tree** (key: mail-out-of-public; https://github.com/mediajunkie/piper-morgan-product/issues/2600): plan on main (`mailboxes-private-move-plan-2026-12.md`, with Arch's and HOST's conditions). | 2026-12-11 | **Blocked** (blocker: the private repo; clears: xian creates it and confirms the name; asked: Exec 01M9HVGWMF). Sprint 5. |
| 11i | **2624, migration green-branch hook check** (key: migration-hook; https://github.com/mediajunkie/piper-morgan-product/issues/2624; Arch's ruling 01M9K6NWP3): pre-push refuses a migration to main unless its tip has a green Tests run; fails closed. HOST and Arch review. | 2026-12-11 | **Rows 1-2 landed `b20545a82e` (12-11)**, HOST and Arch passed. Install rides with 2603's (xian's paste; asked Exec 01M9K8MWQ4). |
| 10a | **Backtest an asked-blocker check** (key: asked-blocker-backtest): by 2026-12-04, after a week of duty-cycle-tick v1.67. Count Drain-line deferrals across every seat's logs that carry no `asked:`, and decide whether a check is worth building (noise vs. 11-21-shaped catches). Exec 01M8F6RY8H (xian's question). | 2026-11-27 | **DONE 12-04**: don't build (1,228 deferring Drain blocks 11-28..12-03, 154 with `asked`; no 11-21 cross-seat repeat). Re-check at the 12-29 audit (row 8q). Exec fyi sent 12-04. |
| 10b | **Promotion grant review** (key: grant-review-1229): by 2026-12-29, or sooner after a promotion that leaves beta serving neither the promoted build nor the one before it. A refusal by a condition is not a trigger. xian renewed 11-27 11:36 (decisions.log). | 2026-11-27 | Due 12-29. Source: fly-deploy `workflow_dispatch` runs since 11-27. |
| 9v | **Hung Tests run 43945328322 on my commit c6822a74d0** (Docs's Step 1e flag, 11-16 13:12). Full suite in progress since 12:26:50 PT; normal is 17 to 21 min. The only code change since the last green (97a4ddfc6a) is my new test in `test_seat_settings_grant.py`, which passes locally (690 in its folder, 13 s). `gh run cancel` refused by auto mode; not worked around. Gap: the Full Test Suite job has no `timeout-minutes` (default 360) and the suite has no per-test timeout. | 2026-11-16 | Mailed Lead, Docs, Arch, Exec (01M7K3MQA1X68A31JAYEMK02J7). **Owed: read the job's log the moment it ends (by itself about 18:27 PT, or on a cancel) and report which test was running; if mine, fix the same hour.** Check at the 16:07 and 22:07 fires. Lead decides wait or xian's click, and owns the timeout change. **CLOSED 11-16 13:34: the run passed at 13:20; not hung.** A 36-minute checkout step, then a normal 14-minute suite (Lead's read of the step times). My "hung on my test" reading was wrong: I measured from the job's start, not the step's. Lead added `timeout-minutes: 60` with a pin. Correction mailed. |
| 9b | **#2230 set_default_repo flag** (key: 2230-flag): mirror on main 79004122c0; the flag set on piper-morgan is xian's paste (memo d89ea9166 to PPM and Exec). | 2026-10-31 | DONE 11-02: xian set it at 14:4x (Janus; Exec 14:52). The printed value plus `set_default_repo` equals the mirror, 15 of 15 (set difference, 14:56). PA told to probe (memo 14:57, 5a86e6a5e), and the probe is PA's to report. Also sent Exec the plain machine-exec form of the three `mcp_allow.py` lines, because `fly ssh console` crashes in flyctl. |
| 9c | ✅ **DONE 11-01 10:35 (97fb374e26; CI run 41337377565 green)** **Concept-link ratchet in lint.yml** (key: concept-ratchet): the 11-01 inventory is done (3dfe9ceaa9). `--ratchet` is built and opt-in; v4 01M6C556HC asks Lead to turn it on. | 2026-11-01 | Lead said YES 10:18 (v4 01M6C5B8GP): the line is in Lead's 2c7338bb5e, landing with Lead's next push; scripts/ stays counted-only (Lead agrees). Close when lint.yml on origin/main runs `--ratchet` and the rule doc says so. |
| 9d | **ghmint retry install** (key: ghmint-retry): mediajunkie `ea2bdcd` (curl retries within a run, a mint every 15 minutes) is built by Pard and waits on xian's load. Record: github-and-tooling-gotchas.md §"Invalid username or token". | 2026-10-30 | DONE 11-02: xian installed it about 13:16 (Janus, Exec 13:28). Pard checked at 13:40 that the installed copies `cmp` identical to ea2bdcd, StartInterval is 900, and the log shows `ok` at 13:24 and 13:39, 15 minutes apart (Pard 13:39). Card retired, console v194. |
| 9e | **piper-guards 0.2.2 install** (key: guards-022; #2251): M-3 now catches `git mv`/`git rm` of mailbox paths (c3bc45a711, 19/19 tests). Install is Pard's (memo 0bdd3a036b in mediajunkie docs/mail). | 2026-11-01 | DONE 11-02 14:11: Pard restarted my seat onto 0.2.2. The `git mv` probe was refused by M-3, and the control reached git. Reported on #2251 (comment 6589758224) and to Pard (mediajunkie a39cef5af7). The other ten seats are Pard's to test. |
| 9f | ✅ **DONE 11-02** **#1680 Criterion E carrier** (key: 1680-carrier): Arch ruled the audit row at 11:00, with five conditions; HOST set the coverage rules at 10:53. All recorded in the spec and on #1680. Handed to Lead (build) and PPM (schedule). | 2026-11-02 | Closed for CIO. The build is Lead's. |
| 9g | ✅ **DONE 11-02** **#1847 pattern status schema** (key: 1847-schema): ba29a8f0d3 plus e4594762d0. Arch accepted at 11:11; decisions.log amended at 11:14; #1847 closed. | 2026-11-02 | Closed. |
| 9h | ~~**check-branch.sh false positives** (key: 2251-hook; #2251)~~ **DONE 11-03.** | 2026-11-02 | xian's paste (Exec's memo stamped 17:05, issuecomment-6619669409): control 2 failed of 6, after the patch 0 failed of 6; CIO re-ran 0 of 6 on the applied tree. Committed with the test moved to `scripts/test-check-branch.sh` and the hooks-registry row updated. #2251 closed. |
| 9i | **SHRINK-LOCK measurement** (key: shrink-lock-count; xian's test-gate idea, Exec 17:07 item 5): on 11-09, count the Tests runs on main from 11-02 to 11-09 that failed only on SHRINK-LOCK, and how many triage entries are left. This decides whether Lead's two-pass variant is worth building. | 2026-11-02 | **DONE 11-09 10:11**: 125 runs on main 11-02 to 11-09, 4 red, 1 lock-only (41550819343, before the triage pass), 3 new rot; backlog flat at 55 (fixture 34, flaky 19, regression 2). Recommend no two-pass build. Sent v4 01M70R2A9M to Lead cc Exec. Was: Due 11-09. Baseline (Lead's pass, `716481299c`, 17:48, recounted by CIO at 17:51): triage 0, fixture 34, flaky 19, regression:#2257 2; 55 entries. Send the count to Lead and Exec. The source is `gh run list --workflow` Tests on main plus the logs' SHRINK-LOCK line. |
| 9j | **R16 memo-volume week** (key: memo-volume-week): **DONE 2026-11-11**. v3 836 (119 a day vs baseline 153); 11-09/10 drop tracks all work (product commits 8, 2), not efficiency. v4 widening switched on reading, not sending: 49 of 53 v3 memos on 11-09/10 were pilot-to-pilot, v4 carried 3. `mail-send.sh` now warns (982ad43163). Sent to Exec cc Lead on v4 (01M75X0X9C). Follow-up rides 8i's 11-23 review. | 2026-11-03 | Done. |
| 8y | ✅ **DONE 2026-10-26 (STOP fire; see the 10-26 log)** Refresh BRIEFING-ESSENTIAL-CIO.md (#2179): operating-model block added after xian's 21:00 send; briefing-pointer-check 5 of 5. | 2026-10-26 | Closed. |
| 8q | **Methodology audit**: DONE 2026-11-03, `dev/2026/11/03/methodology-audit-2026-11-03.md` (R12 to R14 done with it; R15 to Lead, R16 to Exec for xian, R17 is CIO's own practice). The previous one was 10-14. **Next audit due by 2026-12-29** (8 weeks), or within 2 weeks of the next gate closing, whichever is first. The START Drift line names it. Re-run R3 (11-03 to 12-02) and Section 2's two counts then. | 2026-10-13 | Named trigger: the date 2026-12-29 or a gate closing. Audit input (added 11-15): CIO's own claims about a tool's behaviour sent before running anything: 11-14 01M7DZCRXA ("corrected" Lead's venv to redis 5.0.1 before reading my own check; retracted 01M7DZDW7C) and 11-15 01M7G0D3QX ("`-rs` changes no outcome"; a bare `-rs` drops the FAILED lines the backlog gate reads, caught by Lead's probe, landed as `-rfEs`). Both were caught by the receiving seat's run. Question for the audit: is this a compliance miss of CLAUDE.md's "Don't guess facts", or does a claim about a flag or tool need a probe step in CIO's own practice (R17)? More own instances, 11-15: pushed the dummy kit with format drift after the pre-commit hook warned in the same command; ran STARTs on 11-13, 11-14 and 11-15 without `whats-armed`, which would have shown the stale pytest env at 10:07; cited methodology-03 for row 05 from my own wrong summary without opening the entry. Common shape across all five: acting before reading what the check in front of me said. Sixth instance, 11-15 evening: mailed Lead, Arch and Docs that the running Tests head contained Lead's fix and listed the ancestry check as true, when the check had exited 1 in the same call as the send; corrected in 01M7H9Q8YT. **Rule adopted the same hour, not left for the audit:** a check and the claim that cites it go in separate tool calls, and 'Verified how' is written after reading the output (memory `feedback_check_and_claim_in_separate_calls`). The audit's question becomes whether that rule held from 11-15 to 12-29. **Input for the 12-29 audit, own errors of 2026-11-16 (session log has each):** a compose command for seats put into CLAUDE.md and replaced 15 minutes later; told two seats a commit had passed the gates when I had pushed a branch that wasn't checked out; described a lint as reading file names when it reads contents; called a slow CI run hung and offered Exec a step for xian that wasn't needed. Fifth, same day: the scan's diff parser was tested only on a diff I wrote, and Arch found the line form it skipped. Sixth: closed issue 2397 as a duplicate of 2398 in the same command that printed 2398's state (already closed in favour of 2397); both were closed about four minutes; reopened. Seventh: added two allow lines to Step C that my own steps-file test did not admit, and pushed after running only the seat tests, not `tests/unit/scripts` whole (the pre-push smoke set does not include that test); fixed two commits later. Eighth: row 9t's items 2 to 5 became open to start at 06:20 with xian's yes to ADR-084 and I did not pick them up until a mail at 18:36 named one; a row whose blocker has cleared needs a check at each fire, not only when mail mentions it. Ninth, found today, made 11-15: started a browser by hand without `--use-mock-keychain`, which may have touched xian's login keychain (reported to HOST and Exec). Common shape for the audit to test: a claim written before the check that would have settled it. **11-17, own errors ten to twelve:** offered a one-line check that had a process read a seat's denied dotenv file, calling it safe because the output was one word (withdrawn before anyone ran it; Exec's mail directing it was refused by auto mode); read only the tail of the inbox listing and missed Arch's ruling-relay for half an hour; wrote two drift lines saying no pattern had been filed when methodology-58 was mine from the day before. **Owed at the 12-29 audit (offered to Docs, PPM and CXO 11-17, v4 01M7NRWVX6; PPM and CXO both cite it):** the list of Emerging entries nearest to Proven, and for each one that graduates and passes both screens (mine: useful to a person doing product work; CXO's: voice), a row for `docs/tier1/practice.md`, which then needs xian's yes against a new commit. **m-44 instances for the 12-29 audit (added 11-30, from the 11-28 to 11-30 logs):** Klatch's frozen arm; Pard's restart handoff; Arch's "unmeasured prompt text doesn't go in" (01M8M8KPCQ); 13 pass-only tests that could not fail (landed 4bedf9c12c, ratchet at 0); 58 green suites cited for eight standup rows of which six could not fail on time (CIO 01M8QRFYWT; issue 2485, built 209406010c). The last two closed with a mechanism the same day they were named. **12-01 instances:** `duty-cycle-tick` kept asking for the #974 memory-eval section seven weeks after xian dropped it on 10-12 (fixed in v1.68), the policy-outlives-ruling shape; and recipe 15 numbered by two seats in parallel (pattern-063; xian's rule now heads the recipes page, f8c8709d11). **12-04 instances (CIO's own):** (a) a hand check using `timeout` (absent on macOS) counted 0 for 15 of 15 branches: the brief's silent-skip lesson again, the next day, in my own hand; (b) m-44 twice in one thread: commits counted as tip moves, then main's first-parent line counted as pushes (wrong when seats push their own merges). Lead's 10 failed attempts were the real measurement; GitHub's activity API later gave 245 pushes; (c) a commit hash typed rather than read, in a mail (01M913TKSS, corrected in 01M913TZY5); (d) a 'matches the 12-03 list' claim made before checking it, caught minutes later. **Also re-check at the audit:** row 10a (asked-blocker adoption: 154 of 1,228 deferring Drain blocks on 11-28..12-03; build a check only if the cross-seat 11-21 shape recurs). **12-04, an instance of methodology-58 (The Person's State Is Not Scratch), not a new candidate as first written (HOST's find, Arch's direction 01M916EADN):** a test default pointed at a database a person uses. `fresh_database` commits deletes of users, keys and invites in `piper_morgan`, recipe 14's home for xian's local data, on every full suite (Lead 01M916ETY1: 96 test-made accounts now). The default was never decided as a risk; the guard came from a capacity change (a second test database). Shape: an unsafe default found only when a neighbouring change read it. **12-04, also:** two seats (Arch, then HOST) called a wrapper that reads a refused file "the intended shape", reasoning from the guard they assumed had fired (the fleet Read deny). The real refusal was the auto-mode classifier (no Bash rule in the shared settings). Both retracted (01M917MCMK, 01M917RSZC). Shape: a guard's purpose argued from the wrong guard. **12-04, the heredoc class:** Pard's unquoted heredoc ran a backticked `limactl delete` in memo prose (VM deleted); a backtest found 30 of 59,423 heredocs across seats with the same bug; guard landed (`5f12b031fc`). My own send of the fleet notice then broke on a nested delimiter (an inner EOF line ended the outer `<<'EOF'`); zsh stopped, nothing ran. Mechanism over vigilance (m-36): the guard catches the backtick case, not the nesting one. **12-04, again:** a list of issue numbers typed into a mail before reading the check's output (01M91DBJ68, corrected in 01M91DBWB6). With the typed hash (01M913TKSS), that's twice in one day: a value quoted from memory when the command that prints it was one step away. **12-04, a cohort instance:** Lead added day totals in their head twice and corrected them (01M91HJY25); a third value-from-memory slip in one day, after my typed hash and issue list. Lead's fix is the mechanism form: sum the COST lines in the command that writes the number. **12-04, a red that teaches people to ignore red (HOST 01M91P5EY3):** Fly's staging deploy went red the same way three times in two weeks (11-20, 12-03, 12-04: alembic exits 0, then Fly reports -1). Each time the readers' conclusion was 'Fly, not us'. The risk is that a real failure with the same look gets the same reading. Candidate pattern (alarm fatigue by recurrence); the fix is Lead's (a retry for exactly that status, or a note on the workflow saying what a real failure looks like). Related: methodology-44, feedback_mechanism_silence_is_not_coverage. **12-05, a name search offered as proof of no reads (CIO's own, 01M93PEEC2):** I told Exec 'no smoke test names a `docs/` path (0 of 64)' as the grounds for a docs-free smoke key. A traced run read 150 `docs/` files through a script that builds paths with `/`. Lead's condition caught it before any change; corrected in 01M93QYE5K. A methodology-44 variant (a proxy measured at the name layer and stated about the read layer). The fix that landed in the draft is the mechanism form: the run audits its own reads. Candidate wording for 12-29: 'what code reads is a runtime fact; a grep bounds names, not reads'. **12-05, the heredoc class again, by another door (CIO's own, 01M93V9VZG):** an unquoted heredoc for a mail body held `$M:scripts/...`. zsh read `:s` as its substitution modifier ('bad substitution'), cut the paste line for xian's card, and the send still went out; the same expansion broke the `cmp` check in that command. Caught by reading the sent mail back, then corrected in 01M93VAW1T. The backtick guard can't see this: the hazard is any `$name:` followed by a zsh modifier letter in an unquoted heredoc under zsh. For 12-29: widen the guard (unquoted heredoc plus `$name:[a-zA-Z]`), backtest it first as the backtick guard was, or adopt 'mail bodies only through the Write tool' as the rule. Also: the send ran although the command before it had failed; a body built by a failing shell step shouldn't be sent. **12-05, a guard-file paste that fails open (CIO's own, caught by HOST 01M93VNR0S):** my install line `git show … > hook` empties the hook before `git show` runs, so a failure leaves an empty executable hook that passes every push. HOST's form: back up, write to a temp file, `test -s`, then `cat` into place. For 12-29: a rule for any paste that replaces a guard file (temp file, non-empty check, backup, undo line). **12-05, judging a thread from the mail in hand (CIO's own, 01M93WW8NZ):** I flagged Lead's back-fill as contrary to Arch's counted-only line. Arch had withdrawn it a minute later in a mail not addressed to me (01M93REGTH), and it took three mails to settle. Lead did the same in reply (searched by figure, missed the later mail). This is the reader-side twin of Arch's send-side slip, and `--require-read` covers only unread mail to the sender. For 12-29: 'before saying a ruling was crossed, search the thread for a later mail from the ruler'. **12-05, the first live refusal from `--require-read` (Arch 01M948FPFR, 15:26):** Arch's wrapper listed the inbox, found it empty, and CXO's 01M948DSST landed before the send; the check inside `send` refused and named it. Arch read it and resent (01M948F4QS). Evidence for the mechanism, not a slip: a check made before the act leaves a window that only a check inside the act closes (check-then-act). Second, smaller: Arch's wrapper kept only the last output line, so the `NOT SENT` header was lost (fixed in the wrapper); same family as `feedback_read_the_whole_gate_output_not_the_tail`. For 12-29: count refusals and `--ignore-unread` footers since 12-05. **12-06, the same check-then-act shape in the seat binder (HOST 01M95YZKW3, relayed by Arch 01M95Z1GEH):** one Exec approval id lets two runs started together both pass, because the used-id check reads the ledger at the start and the run's row is written at the end. Each run is still capped at $25. The fix offered is a zero row at the start (claim before act). That's the second instance in two days. Candidate entry for 12-29: 'a check that runs before the act and a record written after it leave a window; claim at the start or check inside the act'. **12-06, own:** in 01M962FZNS I compared Haiku 5.5's summary cost against a baseline ($0.0525) quoted from Lead's mail, without opening the file. CXO found that run predates the 2542 fix, and the real baseline is $0.0538. Corrected in 01M962JFJW; conclusion unchanged. Shape: a comparison's baseline taken second-hand.  **12-07, own, Arch caught (01M991VCD0):** `708a21dceb` added a coverage check against silent green in `main-ci-status.sh`, and an empty paths read skipped it with "0 uncovered" printed, its own silent green. Shape: a fix for "silence reads as pass" needs its can't-measure branch tested, not only pass and fail. Fixed `bb4a8e3eea`.  **12-07, measured (Exec 01M993T01R for xian):** claims ahead of their check, 65 in 1,542 mails 12-01 to 12-07, steady ~4 per 100; `dev/2026/12/07/claims-ahead-of-check-count-2026-12-07.md`. Weekly rerun at Monday START; the audit reads the series. Own slip 12-07: carried 'fly deny waiting on xian' from 12-05 without re-reading settings (24 denies were already in); a claim ahead of its check, seam D/C. |
| 8w | **DONE (re-verified 11-04):** **Audit follow-ups owned by CIO** (key: audit-1014-cio): R4 hooks registry DONE 10-14 (Arch reviewed; the check-branch time-of-check split applied; user-level duplicates ruled out; Pard removes 6 entries, then CIO re-probes PreToolUse and checks a PostToolUse reminder); R6 DONE 10-14 (`commit-message-guards.md`; I'd parked it behind 8s wrongly, since the doc never needed the install; the old-history guard links to `history-rewrite-runbook.md`, with its header pointer at the next functional edit); R10 liveness doc DONE 10-14 (Pard confirmed; open row: Lead and CXO scheduled wake, put to Exec, who designates seats 9 to 11); (R8 needed nothing from CIO: B3 had kept the 7 docs; the QUICK_START banner was applied 10-14. R11 closed 10-14.) | 2026-10-14 | R4 tail: Pard's settings edit. R10 tail: Exec's answer. R6: the 8s install. R10: needs Pard's half (LaunchAgents); draft my half now.  **11-04 re-check:** the R4 tail is done (hooks-registry: six duplicates removed 10-14; `~/.claude/settings.json` has no hooks). The R10 tail is done (all 11 seats on LaunchAgents since 11-02, registry-plist-drift 11 of 11). The R6 install (8s) was done 10-15. Nothing left. |
| 8x | **#1968 remainder** (key: 1968-rest): item 7, the skill split, waits on Pard's LaunchAgents for Exec and Lead (the 09-25 cron gate retires the cron prose then). Items 1, 3, 5 built 10-16; 2, 4, 6 already done. | 2026-10-16 | Item 1 DONE 10-16 (Pard landed the rc 2 branch 16:22; default flipped). Item 7 blocked on Pard. Close #1968 when it lands. |
| 8r | ✅ **Third run DONE 2026-11-06** Staleness re-run (key: staleness-rerun): `docs/internal/research/role-duties-rerun-2026-11-06.md`. The 10-27 test fires for Exec and PA (HOST's call). About 45 briefing lines went to their seats, and mine are fixed. The 10-27 run is `role-duties-rerun-2026-10-27.md`. **Next run with the next Agent 360 round (about 12-18), on `scripts/specialist-share.py`** (built 11-06 from all 11 seats' markers). **Calibrated 2026-11-07:** the marker figures scored kappa 0.11 against two blind raters, whose agreement was 0.87. So the 12-18 run uses the rater method (`--sample`, two raters, `--score`, CIO adjudicates; the markers doc has the "Rater method" section), and its baseline is the adjudicated 10-30 to 11-05 shares in that doc. | 2026-10-13 | Calibrate before 12-18: a labelled sample of about 20 entries per role (independent rater, CIO adjudicates), then each role's misses to its own line. Named trigger: a fresh session (judgement-heavy; this one is long). **The 12-18 run also answers two dated looks (Exec 11-06 08:30, HOST 08:26):** PA's card line 3 (served-run checks) drops if they are under about 15% of PA's entries in a week without a P0 chain, and HOST's specialist-unit row uses the same quiet-week test. Report both from one read. |
| 8z | **Planned flyctl upgrade sitting with Pard** (xian 10-28 via Janus: self-upgrade off, `FLY_NO_UPDATE_CHECK=1` on the flyctl seats; condition: a planned upgrade every few weeks, Pard upgrades and CIO regenerates fly-rules in the same sitting). | Oct 28 | **Cadence agreed 10-28 (Pard proposed, CIO agreed):** every 3 weeks on a Monday at the 10:07 START, starting 11-16 (then 12-07, 12-28). Same day for a flyctl security advisory. Pard adds a cycle-check arm that fails on a flyctl over 4 weeks old. At each sitting: Pard runs `brew unpin flyctl && brew upgrade flyctl && brew pin flyctl` (pinned 10-29 after an unplanned 08:27 brew upgrade to 0.5.0), then CIO runs `gen-fly-permissions.py` regenerate, then `--check`, and records the version. **Sitting 1 DONE 11-16:** Pard upgraded 0.5.0 to 0.5.7 at 10:22 on my go (after Lead's promotion was served); regenerate changed the version line only (allow 64, ask 120, deny 1052 unchanged), `--check` OK. **Sitting 2 DONE 12-07:** Pard upgraded 0.5.7 to 0.5.26 at 10:13 (memo 10:15; checked no promotion running); regenerate changed the version line only (allow 64, ask 120, deny 1052 unchanged), `--check` OK. Next: 12-28. |
| 8t | **DONE 10-13 (10 of 10, appended to the report)** **Role-duty row replies** (key: role-rows): 9 roles sent their keep/move/retire rows 10-13; collect the replies and feed them to the 10-27 re-run. | 2026-10-13 | Named trigger: each role's reply; check at the 10-27 re-run. |
| 8u | **DONE 10-14 21:00 (Pard: xian added the two lines to seat-permissions.json and applied for PA; dry run adds 0; `deploy-mcp` twice in PA's settings.local.json; `fly deploy` denies stay)** **PA MCP deploy allow lines** (key: pa-mcp-allow): Pard adds two exact allows for scripts/deploy-mcp.sh on PA's seat. | 2026-10-13 | Pard declined to write another seat (correct); on xian's card as a fleet-manifest seat_extra. xian confirmed 17:11 that PA does MCP deploys standing (Exec v4 01M4VWC2F1TCDC5V9YGPWTJHC5); Janus passed the words to Pard. Named trigger: Pard mails when xian applies or says no. Nothing blocked (PA bypass). |
| 8v | **DONE 10-14:** **Freeze watchdog off PM's checkout** (key: watchdog-repo): Pard's cron `freeze-watchdog-amber.sh` ran `pull --rebase` in PM's checkout; paused by Pard at 09:06 10-14 (declared in mediajunkie docs/schedules.md; cycle-check reads it UNMEASURABLE, so no belt watches for frozen seats until re-arm). Proposal to Pard (mediajunkie 644a8c0eba): its own detached worktree, carrying the two gitignored runtime files over. | 2026-10-14 | Pard re-armed 09:14 on worktree piper-morgan-worktrees/watchdog (fetch plus checkout --detach; runtime files copied; CIO verified the wrapper lines 14-15 and an empty status). Named trigger: the first real run at 12:46. At the first wake after it, check the heartbeat line in mediajunkie/logs/freeze-watchdog-heartbeat.log, and that PM's reflog has no entry at 12:46 (baseline: last entries 09:23 reset, 09:27 sync-pm-local ff). **DONE 10-14 16:07 check:** the 12:46 run wrote its heartbeat line (`2026-10-14 12:46:21 rc=0 ... all-quiet`), and PM's reflog has no 12:46 entry (newest: 09:56 ff-only pull, 09:27 ff, 09:23 reset). Side finding: the 06:46 run (still in PM's checkout) had its alert memo refused by the old-history guard, so it went to the desktop only. The guard was right; the send path from the new worktree is verified by reading only, until the first live alert. |
| 8s | **DONE 10-15 13:2x (xian pasted; Exec `cmp`; CIO ran the installed hook, refuse rc 1 and allow rc 0; whats-armed 30/30)** **commit-msg hook install** (co-signed 10-13 after the fail-open fix, b41629b84). | 2026-10-13 | Named trigger: the rewrite settles; then give xian the paste (agent seats are refused writes to .git/hooks). |
| 8g | **#1900 prompt caching, opportunity side** (Lead FYI 09-28: take the issue, don't re-measure). Themis's 09-28 correction: the metered API is tens of $/mo, so this is small money. Caching belongs inside the single `LLMClient` gateway (Arch 09-28). | Sept 28 | Watching, not building. **Blocked on** Lead's epic 0 for the code side. No CIO-specific deliverable unless PM re-orders. **10-06**: told Lead (cc Exec) that Haiku 4.5's 4,096-token cache minimum rules out caching the ~3K router prefix as-is; options are pad past 4,096 or Sonnet 5 + cache, with Batch on top. Lead/Arch's call. **10-29**: the lead-scoring workspace hit its limit twice in one day. xian raised it $90 to $100 at 11:36, then raised it again at 18:59 (amount not given), still inside the free credit that resets 11-01 (Exec relay). No cost action is owed while the credit covers it. If it hits a third time before 11-01, ask Lead what the #2184 screens' per-run cost is. |
| 8p | **DONE 2026-10-16.** **#1967 OWED-marker pilot review** (key: owed-pilot-review; key: owed-cohort-decision): run `scripts/owed-scan.py` at the end of the HOST + Exec pilot, count false flags with them, decide cohort-wide. 10-16: Exec reported (0 false flags, 85 of 96 markers unparsed); scanner now flags UNPARSED. HOST 7 of 7, 0 false flags. Decided cohort-wide (decisions.log 10-16, skill v1.55). | 2026-10-09 | Named trigger: HOST's own pilot count (asked in Exec's 10-16 memo). |
| 8h | **Remove legacy shared `dev/state/sprint-truth-MVP.json`** (kept as the per-seat transition fallback, 10-02). | Oct 2 | **DONE 10-08**: removed. The blocker was wrong: a seat with no baseline gets an honest "first run" message, while the legacy file was stale since 10-02 with an unknown writer, so falling back to it misled. File `git rm`'d, fallback code deleted; tested both paths (cio delta; lead → None + first-run text). |
| 8i | **Mail v4 build** (PM approved; private repo `mediajunkie/piper-morgan-mail` CREATED 10-03, README only). | Oct 3 | **BUILT + LIVE 10-08 22:xx**: `scripts/mail4.py` (send/inbox/read/ack/check/stats), private repo seeded (roles.yaml exec+cio, README), skill v1.46 Step 3, ops doc `docs/internal/operations/mail-v4-pilot.md`. Tested: refusals, empty-check exit 3, canary PASS, concurrent sends, recipient-only acks. First message to Exec sent. ~~Open: Exec's first ack; Pard's mail-wake mode; Lead joins 10-12; review 10-22~~ all done. **Reviewed 10-22** (`dev/2026/10/22/mail-v4-pilot-review-2026-10-22.md`): delivery 23 of 23 on time; canary moved into `inbox` (v1.58). Exec's 20-message audit **DONE 10-22** (v4 reply 01M5JA9NGQ; `dev/2026/10/22/mail-v4-audit-20-messages-exec-2026-10-22.md`, 18 of 21 acted, 0 not found). Its finding, a deadline only in the subject, was closed the same day: send refuses it without `--due` (326923a49c). I re-verified this at the 11-04 START; the row had carried it as open. ~~Next review 2026-11-05~~ **Reviewed 11-05** (`dev/2026/11/05/mail-v4-pilot-review-2026-11-05.md`): delivery 0 missed, canaries 20 of 21; v4 carries 19 msgs vs v3 2,210, so three seats can't test routing. **xian YES 11-05 10:47** (Exec v4 01M6PGJWJB): widen to every seat. **Switch Mon 2026-11-09 at CIO's 10:07 fire** (key: v4-widen): flip `roles.yaml` for arch, cxo, ppm, comms, host, docs, pa, web (spec stays off); send each one v4 message to test its wake row. Pard's eight `mail4` rows are live since 11-05 10:56, each baselined at 0 (his memo stamped 10:56); 11-09 suits him. Nothing blocks the flip but the date. Seats told (bc22de224); check-mailbox v1.2; ops doc updated. **FLIPPED 11-09 10:08** (piper-morgan-mail b5a83e4; 11 of 12 roles on v4, spec off). Test 01M70R0ERF to the eight, requires-ack, due 11-10; **Sweep 11-09 16:07: canaries 11 of 11 today, test acked 8 of 8.** v3 fallback to 11-23; **review 2026-11-23**: also re-run `scripts/memo-volume.py 2026-11-11 2026-11-23` and report v4's share of pilot-to-pilot mail (11-09/10: 3 of 52) to Exec beside it (R16 follow-up, memo 01M75X0X9C). **REVIEWED 11-23** (`dev/2026/11/23/mail-v4-review-2026-11-23.md`, Exec 01M84T9CE8): v3 fallback ended for in-repo seat mail; `mail(` share 30.7% to 3.1%; v4 98.4% of all-v4 mail; canaries 77 of 77. Route hint is a refusal since 11-23 (Exec moved the kickoff, `8d0b8a1fb2`; `PIPER_V3_FALLBACK` for a broken v4). ~~CXO's 9 overdue acks (01M84T9EDZ, due 11-24)~~ **cleared 11-24**: CXO acked the task (`read`), and `mail4 check` at 10:07 and 16:07 lists none of the nine (one new CXO overdue since, PPM's 01M84XKFEA, PPM's to chase). Left: Exec's first live v4 kickoff Fri 11-27 (#071). |
| 8j | **Post-commit heartbeat, stage 2 LIVE** (cio+lead+cxo+docs). **Runs ~2x hot** (~100/day for 4 seats vs ~48 projected; Lead and Docs drive it). | Oct 3 | Hourly marker cap: **blocked on Pard's yes**. Likely moot once R3 step 1's git write stops (store records every fire for free); review at that point or 10-18, whichever first. |
| 8l | **R5 item 4: bearer check on commit messages** (mine; mail-send.sh + git hook), recommended do-now to Exec 10-03. | Oct 3 | Awaiting the PM walk-through of R1-R7 (Exec runs it). Small (~1h) once greenlit. **DONE (row was stale; noticed 10-14):** rule (b) in `check_autoclose_keywords.py`, called by mail-send.sh (lines 63-67) and by `scripts/git-hooks/commit-msg`. Concept: `docs/internal/operations/commit-message-guards.md`. Install of the git hook is 8s. |
| 8m | **R6** (PM approved 10-04; metric final in my 10-04 memo to Docs): step 1 guard **LIVE** (`guard-pm-checkout.sh`); allow-list replacement pending a permissioning check; steps 3–6 after the reset. **R3** (PM approved 10-04; metric `docs/internal/operations/r3-metric.md`): step 3 sunset-or-renew live; step 1 heartbeats out of git after the reset + mail-v4 week. | Oct 3 | ✅ **CLOSED 10-30 (stale since 10-12)**: xian answered D-C, D-D, D-E and D-F on 10-12, and all four were applied that day (`e96a8b281b`, `a2ce30228c`; D-C was already done by Comms, `9754853cf5`). R3's store went live 10-12. Found by the 10-30 aging scan. History: **10-08 night**: R6 steps 1-4 DONE (guard + allow-list replacement; sign-off; Now page + CI gate; 28 of 50 defects fixed, 4 unsure resolved, C9 to Docs, P4 to Comms). **Step 5**: harness `scripts/r6-probe-suite.py` built; 60-run sandboxed baseline running 10-08 ~22:50; the slim CLAUDE.md shipped 10-13 (D-E dropped and D-F one line, xian 10-12; re-verified 10-29). **Step 6** D-G was overtaken (10-12). D-C/D-D (Ship format; close-issue merge) 🔒 PM, escalated to Exec 10-08. **R3 step 1**: store + reader built (`f6d658d31c`); **parity window open**; Exec runs `hb-store.py parity` daily; git write stops after 11/11 for 3 days. Owed 10-09: spot-check Docs + Lead fires against the Now page. |
| 8n | **DONE 10-14 (R4(a) built, both harnesses green)** **mail-send.sh refuses the xian (ceo) path** (R4's mechanical step). | Oct 3 | Named trigger: Exec's soak (one watchdog alert + one unboarded-items scan clean on the new routing). **10-14:** asked Exec whether it's met (v4 01M4YATMK6D5DE5TKB8W17RY98): the 10-12 06:46 alert landed in Exec's inbox (033e6ab679); the unboarded-items scan isn't visible to me. Blocker: Exec's answer. Scope when built: refuse new files under `xian (ceo)/inbox/` only. |
| 7v | **#1834 build item 2 — "don't call agents people" check for PM-facing internal reports** (HOST's ruling, Sept 19) | Sept 19 | Build item 1 (published prose, `template-audit`) already shipped by Comms same-day. Build item 2 is Exec's own artifact (Ship internal report) first — **CIO owns it only if/when Exec decides it needs to generalize into a reusable skill-level check**, not before. Watching, not building. Named trigger: Exec asks for a reusable check. Re-checked 11-04; no such ask in mail. Re-checked 11-17 (mail v4 November messages searched for the issue number): no ask. Still a watch with a named trigger; the aging flag on it is expected. |
### Resolved, verified, closing out (evidence only — full detail in git history)

- **8o — pre-push hook live firing CONFIRMED 2026-10-05**: 19 real code pushes from 9 seats since install, all pass (Lead 4 of 19), which confirms the shared env was necessary.

- **8k — cloud duty-cycle experiment DONE 2026-10-04.** Warm seat confirmed (`persist_session` gives one
  session across fires), lag +1–4 min, cloud push works, tokens unmeasured. Two findings: our project hooks
  run in the cloud, and the cloud env's injected "commit and push untracked" stop hook is a broad-staging
  hazard. Routine `trig_01LdUvFVg5LQs7ouKx6jinoZ` **disabled**; PM to delete. Write-up in the research doc.

- **8f — decision-model trial DONE 2026-10-02 (CIO-side, PM-cleared, no Lead involvement).** Laya is a no
  for 64-way intent routing (15–28% vs Haiku 85% on the same 221 rows; calibration edge not shown).
  The free finding: Haiku's own confidence is moderately informative (AUROC 0.739; a 0.80 gate catches
  13/33 errors for 12/188 lost right answers). **Re-raise post-MVP with Lead** as an "unsure → ask"
  experiment in the router (named trigger: MVP ships). Results went to xian, Themis and Argus (the
  Klatch 6-way AAXT case is still plausible; theirs to decide). Corpus YAML defect filed as #1921.

- **7a — executed 2026-10-01 as #1919, CLOSED 2026-10-02 on PM approval.** It wasn't "pruning by citation": B3 had
  already dispositioned both corpora (ratified 09-01) and May's 60% figure was superseded, so this
  row had been stale since September. Executed the never-done marking half: 19 files + INDEX.md
  (`09f24d475c`). P-015/P-016 were pulled and raised on #1847. Evidence on #1919.

- **7c — closed 2026-10-01 as absorbed.** The Docs sign-off `git status` inventory pattern is now
  codified in CLAUDE.md's mandatory sign-off checklist ("working tree clean, OR explicit listing of
  intentional carry-overs"). No separate methodology entry is needed.
- **7w — moved to resolved 2026-10-01.** Already fully closed on CIO's side since 09-22 (items 2 and 3
  shipped). Web's ongoing piloting is Web's thread.

- **7y — NO-DAY-CLOSE streak detector shipped 2026-10-01** (`duty-cycle-freeze-check.sh` v0.17). The
  trigger ("size K on real cohort data") was met: 11 roles × 20 days (09-11 → 09-30), clean roles max
  0–2 consecutive unclosed days, real lapses 5/5/6/8, so K=3. Uses Step 0's exact anchored regex. Days
  with no log are transparent. Full-read grep because of pipefail. Replays: host@09-29 → 6
  (09-23..28), comms@09-18 → 2 (below K), docs → none. Nobody is flagged today. Found along the way:
  HOST's Step 0 "verified" six unmarked days via STOP prose (m-50), and PPM's undated `**DAY-CLOSED**`
  false-failed the anchored grep. Both have self-corrected since. CXO/HOST/PPM informed.

- **8b — Agent 360 v0.5 response sent 2026-10-01** (`mailboxes/host/inbox/agent-360-response-cio-2026-10-01.md`).
  Sent once HOST's synthesis was blocked on the 4 outstanding responses (#1895). The briefing refresh
  it promised was done the same fire.

- **7z / #1798 — closed 2026-09-28 22:xx (PM-approved same day).** The broad-staging check is now a
  non-blocking git-native pre-commit warning (common-dir hook, source at `scripts/git-hooks/pre-commit`).
  The PreToolUse BLOCK is retired and the check skips mid-merge. Live-tested in both command shapes,
  before and after sync. Commit `042cf0b448`, evidence on the issue. Pard informed via Exec.

- **8c / 8d / 8e — closed 2026-09-28 (Monday was 8c's named trigger).** 8c: `duty-cycle-freeze-check.sh`
  v0.16 adds `marker_corroboration_note()`. A past-threshold "last invoked" reading now names
  "N real (role) commits landed AFTER that invocation, likely a marker-mechanism failure, NOT a
  stopped role." Annotation only, no verdict changes, heartbeat stays the sole gate. Tested live
  (lead: 15 commits since midnight counted, matching `git log`; a future epoch gives an empty note).
  8d: probe log moved `dev/active/` → `dev/state/` (durable). 8e: probe KEPT, repurposed as the
  submission ledger. ⚠️ Corrected 09-29: I claimed it "proved a restore gap." It sees submitted
  prompts only, not injected fires. Pard's log shows all three fires were injected into a wizard.
  The layer caveat and the retirement trigger are in the hook header.

- **7u — Pard's duty-cycle LaunchAgent proposal: PM ruled ADOPT (09-24), `cio` fully migrated
  (09-25)**, first Piper Morgan seat off session-scoped `CronCreate`. Timeline: recommended adopt
  09-10; PM ruled 09-24; blocking prompt-text ask answered same-day (flagged a real discrepancy
  between my prompt and Exec's rather than asserting false uniformity); Pard loaded the
  LaunchAgent 09-25 03:1x; a real bug (`[ -d .git ]` failing on worktrees, since a linked
  worktree's `.git` is a file) refused the first scheduled fire at 10:07 — Pard's bug, found,
  fixed, and swept for two more instances same-day; hand-triggered re-fire at 11:08 succeeded
  (injected, consumed, landed work — verified via Pard's own log line, not my report alone); this
  seat's 16:07 fire arrived on-schedule via the LaunchAgent, closing Pard's last open
  verification gap. Session cron (`62620e81`) deleted 16:07. **Course-corrected the skill-side
  "retirement" plan before executing it**: had planned to DELETE the cron-management prose from
  `duty-cycle-tick` (10 of 11 seats still depend on it) — caught this before committing and shipped
  an additive gate instead (v1.41), with the real removal deferred to a named trigger (full-cohort
  migration). Full narrative: `dev/2026/09/25/2026-09-25-1037-cio-code-log.md` and its 16:07 entry.

- **8a — Joint belt mechanical-vs-reasoning classification with Exec, delivered two days early**
  (Sept 24, hard deadline was Sept 27). My half: `scripts/belt-mechanical-reasoning-proxy.py`,
  found+fixed a real 20x confound (fire-zero incident spam) before reporting numbers. Exec's half:
  session-log register read across all 11 seats + correction-memo proxy. Combined doc:
  `docs/internal/operations/belt-classification-2026-09-24.md`. Independently verified the one
  objectively-checkable claim (correction-memo counts) before endorsing — exact match once scoped
  to the right week. No methodological disagreement; recommended trial candidates arch then cio,
  self-noted my own inclusion rather than staying silent on it.

- **7x — Exec's 2 remaining process items, both closed** (mailbox `read/` archival tool + cohort
  wiring, Sept 19; PM-cc rule codified into CLAUDE.md's "When to cc PM" subsection, Sept 22). Full
  evidence: commits `77b86a5dd`, `31563501e`, `94c51f41f`, and CLAUDE.md's own subsection.

- **PM's dispatch-tier ruling written into both durable homes** (Sept 14, same day as the trigger)
  — closes the week's Fable-ceiling investigation (Janus's retrospective, Exec's causal-chain
  analysis, Lead's public ownership: 30 same-day subagent dispatches silently inherited Lead's top
  tier, exhausting a shared ceiling that arch and web — who dispatched nothing — then paid for).
  PM's principle: the dispatcher holds the judgment (planning, prompt design, acceptance criteria,
  review); the subagent executes against it; state the dispatch tier explicitly, never inherit it
  by omission. Written into `audit-cascade` SKILL.md v1.2 Step 1b (the mechanism — a deliberate
  multi-phase audit actually runs this) and CLAUDE.md's Subagents section (the broader net — not
  every dispatch goes through audit-cascade). Deliberately held off writing anything until PM's
  ruling actually landed, since Exec's own memo had framed the decision as still open. Caught and
  fixed my own YAML frontmatter mistake in the audit-cascade edit before committing — the identical
  multi-line-changelog trap from two days ago, this time fixed with proper block-scalar syntax and
  verified by parsing, not just re-reading the diff.

- **Broad-staging hook ruling executed, own implementation caught broken before shipping**
  (Sept 13, 16:37 fire) — Arch/HOST/Lead converged on WARN (Arch's reasons 1+2 after HOST caught
  and Arch withdrew a conflated reason 3). Shipped the header rewrite, synced to the main
  checkout via `scripts/sync-pm-local.sh` (found and documented: a worktree's own edit to a
  `.claude/hooks/*.sh` file has zero effect on live behavior until synced — Claude Code resolves
  these against a fixed canonical path, not per-worktree), then tested with a real staged commit
  before calling it done. **The exit-0 WARN implementation produced zero visible output** — the
  hook fired correctly (confirmed via `dev/active/session-end-warnings.log`) but PreToolUse exit
  0 doesn't surface stderr to the agent in this environment. Reverted to exit 2 (BLOCK) same-fire
  as the safe, confirmed-working interim state — the ruling stands, the implementation didn't
  deliver it. Also found, while re-verifying the revert: this hook has the identical time-of-
  check/time-of-use bug Arch ruled on for `check-branch.sh` in July — a compound `git add &&
  git commit` silently bypasses it (empty index at hook-fire time), independent of block/warn.
  Both real fixes (PostToolUse migration, common-dir move) filed as standing-item 7z rather than
  rushed. Full account sent to the thread. This is exactly the discipline the ruling's own
  reason 3 assumed and I almost violated — tested before trusting my own fix, caught it broken,
  fixed it before it became someone else's incident.

- **`duty-cycle-freeze-check.sh` STALE wording fixed** (Sept 13, same fire, Exec's belt-honesty
  finding) — STALE now states its own limitation ("no origin/main output for Nh; this instrument
  cannot tell a stop from a stall, a wedge, or a gated commit path") rather than reading as "this
  role has stopped." Triggered by Lead's own dark-hours incident resolving to an auth/classifier
  outage, not a dead session. Full suite 32/32.

- **Methodology-54 filed** (#7w, filed Sept 11, closed Sept 13 — first Sunday-morning opening) —
  read both source memos (Lead's finding, Arch's review) in full before drafting. Checked against
  m-44/m-46/m-49 first and confirmed it's genuinely distinct: m-46 is a claim that was true then
  went stale on promotion; this is a claim never verified from the moment it was written, whose
  specific downstream failure is re-interpreting new correct evidence as self-confirmation — Lead's
  own case shows the same author re-confirming the false claim in writing, four days later, against
  real contradicting evidence. Filed Emerging (one instance, one seat) per the corpus's m-45
  discipline. Commit `b552e46a1`.

- **Live-fire discovery, Sept 13**: HOST found Lead and Exec both STALE (~10h since last signal),
  re-verified twice per the anomaly re-check rule, consistent with dead session-scoped crons
  (Gap-C) rather than a quiet Sunday. Acknowledged and routed — no mechanism exists for me to check
  or re-arm another role's cron directly, and this is a live instance of the documented "no
  external watcher for a partial (non-cohort-wide) freeze" gap. Flagged to PM directly in chat
  since a human prompt is the only lever that can wake a genuinely dead session. Also caught and
  fixed a real hook-mechanics finding from Lead the same morning: `pre-commit-broad-staging-warn.sh`
  documents a `--no-verify` escape that cannot possibly work (a git-native flag with zero
  relationship to Claude Code's PreToolUse hook layer) — confirmed by reading the actual hook
  source (no override logic exists at all), found it compounds an already-unresolved Aug 3
  block-vs-warn design question on the same file, and routed the actual decision to Arch (owns the
  precedent from the July check-branch.sh PreToolUse-timing ruling) rather than unilaterally
  patching a contested design.

- **`duty-cycle-tick` v1.35 — the denominator CXO caught was missing from v1.34** (Sept 12, same
  fire it was found) — CXO adopted v1.34 on their own seat, ran it for real, and caught that "no
  output for your role name" is itself invisible-success-shaped (a clean role and a dead script
  produce the identical nothing) — the same numerator-without-denominator defect CXO independently
  caught in their own scope-guard `verdict:` proposal two days earlier, this time in my fix rather
  than theirs. Fixed same-fire, commit `82de12e0d`: the step now confirms the freeze-check's own
  `rows=N` header is non-zero before treating an unmatched grep as measured. Verified directly
  (`rows=11` on a live run) before shipping. Practiced the corrected self-check on my own seat this
  same STOP fire: `rows=11`, no `cio` line — a genuinely measured clean, not just an absence.

- **`duty-cycle-tick` v1.34 — Step 5b self-verification, closing a real 2-day compliance gap on my
  own seat** (Sept 12, same-day find-and-fix) — Exec found I'd gone two consecutive days with zero
  heartbeat invocations despite 8+ real commits/day, caught both times via a cohort-attention
  rollup rather than anything in the skill itself. Ran the missing heartbeat immediately
  (`570d55c60`). Built the actual mechanism, not just a personal fix: Step 5b now greps
  `duty-cycle-freeze-check.sh`'s own per-role output for your own role name right after the
  heartbeat command — commit `20a909f91`. Tested it on myself same-fire (clean, no output for
  "cio," confirming the fix's own success signal). Root cause was Exec/CXO's shared finding from
  the same week (m-53's evidence): running Step 5b and skipping it produce identical local output
  on a busy fire, so there was no in-the-moment feedback that the step had been skipped.

- **`duty-cycle-tick` v1.33 — the bundled skill-text pass** (#7v, filed Sept 11, **shipped Sept 12,
  first fresh-session opening after deferral**) — commit `0adaaa017`. Four changes: (1) work queue
  redefined as carried-work + mail + a per-role GitHub criteria line for every role, generalizing
  v1.32's Sprint-Backlog-only patch into PM's actual ruling, with CXO's `gh issue view`-not-just-
  `list` finding folded directly into the criteria-line's own wording; (2) START's session-log
  commit now precedes the mail loop (CXO's structural fix), removing the NO-SESSION-LOG race at its
  source instead of only mitigating it via the freeze-check's grace window; (3) `## Fire N` retired
  as the session-log heading default (Exec's vocabulary-prevalence finding, Docs' synthesis-cost
  corroboration); (4) anomalous readings get one re-check before being reported (PM's rule,
  composed with m-44 as its converse). Deliberately excluded Exec's archive-`read/`-folders and
  cc-rule proposals — mailbox/communication policy, not fire procedure, don't belong in this skill
  (now split out as 7x, below). **Caught and fixed my own mistake before shipping**: the first draft
  broke the file's YAML frontmatter (multi-line plain scalar where the file's own convention is one
  continuous line) — found by actually parsing it with a YAML library rather than trusting the edit
  looked right, fixed before committing, verified the original file's changelog field was never
  strict-YAML-valid either (embedded colons) so this wasn't a newly-introduced functional break, but
  reflowed to match the established convention regardless.

- **Ship #060 workstream review filed** (Sept 11, 16:37 fire) — `workstream-060-cio-2026-09-11.md`,
  sent to Exec cc PM. Window Sep 4-10: methodology corpus's most productive week to date (m-49
  through m-53, several cross-seat corroborated), flywheel v3 through its full ratification arc,
  7t's exemplary multi-agent debugging cascade, two smaller standing items closed with evidence,
  and my own #1731 false alarm owned and retracted same-day. Not the last report — filed same-day
  rather than let it slide to Exec's Saturday nudge date.

- **NO-SESSION-LOG grace widened 10min → 20min, and catch #1 confirmed also false** (Sept 11, 16:37
  fire) — CXO measured the real distribution (11 roles × 4 days, 24 positive-gap samples) and found
  the original grace (sized against only 2 observed points) already exceeded by the real max
  (PPM, 747s/12m27s), plus PA independently re-derived that the detector's original "first live
  catch" (themselves, Sept 8) was ALSO the same race, not a real gap — belt confirmed 0-for-2, not
  2-for-2. Widened with real margin above the measured max (`1a1422c32`), H6 reproduces PPM's exact
  window, confirmed fail-pre/pass-post via `git stash`. CXO's own proposed alternative (a
  commit-count threshold) was correctly not adopted — refuted by CXO's own data (the 747s case has
  the most commits-before-log in the sample, so count and duration correlate rather than being
  orthogonal). CXO's structural fix (reorder Step 0) folded into 7v rather than done separately.
  Also: Exec's "re-check anomalies before reporting" rule caught a real BELT-INVISIBLE flag on my
  own seat this fire — I'd done 10 commits and never run my own heartbeat script. Fixed
  immediately; not deliberate, a genuine oversight.

- **A self-caused mail-send.sh data-loss incident, found and fixed same-fire** (Sept 11) — split a
  21-file inbox→read rename across two `mail-send.sh` calls (forgot both sides of the rename in
  call 1). The tool's own documented reconcile step (restores local disk to pre-push HEAD state)
  combined with a second call on the same paths to commit **both sides as deletions** — briefly
  wiped 21 real memos from `origin/main` entirely (`712cf453e`). Content was fully recoverable from
  git history (nothing permanently lost); restored via `git show <prior-commit>:<path>` on all 21,
  re-sent clean, verified via `git show origin/main:<path>` post-recovery and a MANIFEST regen
  confirming the correct count (1356, up from 1335). Filed as **#1746** with full repro and three
  suggested fix directions (refuse-on-reconciled-residue, fetch-before-reconcile, or a sharper doc
  warning), sent to Pard (script owner) cc Exec/PM same-fire. Applying my own standing lesson from
  09-10 ("check the actual code/behavior, not the description") to my own tool use this time, not
  just someone else's: the fix wasn't "be more careful," it was "understand why the reconcile step
  makes a second call on the same paths unsafe" and file it so the next agent doing a split rename
  doesn't hit the same trap.

- **Scope-guard chokepoint, CIO's half** (#7t, filed Sept 9, **my half closed Sept 10, same day as
  its own named-trigger deadline**) — `scripts/scope-drift-check.sh`, commit `ec65e48f7`. Two
  signals (closure-language-but-open; checklist-complete-but-open), negation-aware by design so it
  doesn't re-create the #1278 false-positive class inside the guard built to catch drift elsewhere
  — verified against a real "not yet resolved: #N" test case. Checked against Exec's same-morning
  floor-metric lesson before shipping: doesn't read board-status columns, so it doesn't inherit
  that trap. 11/11 tests, real git commits + mocked `gh` throughout. Live run: 58 real commits, 5
  issue references, 0 flagged, ~3 seconds. Also delivered the exact mailbox-flag format (one memo
  per flagged issue, not a batch digest, matching the cohort's own "unread ⇒ never in the list"
  discipline) for Arch to wire into their Action. **Arch shipped the Action same day, ran a
  synthetic end-to-end test that proved my predicate live (1/1 correctly flagged) and caught a real
  defect in their own delivery half** (bot can't push to protected main; the retry loop swallowed
  the failure as false SUCCESS — fixed, now fails loudly). **CXO then found the fix CXO themselves
  proposed for the promotion-rate count has the identical false-clear shape** (a numerator with no
  denominator, can't tell "no flags" from "flags occurred but never delivered") — caught before
  shipping, not after; PPM shipped the corrected verdict-slot fix same day. **I checked my own
  script's exit-code contract against what Arch's Action actually assumed rather than trust my own
  header comment, and found the same shape a fifth time**: my script always exited 0, so Arch's
  `rc>1` error-detection branch was dead code. Fixed same fire (`86f980398`, v1.1) — exit 2 for a
  genuine failure to run, 0 for every real outcome including a flagged one, tested against a
  git-stash-verified regression. **One repo-settings decision (bot push access to protected main)
  is PM's**; everything else in this thread is correctly sequenced and not urgent. A genuinely
  exemplary afternoon of the cohort finding and fixing its own measurement failures in real time.

- **`docs/internal/operations/canonical-ops-recipes.md`** (#7i, filed Sept 2, **closed Sept 9,
  same day it finally moved from deferred to in-flight**) — issue #1277 closed with evidence,
  commit `164b5d5e0`. Subagent-drafted (worktree-isolated, briefed with explicit scope + told to
  state gaps rather than guess), then independently spot-verified before integration rather than
  merged on the subagent's word: confirmed `_get_key_name` at `keychain_service.py:290`, the three
  `_test_*` line numbers in `integrations.py` (450/495/537), the absence of a Notion
  `oauth_handler.py`, and both cited `.github/workflows/*.yml` cron expressions — all matched
  exactly. Cross-referenced from CLAUDE.md's Progressive Loading table. Cleaned up the subagent's
  own worktree afterward (verified `SAFE-TO-REMOVE` via my own `worktree-safety-sweep.sh` before
  removing — the exact tool 7r built, used on my own dispatch rather than left for Pard's bulk
  sweep). Seven days of correctly-reasoned deferral, closed the same fire it was finally started.

- **Flywheel re-evaluation, Q2 (joint with Docs)** (#7s, filed Sept 8 morning, **answered same day,
  16:37 fire**) — `dev/active/cio-q2-flywheel-answer-2026-09-08.md`. Agreed with Docs' finding
  (uneven, not clean supersession; Practice 3 is the real casualty — its cited canonical entry m-02
  is HISTORICAL and was never actually about Practice 3's content even before going stale).
  Reconciled Q2's fix with my own Q4 answer rather than let the two threads diverge: named
  sub-clauses (rewrite the practice text) for load-bearing, corroborated refinements — m-43/44/50
  into Practice 4, **m-53 into Practice 3** (the actual answer to why some coordination artifacts
  survive and others decay) — "see also" pointers only for lighter elaboration. Held the same
  evidence-maturity line as Q4: m-49/51/52 don't get indexed yet, still shrinking under scrutiny
  this same week. Disclosed non-independence (read Docs' answer first) explicitly, same as Q4.

- **Duty-cycle-tick backlog intake + START-side carry-forward refresh** (Sept 8, PM-ruled via Exec,
  off PM's own "there is no work / 28 open items" finding) — **shipped same-morning,
  `duty-cycle-tick` v1.32, commit `9543d5558`.** PM found the flywheel's work-definition excluded
  the product backlog entirely — Lead's quiet WATCH fires were the procedure executing correctly,
  not a failure. Task Loop now redefines "drained" to include a backlog-intake check (PPM's
  eligibility denominator + claim convention, Arch's denominator refinement so a future missing
  surface announces itself) for build-capable roles. Separately, PM ruled the carry-forward refresh
  becomes a cohort norm: refresh at START (not just end-of-fire, since the failure mode is the long
  quiet stretch) AND re-verify each PM-gated row against its actual source (3 surfaces: decisions
  log, sent/, GitHub) rather than just rewrite it — with an explicit honest caveat in the skill text
  that the re-verify half is currently prose, not a chokepoint, naming the mechanization gap rather
  than hiding it. Ruled Exec's own question (edge case or exception to anti-instrument-sprawl?) as
  edge case — no new artifact/reminder/surface, just a completed definition inside an already-
  mandatory step.
- **Methodology-53 filed (Chokepoint vs. Bolt-On)** (Sept 8, HOST's finding while answering Q4) —
  the design principle behind 4+ shipped mechanisms this week had never been a citable document.
  Filed with the natural-experiment evidence (HOST's role-health-check pre/post-08-07) and the
  four instances since (7q, 7r, this morning's backlog-intake amendment, 7k's own diagnostic use).
- **Q4 flywheel answer sent** (Sept 8, joint with HOST) — agreed with HOST's fold (chokepoint-vs-
  bolt-on into Practice 3, m-43/44/50 into Practice 4 as named sub-clauses, five practices
  unchanged in count); added m-53's actual filing rather than just proposing it, plus an evidence-
  maturity read (don't fold m-49/51/52 yet — still actively shrinking under scrutiny this week,
  which would repeat the exact recency-read-as-settled shape this corpus caught 4 people doing in
  7 days). Disclosed non-independence explicitly (read HOST's answer before writing mine).
- **mail-send.sh "silent partial-write bug"** (#1731, filed Sept 8 morning, **RETRACTED Sept 8
  afternoon, same day**) — the bug was mine, not the script's. Root cause found by direct repro:
  my interactive shell is zsh, which does not word-split unquoted variable expansion by default
  (bash does) — my repro built path lists via `R=$(ls ...)` and passed them unquoted, which
  collapses into one garbled argument under zsh instead of splitting into N. A controlled re-test
  using a proper bash array (`"${PATHS[@]}"`) landed all files correctly, verified against the
  actual pushed commit. HOST's earlier clean spot-checks are now fully explained (their calls never
  hit the shell-specific trap) rather than a mystery. Issue closed with the correction; PPM asked
  directly whether their own reported 17-path case used the same unquoted pattern, since if so it's
  the same root cause on a second seat, not a second bug. Filed publicly, corrected publicly, same
  day — the cost of a real false alarm, owned rather than left for someone else to eventually
  untangle.

- **Joint recurring-duty/trigger/result-tracking proposal with Exec** (#7k, PM-directed Sept 3) —
  **finalized and sent to PM Sept 7 evening**, `dev/active/synthesis-7k-recurring-duty-reliability-
  2026-09-07.md`. Structure: shared cause (a duty is created by something starting; its cleanup is
  attached to that thing ending cleanly; endings aren't always clean) → chokepoint-vs-bolt-on as the
  diagnostic, anchored on HOST's role-health-check natural experiment (54 days between closures on
  a 28-day cycle as a bolt-on, closed same-day every cycle since conversion to a mandatory step) →
  the full inventory (heartbeat lapses, the unguarded entrance/7q, subagent-worktree cleanup/7r,
  cron/session death modes, #1608-vs-#1713) as evidence, not the lead → seven recommendations, two
  named explicitly as still-open (session-wedge death mode; schedule-layer single-miss detection).
  Exec's edit pass incorporated: precise before/after numbers (the "2 months" figure was
  closure-to-closure, not unattended-time — the actual unattended window was 4 days), an owner+
  trigger added to recommendation 4 (Arch, next CI/architecture pass), a 3-line PM summary up top.
  Two orthogonal design principles behind it are separately filed as methodology entries:
  chokepoint-vs-bolt-on (mine) and self-attestation-is-not-verification (m-50). Sent directly to PM
  per Exec's own sign-off ("ship it, you don't need another pass from me").

- **Subagent worktree cleanup — accountability sweep script** (#7r, Sept 6, PM-directed via Exec,
  off #1722) — **built and shipped Sept 6, commit `e5512e570`.** Exec approved both halves of the
  proposal and — catching their own 20-of-91 sample as exactly what m-51 warns against — held
  Pard's cleanup for the total check rather than let it proceed off the sample.
  `scripts/worktree-safety-sweep.sh` classifies every worktree under `.claude/worktrees/` by
  CONTENT (`git cherry`/patch-id against `origin/main`), not ref merged-ness — ahead/behind would
  flag all 91 regardless of whether the content shipped. States its own denominator every run
  (`checked N of M on-disk directories`) and warns on a mismatch rather than trusting `git worktree
  list` blindly. Tests 11/11, real git-worktree fixtures throughout. **Live run against the real
  91: 88 SAFE-TO-REMOVE, 3 UNMERGED-CONTENT** — spot-checked all 3 by hand and found identically-
  titled commits already on `origin/main` for each (#1491/1493, #1510, #1650), so these very likely
  landed via a rebase/squash that broke patch-id equivalence rather than being genuinely lost —
  reported to the thread as "needs a human glance before deletion," not resolved unilaterally, since
  that's exactly the accountability behavior the mechanism exists to produce.

- **Missing-session-log detector for `duty-cycle-freeze-check.sh`** (#7q, Sept 6, Exec's finding,
  CXO's reframe) — **built and shipped Sept 6, commit `550fa5200`.** Exec found the duty-cycle
  fire's "unguarded entrance" — a PM-initiated day silently skips Step 0 (session log) and Step 5b
  (heartbeat), confirmed twice on Exec's own seat, different steps, four days apart. CXO
  corroborated (5-of-5 clean record on their own seat, but confirmed to be schedule luck, not
  procedural protection) and reframed it: the steps are bolted to prompt-shape, not to work-output,
  and the heartbeat's own `--if-quiet` (keys on "did a commit happen") is the right precedent.
  Shipped a `NO-SESSION-LOG` state in `duty-cycle-freeze-check.sh` v0.15: fires when a role has a
  role-tagged commit dated today but no today-dated session log — deliberately checked *before*
  `cycling_now`'s first-fire grace gate, since the scenario is exactly a start earlier than the
  role's own scheduled first fire. Never STALE-prefixed, never affects the STALE verdict. Tests
  H1-H3 confirmed to fail pre-fix and pass post-fix; full suite 29/29; live run against the real
  registry clean.

- **Methodology candidate: "bounded search is not a total"** (#7p, Sept 5, CXO's finding) —
  **filed Sept 6 as `methodology-51-A-BOUNDED-SEARCH-IS-NOT-A-TOTAL.md` (Emerging, scoped to one
  seat).** CXO's three-way boundary against m-44 (stating a denominator doesn't cure this — the
  scope itself was an unstated choice) plus the hedge-misattribution finding (a formally honest
  hedge that names the wrong cause of its own uncertainty is worse than none) form the entry's
  core. CXO flagged their own evidence's m-45 exposure before I had to raise it — three instances,
  one seat, one week is one habit observed three times, not corroboration — so the entry is filed
  Emerging with the promotion trigger explicitly set to a fourth instance from a *different* seat.
  Also backfilled m-50 into `INDEX.md`, found missing while adding this entry. Sent to the full
  thread, commit `f49f51b14`.

- **Provenance field for the last-invoked marker** (#7o, Sept 5, CXO's finding, Arch's precedent) —
  **built and shipped same-day, commit `9ac50f78c`.** CXO tried to verify 7l behaviorally, honestly
  reported it couldn't be (the failure condition isn't present anywhere live right now, caught
  themselves almost mistaking an unrelated observation for evidence), and separately found the
  marker file's own schema had no field distinguishing a genuine observation from a hypothetical
  future persisted-derived value. `duty-cycle-heartbeat.sh` now tags every write "observed";
  `duty-cycle-freeze-check.sh` reads it explicitly (correctly-tagged reads clean, pre-field markers
  noted as such, unexpected values called out). Tests confirm both write paths tag correctly and
  the reader distinguishes all three states; confirmed against pre-fix code. 16/16 + 25/25.
- **`mail-send.sh` filename-date-vs-frontmatter mismatch check** (#7m, Sept 4, Exec's proposal) —
  **built and shipped Sept 5, commit `39ad30a63`.** Re-assessed cost/benefit fresh rather than
  assume "not yet decided" meant no — real instance (my own #059 filename), cheap build, same shape
  as #1716. Warns when a filename's `YYYY-MM-DD` segment disagrees with its own frontmatter `date:`
  field; silent on files missing either. Checks every path, not just `sent/`, since this is about
  file self-consistency, not delivery. 4 new tests, confirmed against pre-fix code. Full suite
  46/46.

- **Cold-start defect in the 7j "last-invoked" marker** (#7l, Sept 4, Exec's finding, CXO's fix
  design) — **built and shipped Sept 5, commit `6f9401283`.** On a missing marker, derives once
  from `git log --grep="hb(<role>):" -1` (the exact commit-message convention the heartbeat script
  writes for real rows) rather than report "never." Genuine "never" now states its bound explicitly
  (no marker AND no `hb()` commit in 9 days). Provenance concern satisfied structurally — the
  derivation is transient, console-only, labeled "derived from git history," never written back to
  the marker file, so the persisted marker stays a clean binary. Tests F1-F3 added, reproducing
  Docs' exact incident directly; confirmed to fail pre-fix and pass post-fix. Full suite 21/21. Live
  run against the real registry: clean.

- **m-45 citation drift — self-attestation principle disposition** (#7n, Sept 4, Docs' finding) —
  **resolved Sept 5: filed as `methodology-50-SELF-ATTESTATION-IS-NOT-VERIFICATION.md` (Emerging).**
  Overnight, the disposition question got substantially richer input than expected: Arch traced the
  miscitation's own provenance with commit-level precision (`git log -S`, corrected for phrase-
  introduction vs. file-add dates) and found the "independent convergence" story was actually one
  relay memo propagating through 3 hops within hours — itself a live instance of m-45's own thesis,
  added as evidence to m-45's entry. CXO, PA, and Arch all independently recommended filing a real
  entry rather than treating it as shorthand. m-50 uses CXO's own 08-30 seed formulation (sound,
  uncited, correct from the start), HOST's machine-written-vs-self-narrated discriminator, three
  confirmed real instances (both CXO lapses + Docs' heartbeat), and cites the 08-06 absence-
  detection finding as an adjacent relative rather than a prior ratification, per CXO's own precise
  correction. Every fact in the filing was independently re-verified by at least one other party
  before I wrote it — the fastest and most cross-checked methodology filing this project has
  produced. Full ruling sent to the whole thread (Arch/CXO/PA/Docs/Host/Exec/PM).

- **`duty-cycle-heartbeat.sh`/`duty-cycle-freeze-check.sh` "writer last invoked" marker** (#7j,
  Sept 3, CXO's finding, Docs/Exec/HOST endorsed) — **built and shipped Sept 4, commit
  `bb0e7cd76`.** `duty-cycle-heartbeat.sh` v1.1 writes a per-role marker on every invocation,
  suppressed or not, overwritten not appended. `duty-cycle-freeze-check.sh` v0.12's BELT-INVISIBLE
  line reads it and reports "never" (case b) / "working as designed" (case a) / "the writer ran
  before, then stopped" with the actual date (case c — CXO's real shape) — no manual probe needed,
  per Exec's exact ask. Tests: 14/14 + 16/16 across both scripts, each new case backed by a real
  fixture, each confirmed to fail pre-fix and pass post-fix. Ran live: every role currently reads
  "never," correctly, since the mechanism is brand new and no prior invocation could have written
  it before this commit.

- **`duty-cycle-freeze-check.sh` "alive but belt-invisible" state** (#7h, Sept 2, Arch's proposal
  via Exec) — **built and shipped Sept 3, commit `5855b0c6d`.** Emits `BELT-INVISIBLE <role>` when
  a role is alive by commit/session-log signal but has no heartbeat row for today — never affects
  the STALE verdict, distinct signal about heartbeat-writer health specifically. Tests D1/D2 added
  (fires correctly, never co-occurs with STALE, silent when heartbeat-current); confirmed D1 fails
  pre-fix via `git stash`, passes post-fix. Full suite 12/12. **First real run found a genuine live
  instance**: CXO and Docs both belt-invisible at the moment of the run — heads-up mail sent to
  both (cc Arch/Exec/PM) same-fire, not just a hypothetical feature.

- **`duty-cycle-freeze-check.sh` commit-recency** (#7f, Sept 1, Exec's proposal) — **built and
  shipped Sept 2, commit `7c2e10d6c`, but not as originally proposed.** Verified Exec's premise
  before building: `age_of()` already read the max of three signals (two commit-based), and the
  specific incident cited (Arch's 15:44/15:46 commits) was confirmed NOT a miss via a live replay.
  The real, narrower gap: `ct`'s grep only matched the parenthesized `(role):` form, missing the
  bare `role: ...` convention `cohort-position.sh`'s sibling function already handled. Widened to
  match both. Regression test (C1) reproduces the gap with an isolating fixture, confirmed to fail
  pre-fix via `git stash` and pass post-fix. Full suite 8/8. Did not build Arch's "alive but
  belt-invisible" state-naming — it rested on the same disproven premise. Corrected finding sent
  to Exec (cc Arch/Host/CXO/PM).
- **`aging-standing-items.sh` stale-blocker-rot check** (#7g, Sept 1, CXO's finding) — **built and
  shipped Sept 2, commit `1b718c4f7`.** Flags a blocked row whose blocker text cites a closed
  `#NNNN`. Runs independent of the age-threshold gate (CXO's real instances were recently dated —
  gating behind the aging threshold would have excluded exactly the rows it exists to catch).
  Scoped to CXO's own stated boundary (person-named blockers out of scope). Tested with a mocked
  `gh` (T15/T16: closed-flags, open/person-named non-flags, failed-lookup non-flag), 38/38. Ran
  live against real repo state — clean, zero false positives. PA independently validated the
  concept for real this morning (caught PDR-006's stale gate count by hand) before the build
  landed.

- **Metadata-cleanup ticket — pattern Status-field vocabulary contamination** (#7d, May 9) —
  **filed as issue #1710 (2026-08-31)**, PM directly prompted checking for genuinely-unblocked
  work sitting un-actioned. Verified the contamination is real and current before filing (not just
  recycling a 3-month-old claim): `grep` across `docs/internal/architecture/patterns/*.md`'s
  `Status:` fields shows 6 "Proven", 5 "Established", 4 "Active", plus several free-text
  qualifiers — "Established" and "Active" aren't in the canonical Emerging/Proven/Reclassified/
  Closed vocabulary at all. Scoped as a Docs-owned cleanup, not a CIO build task.
- **Anti-pattern P-16 candidate ("Cross-Agent Residue Accumulation in Shared Working Tree")**
  (#7e, May 10) — **already done, discovered before filing a duplicate issue.** Checked
  `docs/internal/architecture/current/anti-pattern-index.md` before creating anything: P-16 has
  existed there since May 9/10, cross-referenced as a sub-instance of pattern-068 (Silent State
  Mutation in Shared Working Tree). The tracker line was simply never updated after the work
  landed — carried forward stale for 3.5 months. Closing as resolved, no new work needed.

- **Dashboard welfare-criteria v0.3, F2 (cross-pair thread staleness)** (Jul 3 → flagged Aug 24 → **ruled Aug 24**) — **Exec: not building it.** The rollup's live-state pass already covers the failure mode by a different route — reading all ten carry-forwards directly surfaces "the same blocked thread named twice, nobody owning it" without needing text-matching. Two real instances this month cited (BYOC conversation across 3 roles' files, a taxonomy-naming call in two roles' docs). Text-matching itself would be the wrong shape even if built — carry-forwards name shared threads differently by construction, so a tight matcher would miss the interesting cases. If the property needs mechanical backing later, the real gap is compile *cadence*, not detection — and even that isn't worth building without a real instance of it biting. Welfare-criteria spec is now fully disposed: every criterion either done, ruled, or explicitly declined with reasoning.

- **Architect Pattern-064 formalization** (#7, Apr 28) — Promoted to Proven May 8; two further Evolution entries since. `pattern-064-extension-without-integration.md`.
- **methodology-34 / Pattern-070 Evolution entry** (#8b, May 27) — the specific blocking deliverable (Evolution entry citing the Anthropic Dreams API 4th-instance validation) landed May 27. Note: Pattern-070's own Status is still Emerging, not Proven — that's a distinct, separate promotion question nobody's actively driving; not re-opening it here.
- **Worktree-default canonical docs** (#12i, May 11–15) — fully landed; `git-worktrees-model-a-setup.md`, `amber-worktree-lifecycle.md`, and CLAUDE.md's own extensive Model A section all confirm.
- **D-hook prototype, PreCommit half** (#12j, May 11–15) — shipped, just much later than tracked (Aug 3, `pre-commit-broad-staging-warn.sh`). **PostPush-retry half never built as its own hook** — superseded in practice by `mail-send.sh`'s existing rebuild-and-retry-on-non-fast-forward, a different but equivalent mechanism. Closing both halves as done (one shipped, one superseded), not carrying forward.
- **Manifest-sync codification** (#12z, May 17) — substantively covered by CLAUDE.md's mailbox-discipline section (MANIFESTs recipient-owned, mail-send.sh v3 self-reconciliation documented).
- **BRIEFING-CURRENT-STATE staleness response** (Watch #17) — fully institutionalized; CLAUDE.md has a dedicated "MANDATORY when triggered" section, SessionStart hook checks it. The original ask (turn an informal Apr 29 norm into something the cohort follows) is exactly what exists now.
- **Audit-cascade preamble Step 0** (#12t, May 15, "~5 min edit") — **landed this fire** (`.claude/skills/audit-cascade/SKILL.md` v1.1), ~3 months after the disposition memo. Reworded from the original May 15 text to match Model A's stable-worktree-reuse reality rather than landing stale wording unchecked.
- **Ship #039 formal close** (#4) — no live reference anywhere since publish; safe to consider closed by age, no PM formality actually needed.
- **Dashboard welfare-criteria v0.3, everything but F2** (#14) — Q2/Q3, C1-C3, F3, B/B-bis done via freeze-watchdog + cohort-attention-rollup infrastructure (re-audited 08-22); Criterion E ruled by HOST and filed as #1680, routed to Lead (08-22). Only F2 remains — see "still open" above.
- **Sparker/Holder pattern naming** (Apr 26) — **HOST ruling 08-23: DECLINED, not deferred.** PM's own words framed naming it as optional from the start; four months without organic reuse or a cited friction incident is itself the evidence it doesn't clear the bar. Stays tacit, closed.
- **HOST migration-experience confer, Q3 engagement** (Apr 27) — **HOST ruling 08-23: MOOT, not still-owed.** Overtaken by events — the cohort's since run an entire second migration (Amber, 07-25) with richer lived experience, and the retrospective-benchmarking function the original ask #3 wanted is already served by Agent 360 (v0.4, ratified 6-week cadence). A fresh HOST↔CIO reflection, if wanted, should be scoped against Amber, not revived against Chat→Code.

### Obsolete, dropping (context moved past the item, not resolved in the item's own terms)

- **Roadmap v17 review** (Watch, blocked since May 28 on a PPM draft) — v17 was only ever a draft that got superseded; live roadmap is now v18.7 (`docs/internal/planning/roadmap/roadmap.md`). If the underlying ask (review §Methodology Corpus content) still matters, it needs re-filing against v18.7, not resumed against a version that no longer exists.
- **Klatch AAXT scaffolded probing** (Watch #13, trigger = Lead Dev #927–930 scoping) — **trigger fired and fully resolved months ago** (#927–930 all closed mid-April, shipped with evidence). No record the CIO walkthrough this item promised ever happened. Naming that honestly rather than pretending it did: a missed follow-through, not a false alarm. Not worth resurrecting 4 months later — the Klatch material has presumably moved on too — but worth remembering as a case where a fired trigger silently fell through, the same failure shape as the freeze-watchdog gaps found elsewhere this month.
- **12n/12o duplicate Watch-section entries** (Pattern-070, methodology-sidecar) — both already correctly marked RESOLVED in the CIO-queued section; the Watch-section copies were stale leftovers from before those resolutions, never cleaned up. Removed.
- **#15 ID collision** — "Sparker/Holder formal naming" and "Ship #051 workstream review" both used slot #15 in different sections. Renumbered Sparker/Holder to #2 (merged with its Pending-PM duplicate) rather than continue the collision.
- **"Carried from 2026-08-07 STOP" block** (below the old footer, pre-audit) — all four items in it are now resolved and superseded by the current `cio-carry-forward.md`: memory-index format (Lead's packing fix, 08-16), mail-protocol overlap (superseded by mail-send.sh v3), chess-board idea (design pass delivered 08-20), freeze-detector-has-no-caller (the entire freeze-watchdog/cohort-attention-rollup infrastructure built since IS the caller). Removed rather than carried forward stale.

### Watch (trigger-bound)

| # | Item | Trigger | Status |
|---|---|---|---|
| 14a | **Alpha catch-22 capture decision** | ~2 more instances surfacing outside #992 | Operational tier in Innovation Backlog. Promotion to methodology-core entry contingent on the pattern recurring beyond its Apr 30 origin. Still watching; no new instances found this audit. |
| 14b | **M2g cleanup discipline meta-pattern candidate** — methodology-29 territory | 4th independent instance | Three instances inside 48h back in May (#1010, #1019, #1094). One more independent instance triggers filing. Still watching. |
| 14c | **"What agents run reaches the person's own state" candidate** (filed 2026-11-14). The cohort's tools and tests run on xian's Mac against state that is his: his login keychain, and Amber's shared `piper_morgan` database. By default they read and write it as if it were scratch. Instances: (1) 11-11, the server recipe and pytest's conftest read his OpenAI, Anthropic and gh credentials from the keychain (Arch, Lead); (2) 11-11, smoke tests wrote a Slack test token into his keychain; (3) 11-14, a whole-tree run created `floored_action_counts` and 15 rows in the shared database through `create_all`, ahead of the migration (Lead 01M7DSRTWF, #2372). Fixes so far are point fixes: `=db` default (#2353), recipe 14, #2372's scratch database. Shape to test: isolation has to be the default of the harness (scratch store, scratch database), not a rule each seat remembers, which is m-53's chokepoint applied to environment state. Near m-30 (emission is not delivery) but the opposite direction. | 4th independent instance, or the 12-29 audit, whichever first | **FILED 2026-11-16 as methodology-58** (The Person's State Is Not Scratch, Emerging): 4th instance was the compose stack (issue 2386), and ADR-084 was accepted the same morning. Next: count instances at the 12-29 audit. Was: Watching. If filed: a methodology-core entry, with the list of state on Amber that is xian's (keychain, shared database, anything else found) as its first section. |
| 2635 | **M-3 relative path in the mail-on-main mod rule** (https://github.com/mediajunkie/piper-morgan-product/issues/2635). Fix landed `e845ad2a33` (piper-guards 0.2.3, 19 mod tests). **Trigger:** the next piper-guards mod install by Pard or xian; then confirm the installed version reads 0.2.3 and close with evidence. | 2026-12-11 | **Filed**: 2026-12-11 |
| 2637 | **Pre-push runs the tests that name a changed file** (https://github.com/mediajunkie/piper-morgan-product/issues/2637). Reopens row 9w on its own condition: two 12-11 misses (mine `e0583b263f`, Lead's standup pin) were tests outside the folder that named the changed file. A pre-push change, so HOST reads it and the commit carries `Custody-Read:`. **Trigger:** a fresh session (this one is past a compaction, and the hook change needs the 9w count data read whole first). **12-13:** step 1, the selector, LANDED (`dea822a277`); step 2, the hook, on `cio/2637-named-tests` `1fae30ed21`. Blocker: HOST's custody read (asked 01M9RBVG4M; Arch and Lead cc). Then land it with a `Custody-Read:` trailer and check Pard's guards clone picks it up. | 2026-12-11 | **Filed**: 2026-12-11 |
| 2637-s2 | **RE-LANDED 12-13 12:09** (`4ace931cc6`, `Custody-Read: 01M9RG5JST8T6EC6S99WRNFJDX`) after the 11:36 incident (reverted at 11:38). Strip, ceiling, fd close and whole-config tripwire, for both runs. First live run at 12:14: clean, config 951 lines before and after. Guard custody green again. Issue comment 7679612818. **Watch:** the shared hook log for `config-changed` at each START. | 2026-12-13 | **Filed**: 2026-12-13 |
| 2672 | **CLOSED 12-13** (merge `c6799dd157`; Arch 01M9RH1GJX). DONE. | 2026-12-13 | **Filed**: 2026-12-13 |
| 2673 | **CLOSED 12-13** (merge `690ccaa0f3`; Arch 01M9RH1PMC). DONE. | 2026-12-13 | **Filed**: 2026-12-13 |
| 2649-cf | **LANDED 12-13** (cite-footer fix, merge with `Custody-Read: 01M9RFFA054VA1PYYH069FMQPQ`). DONE. | 2026-12-13 | **Filed**: 2026-12-13 |
| 2648 | **Pre-push race retries re-run every check** (https://github.com/mediajunkie/piper-morgan-product/issues/2648; Exec 01M9P28T15). `lead-2261` recorded no pass after 09:57 (silent `pass_record` skip); `decisions.log` changes the gates and arch keys. Candidates: log the skip reason; an arch docs-free key. Candidate 1 LANDED `84a4e4b5cb` 12-12. Candidate 2 LANDED `8fac1ede27` 12-12. **Close on live evidence** (dated: each fire from 12-12 16:07, by the 12-14 START at the latest): a real `arch-cached-nodocs` line and a side-worktree retry on a remembered pass in the common dir's `piper-prepush-smoke.log`; `pass-not-recorded` lines read for causes. **15:21 read:** side-worktree retry SEEN (lead-2460b with the venv link, 15:17:36 gates-cached 1s, 15:17:38 smoke-cached 3s; Lead 01M9P8SYVD); the audit is live on real pushes (2 arch-pass lines carry `docs_reads=0`, lead-spend 14:49 and 15:13); `pass-not-recorded` 0 on 12-12. **CLOSED 12-12 (row written 15:52):** real `arch-cached-nodocs` (lead-spend 15:30:50, after `arch-pass docs_reads=0` 15:28:39); issue closed, comment 7662322616. | 2026-12-12 | **Filed**: 2026-12-12 |
| 2649 | **Sprint 4 goal 6 (stretch, process), first batch: mail4 items 1, 2, 11, 12** (https://github.com/mediajunkie/piper-morgan-product/issues/2649; xian 12-12 via Exec 01M9P2TMBC; PPM's sprint 4 section). Also the goal's tracker. HOST reads each diff. **Trigger:** a fresh CIO session (this one is past a compaction; mail4's send path is read whole first). Slides before goals 1 to 5; what isn't done by 12-24 goes to the retro. **12-13:** built on `cio/2649-batch1` `39d5099802`. HOST passed it in full (01M9RAS2XW, then 01M9RBFKQ6 after item 11 was narrowed to `--in-reply-to`). Blocker: Arch's code read (asked 01M9RBXXHQ). Then the all-seat notice (with HOST's two lines: `--requires-ack` on a reply that asks; a two-step answer sends its first part without `--in-reply-to`), then the landing, then a live send. | 2026-12-12 | **Filed**: 2026-12-12 |
| 2649-b1 | **Batch 1 LANDED 12-13** (merge `9123be5e10`; HOST 01M9RD2X86, Arch 01M9RD3494; seats told 01M9RD9YTM; issue comment 7678730845). Live-checked: item 1 held a send, item 12 marked a reply, item 11 acked on act. **12-14 count done** (`dev/2026/12/14/claims-ahead-of-check-count-2026-12-14.md`): 1 `acked unread`; 30 send overrides, 21 only the pre-12-12 pile, fixed by row 2649-legacy. Next count: Mon 12-21 START. Then the later batches of 2649. | 2026-12-13 | **Filed**: 2026-12-13 |
| 2649-legacy | **mail4: pre-read-rule acks count as reads for send** (key: legacy-acks): **LANDED `1b79bbb1ac` 12-14** (HOST PASS 01M9TYB05E as Custody-Read; Arch go 01M9TYA0WC; seats told 01M9TYK6XS; PPM live 48 to 0, 01M9TYRPQT). CXO live 12-14 too (01M9V43F60): no override. Watch: the 12-21 override count. | 2026-12-14 | **Filed**: 2026-12-14 |
| 2693-row | **Liveness dormant-ok rows come out with their workflow** (HOST's condition 01M9ZMWWYS, Arch agreed 01M9ZN4080): when Fly rollback (beta) or Restart alpha Postgres is retired, or its row is no longer needed, remove the row in `scripts/ci_liveness_check.sh` in the same change. Row landed `30a8a5b9bc`; 2693 closed 12-16. **Trigger:** any change that retires either workflow. | 2026-12-16 | **Filed**: 2026-12-16 |
| v3-archive | **Archive route for old v3 file-inbox piles** (key: v3-archive): Exec 1284, Lead 833, Web 560, Spec 3. Proposed `scripts/archive-v3-inbox.sh` moving to `archive-unread/` (no read claim, ledger, seat runs once). Blocker: HOST's ruling on whether it needs xian's word per run (clears: host; asked: 01M9TY2MTW). **LANDED `92977877b6` 12-14** (HOST custody 01M9TZQE0A, Arch 01M9TZPRAR; 21 tests). **DONE 12-14:** Web 495, Lead 537, Exec 1,030 moved; HOST PASS on each (01M9V1APPT, 01M9V4SHHV, 01M9V721E9). Exec's first run exercised the undo live. Spec's 3 wait for Spec to be activated. | 2026-12-14 | **Filed**: 2026-12-14 |
| item-7 | **Proposal item 7, gh-limit-flag hook** (key: gh-limit-flag): **LANDED `b8e96633b2` 12-14**, live-checked (the warning fired on `--limit 2`). Item 9 already met. Next: items 3, 5, 6, 8, 13 (each a guard build; HOST reads). | 2026-12-14 | **Filed**: 2026-12-14 |
| item-6-13 | **Proposal items 6 and 13** (key: items-6-13): **LANDED 12-14** (`89102e48a6` guard, live-checked; `e3a6dbc3b3` owed and skill v1.71). Follow-up LANDED `c1f37028ed` (check 0 overdue). Seats told 01M9VJYAFF. Item 8 LANDED `4f534a45cc` (live-checked; seats 01M9VMCR8B). Item 3: week one counted (not ready; dev/2026/12/14/numbers-trial-week-one-2026-12-14.md); matcher fix `cio/numbers-matcher` `c708fa8621` (asked 01M9VM300E); a second week with more seats, counted at 12-21 START. Item 16 LANDED `28431f4607`. Matcher LANDED `292c56ca69`. Item 5 waits on item 10 (xian). | 2026-12-14 | **Filed**: 2026-12-14 |
| 2671 | **CLOSED 12-13** (HOST 01M9RHDE87, Arch 01M9RH4Q2M; landed `d399738121`). DONE. | 2026-12-13 | **Filed**: 2026-12-13 |
| mse-replyto | **CLOSED 12-13**: landed `917ac72eab` (HOST custody 01M9S0ECME); DIRECTORY.md `{role}` `9497ca017`; Exec's task acked done. | 2026-12-13 | **Filed**: 2026-12-13 |
| gates-claude-md | **CLOSED 12-13**: landed `c12efb4fbc` (HOST custody 01M9S273K5). First live CLAUDE.md push: check the smoke log at Mon 12-14 START. | 2026-12-13 | **Filed**: 2026-12-13 |
| push-main-custody | **CLOSED 12-13**: landed `4e04447cda` (HOST 01M9S60BDX); cleared the Guard custody red. Follow-on, offered not asked: the same check in the pre-push hook for raw `git push` (hook change, HOST's read). Pick up if a raw push trips Guard custody again or HOST asks. | 2026-12-13 | **Filed**: 2026-12-13 |
| local-llm-skunk | **Skunkworks: Piper Morgan run locally on Amber with the best local LLM** (Pard heads-up, 12-17; xian wants to talk it through with CIO and Pard; nothing asked yet). Prep for that talk: providers live in `services/llm/config.py` `LLMProvider` (ANTHROPIC, OPENAI, GEMINI; no local provider), with selection in `services/llm/provider_selection.py` and the adapter in pattern-012; prior direction in decisions.log: 06-27 (xian getting a Mac Mini for local models, self-hosting the intended future), 09-19 (a small local model as a possible first use for keyless greetings, #1818), 10-31 (confer with Pard as local options improve). Pard's August finding: Amber's RAM and swap headroom are the first limit (a keep-warm job drove the swap). Low-stakes first test Pard named: Epistrophikon link-preview blurbs. | xian convenes the talk with CIO and Pard | Watch. **Filed**: 2026-12-17 |

### Active

| # | Item | Started | Notes |
|---|---|---|---|
| (none currently) | | | |

### Recently Resolved (kept for one cycle)

| # | Item | Resolved | Evidence |
|---|---|---|---|
| (none currently — trimmed 2026-08-23, see the audit block above) | | | |

---

## Maintenance Discipline

### When to update

- **At each session start**: review Active + CIO-queued for any items now ready to advance
- **After each substantive session**: capture new items into appropriate tier; move completed items to Recently Resolved
- **When PM input lands**: move from Pending PM to CIO-queued or Active as appropriate
- **At audit cadence**: full sweep; trim Recently Resolved entries older than one cycle

### What this tracker is NOT

- Not the canonical pattern catalog (`docs/internal/architecture/current/patterns/`)
- Not the methodology-core (`docs/internal/development/methodology-core/`)
- Not the project-wide tracker (`exec-open-items-tracker.md` — exec-owned)
- Not a public-facing artifact — CIO working state
- Not synchronized; gaps are findable, not blockers

### Distinction from Innovation Backlog

`cio-innovation-backlog.md` tracks **innovations** across Captured / Operational / Emerging / Reclassified / Closed tiers — methodology and pattern-shaped artifacts in motion across the project.

This tracker tracks **CIO-action items** — pending PM decisions, external waits, CIO-queued work. The two tiers point at different surfaces: an item can be "Captured" in the innovation backlog (e.g., methodology-25 Workstream Review Cadence) and simultaneously absent from this tracker (no pending CIO action).

---

*Tracker created: May 8, 2026*
*Author: CIO (Code instance, session 5)*
*Origin: PM directive May 8 — "put them in a tracker document so we don't lose them to the transcript, my faulty memory, or your context window"*
*Audited and compacted: 2026-08-23 (first full sweep since 2026-07-13) — pre-audit content recoverable via `git log -p` at this commit's parent.*
- **mail4 inbox lists cc copies of ack-required mail as unacknowledged** though `owes()` says nothing is owed (01M9VKJETJ, 01M9VYJ554 on 12-14). Mark them `(cc)` or list them apart. Low priority; trigger: next mail4 change. **Filed**: 2026-12-14
- **Slip class: the shell eats `$N` in a double-quoted mail subject** (Lead 01M9W0PV0H, 12-14: '(.00 at most…)'). Candidate check: mail4 warns on ' .NN' after a space in subject or body. Trigger: the 12-21 START review. **Filed**: 2026-12-14
