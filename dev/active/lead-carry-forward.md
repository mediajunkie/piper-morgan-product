# Lead carry-forward

Times, hashes and mail ids are from tool output in the session log `dev/2026/12/20/2026-12-20-0626-lead-code-log.md`.

## State at 12-20, evening (still one continuous drain)

**Served on beta: `828fac0b06580ad8ff651aab9c55a8051c0a14c9`** since about `17:16` PST 12-20 (run 50706071263; no migration). It carries 2739, 2740, 2741, 2742, 2743, the 2582 first family and the detector gaps. All five of those issues are closed on Web's served reads and CXO's judgement.

**On main, not served: 2582 step 3's second family (web routes), `9ea6545768`, ceiling 39.** HOST's pick (01MAB6TWA92GXK8GKB4VBZYR3D): promote it, then Web drives the moved routes on beta as the seed account, then HOST reads the counters. The precheck at `18:33` was NOT READY on two lines (Tests on `9ea6545768` still running, run 50712587615; a fly-deploy in progress). **Next: re-run `scripts/promote_precheck.sh`, read it whole; on READY re-list the inbox and dispatch alone; then mail HOST and Web the beta commit and run id.** Window closes 21:00 PT; no code push to main while a promotion runs.

**Built, in review (each needs its full suite on the tip, then one squash from a fresh branch off main):**
- **2748 delete fix:** `../lead-2730`, `lead/2748-two-targets`, `2f8913feb1`. The delete confirm gate passes through when the router named more than one target. Asked Arch (review, levers) and HOST (delete-path read): 01MAB77T1K5NJN7770M1CCEM9T. Lands with `Arch-Review:` and HOST's read named. Full suite started at about `18:33` (output `full2748.out` in the scratch folder).
- **2746 part 1:** `../lead-2696`, `lead/2746-release-line`, `bfd18f1d85`. Asked Arch and CXO: 01MAB79WRTEGDZ819SH160G7XC. Full suite not yet run (one suite at a time). No guard file.

**Open questions with Arch (in 01MAB77T1K5NJN7770M1CCEM9T):** the lever for clear (`clear_todos` is not in `FLIP_WRITE_ALLOWLIST`; the live set is xian's secret, through Exec); delete when the router answers clarify (3 of 6 with no session state); whether a corpus row goes in now or with the lever. Not measured: the router with a shown list in session (needs a new PLANNED).

**Queue after those, PPM's order (01MAB4Y49S4YP0EDBDGM4K5BZ9):** 2744 (list caps: ten rows and the overflow paragraph, CXO's words); 2745 ("to-do" spelling; cause not established); 2747's census (Web's seed-account turns only, HOST's method 01MAB4T2SSSCKK4DK5ZFD2VGS2; **Web holds until I name the method**); 2746 part 2 (a paid run, PLANNED to HOST first); 2749 (setup routes call out while holding a pooled session). Then 2582's next family: Slack with `web/utils/llm_key.py`, the rest, and auth last with HOST's per-site read. The method for finding quiet test doubles is on issue 2582 (comment 7899355512).

**Side trees:** `../lead-2730` on `lead/2748-two-targets`; `../lead-2696` on `lead/2746-release-line`; `../lead-2732` on `lead/2582-web-land` (landed); `../lead-spend` holds the 2547 candidates. Stale local branches to delete when idle: `lead/2735-*`, `lead/2582-step3*`, `lead/2582-detector-gaps`, `lead/2582-gaps-land`, `lead/2582-web-routes`, `lead/2582-web-land`, `lead/2739-*`, `lead/2740-*`, `lead/2741-2742-*`, `lead/2743-*`.

**Spend today:** one router read for 2748, $0.0649 on Anthropic (ACTUAL 01MAB6R5SKM5CAH3HB0MCHEYAY). HOST's ledger read after it: Anthropic December $55.0513; OpenAI December $19.4502 of $20.00.

