# Lead carry-forward

State after the 12-19 START fire. Times and hashes are from tool output in the session log `dev/2026/12/19/2026-12-19-0647-lead-code-log.md`.

## State at 12-19 late morning (rewritten at the 09:46 fire)

**Served on beta (`f7dbc7d029`, promotion run 50518490221):** 2720 (`91edf5c479`), group D cuts 1 and 2, 2717.

**On main, not promoted:** group D cut 3, planning (`bb06a30503`, ceiling `4f1c53cd90`, chat module 12188 lines); 2721 test fix (`8e92203fe8`). No migration. Next promotion needs green CI on the landing and a green health watch run.

**Waiting on others:**
- 2720 close: Web's 12-20 half of the served read (asked 01MA7PAS6G11A5Y7RCQWWB1DMH). The 12-19 half passed CXO's bar for the general reply and attention; the standup offer was not exercised and CXO takes the unit pin for it.
- Proposal 4, content generation (01MA7Q258MSDCF3RQ13M5GCFYN): Arch and HOST to rule, including the forced read row moving to exempt.
- 2721 close: main's Tests run on the landing.

**In build:** 2722 (the "overdue one" pick) with a prog subagent (Opus) on `lead/2722-overdue-pick` in its own worktree; re-run everything before the review ask.

**Next, in order:** proposal 4's cut on the rulings; proposal 5 (two unselectable analyze_data branches); 2718 (mypy and signature tidy) once the cuts stop moving the chat module; list orphaned consciousness formatters on 2719.

**Rules learned today:** run `tests/test_architecture_enforcement.py` whole with the touched files before a delete's full suite (the binder ratchet); a fetch in any worktree can move refs under a running suite (2721, now fixed in that file); a red-main style push still carries only its fix.
