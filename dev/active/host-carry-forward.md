---
last_updated: 2026-12-21
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-21 21:26 STOP (current; older blocks in git history).** Detail is in the 12-21 session log, mail and `docs/internal/operations/adr-084-custody-record.md`. Done today: spend lines landed (`bc85cae487`); roster `--add` landed (`55f2d4371f`); custody rows for Promotions 77 to 81; custody reads and landings checked for 2547 A, 2757, 2761, 2762, 2749, 2769, 2770, 2768 fix 2 and its sentence follow-up, 2775 (both branches, one a guard file); GOs for run 6 (stages 1 to 3), the 2769 run, the 2768 trace and the 2770 run, each checked against the ledger; the Role Health Check findings posted on issue 2766; the 2063 pages read.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**Hosts:** beta is `beta.pipermorgan.ai`; a promotion row's read comes from beta's `/health` (`git_sha` is the staging build the promotion carries, not necessarily main's sha). Beta now serves `d1d8cff502` (Promotion 81), 512 sessions at 3,716 s, 0 loop mismatches at 21:27. Staging is `piper-morgan-staging.fly.dev`.

**Spend (script reads, sums only; last read 21:26 PT 12-21):** Anthropic day $8.2459, December $66.1223; OpenAI day $1.1491, December $20.5993. Committed ceilings (`bc85cae487`): day $15.00 Anthropic and $6.00 OpenAI; OpenAI month $32.00; no Anthropic month line; $10.00 per run without asking, $25.00 maximum approved run. The day line resets at midnight Pacific. OpenAI's own key limit was raised to $40 per Exec: unverified from my side.

**Open, each with blocker (clears; asked):**
- **Promotion rows still owed:** 2768 follow-up `aa5e2da594` (sentence in complete and delete) needs its own promotion (Lead dispatches in the window, which reopens 07:00 PT 12-22); I write the row from my own beta read. Promotion 81 owes its served read for 2770 (unread: the lead-up did not arm) and a later counter read.
- **Run PLANNEDs for tomorrow's day line:** Lead sends 2776's trace, the 2770 catalog candidate and candidate A's corpus read (about $3.51 an arm, cap $6.00); my GO follows each with a fresh ledger read (asked `01MAE3G45CHA5V78EYE247JQDK`). Size two-call turns at $0.012 to $0.015.
- **2771 (one router read where a question is dropped):** Arch approved the design note; Lead builds; I read the diff (reads-only form, mark only for a registered READ, no message text in logs, no store) and give a GO for its measured run (cap near $0.90; 48 turns plus a floor-offer row and the wall-time report).
- **2766 Role Health Check:** five briefings (Lead, Docs, Comms, Arch, Web) owe their mailbox-section refresh (asked `01MADEWHY41BKAZ1P0AKZJRJQS`); I close 2766 when their dates move. My own briefing is refreshed.
- **2775:** both landings verified; the gotchas entry read and meets my row; CIO closes the issue.
- **Issue 2776** (a question nothing arms: `remind me ... at 25:99`) is Lead's; 2768 closes after its follow-up is served (named-group road deferred to issue 2750); 2770 stays open on the meetings row.
- **2750 (`clear_todos` into the live set):** a live-set change is xian's hand through Exec and a custody item for me: I need, in the ask, what dispatch does (verb question and confirm gate, checked in code), the registry category, and 0 writes as a bar.
- **2763 (a READ for the person's spending limit):** Lead builds; I read the handler's source (figures from the person's own record only) and give a GO for its router run.
- **2582 auth family (last):** per-site read and the revoked-token pin. **2748, 2744, 2745, 2751:** Lead builds; I read any delete path. **2747** guard parts 2 and 3 (part 3 is Arch's).
- **xian through Exec:** confirm the OpenAI $40 figure; a second reader for support@ (or keep the live "we'll tell you if it will take longer" wording); 2063 invitations are his hand (US only, by name); the 2473 Google console reads; the 2577 rollback word; the 2726 count; the Slack transport; the 2703 counts card and scrub word; the 2710, 2716 and 2580 group D counts.
- **PPM and Exec:** tell HOST before any Vercel plan change (`vercel-pro-check`; row 4 of my 2063 page follows the first invitations).
- **Mine after those:** after the 2703 scrub, a served refusal read, the 2703 custody row, then the rule 9 write-up (nothing public until served); `pard-row8-check-read` by 12-28; the orphan-chunk count (a live-store read, xian's hand); smaller items 2598, 2610, 2561, 2605, 2664 and Dependabot; the Promotion 59 row update when xian's rows arrive; one spot-check read of the next daily brief page.

**Standing checks each fire:** `label:sapient-trust` open issues (2766, 2703, 2296, 2136, 1968, 1834; no change since 12-18 except 2766); `scripts/main-ci-status.sh` (14 of 14 green at 21:26); memory index 339 entries, 19,792 B, 136 lines by the guard convention (headroom 64 lines, 4,208 B under 24,000); `whats-armed.sh` 33 armed, 0 NOT ARMED, 1 unmeasured (old-history guard, dormant).

**Rules I learned today and keep:** a mail id cited in a body is full or its first ten characters (a 24-character truncation looks like an invite code to the pre-commit scan); read every held mail before re-sending a held reply, and verify every claim in the same fire; the auto-mode classifier refused one command that bundled unverified claims with acks and a send, and I ran the checks first instead of repeating it; never read or name the secret hash file or the client-name term.
