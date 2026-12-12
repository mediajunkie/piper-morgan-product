# Lead carry-forward — Fable 5.2 seat again since 2026-11-20 08:56 (Opus 5.5 from 2026-11-17 21:30 until then); Model A worktree ~/Development/piper-morgan-worktrees/lead

## STATE 2026-12-12 07:00 (read this first)

- **Model:** Fable 5.2. Log: `dev/2026/12/12/2026-12-12-0637-lead-code-log.md`. START ran at 06:36 on a mail wake.
- **This file was cut down on 12-12** from 143 blocks (398,372 bytes). Older blocks are in git history (`git log -- dev/active/lead-carry-forward.md`) and in each day's session log.
- **Beta serves `83c47a052e`** since 07:27 PST 12-12 (run 48991263918). It carries 2632, 2631, 2580 step 1, 2582 step 1, the credential count and 2564. Served note 01M9NDX5G7W1AZP9DXXC0NWA9C.
- **2564:** landed and served, In Review; waits on Arch's read of the landing (01M9NBCDGYS6VQDD0DWCJRZQ2E). Then close with `close-issue-properly`.
- **2636:** both branches on main (`6740f497c3`, `215cea1840`), not served. Next: promotion, Web's served clicks on the Revoke and Remove buttons, the greeting and the issue card; then the account on the issue and close. **Detail in mail only until served.** 2638 rode the second branch and closes as landed. 2632 waits on HOST's "close". 2580 step 2 (standup) is drafted, uncommitted, in `../lead-2460b`.
- **Asked after the promotion:** Web's served check for 2632 and keyboard walk for 2631; HOST's read of served pages; CXO's line on the button's look; then the full account on 2632 and close both. xian's counts run through Exec; any `uuid_not_a_current_user` row goes to HOST the same turn.
- **Next unblocked build:** 2580 step 2 (Arch: mine to start), in `../lead-2460b`. Then 2627, 2616 (needs Arch's shape; a migration).
- **Waiting on others, all asked:** 2622 (HOST's go for xian's `--write`, HOST's two reads); 2618 (xian's phone check, 01M9M2217X); 2582 step 2 (two beta log reads today, xian through Exec, 01M9M249K4); 2531 (a GitHub reconnect on a seat account; carded by Exec as no rush).
- **Waiting on xian (through Exec), from before:** 2577's yes; the MCP app's deploy (2614); 2590's phone check; 2625; 2267's own sign-in. Waiting on time: 2586's coverage floor.
- **Known red on Amber only:** `test_commit_message_shapes_1934::test_commit_msg_hook_is_a_git_hook_and_any_install_matches_source` until xian's hooks switch (CIO, 01M9M866EB).
- **To watch:** a collection run with `-o addopts=""` shows 29 false errors; collect with the project's own options. Count nothing from memory.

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

