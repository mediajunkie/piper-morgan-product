# Lead carry-forward

Rewritten 18:49 PST 2026-12-27. The session log is the record: dev/2026/12/27/2026-12-27-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first

0. **The 21:46 STOP fire is owed today** if this session restarts before it: final mail check, day arc, sign-off output, the DAY-CLOSED marker as the last line of the log.
1. **2880** landed on main as 3362d89431 (note 01MAXDEADXQJ0KM8C098WSGZ1E). Not promoted: the window (07:00 to 21:00 PT) was closing and CI on the tip had not finished. Next: `scripts/main-ci-status.sh`, `scripts/promote_precheck.sh` read whole, re-read the inbox, dispatch in its own call, tell HOST, served note; then Web's row (r) (PPM 01MAXATS0MYNT3QKRJZCWN5XXR) and CXO's two forms; close per skill. Arch's two nits (01MAXAY2H92C0PACAVBGCNEB3C) are an optional follow-up.
2. **2875** (two repositories get a statement): branch `lead/2875-two-repos-ask` on origin at f857a0ac23 (commit daf3188967 plus a merge of main). Narrow run rc 0 (5380 passed); type gate rc 0; wide run on f857a0ac23 rc 0, 28135 passed, 354 skipped, 0 failed; branch push rc 0. **In review** with Arch, CXO and HOST: 01MAXDWH329223BMHB6N1QP5GT. On their mail ids: one squash with their ids, promote, Web's rows (p) and (q) (PPM 01MAX935ZQ4HJYFF08W4MN97V9), close.
3. **2879** (self-host asks for the code first): branch `lead/2879-selfhost-code-first` on origin at 3d79ac5dd7 (two commits). Rulings: HOST 01MAX9BF8Q8JJR13WJX65TKR2D, CXO 01MAX9KEVS74TYEY62AQ95A9BK, Arch 01MAXAXT5MX7BJMCW3VCFZHBZV (one shared invite block: done as a template macro; order keyed on the page's one value: done in the template; the line's boolean a separate read: done). Pins and the three older setup test files: 102 passed. Branch push rc 0 (gates 16, architecture 202, smoke 588). A run of all of these on the tip was started after the second restart notice, writing narrow2879b.txt, mypy2879b.txt and wide2879.txt in /private/tmp/claude-501/s/864106691684/scratchpad/m1227/ ; if wide2879.txt has no pytest summary line, rerun. **Owed:** rerun the 64 test files naming the setup page on the tip (the list is in git grep for setup.html, setup.js, routes.setup, setup_page under tests, Python files only), both enforcement files, the type gate, the **wide run**, then the review mail to Arch (template and script diff), CXO (the three rendered first screens, the panel heading, the help text in its new place; the password rule already shows under its field, no change) and HOST (the context boolean and the panel script). Say in it: no browser run was made, the script is pinned as text; a page reload restarts at the code screen; beta is hosted, so the served read needs a self-host-shaped run, which Web and PPM must arrange.
4. **2881** (`in 2-3 hours` saves 9 AM tomorrow): owner Lead, after 2875 and 2879; CXO's ruling on the issue is the acceptance.

## State

- Beta serves f082af13f4 (promotion 116: 2878, 2319). On main, not on beta: 2877 (d35e54fecf; no served read) and 2880 (3362d89431). The next promotion waits for the health watch; window 07:00 to 21:00 PT.
- Closed today: 2864, 2866, 2861, 2870, 2873, 2846, 2874, 2878, 2319, 2877.
- 2872 stays open, tied to 2750; no log ask for the bare `clear` reply (Arch 01MAX1TYJB188QZYP9B7PASBJZ).
- Step 2's spend is closed at 2.963049 of 8.00; no paid call is authorised.
- A served read that completes or deletes uses a scratch row (HOST).
- 2764 is blocked on xian through Exec.

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2730: lead/2875-two-repos-ask, clean, on origin.
- lead-2732: lead/2879-selfhost-code-first, clean, on origin.
- lead-2696: lead/land-2880, clean, landed.

## After these

PPM's order: 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.
