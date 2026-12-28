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

**Last rewritten**: 2026-12-27 21:36 PT (12-27 STOP). Today's detail is in `dev/2026/12/27/2026-12-27-0617-ppm-code-log.md`; older blocks are in the session logs and this file's git history.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-27 STOP `21:36`; sprint 5 runs 12-25 to Thu 01-07)

- **Plan:** Total 432 = heading sum = gh 432. Map v576 `1798436152-afdc` is the next base_version.
  - Closed and marked 12-27: 2087, 2861, 2862, 2864, 2865, 2866, 2867, 2868, 2869 and 2871 (measured, not fixed), 2870, 2873, 2846, 2874, 2319, 2878, 2877.
  - Placed 12-27: 2874-2881.
- **Beta:** f082af13f4 (promotion 116: 2319, 2878).
  - On main, not served: 2880 3362d89431, 2875 59982d9920, 2879 218168dff5. No migration. Main CI green at 21:33.
- **Next promotion, then Web's reads:** 2875 rows p-q (01MAX935ZQ), 2880 row r (01MAXATS0M), 2879 row u (beta, hosted first screen). Mark each close when it is CLOSED and Done.
- **2879:** stays open for Web's scratch-copy browser run, rows s-t (PPM 01MAXG7N91). It runs on main at or after 218168dff5 with green Tests.
  - HOST's conditions (01MAXGA963): a scratch database by name on 5433, dropped by name; no real key without GO; the code masked; the seat browser only.
  - Arch's conditions (01MAXGDNAY): owner-first armed for (s), restart without it before (t), and every step names the scratch database. A scripted provider leg for step 2 is acceptable to PPM.
- **2881:** way (a) ruled by PPM (acceptance comment 8139708491; 01MAXGBH06). CXO's words (01MAXGBNPH); Arch's shape (01MAXGDXDY: `unread_time_amount`, asked first, the marker with a kind). Lead builds; Web rows v-w after promotion.
- **2876** (date parser) owner:ppm, unscheduled. **2872** open, tied to 2750: it closes as unreachable only if 2750 is ruled no-flip.
- **Still queued from 12-26:** 2857, 2858, then 2809, then 2810 (router choice 4; xian's yes is build-and-test only; serving it is a new question through Exec, 01MATTZ6W8).
- **2869 and 2871** reopen trigger: a served sample, or a routing change that the corpus pass shows.
- **Marks owed when each closes:** 2875, 2880, 2879, 2881, 2876, 2872, 2843, 2857, 2858, 2841, 2847, 2849, 2850, 2852, 2806, 2819, 2823, 2643, 2159, 2817, 2809, 2810.
- **PPM decisions owed:** 2580 group D, no-objection per family as each proposal arrives. 2806 waits on CXO's learn words and Web's served read.
- **Calendar tester line (from 2087, closed 12-27):** trigger: the first tester pass that names Calendar to a tester. Put one line on its Calendar row: (a) a Calendar connect through the setup wizard's path, and (b) a calendar question answered from an outside Google account. Neither seen by any seat since 10-25; a failure gets its own issue. Filed: 2026-12-27.
- **2764 (Slack):** blocked on the `PIPER_SLACK_INBOUND_ENABLED` line in xian's sitting, or CXO's or Arch's local read.
- **Sprint 5 goals:** goal 1 done. Goal 2 is D1/D2 (2813, 2814 closed; 2816 landed). Goal 3: 2611 and 2591.
- **Lessons 12-26:**
  - Read an issue's "Not in this issue" before ruling what evidence a row needs.
  - Check a single served sample's request before filing its premise (2855's 422).
  - With several unread mails on one thread, read them all before filing (2859).
  - Mail reads: one per call, no pipe of any kind.
  - Before filing from a decision request, check for unread replies on that thread (2863).
  - Before routing a 'decision only PM can make', grep the plan and decisions.log for an existing carrier or a prior xian choice (2796 rode 2810).
  - A landing order must account for a promotion serving main's tip: "land now, serve later" isn't available (2865).
- **Lessons 12-25:**
  - Read the pins and rulings an earlier issue set before ruling a scope form.
  - A mail id goes into a plan row only from the send output.
  - In zsh, split field pairs with `${pair%%:*}` / `${pair##*:}`.
