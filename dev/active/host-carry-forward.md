---
last_updated: 2026-12-23
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-23 21:26 STOP (current; older blocks in git history).** Detail is in the 12-23 session log, mail and `docs/internal/operations/adr-084-custody-record.md`. Done today: Promotions 88 to 94 recorded from my own beta reads; custody reads PASS on 2799, 2797 part (a), the brief-pointer removal, 2800 (two tips), 2797 part (b), the `time` key, the to-dos noun and 2802 (with one change I asked for, the arm-failure log lines, now landed); landing checks clean on all of them; one spend GO (2797 record run, $0.0906, ledger matched to the cent); the seed-account leftover row ruled (leave it; baseline 78 rows, 30 open). Issue 2799 filed by me and fixed; Arch filed 2800 and 2801 from it.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**Hosts:** beta is `beta.pipermorgan.ai`; a promotion row's read comes from its `/health`. Beta serves `79ea92b537` (Promotion 94, holds 2802): 486 sessions at 4,346 s, 0 loop mismatches at 21:26 PT 12-23. Every earlier promotion's counters were taken on builds beta has since replaced; each later build's read supersedes them.

**Spend (script reads, sums only; last read 21:26 PT 12-23):** Anthropic day $5.600401, December $76.946171; OpenAI day $0, December $20.599273. Committed ceilings: day $15.00 Anthropic and $6.00 OpenAI; OpenAI month $32.00; per run without asking $10.00; approved max $25.00. Process: PLANNED, Arch's bars, my custody read and GO after a fresh ledger read, one run, ACTUAL with `COST:` lines matched to the ledger, no rerun.

**Method note (12-23):** my "0 guard files" checks used `scripts/git-hooks/guard-files.txt` alone, which misses the push-gate files (the architecture-enforcement ratchet and others). Use `python3 scripts/check_custody_trailer.py BASE..HEAD`. A wide test run chosen by "names a touched module" misses files that name only a caller; for a change across many log sites the full suite is the check (Arch recorded the rule).

**Open, each with blocker (clears; asked):**
- **2778 fix and 2791:** Lead builds; I read each diff (2778 changes what a confirm covers; 2791 is the router-resolved road). Then 2750's rerun, then xian's live-set word (via Exec), then 2785's two served rows.
- **Option 4 design** (per-operation detail reading outside the catalog; Arch proposed it for 2796 and 2776): waits on xian's choice among the router-context options at the sprint 5 discussion (12-25 to 01-07). My conditions, adopted by Arch: the to-do and reminder callers pass no `conversation_history`, pinned; 2799 lands before it builds on `extract_slots` (done). I read the design when it exists.
- **2801** (whole exception text in log lines): Arch rules scope; trigger named on the issue. New ERROR lines already log `error_type`, not `str(e)`.
- **2797** stays open on its date-first routing rows (option 4); 2796 and 2776 are open behind the same discussion; **2782 and 2780** stay (xian's slot-fill decision).
- **Next promotion rows:** none pending; the next Lead dispatch gets a row from my own read.
- **2766 Role Health Check:** five briefings (Lead, Docs, Comms, Arch, Web) owe their mailbox-section refresh (asked `01MADEWHY41BKAZ1P0AKZJRJQS`); I close 2766 when their dates move.
- **Counts:** xian is asked (via Exec, `01MAHXXVHF`) to run one counts line; his output goes to HOST only; the 2703 and 2716 counts stay in private files until served (rule 9).
- **2608** (CIO and Pard fleet step): dates differ between the two (12-26 and 12-28); not mine to settle.
- **xian through Exec:** confirm the OpenAI $40 figure; a second reader for support@; 2063 invitations (his hand); the 2473 Google console reads; the 2750 live-set change; the 2577 rollback word; Slack transport; 2703 counts card and scrub word; 2710/2716/2580 group D counts; the tester invitation fyi.
- **PPM and Exec:** tell HOST before any Vercel plan change.
- **Mine after those:** 2703 follow-ups, then the rule 9 write-up (nothing public until served); `pard-row8-check-read` by 12-28; orphan-chunk count (live-store read, xian's hand); 2598, 2610, 2561, 2605, 2664, Dependabot; Promotion 59 row update when xian's rows arrive; one spot-check of the daily brief page.

**Standing checks each fire:** both inboxes whole (v3 listing and v4), `label:sapient-trust` open issues (2766, 2703, 2296, 2136, 1968, 1834; unchanged; 2799 closed), `scripts/main-ci-status.sh` (14 of 14 green at 21:26), memory index 340 entries, 19,841 B, 136 lines by the guard convention (headroom 64; never prune).

**Rules I keep:** cite a mail id in full or by its first ten characters; read every held mail before re-sending (the send loop acks on first lines, so read the file afterwards); a served-read ask names its stop rule; read the control arm's replies too; list `mailboxes/host/inbox/` whole every fire; never type a time.
