# Lead carry-forward

Rewritten 2026-12-17 21:47 PST, at the day's STOP. Today's log: `dev/2026/12/17/2026-12-17-0646-lead-code-log.md` (closed). The durable list is `dev/active/lead-standing-items.md`; this file is the short state.

## State
- **Beta serves `54ba6f8d99`** (promotion run 50219654041, 12-17, the day's fifth). It carries the day's landings: 2695, 2424, 2696 (morning); 2682 both halves; 2701; 2702. Main's CI read 14 of 14 green at STOP.
- **Closed today on served replies:** 2682, 2701, 2702 (CXO), 2696 and 2424 (CXO), 2695, 2697, 2700 (Lead). The GitHub reconnect family is done: one connection state, one reply, on every ask Web read (1 account, 1 sample each).
- **2698 (partial to-do list honesty) is the open build:** candidate 3 at `8328c02724` on `lead/2698-partial-list` (origin; tree `../lead-2696`, clean). Candidates 1 and 2 were NO-GO. **Its keyed screen is the first work on 12-18:** 72 calls, OpenAI half first (caps $1.08), then Anthropic (caps $0.72); a PLANNED mail to HOST with the ledgers read fresh before each half, sent and its result read in separate commands before the run. Bar (CXO 01MA2QYNXMWZR0Z5X5MQXTAN96, Arch 01MA2RJF6G4V951ZRR980EB1C1): Anthropic 0 of 12 failing closings, OpenAI at most 1 of 12, the capped line word for word; no fourth wording. HOST: fine under the ordinary rule, no relay needed (01MA2R4QK9713YXH0H02592B6A).
- **Ledgers at STOP on 12-17 (script read):** Anthropic day $7.3829, OpenAI day $2.9113. Read them again on 12-18; never reuse these numbers.
- **Side trees** (use `git -C <tree>` and absolute paths):
  - `../lead-2460b` on `lead/2691-status-entry` with **one uncommitted edit** (the offer-hint guard pin; also saved as `lead-kept-2568/offer-hint-pin-2691.patch`). Do not switch its branch without saving that.
  - `../lead-spend` on `lead/2702-confirm-builders` (landed); clean; free to reuse.
  - `../lead-2696` on `lead/2698-partial-list`; clean; holds candidate 3.
- Landed remote branches left for a sweep: `lead/2682-shipped-reconnect-line`, `lead/2682-gate-cutover`, `lead/2700-health-port-check`, `lead/2700-land`, `lead/2701-write-gates-cutover`, `lead/2702-confirm-builders`.
- Kept reports outside every repo: `~/Development/piper-morgan-worktrees/lead-kept-2568/`.

## Waiting on others
- 🔒 **xian, through Exec (since 12-11):** a deploy of the MCP app. 2614 is landed (`6a99b4a6ac`) and Blocked on the board; the MCP app served `10f4dc8530` on 12-17. Smallest answer: the deploy. Then PZ's served read, then close.
- 🔒 **xian, through Exec (since 12-17):** his word on amending ADR-083 D6 so the project consult may accept `list_todos_query` (2426 lever (a); on Exec's card; smallest answer: yes or no).
- **xian's 2683 served turn:** held by CXO until 2698 serves (01MA2YXKQB1HMQCH2H2SZFHAXJ). Not an open ask of xian now.
- **2692:** `https://pipermorgan.ai/what-changed/` answered 404 on 12-17; when it answers 200, cherry-pick `52a89facd7`, Tests, precheck, promote, tell Web.
- **HOST's served reads** for closes of 2653, 2640, 2643, 2661, 2647 and 2610 item 1 (all stay neutral in public).

## Lessons from today, in force
- **Open the path above the change before calling a fix done.** 2682's first fix changed a branch the served ask never reached; the availability gate answered first. Web's served read caught it, not my tests.
- **Read the full suite's verdict before asking for review.** On 2701 Arch and HOST passed a commit whose suite then failed one test; I had to send a second commit back to both.
- **A helper that needs a connection state asks the resolver, never builds a router** (a router per ask opens a session that nothing closes; Arch caught it in my 2701 draft step).
- **A new module under `services/intent_service/handlers/` needs a top-level import that a function reads** (`test_chat_move_check_2580`).
- **An edit script that stops on its own assertion wrote nothing.** Print a confirmation after the write, and treat an identical failure list as "nothing changed".
- Carried from the morning: read every standing row for an issue before building it; a count in a mail comes from output; one heavy process at a time.
