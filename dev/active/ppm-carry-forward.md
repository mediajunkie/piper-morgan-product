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

**Last rewritten**: 2026-12-28 18:35 PT (12-28 18:33 WORK). Today's detail is in `dev/2026/12/28/2026-12-28-0634-ppm-code-log.md`; older blocks are in the session logs and this file's git history.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`, PROD-HONESTY `5a50aa31`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-28 `12:36`; sprint 5 runs 12-25 to Thu 01-07)

- **Plan:** Total 431 = heading sum = gh 431. Map v591 `1798514917-1824` is the next base_version. Total 432.
- **19:30:**
  - Roadmap v19.5: Current Position refreshed 12-28. The next refresh is due within 14 days.
  - 2897 placed. Item 3 done (briefing block). Item 1 is Docs', item 2 is CXO's.
  - 2892 landed (4bca036404) and closes on green CI.
  - 2894 step 1: Arch PASS. HOST's Custody-Read is owed, then it lands alone.
- **19:07 onward:**
  - 2884 closed 19:07.
  - 2896 placed (PROD-CONVO, after 2894). Arch ruled shape (2): `plain_text()` and a reader census. 2894's slices and 2893 wait on it.
  - 2886 stays on beta (promotion 52438542721).
- **18:33:**
  - 2888 closed 16:50.
  - 2886 landed (bff99143a3); served rows after the next promotion (Web). The census starts at 165, noted on 2894 and 2893.
  - 2884 item 4 landed (cc766eda66) and closes on green CI.
  - 2892: Arch PASS at ratio 8 on a docstring fix; two whole-tree runs, then CI.
  - Memory rules review handed to CIO (Exec 01MAZMT4BB). My pass is `docs/internal/operations/memory-only-rules-review-2026-12-28.md`. 2889 and 2887 closed 16:00. Promotion 52412927336 carries 2882 and the three deletions. 2888 lands after it. 2886's rulings are all in (Arch, CXO, HOST).
- **2886 re-cut (15:40):** the three forms, the Slack step (with its named limit; product view (a)) and the census ratchet. 2894 (the person's own text, about 115 sites) and 2893 (GitHub and calendar titles) drain the ratchet. Sequence: 2886, then 2894, then 2893.
- **15:33 update:**
  - 2882 closed 14:37. The three deletions landed (2884 batch 1, 2889, 2887); 2889 and 2887 close on green CI, and 2884 stays open for item 4 (unblocked).
  - 2888 built 79f0514e00; Arch and HOST are reviewing.
  - Placed: 2891 (table drop, buildable; beta count is xian's hand through Exec), 2892 (timing test), 2893 (GitHub and calendar titles, split from 2886).
  - 2886 scope: to-dos, reminders and the Slack converter step.
  - Closed and marked 12-28: 2875, 2879, 2881, 2849, 2852, 2850, 2858, 2885, 2880.
  - Placed 12-28: 2882, 2883, 2884, 2885, 2886, 2887, 2888, 2889.
- **Beta:** 3720c1f93f (promotion 118: 2849, 2852, 2850, 2858, 2885).
- **2882:** re-tip b19b3528f5. Arch, CXO and HOST all PASS; my condition is met (01MAZ5Q1Z6). It lands on the wide run, then closes on CXO's served read after the next promotion. The two lines no fault row reaches stay unit-pinned.
- **2884:** Arch's Rule 0 makes items 1, 2, 3 and 5 deletable (batch 1, waiting on Lead's runs). Item 4 (the table and its log field) comes after 2882 lands and is read, with HOST's Custody-Read.
- **2887:** five modules plus three grammar modules; the design record is written. Store line: `repository` is the only reader and writer of `personality_profiles`. PPM and HOST: cut and leave the table. Arch rules. Drop-the-table follow-up to be filed (migration; xian through Exec for a row count). **Place it when it's filed.**
- **2886:** escape for the sentence form and the numbered list (the pick list too, Web's served before). Comes after 2882 and 2884 batch 1.
- **2888** (fault-run row 955): after 2882. **2889** (500 page toast): Lead builds, CXO reads the words.
- **2883** (Docs). **2876** (dates and relative amounts). **2872** open, tied to 2750.
- **Still queued:** 2857, then 2809, then 2810 (xian's yes is build-and-test only; serving it is a new question through Exec, 01MATTZ6W8).
- **Lessons 12-28:**
  - A served read row names an input that reaches the code on the served road, not the test fixture's (2880 r).
  - Ack only after the send prints.
  - Re-run the snapshot if the map comes back unchanged after a placement.
  - A product condition can ride a reviewer's gap: say so in the acceptance (2885 strict zip, 2882 pin).
- **Marks owed when each closes:** 2894, 2891, 2892, 2893, 2884, 2886, 2887, 2888, 2889, 2883, 2876, 2872, 2843, 2857, 2841, 2847, 2806, 2819, 2823, 2643, 2159, 2817, 2809, 2810.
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
