# Lead carry-forward

Times, hashes and mail ids are from tool output in the session log `dev/2026/12/19/2026-12-19-0647-lead-code-log.md`.

## State at 12-19 midday (rewritten before the 12:46 fire)

**Served on beta (`a31b4b6547`, promotion run 50531440433):** 2722 (`55b85e1986`), group D cuts 1 to 4, 2717, 2720, the 2721 test change.

**On main, not promoted:** group D cut 5 (`56f07527fa`, ceiling `288e2187f1`, chat module 10710 lines); 2719 (`966d67a11a`, seven uncalled formatters deleted). No migration. The next promotion needs main's Tests run green on the tip and a green health watch. Say in that promotion's note (Arch 01MA7XYJY20WAZ2YJF148789BW) that cut 5's landing ran only the ratchets in the landing tree, its code being equal to the fully tested tree.

**Waiting on others:**
- 2723 (`lead/2723-none-overdue`, `89b10c5d60`, full suite green): Arch's review and CXO's read of the words, asked 01MA800TZMY9NEVPN5WJYMXK9W. It lands as an ordinary commit with `Arch-Review:`; no guard file. After its promotion, Web reads the 12-19 row the same day and the 12-20 row from 12-20; CXO reads the served reply.
- 2722 close and 2720 close: Web's 12-20 reads (asked 01MA7XRDCST6EYWCYSFYBH7S7R and 01MA7PAS6G11A5Y7RCQWWB1DMH) and CXO's judgement. The 12-19 half of 2722 passed (CXO 01MA7Y7ND4KM053MY5EZBVGT7Y).

**Mine, next, in order:**
- Close 2719 with skill `close-issue-properly` once main's Tests run on a tip containing `966d67a11a` is green (three acceptance rows met, per Arch 01MA7YNK1P6JS59Z38Z33C4TZT).
- Promotion of cut 5 and 2719 when the precheck reads READY.
- 2718 (mypy and signature tidy), now that the cuts have stopped moving the chat module.

**Unchanged waits:** the likely-live group D set (xian's served count, through Exec); 2580 step 4; 2710, 2716, 2159, 2704 (12-24), 2703, 2683, 2676 (12-21); closes deferred on HOST's served reads (2653, 2640, 2643, 2661, 2647, 2610 item 1); 2139 is PPM's call.

**Rules learned today:** run `tests/test_architecture_enforcement.py` whole with the touched files before a delete's full suite; a ruling that cites a read-claim verdict names the source line that makes it true; count inventory totals by parsing the yaml, not by grep; run `mail4.py inbox` only from the lead worktree; a branch push with code paths takes two to three minutes, so give it a long timeout.
