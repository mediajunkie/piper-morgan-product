# Lead carry-forward

Times, hashes and mail ids are from tool output in the session logs `dev/2026/12/21/2026-12-21-0636-lead-code-log.md` and `dev/2026/12/22/2026-12-22-0647-lead-code-log.md`.

## At 13:16 PST 12-23 (rewritten at each substantive fire)

- **Beta serves `4c0c474a65`** (promotion run 51438402159, success): carries 2792, 2789, 2796 step 1. Nothing of mine is on main unserved.
- **Closed today:** 2788, 2790, 2793, 2795, 2789, 2792.
- **2796:** step 2 NO-GO twice; line lever closed (Arch); open behind xian's sprint 5 router-context discussion (PPM). Branches `lead/2796-step2-create-todo-keys` and `lead/2796-step2b-leave-text-out` are the record; nothing lands from them.
- **2776:** description lever closed on this morning's record, no rerun (Arch 01MAJC4BPAKKRNKCFMT7ZDK2SE); open behind the same discussion.
- **2797** (to-do dates): everything built is SERVED and passed (parts (a) and (b), the `time` key, the to-dos noun). Part (c) is marked N/A-not-reproduced by PPM on my six-shape trace. **Open only on the date-first routing rows**, which wait on xian's option 4 discussion through Exec (with 2796 and 2776). A junk-title write when a router invents a title is a condition on 2796, not filed.
- **2802**: CLOSED 12-23 (served on beta `79ea92b537`; comment 8021764137). For later served reads, give Web a title no other seed row holds; the seed baseline is 78 rows, 30 open (HOST 01MAK50NWBYR3CAVMZQ7RH38F7).
- **2799**: CLOSED (served on beta `e34baeb1ef`).
- **2800**: CLOSED (served on beta `01cdecd5a5`). **2801** (exception text logged whole) is Arch's.
- **Paid runs:** all of today's GOs are spent and closed. Anthropic day $5.5098 of $15.00 at HOST's 13:08 PT read. Any new run needs a new PLANNED; the next arm starts only after HOST's ledger match.
- **Counts:** xian's output goes to HOST only; HOST passes me the 2159 and 2580 numbers; then one census commit (2159 step 2).
- **Sprint 5 (from 12-25):** the router-context page for xian is `docs/internal/planning/router-context-one-page-2026-12-23.md` (Exec). Slot-fill reading (2782, 2780), 2796 and 2776 wait on it.
- **Trees:** `../lead-2696` on `lead/2796-step2b-leave-text-out` at `daa1794184`, clean; `../lead-2732` detached at `3543c7605d`, clean. Both are free to reuse. Results in scratch `r2796/` and `r2796b/` (not in the repo).

## At STOP 12-22, written 21:47 PST: tomorrow's order (read this first)

