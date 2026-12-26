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

**Last rewritten**: 2026-12-25 21:34 PT (12-25 21:33 STOP). Today's detail is in `dev/2026/12/25/2026-12-25-0443-ppm-code-log.md`; older blocks are in the session logs and this file's git history.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-25 STOP `21:34`; sprint 5 runs 12-25 to Thu 01-07)

- **Plan:** Total 438 = heading sum = gh 438 (D 44, V 114, Q 52). Map v540 `1798262132-2bcc` is the next base_version. Bare `python3` works again (CIO 01MAQAXK8Q).
- **Beta:** `b08a72ade0` (promoted 12-25 12:40), holding 2821, 2829, 2830, 2836 and the earlier documents update.
- **Landed 12-25, not served** (Lead promotes in the next window, then Web's served reads; Arch and HOST validated the squashes, Arch's corrected method 01MARD4ESB): 2812 `46e4305400`, 2816 `10c08f81ff`, floor guard for 2835 `cb8d5a1937`, 2837 `a9203240c0`, 2839+2840 `88f535276e`, 2842 `5314767d4d`, 2843 `6dbe9625cf`, 2844 `bc16bb0c5b`. Close reads are on each plan row. Mark each close only after CLOSED and board Done.
- **2845 (docs/ out of the image):** built `dc4814149a`, Arch PASS (01MARC5618). Waits on HOST's read; then Exec asks xian (01MARCB3N9); it stays out of the promotion without his yes; Web's served read after; revert on a missing file.
- **Order sent to Lead (01MARCE5B2), after the promotion:** 2807, 2808, 2819; 2841's router fix with 2847 if one PLANNED carries both (rule 7; `accounts` nit rides it); 2846 (delete SemanticIndexingService, ruled); 2850; 2849.
- **Acceptance calls made 12-25 (on the issues):** 2835 closes on the guard plus CXO's served read; row 2 wording to amend on landing (OWED, trigger: 2835 served). 2841 closes only on the first-message delete confirm. 2843 scope: month-day either order, ISO, ordinal suffix; bare weekday out (2524's pins). 2816's ingest chunk-id item moved to 2555 (comment 8084670746).
- **Closed and marked 12-25:** 2794, 2813, 2814, 2815, 2820, 2821, 2822, 2824, 2827, 2828, 2829, 2830, 2831, 2836.
- **Marks owed when each closes:** 2812, 2816, 2835, 2837, 2839, 2840, 2842, 2843, 2844, 2845, 2841, 2818 (Web's read), 2823, 2643 (the counts run decides it; Exec 01MAPM8N0S), 2159, 2817, 2819, 2806, 2807, 2808, 2846, 2847, 2849, 2850, 2796, 2797, 2791, 2759, 2760, 2763, 2764, 2765, 2772, 2773, 2774, 2776, 2777, 2778, 2780, 2781, 2782, 2783, 2784, 2785, 2786, 2738, 2753, 2754, 2747, 2749, 2750, 2751, 2572, 2577, 2710, 2698, 2716, 2726, 2582, 2580.
- **PPM decisions owed:** 2580 group D, no-objection per family as each proposal arrives. 2806 waits on CXO's learn words and Web's served read.
- **2764 (Slack):** blocked on the `PIPER_SLACK_INBOUND_ENABLED` line in xian's sitting, or CXO/Arch's local read.
- **Sprint 5 goals:** goal 1 done. Goal 2 is D1/D2 (2813, 2814 closed; 2816 landed). Goal 3: 2611 and 2591.
- **Lessons 12-25:**
  - Read the pins and rulings an earlier issue set before ruling a scope form (the bare weekday reversed 2524; I withdrew it on the issue).
  - A mail id goes into a plan row only from the send output, never before the send.
  - In zsh, split field pairs with `${pair%%:*}` / `${pair##*:}`, never `set -- $f`.
  - Read mail plain: no pipe, not even `cut`.
