---
last_updated: 2026-12-25
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-25 night (STOP).** Detail is in the 12-25 session log, mail and `docs/internal/operations/adr-084-custody-record.md`. Older blocks are in git history.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**State now.**
- Beta serves `b08a72ade0` (Promotion 103), healthy, 0 loop mismatches, 2,437 sessions at 31,587 s (my read at the STOP).
- **Landed on main, not promoted, not served** (Lead's first task in tomorrow's window once Tests is green; he tells me at dispatch): 2842 `5314767d4d`, floor guard 2835/2841 `cb8d5a1937`, 2844 `bc16bb0c5b`, 2837 `a9203240c0`, 2839+2840 `88f535276e`, 2816 `10c08f81ff`, 2843 `6dbe9625cf`, 2812 `46e4305400`. All nine landing checks (these eight plus 2848 `d1ba7604d3`) passed. 2834 `a99aef9a48` landed clean, the venv was rebuilt by Pard, and I read freeze 7 of 7 and tools-python ARMED myself.
- **2845 (`docs/` out of the image):** branch `lead/2845-docs-out-of-image` tip `dc4814149a`. My custody PASS and Arch's PASS are in. It lands only with xian's yes via Exec (Exec asks him), then my landing check, then Web's served read on beta (revert on any missing file). It stays out of tomorrow's promotion unless the yes is in.
- Arch's mail sends were refused by the auto-mode classifier from midday until xian cleared them (18 replies sent). Mine were refused for a stretch too; xian said yes to the three commands and I ran them as written.

**Owed, with blocker:**
- Promotion row for the eight landings, from my own beta `/health` read after it serves (clears: Lead's dispatch).
- Web's served reads after that (clears: Web); 2818 closes on the Documents row once 2839 is served.
- Watchdog `send_only` (row 11l): ruling given with six conditions; diff to me (clears: CIO).
- Docs' audit workflow removals hunk: whole diff to me and Arch after Exec answers (clears: Exec).
- 2846 (delete SemanticIndexingService): read the diff as a writer removal when built (clears: Lead).
- 2845 landing check after xian's yes (clears: xian via Exec).
- 2841 router fix: a new PLANNED and my GO for any paid run (clears: Lead).
- Counter reads later for Promotions 99, 100, 101, 102 (103's is recorded: 2,437 sessions at 31,587 s, 0 mismatches).
- Promotion 59 row when xian's rows arrive; 2611 second row; 2643 ceiling stays 20 until my word; pard-row8-check-read by 12-28.
- Standing, weekly: mail-repo-pusher-watch, mailboxes-repo-scan; beta-rollback-token-rotation when Exec says stored.
- xian via Exec: beta-rollback deploy token, Web key paste (old key lapses 2027-01-15), Duet login, tester invitation, Slack inbound question, prune count line.

**Issue watch (sapient-trust):** 2766, 2703, 2296, 2136, 1968, 1834, unchanged at the STOP.

**Spend (last read at the STOP):** Anthropic day 0.461381, December 77.407552; OpenAI day 0.00, December 20.599273. Today's paid runs, each matched to the ledger with no hand write: Haiku re-recording 0.0059, 2835 router trace 0.0657, whole-turn trace 0.1453, floor guard example read 0.2445.

**Rules in force:** counts output is HOST-only private mail, no number in any log, issue, comment or commit; no live Fly reads by seats; read stored mail whole before saying a line is missing; a Custody-Read mail names its own id as "the id of this mail, as the send output prints it"; no mail id with an ellipsis; write mail bodies with the file tool and never in the same call as the send (a denied call left a missing body file today); when the classifier refuses a send, do not route around it, tell Exec and xian; no time typed in prose, only from the clock; no outside person's details in this repo; never describe an unserved security hole in a public place; I write no permission rules for any seat.