1. **Promote 2788 (`fe181e82d8`)** once the window opens (07:00 PT): precheck READY read whole, inbox re-read, dispatch in its own call, tell HOST. Then ask Web to read `add a to-do to call the dentist tomorrow` served; check the road is reachable before writing the step. Its measured row is met.
2. **Build 2790** (plan and ruling ids in the night block below). Stop rule on beta until it lands.
3. **Carrier 1, next candidate (Arch 01MAGPXBEHXVVR1NWP14Z8B324): lever (b), router side.** `create_reminder`'s description gains one sentence (when the session state shows a pending offer waiting for what the reminder should say, the reply is that text unless it is plainly another request); corpus rows if needed. Lever (a) is ruled out (the line stays data); (c) is forbidden. New PLANNED: the same 13 rows plus CXO's row as its own bar (`review the beta notes`, the re-ask's example, 6 of 6; CXO 01MAGP1SYZT90M5CB9MBX0KRPT), T 42 of 42, N 0 of 18, L, D; **plus the full-corpus table once against main**, bar: no unrelated row changes. HOST sets the cap; fresh GO needed. Re-ask once then release lands only with a T that passes. If (b) fails, Arch writes a question for xian through Exec; I do not strengthen the line.
4. **Owed to HOST before any carrier landing** (key: 2782-actual-host-two): the `reason` values, and the 98 calls against 102 recorded steps; a captured request body is the cleaner evidence for a landing.
5. Ledger at HOST's last read: Anthropic day $5.223515 of $15.00 (resets tomorrow).

## State on 12-22, night, written 21:19 PST (supersedes every block below where they differ)

- **Beta serves `7dc3a2b311`** (Promotion 86, run 51246571204, standing grant). It carries 2786 and 2787. **2788 `fe181e82d8` is on main, NOT served:** promote it tomorrow inside the window (precheck READY read whole, inbox re-read, dispatch in its own call, tell HOST), then ask Web to read `add a to-do to call the dentist tomorrow` served (title `call the dentist`, a due date, the reply names the date). That read also settles 2773's example row.
- **2787: CLOSED** (landed, served, CXO passed Reads 1, 3, 4).
- **2786:** served row PASSED on the consent-check road (CXO 01MAGN7QZTZJ03Y3YNCFDRS1N4). Open only for row 1, measured in 2750's rerun after 2778.
- **2790 (first `mark them done` answer writes at once, no yes/no; owner Lead): BUILD FIRST at tomorrow's START, in a fresh session.** Rulings: Arch's mechanism 01MAGGQ09PAR5JAZC69QK04N0H and scope 01MAGJVRY8KH32S8ZPMQR30X8Y; CXO 01MAGFHRKH3QXMFMSHQ0WGGW49 and 01MAGJS216JGK18Q6WV6WV88MB; HOST 01MAGJQD8X09S7Q82QT0EZ6RDT. In short:
  - two write sites in `reminder_clear.py::_handle_verb_answer_turn`: the first-answer `wants_complete` branch and the always-ask branch (`wants_complete or _USUAL_ANSWER_RE`). More than one row: store nothing, write nothing, arm a complete-confirm offer (mirror `_delete_confirmation_offer`), question from complete's own renderer; one row keeps today's behaviour;
  - on `yes`: principal check, store the meaning, complete exactly the offer's ids, then `Got it — 'clear' means mark done, and I'll remember that.` with the summary. On `no`: nothing stored or written, the existing decline;
  - the delete branch's store (`VALUE_DELETE` before the delete confirm, and before the delete cap) moves to the `yes`. The exception-clause store stays (PM, 2026-08-15);
  - a registered entry with `effect=WRITE` (`action_triggered=True` if a new kind);
  - pins through `process_intent`: 8 rows asks and completes 0; `yes` completes 8 and stores; `no` stores nothing; one row unchanged; both nouns (a named plural reminder whole turn too); the remembered-complete road; the always-ask site; a `no` leaves the meaning unset on each road; a reversal. HOST reads the diff. No measured run (no router change).
  - **Until it lands: no served read answers `mark them done` on beta (CXO's stop rule).** The router-resolved road is issue 2791, with 2750.
  - Branch `lead/2790-first-answer-confirm` exists locally in `../lead-2696` with no commits; that tree is now on `lead/2788-date-key` (landed).
- **UPDATE 21:30 PST: the paid read RAN (GO 01MAGNK2DFPASB3WQXJ9XK6XV6; ACTUAL 01MAGP0DEYHHS0B77EAY0DWDMV; $0.4012). Carrier NO-GO on T (12 of 36 real tasks taken); N, D pass. 2788's bar met (dentist `when`, fern `due`, 6 of 6 each).** No rerun; candidate unchanged; the next lever is Arch's to rule. Owed to HOST at START (key: 2782-actual-host-two): the `reason` values, and which recorded steps are provider calls. The line below is the state before the run.
- **2782 with 2780 (D4a carrier 1) and 2788's router read: PLANNED sent 01MAGNBTG5R26QG4K430WTJRWE; NO call before HOST's GO.** Tree `../lead-2732` on `lead/2782-task-question-line` at `3d131e8dcb`, clean; do not edit it. Run script in the scratch directory under `r2782/run.sh` (args: GO mail id, `3d131e8dcb`, cap); if the scratch directory was cleared, rebuild it from the PLANNED mail's row list. After the run: COST lines to HOST first, then ACTUAL. Open with Arch: which 2776 rows ride; whether a router-request hash pin should move. Open with CXO and Arch: `none` asks again (as built) or releases.
- **2781:** CXO's exit-phrase words for the clear re-ask are on the issue (comment 7980096863); not built.
- **Lessons today (three times):** before writing a served step, check from source or a record that the road is reachable on beta; say which conditions could not be checked; read a control arm as a record of what beta serves; an example sentence in a reply is read by the real router before it ships.
- **Paid queue after the 2782 read:** 2778, then the 2750 rerun (rows for 2786 row 1 and 2785), then 2759 candidate A, 2774, 2777, 2781, 2772.

## State on 12-22, evening, written 19:12 PST (supersedes every block below where they differ)

- **Beta serves `71f3b29ec1`** (Promotion 85, run 51223325328, on xian's word in session). It carries 2773's narrow step and 2785.
- **Served reads on it (Web 01MAGAEA7Z4C1ATCJAY05BQ2AW):** 2773 steps 1 and 3 PASS (CXO); the example sentence lost its date (issue 2788). 2785 could not be read: its code is not reachable on beta until `clear_todos` is in the live set (2750, waiting on 2778). Order (PPM): 2778, 2750 rerun and flip, 2785's served read.
- **2786: LANDED `03ea70f4b9`** (Arch validated, HOST clean). Not served. Row 1 in the 2750 rerun; a served `thanks, that's helpful` read after the next promotion. Issue 2789 filed (the 2219 test leak).
- **2787 (plural-noun clear offered the whole list; the served fault):** built on `lead/2787-plural-named-clear` in `../lead-2696`, commit `93256dc89c`, main merged in (`55698f2c93`). 45 pins pass; 55 clear-flow files and enforcement 2296 passed; mypy gate 0. Full suite was running when this was written. Next: push the branch, send the review ask (draft in the scratchpad as `review2787.md`; it carries the finding that `mark them done` is applied at once on this road), HOST's diff read, one squash with `Arch-Review:`, then promote and Web's served read (first owed).
- **2788 (lost date; Arch ruled 01MAGCM9HAB6V2QEBD73G9DPK2):** build the key alias (`due`, `when`, `due_date`, one shared reader), CXO's line for an unreadable date, pins through `process_intent` with each key. A real router read of two sentences, 6 each, is folded into the next PLANNED with the bar set before the run (the date under one of the three keys, 6 of 6 each). A word under no key is a router-side fix, never read from the message.
- **2782 with 2780 (D4a carrier 1):** branch `lead/2782-task-question-line` in `../lead-2732`, UNCOMMITTED: handler change, stubs in four test files, new pin file (12 pass), consult docstring, six harness rows. Ten task-question files 235 pass; mypy gate 0. Not yet: routing doc, full suite, dry run, PLANNED (with 2788's read and 2776's re-measure), HOST's GO. Question open for CXO and Arch: on `none` it asks again; should it release instead?
- **Lessons today:** read a control arm's replies as a record of what beta serves, not only as a baseline. Before asking Web for a served read, check the fix's code is reachable on the road beta serves. An example sentence in a reply is read by the real router before it ships.
- **Paid queue (one at a time, each its own PLANNED and GO):** the 2782 carrier run (with 2788's read), 2778, then 2759 candidate A, 2774, 2777, 2781, 2772.

## State on 12-22, early afternoon (supersedes the midday block below where they differ)

- Beta serves `be042c3278` (Promotion 84, recorded by HOST). 2770 and 2779 are CLOSED.
- 2771: landed and served; chats 2 and 3 PASS. Open only for one served read of the release line on top, which will use 2773 step 1's question once that is on beta.
- 2773 step 1: built on `lead/2773-ask-for-title` tip `52f9405650` in `../lead-2696`, pushed, full suite green, type gate green. In review (01MAFSXEGY7BHEQFS1K6JM4V11): Arch the diff, CXO four wording questions and the bare-`friday` gap, HOST a Custody-Read for `scripts/ratchet_ceilings.json`. Next: apply rulings, squash with `Arch-Review:` and `Custody-Read:`, land, promote, ask Web for the served read.
- 2773 step 2: after step 1 lands; its own PLANNED, HOST's GO, Arch's bars. Two remainder issues to file before 2773 closes.
- 2676 recounted 12-22; next count 2027-01-05.
- This evening: 2159 export counts, tell Exec if xian's are not in.
- Lesson: a served step copied from a harness label may not be reachable by chat; check how the harness arms a kind before writing the step.

## State on 12-22, midday (2770 closed; 2771, its fix and 2779 on main, not yet promoted)

**Served on beta: `3c852ec504`** (Promotion 83, HOST's row). **Main holds three landings beta does not serve:** 2771 `6f19575589`, 2779 `8b46e70d87`, 2771's one-sentence fix `eaa8ea219d`. They go in ONE promotion: never serve 2771 without its fix.

**Next step: the promotion.** Wait for main's CI green on `eaa8ea219d` (or a later head with no runtime difference), run `scripts/promote_precheck.sh` and read it whole, re-read the inbox, dispatch in its own call, tell HOST. Then send Web the served-read steps for 2779 and 2771 (listed in the standing rows), CXO rules on the quotes, then close both per `close-issue-properly`. No code push to main while the promotion runs.

**2770: CLOSED** on served evidence (comment 7963277427).

**2771:** measured run done, every bar met (ACTUAL 01MAFGV4TTD916SMTJ4W4AMKV5). The replies read whole showed a doubled sentence on the batch kinds; fixed in `eaa8ea219d` (the release mark is not set where `dropped_confirm_note` gives a note). Arch's validation of that landing was asked in 01MAFNW619SX7WVAFK9VMEER58.

**2773:** step 1 approved and not built; step 2 ruled as reuse of the turn's reading. Whole design in the standing row `2773-create-no-title`. Build step 1 on a branch from main after the promotion is dispatched (a new branch in `../lead-2732` or `../lead-2696`; both are clean and their branches are landed).

**2776 and 2780:** unchanged; 2780 waits on xian's go for ADR-078 D4a (Arch asked through Exec). **2781** (owner:lead): the other four exit endings, after 2779 is served.

**Spend 12-22:** Anthropic $3.0378 after five runs (HOST checked against the ledger). Next paid runs, each its own PLANNED: 2773 step 2 when built, 2750's flip screen, 2759 candidate A's corpus read.

**Fire housekeeping still owed if this wake ends early:** `scripts/sync-pm-local.sh`; `scripts/duty-cycle-heartbeat.sh lead START --if-quiet`; `scripts/duty-cycle-freeze-check.sh` read whole; 2159's export counts (tell Exec this evening if xian's counts are not in); 2676's recount, due 12-21, not yet checked today.

**Rules learned 12-22:**
- A served-read lead-up from a trace worked first time; the two-turn reminder lead-up (`remind me`, then the task) arms the time question with no clock in it.
- A catalog example is read by the floor model too (`plain_capability_lines`): an added phrase is words a person may see, so CXO rules it before the run.
- A measured run's main arm carries every row that has a bar, or a miss cannot be told from noise (2776 stage 1's 4 of 6).
- An added catalog example alone did not move the router on a bare one-word description; look at the description first.
- A catalog change turns three router-request hash pins red by design; they move only in the landing commit, named in its subject.
- The whole-turn harness no longer sends the lazy personalization insert (replaced 12-22 with the row it would have made).
- A harness row object must carry every field a reply formatter reads: a thin row made main's create reply fail after the write and I reported the write-failure line as the product's (corrected on issue 2773).
- A question kind's handler and the whole turn can arm different kinds for the same message: three whole-turn deletes armed the destructive confirm or the pick, never `todo_batch_delete`. Peek the armed kind before naming a row.
- When two branches touch the same files, land the first and merge main before the second's PLANNED: the measured tip must be the one that lands.
- Counting that a line is present does not show how the reply reads. Read replies whole, first and last line, before reporting a words bar: the batch kinds said "nothing happened" twice and bars A and B passed.
- A reply's exact words differ by question: the time question declines with `that reminder`, the task question with `a reminder`. Run the pin before quoting a line to CXO.

**Run 6 is finished: $4.7208 of $8.00** (ACTUALs 01MADBSXJZ8FRY70WSNZKXSENH, 01MADC473738TZQPSZWDX7XZ5Y, 01MADCZB47S689PMGAF652JEPD; HOST confirmed each ledger read; Anthropic $7.7434 on 12-21).
- 2762 met every bar and landed.
- **2759: candidate B failed the corpus bar (12 flips, bar 0). Nothing landed.** Arch (01MADCGS36FKF5SBVX35DK9Z9J): "descriptions first" is no longer a default; both forms are screened when cheap. **First wake on 12-22: send a PLANNED for candidate A's corpus read** (`lead/2759-a`, `5d6370ea65` in `../lead-2696`; rebase it on main first, re-render, and check the prompt differs from main by one line; main, control, A; x1 on the 651-row corpus; about $3.51, cap $6.00; 0-flip bar, noise rows reported), then A's four whole-turn rows on A's tree. **Size whole-turn arms at $0.015 a two-call turn** (the control arm reached its cap on 12-21 from a $0.005 estimate). If A fails too: the fix is the main call seeing the shown list (ADR-083), CXO and Arch.
- Issue 2753's corpus row can ride A's PLANNED.

**Closed 12-21:** 2758, 2752, 2755, 2746, 2547, 2762, 2761, 2757, 2267. **Filed 12-21:** 2762 (mine), 2760 (PPM), 2761 (CXO), 2759 (CXO), 2763 (HOST; owner:cxo; needs a new READ op and its own PLANNED), 2764 and 2765 (mine, owner:cxo), 2768 and 2769 (Arch, owner:lead), 2770 (mine).

**2747 part 2, candidate 4 (not built; after run 4):** candidate 2's position rules, CXO's sentence `If you cannot tell, say so in one sentence and stop there.`, the no-list sentence, no widened sentence, and a creation fact in the floor's view (`floor_shown_list.py` has none today; part 1's pins grow with it; Arch asked CXO whether "newest" means created or due). Same bars, neighbours x6 both arms, invented labels counted. Issue 2754 goes in with it: the floor's view reads a pick's rendered list from the pick's own record on the open and the released turn, and does not write `last_numbered_list`. PPM added the acceptance row to 2747.

