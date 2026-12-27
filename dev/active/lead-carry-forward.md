# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/26/2026-12-26-0647-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-26.

## State at 2026-12-26 18:47 PST (written during the 18:46 fire's drain)

- **Beta serves `8b00dcad36`** (promotion 109, run 52040398215): 2854's complete fix and 2856. Web's reads are in; CXO passed both.
- **2856: CLOSED.** **2854:** the complete fix is served and read; the issue stays open for the rest of the eleven-write table.
- **Landed, not served:** 2855 (`329efdf064`) and 2796's `date` key (`c06d05ca89`), both validated by Arch and HOST.
- **2860:** built at `55f18d98fe`, merged with main `c3b8c98e31`, three reviews in hand (ids in standing items). Owed: read its wide run (`.../scratchpad/m1226/wide20.txt`), mypy gate, one squash, landing mail; then the promotion of 2855, the key and 2860 (precheck READY read whole, inbox, dispatch in its own call, tell HOST), then Web's reads.
- **2796 table 2:** the sentence branch is rebased on the key (`3765431b83`), rendered (655 of 655 each way, files in `.../scratchpad/m1226/r2796d/`), ceiling at most $5.95. Owed: the candidate's pin files, then a new PLANNED to HOST. Bars are Arch's, unchanged (01MATF8Y87NRMPWMJD2QXTPWFH). No paid run is authorised now.
- **2862:** not new with 2854 (issue comment 8109888862). Owed after 2860: the trace Arch asked for (01MATP37X3B2H61GNQ57ZCFYWB). **2861** follows it.
- **2764** (blocked on xian through Exec), **2806 row 4:** unchanged.

## Next, in PPM's order

2860 lands; the promotion (2855, the key, 2860) and Web's reads; 2862's trace and Arch's ruling; 2796 table 2 and pass 2; then 2861, the rest of 2854's table, 2846, 2850, 2849, 2852, 2858 (rides the next change there), 2819, 2841 with 2847 (rule 7), D2 (2554), 2810, 2809, 2811, 2838, 2806 row 4.

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2730`: on `lead/2860-no-title-below-floor` (pushed at `55f18d98fe`; local merge of main on top). Keep until 2860 lands.
- `../lead-2732`: on `lead/2796-router-arg-rule` (pushed at `3765431b83`). The candidate tree for table 2.
- `../lead-2696`: detached at `5d82d739e6` (the commit before 2854, used for the 2862 comparison). Free.
- Scratch (not in the repo, may be cleared): `/private/tmp/claude-501/s/864106691684/scratchpad/`.

## Rules I slipped on (re-read before acting)

- Mail reads are never piped, and the inbox listing is never cut (`guard-inbox-cut` refuses `| tail`).
- A pre-push in a side tree with no mypy venv leaves the mypy gate UNCHECKED: run `../lead-spend/venv-mypy-gate/bin/python scripts/check_mypy_gate.py` by hand there before landing, with the lead venv first on the path.
- A branch push is refused unless that branch is checked out (the checks read the worktree).
- A stacked branch conflicts when its base lands as a squash: cherry-pick the top commit onto main's tip instead of merging.
- A first census with a loose pattern missed strings ending in a full stop; the pin's stricter scan found them. Run the pin's own scan as the census.
- No realistic made-up full name in a test (Arch, 12-25): use a plain stand-in.
- Before naming test directories in a pytest call, check each exists: a missing one makes pytest exit 4 with nothing run (twice on 12-25).
- A new call added to `services/intent/intent_service.py` fails the line-count ratchet (issue 2580): put the code in its own module and call it from a module that is not ratcheted. Run both enforcement files before the wide run.
- A pin on the words a route raises does not show what a person reads: the app's handler in `web/app.py` replaces every 404's words. Pin through the app (2837, 12-26).
- An expected served reply that depends on the router's arguments is a guess until the router is measured for that phrasing (2843, 12-26).
- A landing that depends on a handler needs the integration files that name it in the pre-landing run (2854 turned main red on 12-26 through `tests/integration`, which the wide run does not cover).
- When a second change lands in the same file before mine, merge main and run the wide suite again before landing (done for 2855 and the date key, 12-26).
