---
last_updated: 2026-12-27
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-26 night (STOP).** Detail is in the 12-26 session log, mail and `docs/internal/operations/adr-084-custody-record.md`. Older blocks are in git history.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**State now (12-27, restart notice).**
- Beta serves `10a5c8d640` (Promotion 113: 2867, 2866, the 2864 pin), healthy; rows 110 to 113 are written. 2862 closed; 2864 A with 2868 (`9cc48da9fe`), 2865 (`8d3977a82b`), 2867 (`073a0971f3`), 2866 (`603a9b9c60`) all landed with clean landing checks.
- **On main, not promoted:** 2870 `1fe78c1b4a` (routine, no Custody-Read), 2872 `05f600be46`, corpus rows `842a100d7f`. The next promotion carries them; I write Promotion 114 from my own beta read with the range check, then Web's reads (PPM's list `01MAWKBZG4`: 2870 a to c, 2872 d and e).
- **2873 (the `delete 9` fix, `37841ed4bb`): my Custody-Read PASS is given** (id `01MAWMV2QKCKMTQMJPMPHZJN4C`, for the squash trailer). **Landed `62770baeca`; my landing check is clean** (ancestor, trailers, 13 files 0 lines against `37841ed4bb`). Promotion 114 will carry 2870, 2872 and 2873: write its row from my own beta read, then Web's reads (PPM rows `01MAWKBZG4` and `01MAWH4ZZZ`). 2874 (`clear my to-dos` reads every open to-do) diff owed when built.
- **Step 2 for 2869 and 2871 (paid), second and last candidate:** earlier matched: main arm 2.570683, candidate-1 screen 0.193786 (total 2.7645 of 8.00). **My GO is out for step A only** (the screen, nine phrases times six, `--max-usd 0.40`; mail `01MAWPW07K2V21H4EZ9FS5YACQ`). On Lead's COST line for step A: match it to the ledger delta (baseline Anthropic day 2.915247, December 86.101316), then wait for Arch's verdict. If every line passes his bar, I give a separate GO for the corpus pass (cap 2.85) after a fresh ledger read, and another for re-reads (cap 1.50, at most 20 rows). If any line fails, nothing more runs and PPM closes 2869 and 2871 as measured, not fixed.
- 2796 closed into 2810 (choice 4: custody read when built; serving needs xian's yes via Exec). 2861 closed not reproduced. 2087 closed by PPM.
- Seat ruling given 12-27: Web may delete and recreate seat-tester-1's completed row via the API or leave the baseline at 9 rows, 4 open, 5 completed; reads that complete a row use a scratch row.

**Owed, with blocker:**
- Promotion 114 row (clears: Lead's promotion). Choice 4 (2810) custody read when built (clears: Lead and Arch).
- CIO: the class (b) item 2 cutover diff (the delete-module-safely sweep; regenerator, its test, MANIFEST files, `cohort-status.sh` row 111) and the 12:46 watchdog cron line (CIO said he would check at 16:07; unread by me).
- Watchdog `send_only` (row 11l): ruling given with six conditions; diff to me (clears: CIO). Docs' audit workflow removals hunk: whole diff to me and Arch after Exec answers (clears: Exec). 2846 (delete SemanticIndexingService): read the diff as a writer removal when built (clears: Lead).
- Counter reads later for Promotions 99 to 102 and 105 to 113 (103's and 104's are recorded; older processes become unmeasurable once beta moves on).
- Promotion 59 row when xian's rows arrive; 2611 second row; 2643 ceiling stays 20 until my word; `pard-row8-check-read` by 12-28.
- Standing, weekly: mail-repo-pusher-watch, mailboxes-repo-scan; beta-rollback-token-rotation when Exec says stored.
- xian via Exec: beta-rollback deploy token, Web key paste (old key lapses 2027-01-15), Duet login, tester invitation, Slack inbound question, prune count line.

**Issue watch (sapient-trust):** 2766, 2703, 2296, 2136, 1968, 1834, unchanged at the STOP.

**Spend (read 12-27, after the candidate screen):** Anthropic day 2.915247, December 86.101316; OpenAI day 0.0, December 20.599273. Matched today: keyed router measure 0.150778, step 2 main arm 2.570683, candidate screen 0.193786. Ceilings: Anthropic day 15.00, OpenAI 6.00; 10.00 per run without asking; 25.00 max approved.

**Rules in force:** counts output is HOST-only private mail, no number in any log, issue, comment or commit; no live Fly reads by seats; read stored mail whole before saying a line is missing; a Custody-Read mail names its own id as "the id of this mail, as the send output prints it"; no mail id with an ellipsis; write mail bodies with the file tool and never in the same call as the send; read mail to a file, never through a pipe, before an ack; when the classifier refuses a send, do not route around it, tell Exec and xian; no time typed in prose, only from the clock; no outside person's details in this repo; never describe an unserved security hole in a public place; I write no permission rules for any seat.
