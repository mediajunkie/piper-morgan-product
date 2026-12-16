# Lead carry-forward

Rewritten 2026-12-16 during the 06:46 START drain. Today's log: `dev/2026/12/16/2026-12-16-0643-lead-code-log.md`.

## State
- Beta serves `189729c142` (health read during this drain). No served-code change of mine reached main today; everything built today is on side branches.
- Anthropic day ledger 12-16: $8.3256 after the last run (the 2691 neutral-clause control). Line is $10.00; HOST's rule is ledger plus cap at most $9.50, read fresh in the command that starts each run. Room left today is about one small run.
- OpenAI: $0.00 today. HOST allowed the seat's test key for the 2691 router sentinels (cap $0.30); not used yet.
- Closed today: 2568 (completed; the default tier stays on `claude-sonnet-4-6`).
- Kept replies outside every repo: `~/Development/piper-morgan-worktrees/lead-kept-2568/` (`screen-2683/exA`, `exB` rendered and never sent, `control`; `sample-2691/` with `sentinels-8.txt`; `prose/`, `ethics/`).
- Side trees (none for main as they stand):
  - `../lead-spend` on `lead/2683-control-user` (a control arm, done). Its other local branches: `lead/2683-unrun-query-directive` (`a4757d1794`, **floor option B, the one to measure**), `lead/2683-classifier-example` (`56aa77c406`, NO-GO), `lead/2692-settings-what-changed-link` (`52a89facd7`, held for Web's page).
  - `../lead-2460b` on `lead/2683-control-sys` (a control arm, done, committed on that branch). Its other local branches: `lead/2691-guidance-status-clause` (`c9c6661c23`, NO-GO as worded), `lead/2683-unread-query-reply` (`aa86f1f36f`, option A, withdrawn, kept for the record).
- xian approved several of my side-tree commands by hand this morning. CIO and HOST: no allow rule; use `git -C <tree>` and absolute paths (01M9ZS0DWWWYQPW42Z559WXKB1).

## Waiting on someone
- **2691:** Arch's ruling on the next lever after four clauses failed on one row and the neutral control moved nothing (01M9ZWZKZ564YB2923R8WWJBP4). Side trees now sit on `lead/2691-control-neutral` (`../lead-2460b`) and `lead/2691-clause-2` (`../lead-spend`), both committed.
- **2683:** nothing waited on; the next step is mine (below). Arch records the todos row as a known miss when B lands.
- **2692 footer link:** lands when `https://pipermorgan.ai/what-changed/` answers 200 (404 during this drain): cherry-pick `52a89facd7`, Tests green, precheck, promote with candidates listed and Comms cc, tell Web.
- **2680:** the next failed pre-push smoke writes a capture. Quote the assertion line, summary and process lines to Arch (HOST: never the file whole).
- **Closes waiting on HOST's served reads:** 2653, 2640, 2643, 2661, 2647, 2610 item 1 (all neutral; detail only by mail to HOST and Arch).

## Next, mine (12-17, each with its own PLANNED and a fresh ledger read)
1. **2683 floor option B, the measured read.** Write the harness (a new keyed script, HOST reads it first): a scratch user in the local database with pending to-dos in two projects (precedent `tests/integration/test_pending_todos_query_1544.py`), the real gather, the floor's own respond (precedent `scripts/floor_prompt_rerun.py`), x6, both bases, both providers, main and candidate. Arch's bar and HOST's conditions are in the standing row. Send Arch the branch diff with the PLANNED; CXO reads replies by folder path.
2. **2691**, when a wording comes: sentinels, then OpenAI sentinels, then the full corpus on its own day.

## Rules I added for myself today
- Before telling a reviewer a turn "read nothing", open the code that runs after the hand-off, not only the handler. (Option A was ruled on my wrong premise; the 1570 and 1394 pins caught it.)
- A pattern across two runs is a reading, not a finding: ask for the control before building on it. (The edge reading failed for the row it was about.)
- Never write a count history from memory; quote the tables. (This morning's 2683 mail, corrected the same hour.)
- Setting a key on `intent.context` in place is fine; replacing the dict trips the original-message write ratchet.
