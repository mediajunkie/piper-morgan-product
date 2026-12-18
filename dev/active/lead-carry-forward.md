# Lead carry-forward

Rewritten 2026-12-18 10:26 PST. Log: `dev/2026/12/18/2026-12-18-0509-lead-code-log.md`. Standing items hold the durable rows; this is the state a resumed session needs.

## Served
- Beta serves `3b300a8928`. No migration since `b2651split`.

## On main, not yet served (one promotion owed, no migration)
- **2426** consult list read (`b1cfbb0b9f`), **2524 handler step** (`ca21b3fe23`), **2159 step 3 rulings** (`25ae018d59`).
- Owed by me: when CI Tests is green on main's head, `scripts/promote_precheck.sh` read whole, re-read the inbox, dispatch in a separate command. No code push to main while it runs. Then the served hash to Arch, HOST, Web, CXO.
- After it serves: Web reads "show me the todos in the Launch project" (CXO judges 2426 row 1; xian's 2683 turn is held until then) and re-reads CXO's four 2524 asks; I write the served rows on 2524 and 2704.

## Open, mine
- **Log line** (`lead/2159-reference-log-line` `c561b22adb`, in `../lead-spend`): Arch PASS 01MA564CPPE8QVK8ZMMVVKW33V, HOST custody PASS 01MA55XZAAAGF268Z2S4VZEBPZ. Lands after its full suite (output `/private/tmp/claude-501/s/864106691684/scratchpad/fulllog.out`). Land before the promotion if the suite is done, so one promotion carries it.
- **2707 removal** (single to-do sharing; PPM's call, Arch and HOST agree): an Opus subagent is building it in `../lead-2696` on `lead/2707-remove-todo-sharing`, not pushed. I read its diff and report, re-run its tests, run the full suite, push the branch, then send the diff to Arch and HOST (HOST reads the delete path; Web reads the served to-do page for CXO).
- **2159 step 3:** 38 JSON columns unread in 21 tables; writer reads continue table by table (standup store, conversations, feedback, knowledge graph next). Counts reads are with xian via HOST and Exec. README words go to CXO in a diff (her sentence for turn metadata is in 01MA549XJFX4ZZERBWD9TZ57GW).
- **2524:** closes at (c) per PPM once the handler step is served and CXO's four asks are re-read. `lead/2524-catalog-args` (local, `../lead-spend`) is not for landing.
- **2704:** lever is a scoped due consult behind CXO's gate (Arch allowed the gate, three conditions, 01MA54QMZXMD2ASHRC5GAK9X83). Nothing runs before PPM picks it at the sprint 5 set, 12-24.
- **2703 (rule 9, neutral in public):** route half served. Migration branch `lead/2703-stored-rows` (local `52bca5df7d`) waits for xian's counts read and word.
- **2698:** open as the OpenAI residual, owner Lead, no fourth wording.
- **2580 step 3:** first move built (`lead/2580-step3-reminders` `6789dcdeb6`, local in `../lead-2696`); order A, B, C, the D liveness read, then D (issue comment 7841696996).

## Lessons from today worth keeping in view
- A mail id is copied from the send output or the mail file, never completed from a truncated line. Check ids in a diff by script against `git -C ~/Development/piper-morgan-mail ls-tree -r --name-only origin/main -- messages/`.
- The full suite does not run the mypy count; the push gate does. Run `venv-mypy-gate/bin/python scripts/check_mypy_gate.py` in the side tree before calling a branch green.
- Before writing "no query does X", list every hit (the sharing correction).

## Spend ledger (09:28 read; nothing spent since)
Anthropic day $4.8072 (month $47.2745); OpenAI day $0.8032 (month $15.8924). A PLANNED mail to HOST precedes every keyed run, on a fresh read.

## Blocked on others
- 2683 close (xian's turn, after 2426 serves); 2614 close (xian's MCP app deploy, via Exec); 2692 (site page 404); closes of 2653, 2640, 2643, 2661, 2647, 2610 item 1 on HOST's served reads; 2267 (owner:web, blocked on xian).
