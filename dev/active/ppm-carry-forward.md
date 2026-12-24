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

**Last rewritten**: 2026-12-24 06:42 PT (12-24 06:33 WORK). Today's detail is in `dev/2026/12/24/2026-12-24-0605-ppm-code-log.md`; older blocks are in the session logs and this file's git history.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-24 `06:42`)

- **Plan:** Total 416 = heading sum = gh 416 (D 43, V 99, Q 51). Map v512 `1798123281-28e5` is the next base_version.
- **Closed and marked 12-24:** 2732 (`06:38`).
- **Sprint 5 draft** (refreshed for xian's yes; on main c9d7bb5177 plus 2801's line):
  - Exec's card `pm-sprint-5-approve` is up. The stretch order isn't asked; the 2159 slide has its own card.
  - Goal 0: 2801, 2798, 2794, then 2773's carrier. 2778 waits with the router-discussion group (2796, 2797, 2776, 2780, 2782).
  - 2610, 2611 and 2591 are in, as xian agreed 12-10.
- **Sprint 5 START (12-25):** fill the Sprint 5 field for what starts without his yes (the documents pass D1 to D3a's issues, 2600, 2610, 2611, 2591, goal 0, the carried review fixes), plus whatever he approves. Read back. The Sprint 4 field stays as the record (38).
- **Sprint 4 close read** `sprint-4-close-read-2026-12-24.md`: re-read at STOP tonight for any close today; CIO may add a goal 6 line (fyi 01MAM7S3X1).
- **2801:** RULED (Arch 01MAM7G1CJ); 6 acceptance rows by PPM; owner:lead; handoff 01MAM7KRJJ. Engines first; HOST reviews the engine change.
- **Checkbook flag 2:** asked Lead and Web (01MAM7Y4JN) about 2640, 2643, 2651, 2653, 2580 and 1391.
- **Option 4:** waits on xian through Exec from 12-25 (the router discussion in sprint 5).
- **Seed account:** baseline 78/30 (HOST). **Conditional:** "do to-dos get a time of day?", only on a served report of a lost hour.
- **Marks owed when each closes:** 2796, 2797, 2798, 2801, 2794, 2791, 2759, 2760, 2763, 2764, 2765, 2772, 2773, 2774, 2776, 2777, 2778, 2780, 2781, 2782, 2783, 2784, 2785, 2786, 2738, 2753, 2754, 2747, 2749, 2750, 2751, 2572, 2577, 2159, 2710, 2698, 2716, 2726, 2582, 2580.
- **Lessons 12-24:** build a sprint's set from every ruling that names it (grep decisions.log), not from the last draft; issue comments go through `scripts/issue-say.py`; a close mark goes in a row's last column.

## Earlier (12-23 STOP; superseded where 12-24 says otherwise)

- **Plan:** Total 417 = heading sum = gh 417 (D 43, V 100, Q 51). Map v510 `1798089813-c3ad` is the next base_version.
- **Closed and marked 12-23:** 2788, 2790, 2795, 2793, 2789, 2792, 2799, 2800, 2802.
- **Placed 12-23:** 2792–2802.
  - 2794 and 2798 carry `owner:ppm`.
  - 2797 carries `owner:lead`; 2801 carries `owner:arch`.
- **On beta:** `79ea92b537` (Promotion 51506856193): 2799, 2800, 2797 (a, b, time key, noun), 2802.
- **2797:** 6 rows checked; (c) N/A not reproduced; the known gap N/A. Open only on the date-first routing rows, which clear via option 4.
- **2796/2776:** clear only via option 4. 2796 also carries an option 4 condition: no junk title written from the command's own words.
- **Option 4:** waits on xian through Exec from 12-25. HOST's conditions are adopted: no history, pinned; 2799 first (done).
- **2801:** waits on Arch's scope ruling. HOST named `write_ask_reminder_timezone_failed` `error=str(e)` for it.
- **Seed account:** baseline 78/30 (HOST 01MAK50NWB). Later reads use unique titles.
- **Conditional, PPM's:** "do to-dos get a time of day?" (Arch 01MAJTTJYW), only on a served report of a lost hour.
- **Marks owed when each closes:** 2796, 2797, 2798, 2801, 2794, 2791, 2759, 2760, 2763, 2764, 2765, 2772, 2773, 2774, 2776, 2777, 2778, 2780, 2781, 2782, 2783, 2784, 2785, 2786, 2732, 2738, 2753, 2754, 2747, 2749, 2750, 2751, 2572, 2577, 2159, 2710, 2698, 2716, 2726, 2582, 2580.
- **Thu 12-24:**
  - sprint 5's set: 2778 beside 2773, the D4a carriers, and scheduling for 2794 (now with a second served case, CXO 01MAK4YJTE), 2798 (beside 2246, 2691 and 2694) and 2801 once ruled;
  - the board checkbook; the 2732 hold;
  - the retro with CIO 01MACXB4XE; sprint 4's count of record is 38.
- **Lessons 12-23:**
  - Logs are append-only: correct below the entry, never in place.
  - Never pipe or redirect a read, nor the inbox listing.
  - Never write an estimated minute.

