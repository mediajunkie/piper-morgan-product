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

**Last rewritten**: 2026-12-23 21:33 PT (12-23 21:33 STOP). Today's detail is in `dev/2026/12/23/2026-12-23-0608-ppm-code-log.md`; older blocks are in the session logs and this file's git history.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-23 STOP; for 12-24 START)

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

## Earlier (12-22 STOP; superseded where 12-23 says otherwise)

- **Plan:** Total 415 = heading sum = gh (V 98, D 42, Q 52). Map v497 `1798002277-84ea` is the next base_version.
- **Closed and marked 12-22:** 2775, 2768, 2770 (`10:44`), 2779 (`12:59`), 2771 (`15:37`), 2787 (`21:00`).
- **Placed 12-22:** 2778–2791. 2783 and 2784 carry `owner:ppm`. PPM filed 2790 and 2791.
- **On beta `7dc3a2b311` (Promotion 86, standing grant):** 2786 and 2787.
  - 2786: the served row PASSed (CXO 01MAGN7QZT). Row 1 (no promise, 6 of 6) waits on 2778, then 2750's rerun.
  - 2785: its served read waits on 2750's flip.
- **2788:** the measured row is MET (dentist `when` 6/6, fern `due` 6/6; ACTUAL 01MAGP0DEY). The alias is on main `fe181e82d8`. It closes on the next promotion plus Web's served read, which also settles 2773's example row.
- **2782/2780 (D4a carrier 1):** NO-GO on T, 12 of 36 (21:27 run, $0.4012).
  - N, L and D pass. Nothing lands.
  - Arch rules the lever (Lead leans: the code-built line's wording, then the router side).
  - CXO adds a row: the re-ask's own example (`review the beta notes`) taken 6/6, or change the example.
  - 2782's served fault stays on beta.
  - 2776 waits on this carrier, then its own PLANNED (Arch 01MAGNFYV3).
- **2790 (clear first answer writes with no yes/no):** ruled (CXO B, Arch A and C). Two write sites in `reminder_clear.py`; a `no` stores nothing. Lead builds it at 12-23 START. **Stop rule:** never answer `mark them done` on beta until it lands.
- **2791:** the router-resolved road, with 2750's flip.
- **2781:** CXO's words for the clear re-ask's exit phrase go on it (Lead).
- **2750:** screen NO-GO on bar 4; the flip waits on 2778.
- **D4a:** xian said YES 12-22 `17:26`. Arch's sequence: the reminder task carrier, then 2773's title question; one carrier at a time.
- **Router-context discussion:** in the sprint 5 draft as a leadership discussion (Exec 01MAG86D9E).
- **Marks owed when each closes:** 2759, 2760, 2763, 2764, 2765, 2772, 2773, 2774, 2776, 2777, 2778, 2780, 2781, 2782, 2783, 2784, 2785, 2786, 2788, 2789, 2790, 2791, 2732 (held to Thu 12-24), 2738, 2753, 2754, 2747, 2749, 2750, 2751, 2572, 2577, 2159, 2710, 2698, 2716, 2726, 2582.
- **2063:** counsel before 0.9.1 and jurisdiction stay open; sending invitations is xian's hand.
- **Sprint 4 early warning** (01MA8EJVJZ):
  - 2159: re-verify at START whether xian's counts arrived; they were due 12-22.
  - 2572: needs xian's read of the headline.
  - 2577: needs a real rollback.
- **Thu 12-24:**
  - sprint 5's set: 2778 up beside 2773; the D4a carriers in order; 2790 after its 12-23 build; 2776 behind carrier 1;
  - the board checkbook; the 2732 hold; the sprint-4 items;
  - the retro, with CIO 01MACXB4XE and the PROD-CONVO reconcile question.
- **xian items via Exec:** 2439 wording; the Iteration field; the 2683 turn; HOST's caps proposal (01MA8F8E4D).
- **Spend:** Anthropic $5.223515 for 12-22 after the 21:27 run (Lead's ledger read, 01MAGP0DEY).
- **Lessons 12-22:**
  - Read the clock before writing any time.
  - When two mails from one seat cross, read both before ruling.
  - Never pipe or redirect a read, even a re-read after a lock error (slip at 19:41).
  - Before filing an issue someone else was asked to file, check the inbox; if it's already filed, say so at once so it isn't doubled (2790).
  - Read a control arm's replies as a record of what is served, not only against its bars.
- **Lessons 12-21:** a served-read lead-up must be proven from source or a trace; a question must come from code that arms it; stage in one call, commit in the next; run `scripts/log-entry.sh` on its own.