**Side trees:** `../lead-2730` on `lead/2776-reminder-description` (`80c5bd9b28`, frozen for its re-measure; the dead `lead/2776-reminder-example` is also there); `../lead-2696` on `lead/2779-reask-tail` (also holds the landed `lead/2770-end-state`, `lead/2770-time-question-summary`, `lead/2759-a`, `lead/2759-b`); `../lead-2732` on `lead/2771-central-read` (frozen at `76e97381da` for its measured run); `../lead-2747` (`lead/2746-e-c3-run`, run-only, never lands).

**Run files:** under `/private/tmp/claude-501/s/864106691684/scratchpad/`: `r2771/` (run script, `tab.py`, `g.py`, dry runs), `r2770e/` (the end state's results), `r2776d/` (the description candidate's stage scripts, both arms' results, three rendered corpus arms), `r2770b/`, `r2776/`, `r1222/`, `run6/`, `r2759/`. They may not survive a reboot; the counts that matter are on the issues and in the ACTUAL mails.

**Small things owed:** my run script's call counter over-counts (HOST: a counter bug, fix before quoting it again). 2760 (the OpenAI cell). Candidate 4 for 2747 part 2 with 2754 (below).

**2547 is closed (12-21, candidate A served).** The OpenAI cell is issue 2760; its history is in the session logs of 12-19 and 12-20 and on issue 2547.

**Waiting on others:**
- xian, through Exec: OpenAI credits and the month-line answer (01MA9YTPQPFBJ4V1RQ80YT46M9 and HOST's pair); his word for the 2577 rollback test (steps: 01MAA1DNB6XP73DN58Z4V1D9V6); beta's Slack transport (01MA8K4RZWFDADVRQ9X8VZD5P6); 2572's one served read; 2159's export counts (tell Exec Tuesday 12-22 evening if not in). 2473: his read of the other Google project's two clients' redirect lists (card: 01MADMSP3PGM91DZ4SS4BPRRNC).
- Unchanged: group D count (xian via Exec); 2580 step 4; 2710, 2716, 2704 (12-24), 2703, 2683, 2676 (12-21); closes deferred on HOST's served reads (2643, 2661, 2647, 2610 item 1; 2653 and 2640 closed 12-24); 2139 is PPM's call.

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

## State on 2026-12-22, late afternoon (supersedes the blocks below where they differ)

- **Beta serves `be042c3278`.** Main has 2773's narrow step `85b4c8091a` (not served). Promote when `scripts/promote_precheck.sh` reads READY (it read NOT READY: Tests on the landed commit unfinished, beta not quiet). Tell HOST at dispatch; then ask Web for CXO's three steps.
- **2771: closed.** Nothing owed.
- **2750 screen: measured, NO-GO on bar 4** (ACTUAL 01MAG39D6P6AMW1WCQ9N3C09EX). Waits on 2778; rerun needs a new PLANNED. Pins on main `81cb8a8275`.
- **Promotion of `85b4c8091a`:** precheck READY but the dispatch was refused on my seat; xian asked through Exec (01MAG3SF7NS62A2ZKYRE4HQAPH). Re-run the precheck before any dispatch.
- **Waiting on xian (through Exec, asked by Arch 01MAFAHPV02N9ZDW7FKCDKHXT9):** ADR-078 D4a. Blocks 2773's full question, 2782, 2780, 2776.
- **This evening:** 2159 export counts, tell Exec if xian's counts are not in.
- **Paid queue after 2750:** 2759 candidate A, 2774, 2777, 2778, 2781, 2772; each its own PLANNED and GO.

## State on 2026-12-22, mid-afternoon (after the 2773 step 1 run)

- **2773 step 1: measured NO-GO, holds.** Candidate `5aab9a343a` (pushed, `../lead-2696` is checked out on it, clean). ACTUAL 01MAFYBACMWMQXG0B6WSXJAFH2. Do not land, do not edit the candidate, do not rerun, until Arch rules. Squash trailers when it does land: `Arch-Review:` and `Custody-Read: 01MAFT9ABKESHVGWYPYW6S7PME` (HOST re-read the delta in 01MAFX4YNBAE5M5JXNR1Q45AGZ).
- **Why:** router `none` on the answer turn binds, so `hmm, let me think` became a to-do; a title that reads as a command (`review the Q3 roadmap`) is not taken. Lever: ADR-078's third carrier (D4a), xian's decision, asked by Arch through Exec.
- **2782:** measured on main, 6 binds in 18, stays open; same lever.
- **Still owed by Lead when unblocked:** the acknowledgment-road line (CXO's words); step 2 rebase and its own PLANNED; the two remainder issues before 2773 closes; Web's served read of the title question (also 2771's release-line row) after landing.
- **Spend today:** Anthropic $3.88272 after the run.
- **Beta** still serves `be042c3278` (Promotion 84). No promotion pending from Lead.
- **This evening:** 2159 export counts, tell Exec if xian's are not in.
- **12-24 morning:** 2732 CLOSED. 2801 is mine and first (row 1 on `lead/2801-hide-parameters`). Sprint 5 draft holds my sizes (2798 about 1 day, 2794 about 2 days); 2778 waits with the router discussion's group. Board check answered: 2653, 2640, 2643 wait on HOST (01MAM8EM56Z1VK59E2726H1D5Q).
- **12-24, after the first promotion:** 2653 and 2640 CLOSED on HOST's word. 2801: row 1 served; rows 1b, 1c and 2 on main, waiting for a READY precheck to promote; rows 3 and 1d built and in review (branches on origin). Side tree `../lead-2696` holds the 2801 branches. The interim rule for new ERROR lines (log `error_type` and the session id, never the error's text) stays in force.
- **12-24, 09:46 fire:** 2801 rows 1b, 1c and 2 SERVED (beta `d2930c9ff7`). Rows 3 (`67f67dda39`), 1d and 1e (`4fd18f98cc`) on main; 1d and 1e wait for a READY precheck to promote. Then 2801's close with PPM. **Criteria line (2b):** `gh issue list --label owner:lead --state open`, newest by update.
- **12-24, after the third promotion:** 2801 CLOSED; beta serves `b70ec316c6`. Next in goal 0: 2798, then 2794 (move `owner:` to lead when starting each).
- **12-24 late morning:** 2798 and 2794 are mine; both wait on rulings (see standing items). `../lead-2696` is on `lead/2794-list-due-dates` with one local commit.
