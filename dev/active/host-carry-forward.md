---
last_updated: 2026-12-26
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-26 night (STOP).** Detail is in the 12-26 session log, mail and `docs/internal/operations/adr-084-custody-record.md`. Older blocks are in git history.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**State now.**
- Beta serves `9b0959cbdc` (Promotion 110: 2855, the 2796 date key, 2860), healthy, 0 loop mismatches, my read at the STOP.
- **Landed on main, not promoted, not served:** 2862 part 1 `9e9895bb84` (my Custody-Read `01MATS6DMZ4D61HQY63A3C8V9C`, landing check clean). Lead dispatches in the next window once the precheck reads READY and Tests is green; he tells me at dispatch, and I write the Promotion 111 row from my own beta read. Web's reads follow.
- **Built, not landed:** 2865 (2864 change B) `88538072ca`, my Custody-Read PASS (id in my 01MATYGG9K reply). Arch: land B after or with A, never before. **2864 change A is not built**: my custody read comes when it is (the one helper and its three call sites; the overdue count uses the list's own day reading).
- **2796 closed into 2810** (router choice 4, xian's 12-24 yes covers build and test only). Two router-wording passes both failed Arch's bar. **My paid GO on 2796 is closed; no paid step is authorised.** Serving choice 4 is a later question to xian through Exec, with my custody read in it: what each second call sends, what is stored, the spend counter and its ceiling.
- 2862 part 2 (complete-at-once for "I finished X") decided no change (2863 closed); it reopens only on a served signal, then to Exec.

**Owed, with blocker:**
- Promotion 111 row (2862 part 1, and 2865 only if A has landed) from my own beta read (clears: Lead's dispatch). Web's served reads are already in the Promotion 109 and 110 rows.
- 2864 A build, custody read (clears: Lead). 2865 landing check (clears: Lead lands). Choice 4 (2810) custody read when built (clears: Lead and Arch).
- CIO: the class (b) item 2 cutover diff (the delete-module-safely sweep; regenerator, its test, MANIFEST files, `cohort-status.sh` row 111) and the 12:46 watchdog cron line (CIO said he would check at 16:07; unread by me).
- Watchdog `send_only` (row 11l): ruling given with six conditions; diff to me (clears: CIO). Docs' audit workflow removals hunk: whole diff to me and Arch after Exec answers (clears: Exec). 2846 (delete SemanticIndexingService): read the diff as a writer removal when built (clears: Lead).
- Counter reads later for Promotions 99 to 102 and 105 to 110 (103's and 104's are recorded; older processes become unmeasurable once beta moves on).
- Promotion 59 row when xian's rows arrive; 2611 second row; 2643 ceiling stays 20 until my word; `pard-row8-check-read` by 12-28.
- Standing, weekly: mail-repo-pusher-watch, mailboxes-repo-scan; beta-rollback-token-rotation when Exec says stored.
- xian via Exec: beta-rollback deploy token, Web key paste (old key lapses 2027-01-15), Duet login, tester invitation, Slack inbound question, prune count line.

**Issue watch (sapient-trust):** 2766, 2703, 2296, 2136, 1968, 1834, unchanged at the STOP.

**Spend (read at the STOP):** Anthropic day 5.778517, December 83.186069; OpenAI day 0.00, December 20.599273. Today's paid runs, each matched to the ledger with no hand write: 72 calls 0.259645, 24 calls 0.087573, 2796 table 1 candidate arm 0.334638 and main arm 0.330268, 2862 router run 0.129247, 2796 table 2 batch 3.538300, pass 2 main arm 0.480625 and candidate arm 0.484941. Ceilings: Anthropic day 15.00, per run 10.00 without asking, 25.00 maximum.

**Rules in force:** counts output is HOST-only private mail, no number in any log, issue, comment or commit; no live Fly reads by seats; read stored mail whole before saying a line is missing; a Custody-Read mail names its own id as "the id of this mail, as the send output prints it"; no mail id with an ellipsis; write mail bodies with the file tool and never in the same call as the send; read mail to a file, never through a pipe, before an ack; when the classifier refuses a send, do not route around it, tell Exec and xian; no time typed in prose, only from the clock; no outside person's details in this repo; never describe an unserved security hole in a public place; I write no permission rules for any seat.