**2547 decline, where it stands:** B's OpenAI run on 12-20 got no reply (62 calls answered "no credits", $0.00 of work, counted $1.2896; ACTUAL 01MA9YTFX0ZN93XMG5KQTWZ27J). Ledger after: OpenAI December $19.4502 of $20.00. HOST: the row stays, nobody writes (01MA9Z7SNDSYPYBG8PF7R4NRGP). **Arch's cut-off (01MA9YW082KGJ4TGNFFQ8KM6PB): credits and ledger room by Monday 12-21 18:00 PT and B gets its read (new PLANNED, HOST's GO, remove the `s3/` error results first); otherwise A lands Tuesday 12-22 under clause 4.** A's squash still needs: main merged in, the full run, mypy gate, custody check.

**Earlier detail on the decline (12-19), still in force:**

**In my hands: the 2547 decline screen (with 2567's example). State at 12-19 21:12 PST.**
- **Candidate A** = branch `lead/2547-decline-screen` in `../lead-spend`, local wip, not pushed, tip `750c5ca602`. Main's prompt plus three lines ("what's the deadline for the launch milestone?" after the meeting example; "change my spending limit to $25" and "make my limit $40 a month" after `create_ticket`), the verb-step and `router_none_stands` exemptions for curated decline keys, CXO's constant, the ledger row (ceiling 38 to 39), the corpus build (`decline:` form in 1283, four rows, probe, builder, 650 rows in the router corpus), the 2413 hash pin moved (`OPENAI_ACTUAL_ID` placeholder still in its docstring: A's OpenAI ACTUAL is 01MA8WVCGKRK9H5AKKMVG251YR), two row-count pins at 650. Full unit run before the pin moves: 25352 passed, 2 failed (those two pins); not repeated since.
- **A's evidence:** Anthropic meets the bar in every cell on both bases (ACTUAL 01MA8W0P65BBBVYBT5SCM34TXE; Arch PASS 01MA8W8F25VN80SCWXRFYRCAB8). OpenAI misses one cell: "set my limit to 100" 2 of 6 on gpt-4o (ACTUAL 01MA8WVCGKRK9H5AKKMVG251YR).
- **Arch's ruling for 12-20 (01MA8WYRG7V8S8062F0X4AQNEK): candidate B** = A with the second line changed to "set my limit to $40 a month". Reads: OpenAI cut down (candidate arm only, 12 phrases x6 and 36 corpus rows x1, 108 calls, cap about $1.30 per HOST 01MA8X2AAS9AXEPB5PSB35ENQQ; tonight's control stands) and the full Anthropic shape (456 calls, about $3.73). Each its own PLANNED with a fresh ledger read; **no call before HOST's GO.** Keep A intact on its commit; build B as a new branch from A's tip (B also needs my example-line pin and the 2413 hash updated).
- **Fallback rule (Arch 01MA8X3SVYZHXX2NYB0Q4GPFZA, PPM, CXO):** a miss only on OpenAI target cells, or no read in time for 12-24: the decline lands with all three phrasings; the OpenAI cell is filed as its own Production issue; the line with more target cells met lands, a tie goes to A; any neighbour, corpus, spending-question or meeting-example miss is NO-GO back to Arch. CXO's conditions: 2547's close comment names the filed issue and its number; CXO reads the three phrasings served on Anthropic.
- **Order, ruled by Arch (01MA8XMGZ8QHWZ23D55YNCDPWS): OpenAI first.** If B does not meet "set my limit to 100" 6 of 6 on OpenAI, skip B's Anthropic run and land A under the fallback. If B meets it but misses any neighbour, corpus, spending-question or meeting-example cell against tonight's control: NO-GO for B, back to Arch before anything lands. If B meets everything on OpenAI, the full Anthropic shape runs; B lands only if it meets the bar there too, otherwise A lands under the fallback.
- **Ledger at 20:54 PST 12-19:** OpenAI December $18.1606 of $20.00 ($1.8394 left). Anthropic's day line resets at midnight Pacific.
- Scratch folder `decline-screen/` holds request files and raw replies (`s2/` for the passing Anthropic run and the OpenAI half). If it is gone: control requests re-render from main with `scripts/router_batch.py render-classifier --base {neutral,piper_md} --label control-{p12,corpus}-BASE --samples {6,1} --phrase-file dev/2026/12/19/2547-decline-screen/{phrases-12,corpus-phrases}.txt`; candidate the same from the candidate tree with label `candidate-…`; interleave control, candidate per row; check every pair differs by exactly the three lines.
- Launch form: memory `reference_keyed_measurement_run_launch_line`. Senders: `dev/2026/12/14/2568-sonnet55/classifier_rendered.py send` (Anthropic), `dev/2026/12/06/2562-trace/send_classifier.py --provider openai`, `dev/2026/12/16/2691-sample/router_sync.py [--provider openai]`. Scoring: `score_decline.py` and `replay_parse.py` in `dev/2026/12/19/2547-decline-screen/` (run `replay_parse.py` from the candidate tree for the candidate arm). pytest needs `--maxfail=30` (addopts carries `-x`).
- Landing: one squash with `Arch-Review:` and `Custody-Read:`; the subject names the ceiling raise and the moved hash pin; the body names the `update_status` effect and the row-count pins (647 to 650).
- **Monday 12-21 evening:** tell PPM whether the decline lands by 12-24. Exec has the warning and its update (01MA8PN22HPZQ80BKMFM85EGT7, 01MA8WW7NZWYZG4EFB4HRRQ4QD).
- New issues from tonight: 2727 ("what's due this week?" answers with the calendar line; owner lead; standing-items row) and 2728 (the router's OpenAI answer to the milestone phrase; Arch filed).

**Waiting on others:**
- xian, through Exec: OpenAI credits and the month-line answer (01MA9YTPQPFBJ4V1RQ80YT46M9 and HOST's pair); his word for the 2577 rollback test (steps: 01MAA1DNB6XP73DN58Z4V1D9V6); beta's Slack transport (01MA8K4RZWFDADVRQ9X8VZD5P6); 2572's one served read; 2159's export counts (tell Exec Tuesday 12-22 evening if not in).
- Unchanged: group D count (xian via Exec); 2580 step 4; 2710, 2716, 2704 (12-24), 2703, 2683, 2676 (12-21); closes deferred on HOST's served reads (2653, 2640, 2643, 2661, 2647, 2610 item 1); 2139 is PPM's call.

**Rules learned today:**
- A test that mocks a function which validates against a registry hides the error that function exists to catch. Run the real function over a stand-in session.
- A census or count change: search all of `tests/` for the old number and the set's members before the full run, not after it.
- A status line about an item untouched for a week: open the issue, its last comments and the tool before the first sentence (three wrong statements today came from memory).
- Run the mypy gate before the review mail, not after.
- A new regex in an intent module trips the binder ratchet. Add a branch to the module's existing pattern, or use plain string tests on the model's sentence; never touch the ceiling.
- Read the commit hook's output before pushing (a format warning reached main on 12-20).
- A background full suite in a tree means no edits in that tree until it ends; build the next change in its own worktree.
- "The handler already handles it" is a statement about one function. Drive the turn through the harness (`_say` in `test_numbered_delete_always_asks_2675`) before saying a path handles a case: on 12-20 the delete confirm gate in front of the handler bound one number and dropped the second target.
- A double that names a scope by string goes quiet when the call site changes scope. After a scope move, log every scope entry a test did not double and compare with the moved files.
