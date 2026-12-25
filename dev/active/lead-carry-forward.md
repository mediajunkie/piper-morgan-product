# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/25/2026-12-25-0417-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-25.

## State at 2026-12-25 07:17 PST (written during the 06:46 fire's drain)

- **Beta serves `40a08ae0bb`, 0.9.0.1, revision `b2651split`** (promotion run 51803709566, dispatched 07:00 PT on 12-25, served and healthy at 07:05). It carries issues 2818, 2822, 2823, 2828, 2831 and the counts script change (`8a47e028d5`).
- **Waiting on Web's served reads** for 2818, 2822, 2823, 2828 (asked in 01MAPVSYH26448EQV32CE3YHZ5). Close each on the green Tests run and CXO's pass of the read. 2831: I asked HOST how to check it as served (same mail); my proposal is the served commit plus its tests, no key-shaped entry on beta.
- **Code-push hold is off main** (`082d6e65cb`). Main is open.
- **Issue 2821** complete on `lead/2821-undated-delete` (tip `90e955a363`, pushed): which line went, Arch's capped-page condition, the undated delete, the decline that names its line. Waiting: Arch on the delta (01MAPTY8P9YSC8KV7Y8R0ZYPQP), CXO on the decline lines (01MAPTYX5T1DRVPF354CAQMN5H). Lands as ONE squash with Arch-Review; then update the issue (PPM added two acceptance rows); then it needs a promotion and Web's reads (dated delete result, complete, undated delete: CXO's list).
- **Issue 2830** on `lead/2830-clear-noun` (`164290f7a7`, pushed). Review asked of Arch and CXO: 01MAPVV32SZDR2GS10XRGTQWF6. Five pins moved through one constant, named in the commit.
- **Issue 2829** (the wider "todo" sweep) being built in `../lead-2730` on `lead/2829-todo-words`, uncommitted when this was written: 47 Python strings and 6 page lines changed, a whole-tree pin test with 55 named exceptions. Next: update the tests that assert the old words and name them, the rendered list to CXO before it lands, the census on the issue with its denominator, review to Arch.
- **Counts test stand-ins** landed (`27dbff7780`, Arch's ask).
- **Migration `c2813docrec`** (2813 with 2814): one commit `10762a6a93` on `lead/migration-c2813docrec-c`, draft pull request 2832 green. Arch-Review 01MANMMGE31JJJTW31RSD5SHRH, Custody-Read 01MANMHF2FD99FG2S5ES7JPFXS. **Waits for xian's day (Mon 12-28 or Tue 12-29) through Exec.** That morning: land the same commit, recipe 14 on Amber, "ready" mail, precheck with `MIGRATION_APPROVED=yes`, `SNAPSHOT_ID`, `SNAPSHOT_CREATED_AT`, dispatch within 30 minutes of the snapshot.
- **The machine's `python3` is 3.15.3 with no `yaml`** (since the morning of 12-25). `scripts/main-ci-status.sh` and `scripts/promote_precheck.sh` read "could not measure" under it. Until CIO and Pard fix it, run both with `PATH=<lead worktree>/venv/bin:$PATH`. Told CIO and HOST: 01MAPV1J6J3GNSVRDW7YSGQ690.
- **Paid runs:** none authorised. Any run needs PLANNED, HOST's GO, COST, then ACTUAL.
- **The v0.9.0.1 tag push is xian's own hand.** Nothing for Lead.
- **2764 local Slack read:** blocked, no seat has a test Slack workspace; clears: xian through Exec.
- **Counts from xian's beta run stay in private mail only** (HOST's rule): no number in a log, issue, comment or commit.

## Next, in PPM's order

After 2829: 2816 and D2 (2554) on a branch while the migration waits; 2827 (precheck deploy row; HOST's read and xian's yes through Exec before landing); 2819 (delete the six documents routes; after 2813, 2814 and 2816; skill `delete-module-safely`); 2807; 2808; 2812; choices 4 (2810) and 2 (2809); 2811's arms (rule 7; no paid call is authorised).

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2730`: on `lead/2829-todo-words`, uncommitted work. Also holds `lead/2830-clear-noun`, `lead/counts-test-stand-ins` (landed).
- `../lead-2732`: on `lead/2821-undated-delete` at `90e955a363`, clean.
- `../lead-2696`: on `lead/migration-c2813docrec-c` at `10762a6a93`. **Keep as is** until the migration lands. Suite 2's database is at `b2651split`.
- Scratch (not in the repo, may be cleared): `/private/tmp/claude-501/s/864106691684/scratchpad/`; issue 2829's scan and lists are in its `w2829/` folder.

## Rules I slipped on (re-read before acting)

- Mail reads are never piped, and the inbox listing is never cut (`guard-inbox-cut` refuses `| tail`).
- A pre-push in a side tree with no mypy venv leaves the mypy gate UNCHECKED: run `../lead-spend/venv-mypy-gate/bin/python scripts/check_mypy_gate.py` by hand there before landing, with the lead venv first on the path.
- A branch push is refused unless that branch is checked out (the checks read the worktree).
- A stacked branch conflicts when its base lands as a squash: cherry-pick the top commit onto main's tip instead of merging.
- A first census with a loose pattern missed strings ending in a full stop; the pin's stricter scan found them. Run the pin's own scan as the census.
- No realistic made-up full name in a test (Arch, 12-25): use a plain stand-in.
