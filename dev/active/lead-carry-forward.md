# Lead carry-forward

Times, hashes and mail ids are from tool output in the session log `dev/2026/12/21/2026-12-21-0636-lead-code-log.md`.

## State on 12-21, 15:18 PT (after run 6 and the 2762 landing)

**Served on beta: `87bc4096b8`.** **On main, not served: 2757 `7004774b41`, 2761 `ff47bf562d`, 2762 `05214194f1`.** One promotion carries all three when `scripts/promote_precheck.sh` reads READY whole (Tests on the new head; no deploy run in progress): re-read the inbox, dispatch in its own call, tell HOST. No code push to main while it runs. Then one served-read ask to Web:
- 2757: clear's verb question and the grouped delete confirm, each followed by `show my to-dos`; the release line first on the grouped confirm only; a later `yes` deletes nothing; counts unchanged.
- 2761: a grouped line and the overdue form, each answered `no`: the decline names the group's count.
- 2762: `show my to-dos`, then `delete all of them`: the delete list (`I can delete one to-do at a time for now. You asked about these:`), nothing deleted.
Then CXO reads, and each closes with the skill (2762: the count-sentence row is N/A, CXO 01MADCJ41JEG6XCM0N09BK2H8F).

**Run 6 is finished: $4.7208 of $8.00** (ACTUALs 01MADBSXJZ8FRY70WSNZKXSENH, 01MADC473738TZQPSZWDX7XZ5Y, 01MADCZB47S689PMGAF652JEPD; HOST confirmed each ledger read; Anthropic $7.7434 on 12-21).
- 2762 met every bar and landed.
- **2759: candidate B failed the corpus bar (12 flips, bar 0). Nothing landed.** Arch (01MADCGS36FKF5SBVX35DK9Z9J): "descriptions first" is no longer a default; both forms are screened when cheap. **First wake on 12-22: send a PLANNED for candidate A's corpus read** (`lead/2759-a`, `5d6370ea65` in `../lead-2696`; rebase it on main first, re-render, and check the prompt differs from main by one line; main, control, A; x1 on the 651-row corpus; about $3.51, cap $6.00; 0-flip bar, noise rows reported), then A's four whole-turn rows on A's tree. **Size whole-turn arms at $0.015 a two-call turn** (the control arm reached its cap on 12-21 from a $0.005 estimate). If A fails too: the fix is the main call seeing the shown list (ADR-083), CXO and Arch.
- Issue 2753's corpus row can ride A's PLANNED.

**Closed today:** 2758, 2752, 2755, 2746, 2547. **Filed today:** 2762 (mine), 2760 (PPM), 2761 (CXO), 2759 (CXO), 2763 (HOST; owner:cxo; CXO ruled option 1; needs a new READ op and its own PLANNED; below V's fixes and 2760), 2764 and 2765 (mine, owner:cxo).

**2747 part 2, candidate 4 (not built; after run 4):** candidate 2's position rules, CXO's sentence `If you cannot tell, say so in one sentence and stop there.`, the no-list sentence, no widened sentence, and a creation fact in the floor's view (`floor_shown_list.py` has none today; part 1's pins grow with it; Arch asked CXO whether "newest" means created or due). Same bars, neighbours x6 both arms, invented labels counted. Issue 2754 goes in with it: the floor's view reads a pick's rendered list from the pick's own record on the open and the released turn, and does not write `last_numbered_list`. PPM added the acceptance row to 2747.

**Side trees:** `../lead-2696` (on `lead/2762-landing` at the landed commit; holds `lead/2759-a`, `lead/2759-b`; reuse for A's run), `../lead-2730` (`lead/2761-landing` at an older main; reuse as a control tree after moving it to main), `../lead-2747` (`lead/2746-e-c3-run`, run-only, never lands), `../lead-2732` (detached at `44b3ccb850`), `../lead-2460b` (has an uncommitted edit to `tests/test_architecture_enforcement.py`: read it before reusing the tree).

**Run files:** `/private/tmp/claude-501/s/864106691684/scratchpad/run6/` (stage scripts, `score2.py`, both arms' turn files) and `/private/tmp/claude-501/s/864106691684/scratchpad/r2759/` (batch requests, results, reports, ledgers). They may not survive a reboot; the counts are on issues 2759 and 2762.

**Small things owed:** my run script's call counter over-counts (HOST: a counter bug, fix before quoting it again). 2760 (the OpenAI cell). Candidate 4 for 2747 part 2 with 2754 (below).

**2547 is closed (12-21, candidate A served).** The OpenAI cell is issue 2760; its history is in the session logs of 12-19 and 12-20 and on issue 2547.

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
