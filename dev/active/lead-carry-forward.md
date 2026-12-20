# Lead carry-forward

Times, hashes and mail ids are from tool output in the session log `dev/2026/12/19/2026-12-19-0647-lead-code-log.md`.

## State at 12-19 19:28 PST

**Served on beta: `5d92eb1766`** since 16:47 PT 12-19. **No promotion before the 06:46 fire on 12-20**: the second `/health` read for 2582 (uptime under `services.uptime_seconds`, at least 8 hours after the first at 16:47:48 PST) comes first.

**On main, not promoted:** `0a4e809f8a` (degradation tests, test-only), `c40fe33fb2` (2547 Slack sender-only lines), `9d97296398` (a direct message is known only by a `D` channel id). Main's CI read 14 of 14 green at 19:07 with a Tests run for `9d97296398`.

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

**12-20 06:46 fire, first:** second `/health` read (2582), then the rollback dry run and the run-steps card to Exec (2577, recipe 17). A real rollback needs xian's word each time.

**Waiting on others:**
- Beta's Slack transport, HTTP events or Socket Mode: xian through Exec (01MA8K4RZWFDADVRQ9X8VZD5P6). CXO's served read of the Slack lines waits on it.
- 2724, 2723, 2722, 2720 closes: Web's 12-20 reads and CXO's judgement. Reconcile 2720's Wanted list before closing it.
- 2572: xian's one served read (asked through Exec). 2159: tell Exec Tuesday 12-22 evening if xian's export counts are not in.
- Unchanged: group D count (xian via Exec); 2580 step 4; 2710, 2716, 2704 (12-24), 2703, 2683, 2676 (12-21); closes deferred on HOST's served reads (2653, 2640, 2643, 2661, 2647, 2610 item 1); 2139 is PPM's call.

**Rules learned today:**
- A test that mocks a function which validates against a registry hides the error that function exists to catch. Run the real function over a stand-in session.
- A census or count change: search all of `tests/` for the old number and the set's members before the full run, not after it.
- A status line about an item untouched for a week: open the issue, its last comments and the tool before the first sentence (three wrong statements today came from memory).
- Run the mypy gate before the review mail, not after.
