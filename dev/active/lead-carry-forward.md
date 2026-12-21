# Lead carry-forward

Times, hashes and mail ids are from tool output in the session log `dev/2026/12/21/2026-12-21-0636-lead-code-log.md`.

## State on 12-21, 13:38 PT (after promotion 3 and the 2757 landing)

**Served on beta: `87bc4096b8`** (run 50901005423): 2547's chat decline, E, 2755, plus 2752 and 2758. **On main, not served: 2757 `7004774b41`.** Its promotion goes when `scripts/promote_precheck.sh` reads READY whole (Tests on the new head; beta up 30 minutes): re-read the inbox, dispatch in its own call, tell HOST. No code push to main while it runs. Then ask Web for 2757's served read (clear's verb question and the grouped delete confirm, each followed by `show my to-dos`; the release line first on the grouped confirm only; a later `yes` deletes nothing; counts unchanged), CXO reads, close.

**Waiting on others:**
- Web's three follow-up chats (01MAD8MEYY5F93GHYR15QHFYBG) and CXO's read of the first served reads (Web 01MAD8CPYGQT6Q7GECGWWFW0BQ). Then close 2547 (naming issue 2760), 2746 and 2755 with the skill: body first, comment, close.
- Arch and CXO on 2761 (`d3bb6580ca`, ask 01MAD8K5BPXJ567KKZ8G96ZYV2). Then full suite, one squash with `Arch-Review:`, landing mail, served read.

**Next build: one router candidate for 2762 and 2759**, then a PLANNED to HOST and Arch. Bars are set: 2762 in Arch's 01MACN0K3S0V87K1EDRD6Z25PD and the issue; 2759 in Arch's 01MAD6A57VXXZ5VDZNGZ1FMZ8Y (and CXO: a clarify is one short sentence naming the two readings).

**Closed today:** 2758, 2752. **Filed today:** 2762 (mine), 2760 (PPM), 2761 (CXO), 2759 (CXO), 2763 (HOST; owner:cxo).

- Commits: `c098ec9eb6` whole-turn pin; `6e716a7f84` one-or-all ends in code; `736703fb11` a released turn the router answers "clarify" ends in code on all four kinds (Arch and CXO's ruling; HOST PASS); `0288c6bd68` issue 2755 (`note_read_claimed`: a READ the handler's own router read claims lets the consult run); `824ed238f8` two condition pins (tests only).
- Full suite on `0288c6bd68`: 25913 passed, 0 failed. On `824ed238f8`: the four files (118), architecture and ratchet files (200), mypy gate at ceiling. Not the full suite.
- **Review asked: 01MACSGNF79FCGYDN4ZP5AYW2P** (Arch, HOST). It also asks Arch to rule on two more roads to the 2755 defect that the mark does not cover: clear's verb question releases through `armed_turn_consult.classify_armed_reply`; the grouped confirm drops with no router read.
- **PLANNED for run 4 sent: 01MACSH57DEN2KDW0JMKQVH9VT** (HOST, Arch). 11 rows x6 = 66 whole turns, cap $1.30, documented live set. **No call before HOST's GO.** Launch: copy `scratchpad/run3/run3.sh`'s whole-turn line; tree `../lead-2730`; no `PIPER_INVERSION_LIVE_CATEGORIES` on the command line (the script sets it); `--row` for each of the 11 rows (all but `list-shown/delete-all-of-them`); `--max-usd 1.30`; `--approved-by "HOST <GO id>"`; `--out` a new folder under `scratchpad/run4/`. Then ACTUAL to HOST with the COST line.
- Landing: merge main into the branch (2752 is not in it), full suite on the merged tree, mypy gate, custody-trailer check, then one squash each for E and 2755 with `Arch-Review:` and `Custody-Read:` from the reads of the final diff. 2755 does not land before E.

**2747 part 2, candidate 4 (not built; after run 4):** candidate 2's position rules, CXO's sentence `If you cannot tell, say so in one sentence and stop there.`, the no-list sentence, no widened sentence, and a creation fact in the floor's view (`floor_shown_list.py` has none today; part 1's pins grow with it; Arch asked CXO whether "newest" means created or due). Same bars, neighbours x6 both arms, invented labels counted. Issue 2754 goes in with it: the floor's view reads a pick's rendered list from the pick's own record on the open and the released turn, and does not write `last_numbered_list`. PPM added the acceptance row to 2747.

**Side trees:** `../lead-2730` (E and 2755), `../lead-2696` (2752, landed; tree can be reused), `../lead-2747` (`lead/2746-e-c3-run`, run-only, never lands), `../lead-2732` (detached at `44b3ccb850`), `../lead-2460b` (has an uncommitted edit to `tests/test_architecture_enforcement.py`: read it before reusing the tree).

**Run files:** `/private/tmp/claude-501/s/864106691684/scratchpad/run3/` and `/private/tmp/claude-501/s/864106691684/scratchpad/run4/` (the PLANNED); run 2's in `/private/tmp/claude-501/s/864106691684/scratchpad/part2/`. They may not survive a reboot; the counts are on issues 2746, 2747 and 2752. Run 3 cost $2.0381 of $3.20 (HOST confirmed the ledger).

**Small things owed:** my run script's call counter over-counts (162 against the provider log's 154); HOST: a counter bug, no mail needed, fix before quoting it again. HOST has not answered whether run 2's replies file may be posted. Issue 2753's corpus row rides the next router PLANNED. Tell PPM this evening where the 2547 decline stands.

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

**Rules learned 12-21:**
- A live-set token is checked with `unrecognized_flag_tokens` before a measured run. A non-empty set makes the consult run; only a real token makes anything dispatchable.
- A dry run with the router stubbed to "none" proves the "none" path only. Stub each answer the bars depend on (an operation, a clarify) before paying for the run.
- A frame walk to label a caller loses the trail at `asyncio.wait_for`: label by the call's arguments or a context variable.
- An offline screen that hands the model its context cannot show whether the app builds that context. One whole-turn row per context source belongs in the same run.

**Rules learned 12-20:**
- A test that mocks a function which validates against a registry hides the error that function exists to catch. Run the real function over a stand-in session.
- A census or count change: search all of `tests/` for the old number and the set's members before the full run, not after it.
- A status line about an item untouched for a week: open the issue, its last comments and the tool before the first sentence (three wrong statements today came from memory).
- Run the mypy gate before the review mail, not after.
- A new regex in an intent module trips the binder ratchet. Add a branch to the module's existing pattern, or use plain string tests on the model's sentence; never touch the ceiling.
- Read the commit hook's output before pushing (a format warning reached main on 12-20).
- A background full suite in a tree means no edits in that tree until it ends; build the next change in its own worktree.
- "The handler already handles it" is a statement about one function. Drive the turn through the harness (`_say` in `test_numbered_delete_always_asks_2675`) before saying a path handles a case: on 12-20 the delete confirm gate in front of the handler bound one number and dropped the second target.
- A double that names a scope by string goes quiet when the call site changes scope. After a scope move, log every scope entry a test did not double and compare with the moved files.
- An edit and the send, upload or push that depends on it go in separate calls, and the edited file is read before it is sent. On 12-20 a failed edit and the send were one command, twice in one day (an issue body blanked; a mail sent in its superseded form).
- A pin that publishes a record by hand proves the reader, not the writer. Before building on "the router's answer", trace from `process_intent` that the turn asks the router at all (a turn that popped a pending question did not).
