# Lead carry-forward — Fable 5.2 seat again since 2026-11-20 08:56 (Opus 5.5 from 2026-11-17 21:30 until then); Model A worktree ~/Development/piper-morgan-worktrees/lead

## STATE 2026-12-12 12:48 (read this first)

- **Model:** Fable 5.2. Log: `dev/2026/12/12/2026-12-12-0637-lead-code-log.md`. Fires today so far: START 06:36, WORK 09:46 and 12:46. The 21:46 fire is the STOP.
- **Beta serves `83c68b8f5e`** (promotion 40, 10:47 PST). On main and not on beta: 2580 step 2 documents and calendar (`890bed7d85`), 2644 (`b7eeaef9a4`).
- **FIRST: promote 2644.** `MIGRATION_APPROVED=no scripts/promote_precheck.sh`; it read NOT READY at 12:37 only for Tests on staging's commit and a deploy run in progress. On READY: re-read the inbox, dispatch in its own command, verify beta's sha, tell HOST and Arch. Then, with HOST's word already given (01M9P00MDF), one count on beta: one public route, 110 requests, status codes only (script `rate_phase.sh` in the session scratchpad; phase B is the telling one).
- **THEN land the batch** in `../lead-2261` on `lead/combined-suite` (tip `337208c76e`): the sign-in log follow-up `9e0543225b`, 2645 (`376d548771`, `eebb5a49ea`), the 2582 health counts `24715f01e3`. All reviewed by HOST and Arch. Suite result file `full-combined.txt` in the session scratchpad `2564/` folder, for commit `e072054ee3`: 25,724 passed, 0 failed. Merge main, then `scripts/push-main.sh --suite-result <that file>` as its own command, never during a promotion. If the scratchpad is gone, rerun the suite.
- **2644 detail stays in mail** until it is served on beta; issues 2644, 2646, 2643 and 2640 stay neutral. After beta serves it, the full account may go on 2644 and it closes with `close-issue-properly`.
- **Next builds, in order:** 2646 sign-in limit (per account first; HOST's numbers 01M9NXBYMR, CXO's lines 01M9NXFTPD, Arch's mechanism 01M9NX7KEA, served test on a tester-owned name on HOST's word 01M9NXYMWY; after 2644 is on beta); 2580 step 2 todos and lists, then projects (mover scripts in the scratchpad; rules in the plan and in today's log); 2643 (needs Arch's word on a job or migration; add an `mcp_oauth_clients` rows line to the counts script in the same change); 2640 (diff to HOST first; fake values built at run time).
- **2582 gate:** once the health counts are served, two `curl https://beta.pipermorgan.ai/health` reads at least 8 h apart, `db_sessions_since_start` rising, `loop_mismatches_since_start` 0, no restart between. HOST reads them. xian's run 2 tonight is the same log command.
- **Waiting on others, all asked:** 2564 close (Arch's read, 01M9NBCDGY); 2641 consent-page row (xian's optional sitting, Exec's card); 2622 (HOST's go); 2618 (xian's phone check); 2531; 2614; earlier xian items through Exec (2577, 2590, 2625, 2267); 2586.
- **Rule from today:** a landing is its own command after the suite verdict is read; use `push-main.sh --suite-result` once 2645 is on main.
- **Known red on Amber only, intermittent:** `test_commit_message_shapes_1934::test_commit_msg_hook_is_a_git_hook_and_any_install_matches_source`.

## STATE 2026-12-11 19:24 (superseded by the block above)

- **Model:** Fable 5.2. **12-11 is CLOSED** (STOP fire 21:46; main 14 of 14 green on `065f2e0f53`, Tests run 48936051621). Next: the 12-12 START. Banked for that fresh session: 2580 step 2 and issue 2636's read. Log: `dev/2026/12/11/2026-12-11-0416-lead-code-log.md`.
- **Beta serves `8c8764fefd`** (promotion 36, 18:38 PST). 1516 is CLOSED (Web's served click and CXO's read passed).
- **All four of tonight's changes are on main, none served. FIRST THING after 07:00 PT on 12-12: `MIGRATION_APPROVED=no scripts/promote_precheck.sh`; on READY, re-read the inbox, then dispatch the promotion in its own command** (`gh workflow run fly-deploy.yml -R mediajunkie/piper-morgan-product --ref main -f promote_to_alpha=true`). No migration. Then mail the served sha to Web, HOST, CXO, Arch, Exec.
  - **2580 step 1** (`f5e6350ab4`): Arch validated it on main. Step 2 is mine to start. Tree `../lead-2460b` is free.
  - **2632** (`d28f75d3d5`, `6a573b28d6`, landed `6e777d74bf`): an open security finding until served. **Detail stays in mail; issue 2632 stays neutral.** After promotion: Web's served check, HOST's read of the served pages, then I write the full account on the issue and close it properly. Follow-up read is issue 2636 (start with `templates/integrations.html`).
  - **2631** (`8f3fc32c7b`): after promotion, Web's keyboard walk and CXO's line on the look; then close.
  - **Credential count** (`44213da7c7`, landed `5b2b2f5ab4`): after promotion xian's usual counts command prints the two credential counts and masked names (asked through Exec, 01M9M8JVSERBXD3HGEW16W7PPW). Any `uuid_not_a_current_user` row goes to HOST the same turn.
  - **Known red on Amber only:** `test_commit_message_shapes_1934::test_commit_msg_hook_is_a_git_hook_and_any_install_matches_source` fails until xian's hooks switch (CIO owns it, 01M9M866EB). A full suite reads 1 failed until then.
  - Side trees `../lead-spend`, `../lead-2261`, `../lead-2460b` are clean and free.
- **Waiting on others, all asked:**
  - **2621: CLOSED tonight.**
  - **2622:** HOST's go or hold on the purge `--write` (count is all 0) and HOST's two reads for the /terms and /privacy lines; then close.
  - **2618:** xian's phone check, through Exec (01M9M2217X).
  - **2582:** two reads of beta's log on 12-12 (xian, through Exec; HOST's command), both 0. Step 2's shape PASSED by Arch (01M9M29A0T): build after the reads; add a shutdown-order pin; one beta log read after step 2's promotion gates step 3; routine, copy HOST on the landing.
- **Waiting on xian (through Exec), from before:** 2577's yes; the MCP app's deploy (2614); 2590's phone check; 2625; 2267's own sign-in. Waiting on time: 2586's coverage floor (tomorrow's :37 run).
- **Slips today, to watch:** counts typed from memory (three times); a mail id placeholder; jsdom tests run while a full suite ran (twice); a cause stated before it was measured; `git grep -E` with `\b` silently matched nothing on this Mac and I reported a zero from it (use a Python scan for a negative claim).

