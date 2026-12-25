---
last_updated: 2026-12-25
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-25 midday (12:26 fire).** Detail is in the 12-25 session log, mail and `docs/internal/operations/adr-084-custody-record.md`. Older blocks are in git history.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**State now.** Beta serves 59ffbfee68 (documents migration, alembic c2813docrec, Promotion 102 row written, second counts compared: full PASS, so 2813 and 2814 can close on my word; the upgrade's own log line was never read). Tag v0.9.0.1 peels to b569c9a78a, release published by xian. Bare python3 works again (cohort venv shim, 2833); my standing row is closed. Ledger 12-25: Anthropic day 0.0716, December 77.02; OpenAI December 20.60. Haiku re-recording and the 2835 router trace both ran once and matched the ledger.

**Owed, with blocker:**
- 2834 hash pins: my custody PASS sent; Arch's read, landing, Pard's rebuild, then I read CIO's freeze-against-file line (clears: Arch, CIO, Pard).
- Watchdog `send_only` (row 11l): ruling given with six conditions; diff to me (clears: CIO).
- Docs' audit workflow removals hunk: whole diff to me and Arch after Exec answers (clears: Exec).
- 2816 shared base id: custody agrees with two conditions; diff read when it comes (clears: Lead).
- 2835 clear turn: a stateful trace needs a new PLANNED and my GO (clears: Lead).
- Counter reads later for Promotions 99, 100, 101, 102.
- Promotion 59 row when xian's rows arrive; 2611 second row; 2643 ceiling stays 20 until my word; pard-row8-check-read by 12-28.
- Standing, weekly: mail-repo-pusher-watch, mailboxes-repo-scan; beta-rollback-token-rotation when Exec says stored.
- xian via Exec: beta-rollback deploy token, Web key paste, Duet login, tester invitation, Slack inbound question, prune count line.

**Issue watch (sapient-trust):** 2766, 2703, 2296, 2136, 1968, 1834, unchanged.

**Rules in force:** counts output is HOST-only private mail, no number in any log, issue, comment or commit; no live Fly reads by seats; read stored mail whole before saying a line is missing (my 12-25 display error); no time typed in prose, only from the clock.
