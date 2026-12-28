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

**Last rewritten**: 2026-12-28 09:33 PT (12-28 09:33 WORK). Today's detail is in `dev/2026/12/28/2026-12-28-0634-ppm-code-log.md`; older blocks are in the session logs and this file's git history.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-28 `09:33`; sprint 5 runs 12-25 to Thu 01-07)

- **Plan:** Total 433 = heading sum = gh 433. Map v580 `1798477887-3989` is the next base_version.
  - Closed and marked 12-28: 2875, 2879, 2881 (07:35); 2849 (07:42).
  - Placed 12-28: 2882, 2883, 2884, 2885, 2886.
- **Beta:** fcc6f0a7c5 (promotion 117: 2877, 2880, 2875, 2879, 2881). Main CI green at START.
- **2880:** open, tied to 2885. Its layout fails on screen (Web 01MAYPAJAT); it closes on 2885's served read of the two-turn input (`clear all my to-dos`, then `2, 3, 4, 5, 6 and 7`).
- **2885:** seam (c), a shared list helper with escaped titles; 7 builders in 5 files; pin 2 is a named table; the Jest render pin passes. Lead runs the Python pins, then Arch reviews (routine). HOST: no objection if the sanitizer is untouched.
- **2886:** the escape for the sentence form and the numbered list, after 2885.
- **2882:** Lead builds. Write contexts get `Check whether it went through before you try again.`; one generic line. Served read through `served_fault_run.py` rows plus one write-context row (none on beta).
- **2850** (Arch and HOST PASS) and **2852** (Arch PASS): Lead lands. **2858:** CXO's one-item delete words go in, then Lead lands (unit pins are the acceptance).
- **2883** (Docs) and **2884** (Rule 0 proposal; it now includes Arch's two candidates from 2885) are placed.
- **2876** (dates and relative amounts): after 2881, weeks first. **2872** open, tied to 2750.
- **Still queued:** 2857, 2858, then 2809, then 2810 (xian's yes is build-and-test only; serving it is a new question through Exec, 01MATTZ6W8).
- **Lessons 12-28:**
  - A served read row names an input that reaches the code on the served road, not the test fixture's (2880 r).
  - Ack only after the send prints.
- **Marks owed when each closes:** 2880, 2885, 2886, 2882, 2850, 2852, 2858, 2883, 2884, 2876, 2872, 2843, 2857, 2841, 2847, 2806, 2819, 2823, 2643, 2159, 2817, 2809, 2810.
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
