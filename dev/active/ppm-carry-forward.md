---
currency_claim: none
currency_claim_reason: "Rewritten at the end of every substantive fire (multiple times/day) — a
  max_age_days check would either be trivially satisfied or would need an implausibly short
  window. Declared honest per check-refresh-promises.py's --state-files mode (found ungapped/
  undeclared 2026-09-12, PPM's own seat, same self-audit pattern CXO/CIO/Exec ran this week) —
  see the prose 'Last rewritten' timestamp at the top of this file for the actual live claim."
---

# PPM Carry-Forward

**Role**: Principal Product Manager (PPM)

**Last rewritten**: 2026-12-21 21:33 PT (12-21 STOP). Older blocks (10-07 through 12-20) were trimmed at this STOP; the session logs and this file's git history hold them.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-21 STOP; carry into 12-22, Tuesday). The log `dev/2026/12/21/2026-12-21-0633-ppm-code-log.md` holds the day.

- **Plan:** Total 407 = heading sum = gh (V 90, D 42, Q 52). Map v480 `1797915776-6c34` is the next base_version.
- **Beta serves `d1d8cff502` (Promotion 81):** 2770 (3 of 4 releases) and 2768 fix 2. The 2768 follow-up `aa5e2da594` (complete and delete sentence, CXO's fallback) is on main, not served; the promotion window reopens 07:00.
- **2768:** fix 2 served PASS. Lead closes after the follow-up is served and read, deferring the named-group road by URL to 2750 (CXO's position). Mark it then.
- **2770:** landed as measured (Arch's exception after the result, in decisions.log); stays open on `list my meetings at 3pm`, with PPM's catalog row. Its served read is blocked: the lead-up must be traced (tomorrow's PLANNED, with 2776's trace and the catalog candidate; HOST says the spend is the new day's).
- **2771:** effect option 1 ruled (Arch, CXO accepted); not built yet.
- **2759:** A's corpus read is a PLANNED for 12-22 (HOST, new day line).
- **New today, all placed:** 2773 (`for tomorrow` title), 2774 (UTC label; beta's seed account showed PST), 2775 (promotion lock, owner:cio; CIO closes), 2776 (unarmed time question, blocks 2770's read), 2777 (due-tomorrow filter ignored; harness only).
- **Marks owed when each closes:** 2759, 2760, 2763, 2764, 2765, 2768, 2770, 2771, 2772, 2773, 2774, 2775, 2776, 2777, 2732 (held to Thu 12-24), 2738, 2753, 2754, 2747, 2749, 2750, 2751, 2572, 2577, 2159, 2710, 2698, 2716, 2726, 2582. (Marked 12-21: 2758, 2752, 2746, 2755, 2547, 2761, 2762, 2757, 2769.)
- **2063:** the private-invitation rows are all served and ticked (6 of 8). Open: counsel before 0.9.1, and jurisdiction. Sending invitations is xian's hand.
- **Sprint 4 early warning** (01MA8EJVJZ): 2159 needs xian's counts by Tue 12-22; 2572 needs xian's read of the headline; 2577 needs a real rollback.
- **Thu 12-24:** sprint 5's set (weigh 2704 with 2773 and 2777 in the due-date family), the board checkbook, the 2732 hold, the sprint-4 items; the retro gets CIO 01MACXB4XE and the PROD-CONVO reconcile question (Sprint 4 iteration = 37; convo issues not in it).
- **xian items via Exec:** 2439 wording; the Iteration field; the 2683 turn; HOST's caps proposal (01MA8F8E4D).
- **Spend:** Anthropic 12-21 closed at $8.2459 of $15.00 (HOST's ledger read).
- **Lessons 12-21:**
  - A served-read lead-up must be proven from source or a trace to arm what it claims, or the read can't be made (2770's 25:99).
  - A question must come from code that arms it, or not be asked (Arch, CXO; 2776).
  - Landing a partial pass needs every row no worse than main and the issue kept open; name it as an exception taken after the result.
  - Stage in one call, commit in the next (one slip at 18:24).
  - Run `scripts/log-entry.sh "title"` on its own, never `>> $L`: it writes the heading itself, so redirecting doubles it.
