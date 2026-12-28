---
last_updated: 2026-12-27
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-26 night (STOP).** Detail is in the 12-26 session log, mail and `docs/internal/operations/adr-084-custody-record.md`. Older blocks are in git history.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**State now (12-27, restart notice).**
- Beta serves `48cbaa2c66` (Promotion 115: 2874, 2846), healthy, alembic `c2813docrec`; **the Promotion 115 row is written** from my own read (10 sessions at uptime 296 s, 0 mismatches, range 54 commits, 1 guard touch with Custody-Read); Web's reads are in it (f passes; 2872 line still unreached, tied to 2750; no write). Row 114 holds Web's reads. Rows 110 to 115 written.
- **On main, not promoted:** 2878 `fa2c20c8bb` and 2319 `f082af13f4` (both landing checks clean); Lead dispatches one promotion carrying both on a green Tests tip. Lead will carry 2319 with it if its reviews arrive in the window; I write the next promotion row from my own beta read (Web's rows l to n for 2878, h to k and o for 2319). 2874 `4cd95d2a3c` and 2846 `410dafebfe` are served in 115.
- **2874** (`ba56169ecd`): my Custody-Read PASS is given; Web's served turn (2 of 2) shows `clear my to-dos` reaches the ask on beta and lists the due reminder alone, so 2874 fixes what people meet; PPM and CXO say **land 2874 first**, then 2878. **Landing check owed when Lead pushes.** **2878 (`87e34cb06b`, tip `81c5e9ebe2` with one test-only commit): my Custody-Read PASS is given (id `01MAX059V77T0FT3247ZW1VK66`) and my twelve-row condition is met (complete and clear list all twelve; delete's cut list binds nothing); landed `fa2c20c8bb`, my landing check clean (3 of 3 files 0 lines).** (shared pool rule in `_name_pools`, noun said in the acting message only, three verbs complete, delete, clear; issue `2878`): **my diff read is owed when built** (I mailed my checks: delete keeps the 2019 one-at-a-time cap and a yes; complete and clear name the rows, `all` never firm; no widening from the last list; clear re-entry not refused; no test weakened).
- **2846** (`16bece78ca`, delete `semantic_indexing_service`, ceilings lowered): my Custody-Read PASS is given (id `01MAWV43K29BCCESTEXBMH6K6N`); **landed `410dafebfe`, landing check clean** (ceilings file 0 lines; decisions.log added lines only). 2877 (`PatternRecognitionService`) ruled deletable by Arch after 2846; public line is only "owner scoping on its candidate fetch, moot with the delete"; details stay in mail. **2877 (`36506a805a`) built: my Custody-Read PASS is given (id `01MAX7JT86MZW2MGQV13KNKGXX`); landing check owed after Lead pushes** (five files, ceilings file four numbers lowered).
- **2319** (`9545cdf1b7`, any-token rule, one helper `unread_written_date`, bounds): my Custody-Read PASS is given on the delta (id `01MAX41V1HF2M76KV3BRXQE9G5`, covers the guard-file comment line); **landed `f082af13f4`, my landing check clean (7 of 7 files 0 lines)**. 2875 (`from X to Y` repo ask) diff read owed when built.
- **2846** (`16bece78ca`, delete `semantic_indexing_service`, ceilings lowered): my Custody-Read PASS is given (id `01MAWV43K29BCCESTEXBMH6K6N`); **landed `410dafebfe`, landing check clean** (ceilings file 0 lines; decisions.log added lines only). 2877 (`PatternRecognitionService`) ruled deletable by Arch after 2846; public line is only "owner scoping on its candidate fetch, moot with the delete"; details stay in mail. **2877 (`36506a805a`) built: my Custody-Read PASS is given (id `01MAX7JT86MZW2MGQV13KNKGXX`); landing check owed after Lead pushes** (five files, ceilings file four numbers lowered).
- **2319** (delta owed: Arch and CXO conditions plus PPM's any-token rule; I asked to read the delta as a write path) (`458c6d40f4`, unread written date in a reminder asks, saves nothing): my Custody-Read PASS is given (id `01MAWY666VGK4QADN3M6BVMFK3`, for the squash trailer; guard file comment-only; every None-time caller asks and writes nothing). **Landing check owed** when Lead pushes (ancestor, trailers, 7 files 0 lines against `458c6d40f4`). **2875** (`from X to Y` repo ask) diff read owed when built.
- **Floor on a bare `clear`:** the reply recurred (2 of 2), wrote nothing; Arch will ask Exec for the served log line only if it ever comes with a write or a claim of done, or when 2750 reopens for a new screen. I send that ask if he says so; no seat reads beta's log.
- **Step 2 for 2869 and 2871 (paid): CLOSED.** All three arms matched to the ledger (main arm 2.570683, candidate-1 screen 0.193786, candidate-2 screen 0.198580; total 2.963049 of 8.00). Candidate 2 failed Arch's bar on two target lines; steps B and C never ran and no GO was given for them. By PPM's rule 2869 and 2871 close as measured, not fixed, with the three-arm table and the cost on each; no third candidate; the corpus rows `842a100d7f` stay as pins. Nothing paid is authorised.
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

**Spend (read 12-27, after step 2):** Anthropic day 3.113827, December 86.299896; OpenAI day 0.0, December 20.599273. Matched today: keyed router measure 0.150778, step 2 total 2.963049. Ceilings: Anthropic day 15.00, OpenAI 6.00; 10.00 per run without asking; 25.00 max approved.

**Rules in force:** counts output is HOST-only private mail, no number in any log, issue, comment or commit; no live Fly reads by seats; read stored mail whole before saying a line is missing; a Custody-Read mail names its own id as "the id of this mail, as the send output prints it"; no mail id with an ellipsis; write mail bodies with the file tool and never in the same call as the send; read mail to a file, never through a pipe, before an ack; when the classifier refuses a send, do not route around it, tell Exec and xian; no time typed in prose, only from the clock; no outside person's details in this repo; never describe an unserved security hole in a public place; I write no permission rules for any seat.
