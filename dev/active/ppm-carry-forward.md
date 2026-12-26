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

**Last rewritten**: 2026-12-24 21:36 PT (12-24 21:33 STOP). Today's detail is in `dev/2026/12/24/2026-12-24-0605-ppm-code-log.md`; older blocks are in the session logs and this file's git history.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-24 STOP `21:36`; sprint 5 starts Fri 12-25, runs to Thu 01-07)

- **Plan (12-25 night):** Total 438 = heading sum = gh 438 (D 44, V 114, Q 52). Map v540 `1798262132-2bcc` is the next base_version. Bare `python3` works. Placed 12-25: 2839-2847, 2849, 2850. Landed 12-25, not served (promotion in Lead's next window, then Web's served reads; mark closes only after CLOSED + board Done): 2812, 2816, 2835 floor guard, 2837, 2839/2840, 2842, 2843, 2844. 2845 built `dc4814149a`, Arch PASS; HOST read, then Exec asks xian, then Web's read. 2841 waits for the router fix (2847 may share its PLANNED). Order sent to Lead 01MARCE5B2: 2807-2808-2819, router fix with 2847, 2846, 2850, 2849.
- **Beta:** `b569c9a78a`, version 0.9.0.1 (19:53 PT), carrying 2815, 2820, 2159 step 2 and the counts line. On main for the next promotion: 2818, 2822, 2823. Built and passed: 2828 (lands next).
- **Closed and marked 12-24:** 2732, 2798, 1270 (superseded), 2794, 2815, 2820; 2824 (my duplicate of 2823).
- **Sprint 5 goals:** 1 is done (2798, 2794); 2773 is in only if the router talk happens. Goal 2 is D1/D2: 2813+2814 have both reads on PR 2826 green; xian's snapshot is Mon 12-28 or later, at most 30 min before dispatch, counts run first (Exec). 2816 next. Goal 3 is 2611 and 2591.
- **Goal 0 order (PPM 12-24):** 2822 and 2823 are landed; 2820 is closed. Then 2821, 2828, 2829, 2830 (small, words), and 2827 behind the goals and 2600.
- **Marks owed when each closes:** 2818 (Web's served read), 2822, 2823, 2643 (the counts run decides it; Exec 01MAPM8N0S, 12-25), 2159, 2821, 2828, 2829, 2830, 2827, 2813, 2814, 2816, 2817, 2812, 2819, 2796, 2797, 2801, 2791, 2759, 2760, 2763, 2764, 2765, 2772, 2773, 2774, 2776, 2777, 2778, 2780, 2781, 2782, 2783, 2784, 2785, 2786, 2738, 2753, 2754, 2747, 2749, 2750, 2751, 2572, 2577, 2710, 2698, 2716, 2726, 2582, 2580.
- **PPM decisions owed:**
  - 2819: DECIDED 12-24 `21:36`: delete all six (comment 8057314353; Lead 01MANV79N5). The mark is owed at close.
  - 2580 group D: give no-objection per family proposal, as each arrives.
  - 2806: position DONE 12-25 (comment 8072448958); waits on CXO's learn-a-pattern words and Web's served read (01MAQ4DREP).
- **2764 (Slack):** blocked on the `PIPER_SLACK_INBOUND_ENABLED` line in xian's sitting, or on CXO/Arch's local read.
- **v0.9.0.1:** xian pushes the tag (Exec's card), then Docs runs a real update, then PZ corrects the notes, then they're posted. Arch validates the served sha first.
- **Lessons 12-24:**
  - Whoever writes "waits on X's word" names the asker and mails them that hour (methodology-62).
  - Read each item's milestone before setting a sprint (2662/2663 slip).
  - Read pending mail before filing discovered work named in a review mail cc'd to Arch (2824 duplicate).
  - In zsh, pass placement arguments separately, never `set -- $spec`.
  - Match a Total line by its count prefix, not by a timestamp from an earlier script.

## Previous Now (12-24 `06:42`; superseded where the block above says otherwise)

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

