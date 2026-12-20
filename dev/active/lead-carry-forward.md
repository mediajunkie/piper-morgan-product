# Lead carry-forward

Times, hashes and mail ids are from tool output in the session log `dev/2026/12/19/2026-12-19-0647-lead-code-log.md`.

## State at 12-19 19:28 PST

**Served on beta: `5d92eb1766`** since 16:47 PT 12-19. **No promotion before the 06:46 fire on 12-20**: the second `/health` read for 2582 (uptime under `services.uptime_seconds`, at least 8 hours after the first at 16:47:48 PST) comes first.

**On main, not promoted:** `0a4e809f8a` (degradation tests, test-only), `c40fe33fb2` (2547 Slack sender-only lines), `9d97296398` (a direct message is known only by a `D` channel id). Main's CI read 14 of 14 green at 19:07 with a Tests run for `9d97296398`.

**In my hands: the 2547 decline screen (with 2567's example).**
- First Anthropic run: the candidate missed Arch's bar (ACTUAL 01MA8PMF5RDRCYHK17P8GDA6Z6; $3.74). Arch's ruling: 01MA8Q1RRZ31K21C30K5870EZE, then 01MA8QK49F799QQN6M22SXFBC7.
- Candidate branch `lead/2547-decline-screen` in `../lead-spend`, wip, not pushed, tip `a44e10c0e0`: the two example lines, the second line "make my limit $40 a month", the verb-step and `router_none_stands` exemptions for curated decline keys, pins (incl. `update_status`). Its intent-service, enforcement and ratchet run fails only the two pins meant to fail until the screen passes (the 2413 request-hash pin, the vocabulary lint).
- **PLANNED for the second run is with HOST: 01MA8QW8JQWY2TFTZK0TZZZ8A4** (two stages, cap $4.60). **No call before HOST's GO.**
- **Stage 1 (18 calls, cap $0.25):** `classifier_rendered.py send <scratch>/decline-screen/send-split.jsonl --out …/results-split.jsonl --max-usd 0.20`, then `router_sync.py --max-usd 0.05 --samples 6 --phrase "what's due this week?"` from main's tree. Launch form: memory `reference_keyed_measurement_run_launch_line`. ACTUAL to HOST and Arch.
- **Stage 2 (456 calls, cap $4.35) renders only after Arch has read stage 1.** Full shape on the three-line candidate. Don't start it if it can't finish before midnight Pacific (35 minutes last time); tell HOST.
- If the scratch folder is gone: re-render stage 1 by inserting one example line each into the control request for "what's due this week?" on `neutral` (method in the log, 19:18 entry).
- OpenAI half: held until the candidate is final; its own PLANNED, $4.1076 of the month left.
- Landing, once it passes: one squash with `Arch-Review:` and `Custody-Read:`; ceiling 38 to 39 named in the subject; the 2413 hash pin's value moves with the screen ids in its docstring and the subject says so; the body names the `update_status` effect; three corpus rows and the 2567 row (which corpus: still to ask Arch); `CATEGORY_TEACHING` line with the ACTUAL id.
- **Monday 12-21 evening:** tell PPM whether the decline lands by 12-24. Exec has the early warning (01MA8PN22HPZQ80BKMFM85EGT7).
- "what's due this week?" answers with the date and time on main (source read); CXO asked Web for a served read (01MA8QMDGAJ5GNGMSM86Q0866Z). Not mine unless CXO files it.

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
