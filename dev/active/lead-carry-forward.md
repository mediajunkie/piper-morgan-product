# Lead carry-forward

Rewritten 2026-12-16 at the 21:46 STOP fire. Yesterday's log: `dev/2026/12/16/2026-12-16-0643-lead-code-log.md` (closed). Every figure here was read on 12-16; re-read before relying on one. Durable detail is in `dev/active/lead-standing-items.md` (rows 2691, 2694, 2426).

## State
- **2683 (honest reply when a lookup did not run) is on main and served:** `58f2b27e0b`, ceilings `c954aea4a6`, pushed as `5fa78bfd19`; promoted 12-16 (run 49881036138); beta read healthy on `5fa78bfd19`. Alpha Health Watch has run green since. No code commit on main beyond what beta serves, as of 21:46.
- **Ledgers at close of 12-16:** Anthropic $9.4725, OpenAI $1.9788. No Exec relay id was used; the four floor-B ids were scoped to floor B, which is finished, and must not be used. **12-17 is back on the ordinary rule:** ledger plus cap at most $9.50, PLANNED to HOST before each run with a fresh read, ACTUAL after.
- **Ratchet ceilings lowered 12-16:** `mypy_arg_type` 345, `chat_module_lines` 16589.
- Kept replies outside every repo: `~/Development/piper-morgan-worktrees/lead-kept-2568/` (`screen-2683/floorB/`; `sample-2691/entry/`). The 2426 run's `--out` report and `.rows.jsonl` go there too (HOST 01MA06BN7YRXNDTGBFW6REH7AJ).
- Side trees (use `git -C <tree>` and absolute paths):
  - `../lead-2460b` on `lead/2691-status-entry`: W1 description (`526b9a429f`), main merged in (`f1490326d0`), **one uncommitted edit**, the offer-hint pin in `tests/test_architecture_enforcement.py` (HOST custody id 01MA01HJABMCS0NTBK9EZR6ZBS; commit only in the landing with that `Custody-Read:` trailer). Do not switch that tree's branch without saving it. On the merged tree: 10525 passed, 3 failed (the router hash pins, which move in the landing commit).
  - `../lead-spend` on `lead/2691-status-entry-w2` (`f2d21bc9c7`): W2, a screen arm only, not merged with main.
- Scratchpad runner scripts may be gone; harnesses are in the repo (`dev/2026/12/16/2683-floor/floor_unrun.py`, `scripts/inversion_router_control.py`).

## Next, mine (12-17, one keyed session, in this order)
1. **2426 lever (a) screen** (Arch's ruling on the issue; GO 01MA06JQ32PM97JMKPZ7CB5Q01): `scripts/inversion_router_control.py --projects` with the six names on Web's test account, eight phrases x6, 48 to 96 calls, cap $0.55. One base only (the router's request is a fixed system prompt); say so in the PLANNED mail. Bars are in the standing row. Pass: xian's word through Exec to amend D6. Main never CLARIFYs the first two phrases, or fail: lever (b), no further ruling needed.
2. **2691 three-arm screen:** main, W1, W2 on the eight sentinels x6 (144 calls, about $0.5). A wording passes only if all eight are 6 of 6, with "can you connect to GitHub?" on `get_capabilities`. W1 preferred if both pass; if neither, back to CXO and Arch, no third wording in the run.
3. **2691 full router corpus x1** on the passing wording (about $4.70), bar set before the run; OpenAI sentinels.
4. **2691 landing** (Arch 01MA01FV2RB3AC6JP28TA06WZ8, 01MA02VYEN3NZZCXMB57K0C0G6, 01MA03J29M9W00THNJA3E6KG9Y): four dispatch tests unedited; the 3 hash pins moved with the reason; the guard pin with its `Custody-Read:`; the subject names the baseline entry ("2691 status entry joins the expected-ungrouped lists (router-visible READ, no flip by ruling)"); the list comment cites decisions.log 12-16 and Arch's mail; the landing note says the description does not reach the classifier's prompt, with the hash comparison. Then Tests, precheck, promote, and Web's served read (four connectors x three states, calendar first, plus the general list). CXO closes.

## Waiting on someone
- **2683 close:** one served turn on xian's own account ("show me the todos in the Launch project", fresh conversation), on Exec's rollup; Exec knows beta serves the fix (01MA06644H8K650GDPMRTQ7C8B). Otherwise CXO closes on the render-test caveat in two weeks (01MA04RGN3SE5MW7KP1F8W9V7K). Nothing owed by me.
- **2692 Settings link:** lands when `https://pipermorgan.ai/what-changed/` answers 200 (404 at 21:46). The page is on a website branch and waits for xian's answer on Exec's card (Web 01MA174CXB4P9Z85MRWM7Y3SRC; PPM 01MA17DBKN61676ZT6CK91BB4A: the nine lines are chosen, not yet approved as worded). Then: cherry-pick `52a89facd7`, Tests green, precheck, promote, tell Web.
- **2694** (connect form's state answer): after 2691 is landed and served; starts with a router sample of the three connect phrases.
- **2680:** the next failed pre-push smoke writes a capture; quote the assertion line, summary and process lines to Arch.
- **Closes waiting on HOST's served reads:** 2653, 2640, 2643, 2661, 2647, 2610 item 1 (all neutral; detail only by mail to HOST and Arch).

## Rules I added for myself on 12-16
- Before telling a reviewer a turn "read nothing", open the code that runs after the hand-off, not only the handler.
- A pattern across two runs is a reading, not a finding: ask for the control before building on it.
- Never write a count history from memory; quote the tables.
- Counted columns are a proxy. Read every reply in the row a change is for before calling a cell a pass.
- Count leftover rows after every keyed run that seeds data.
- Before hand-editing a fixture, read its header for a builder.
- A new rail entry trips registration pins outside its own test file: run the whole intent-service folder, enforcement and the ratchets before calling it built.
- One heavy process at a time includes a "quick" test run beside a keyed run.
- When the router names an op that is not live, check what the classifier names for the same phrase and which floor category each path uses, before saying a served turn is unchanged.
- Before asking Web for a served read of a fix, check that Web's account can reach the path the fix is on.
