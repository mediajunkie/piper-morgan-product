# Lead carry-forward

Times, hashes and mail ids are from tool output in the session logs `dev/2026/12/21/2026-12-21-0636-lead-code-log.md` and `dev/2026/12/22/2026-12-22-0647-lead-code-log.md`.

## State on 12-22, morning (after the trace run, the promotion and 2768's close)

**Served on beta: `c32775dc02`** (promotion run 51090164795, 07:06 PT; HOST's Promotion 82). It carries the 2768 sentence follow-up `aa5e2da594`. No code on main past it.

**2768 is CLOSED** (comment 7956712109). The named-group road is issue 2750's.

**2770: the summary candidate failed its run 12-22 (NO-GO, ACTUAL 01MAF88F1HQVWS9B4BSQGA0SN7).** The end state is ruled (Arch 01MAF8FGDG8N5V6GFTTGMZTYAP, bars A to F; PPM and CXO settled the release row; CXO's re-ask words) and built on `lead/2770-end-state` in `../lead-2696`. **Next: its tier result, then the PLANNED (11 rows × 6 on both arms, HOST's wrong-save bar as its own line), HOST's custody read and GO, the run.** Run script: `/private/tmp/claude-501/s/864106691684/scratchpad/r2770e/run.sh`.

**2776: both candidates failed their runs 12-22; nothing landed.** The description candidate `80c5bd9b28` fixed `25:99` 6 of 6 and missed the task-answer row by one turn (ACTUAL 01MAFA5JYVHYV6595ZH0QKVE80). Arch: it waits on issue 2780 (the task question's read shown what is open), which waits on **xian's go for ADR-078 D4a, asked by Arch through Exec**, and on 2770's end state landing. Then `80c5bd9b28` is re-measured with the same bars.

**2771: built and in review** (`lead/2771-central-read` `5edd7378f5`, tier green; review ask 01MAFANHX5C6TMZZ0FGAWXPQHQ). Owed: harness lead-ups for the eight kinds, then its PLANNED.

**Filed 12-22: issue 2778** (a part-of-the-list ask with an exception is read as the whole list). Lever is Arch's; PPM places.

**Spend 12-22:** Anthropic $1.7218 after three runs (2776 stage 1 twice, 2770 once). Paid runs go one at a time, each on its own PLANNED: 2770's end state next (caps $1.20 + $1.20 proposed), then 2771's, 2750's flip screen, 2759 candidate A's corpus read.

**Then, in PPM's order:** 2750's flip screen PLANNED, 2759 candidate A's corpus read; 2780 on xian's go; 2779 after 2770 lands; 2773, 2774, 2777, 2778 where PPM places them. Owed to CXO and HOST: an in-process trace (no model) of why main's `create a to-do for tomorrow` reply says it could not finish while a to-do titled `for tomorrow` was stored; the result goes on issue 2773.

**Rules learned 12-22:**
- A served-read lead-up from a trace worked first time; the two-turn reminder lead-up (`remind me`, then the task) arms the time question with no clock in it.
- A catalog example is read by the floor model too (`plain_capability_lines`): an added phrase is words a person may see, so CXO rules it before the run.
- A measured run's main arm carries every row that has a bar, or a miss cannot be told from noise (2776 stage 1's 4 of 6).
- An added catalog example alone did not move the router on a bare one-word description; look at the description first.
- A catalog change turns three router-request hash pins red by design; they move only in the landing commit, named in its subject.
- The whole-turn harness logs a refused personalization insert on every floor reply (the app's lazy seed for a user with no row). Known to HOST; not a new write.

**Run 6 is finished: $4.7208 of $8.00** (ACTUALs 01MADBSXJZ8FRY70WSNZKXSENH, 01MADC473738TZQPSZWDX7XZ5Y, 01MADCZB47S689PMGAF652JEPD; HOST confirmed each ledger read; Anthropic $7.7434 on 12-21).
- 2762 met every bar and landed.
- **2759: candidate B failed the corpus bar (12 flips, bar 0). Nothing landed.** Arch (01MADCGS36FKF5SBVX35DK9Z9J): "descriptions first" is no longer a default; both forms are screened when cheap. **First wake on 12-22: send a PLANNED for candidate A's corpus read** (`lead/2759-a`, `5d6370ea65` in `../lead-2696`; rebase it on main first, re-render, and check the prompt differs from main by one line; main, control, A; x1 on the 651-row corpus; about $3.51, cap $6.00; 0-flip bar, noise rows reported), then A's four whole-turn rows on A's tree. **Size whole-turn arms at $0.015 a two-call turn** (the control arm reached its cap on 12-21 from a $0.005 estimate). If A fails too: the fix is the main call seeing the shown list (ADR-083), CXO and Arch.
- Issue 2753's corpus row can ride A's PLANNED.

**Closed 12-21:** 2758, 2752, 2755, 2746, 2547, 2762, 2761, 2757, 2267. **Filed 12-21:** 2762 (mine), 2760 (PPM), 2761 (CXO), 2759 (CXO), 2763 (HOST; owner:cxo; needs a new READ op and its own PLANNED), 2764 and 2765 (mine, owner:cxo), 2768 and 2769 (Arch, owner:lead), 2770 (mine).

**2747 part 2, candidate 4 (not built; after run 4):** candidate 2's position rules, CXO's sentence `If you cannot tell, say so in one sentence and stop there.`, the no-list sentence, no widened sentence, and a creation fact in the floor's view (`floor_shown_list.py` has none today; part 1's pins grow with it; Arch asked CXO whether "newest" means created or due). Same bars, neighbours x6 both arms, invented labels counted. Issue 2754 goes in with it: the floor's view reads a pick's rendered list from the pick's own record on the open and the released turn, and does not write `last_numbered_list`. PPM added the acceptance row to 2747.

**Side trees:** `../lead-2730` on `lead/2776-reminder-description` (`80c5bd9b28`, frozen for its re-measure; the dead `lead/2776-reminder-example` is also there); `../lead-2696` on `lead/2770-end-state` (also holds `lead/2770-time-question-summary`, `lead/2759-a`, `lead/2759-b`); `../lead-2732` on `lead/2771-central-read`; `../lead-2747` (`lead/2746-e-c3-run`, run-only, never lands).

**Run files:** under `/private/tmp/claude-501/s/864106691684/scratchpad/`: `r2776d/` (the description candidate's stage scripts, both arms' results, three rendered corpus arms), `r2770b/` (the summary candidate's results), `r2770e/` (the end state's run script), `r2776/`, `r1222/`, `run6/`, `r2759/`. They may not survive a reboot; the counts that matter are on the issues and in the ACTUAL mails.

**Small things owed:** my run script's call counter over-counts (HOST: a counter bug, fix before quoting it again). 2760 (the OpenAI cell). Candidate 4 for 2747 part 2 with 2754 (below).

**2547 is closed (12-21, candidate A served).** The OpenAI cell is issue 2760; its history is in the session logs of 12-19 and 12-20 and on issue 2547.

**Waiting on others:**
- xian, through Exec: OpenAI credits and the month-line answer (01MA9YTPQPFBJ4V1RQ80YT46M9 and HOST's pair); his word for the 2577 rollback test (steps: 01MAA1DNB6XP73DN58Z4V1D9V6); beta's Slack transport (01MA8K4RZWFDADVRQ9X8VZD5P6); 2572's one served read; 2159's export counts (tell Exec Tuesday 12-22 evening if not in). 2473: his read of the other Google project's two clients' redirect lists (card: 01MADMSP3PGM91DZ4SS4BPRRNC).
- Unchanged: group D count (xian via Exec); 2580 step 4; 2710, 2716, 2704 (12-24), 2703, 2683, 2676 (12-21); closes deferred on HOST's served reads (2653, 2640, 2643, 2661, 2647, 2610 item 1); 2139 is PPM's call.

**Rules learned 12-21:**
- A served-read lead-up is proven by a trace of the classifier's and router's readings, not by a harness that fixed the classifier. My 2770 steps flagged the gap and still cost Web two chats; next time the trace comes before the steps.
- When main gains commits during my full suite, say so in the landing mail, show the files are disjoint, and run both sides' tests on the re-based commit before pushing.
- A failed promotion dispatch that left beta unchanged turns `Fly deploy` red and, until issue 2775 lands, locks the precheck and code pushes. A `dev/` push starts no deploy; the red-main override is for a fix only. Recovery is in the gotchas file.
- After a failed dispatch, the retry goes right after a staging deploy has concluded and `/health` shows its commit, and there is one retry, said in advance.
- A `mail4.py send` is refused whenever new mail arrived; put the send in its own call after the inbox list, never chained behind an edit that assumes it went.
- A probe of a live-routed handler sets the live set first. With none set, `run_clear_todos` resolves and then hands the turn to the older path, and I read that path's reply as the handler's (the "4 bound, 6 shown" claim I had to withdraw).
- `mail4.py read` through a pipe does not count as a read: the ack is refused and the next send is held. Read plain, always.
- A scripted edit that asserts one match and fails writes nothing; the tests then pass on the old code. Read the script's own output before reading the test line.
- When a measured row misses, report the row and stop: the bar and the landing are Arch's. On 2770 the landing went ahead by a named exception because no row was worse than main.
- A served-read ask names how each question is armed only after I have armed it that way myself (in process at least). On 12-21 I wrote that `clear my to-dos` arms the verb question; it does not on beta.
- Before adding a call to a function, grep the tests for source pins on it (`git grep -n "<function name>(" -- tests`): two source pins fixed where `read_op_claims_turn` may be called and I found each by a failed 8-minute run.
- A fix for one question kind covers one handler. Two handlers can ask the same-looking question (`clear_todos`' and `reminder_clear`'s verb questions); check the pending record's marker before saying which one a chat reached.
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
