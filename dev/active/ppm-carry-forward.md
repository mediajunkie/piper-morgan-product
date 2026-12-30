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

**Last rewritten**: 12-29 15:34 WORK. Since 09:33: 2893 and 2898 CLOSED and marked (Total 428 = gh; map v595 `1798583006-cbc8`). 2894-c served on beta c6ab26d7fa (CXO accepted rows 4, 6, 7). 2894-d (cedb64be3e) has Arch, HOST and CXO PASS and waits to land. 2894 stays open. 2891 step one is served. Step two (23d31b22f0, draft 2899) has Tests green, Arch and HOST PASS, and waits on the beta count (Exec) and xian's three words (Lead to Exec 01MB1ZVMBG); add the 🔒 marker to the plan row once Exec puts it to xian. Row-5 unquoted name cut: CXO files nothing yet. Earlier: 12-29 09:33 WORK. Since START: 2894's next slice landed (986ac46252, beta served, CXO accepted those rows; 2894 stays open for the restore-reply read slice and 2893). 2886 and 2896 CLOSED 07:33 and marked. 2898 placed (PROD-CONVO; CXO ruled show-as-typed; Lead builds). Unasked archive settled: keep the rule, no issue (Arch 01MB1DCN6W, CXO 01MB1DS2FN). Plan 430 = gh; map v593 `1798565182-5390`. The Beta and 2886 bullets below are from 12-28 and are superseded by this line.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`, PROD-HONESTY `5a50aa31`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-28 `21:35` STOP; sprint 5 runs 12-25 to Thu 01-07)

- **Plan:** Total 431 = heading sum = gh 431. Map v592 `1798522521-b65b` is the next base_version.
- **Beta:** cc766eda66 (promotion 120: 2888, 2886, 2884 item 4). **Tomorrow's first promotion** carries 2896 (e868c34d21), 2892, 2894 step 1 (13bf727376) and slice A (a268a0d2f3). Web's served rows follow, split into "fixed by slice A" and "expected, later slice" (01MB032ANS).
- **The title-escape thread:**
  - **2886** stays open for two unread rows: the numbered list over the cap, and session activity. Its acceptance is unchanged (PPM 01MAZYBCYG). It closes on Web's read after the promotion.
  - **2896** closes on the served saved-file row. CXO accepts the hybrid as a known limit.
  - **2894:** the next slice is `_quote_list` deleted (Arch Rule 0 yes), the summaries escaped at each echo with two pins, the 40 templates with the call-site test, and the bare-list net. Its acceptance has rows for the reader trace, the summary echo pin and bare titles found by reading.
  - **2893** follows 2894.
- **2897** (audit 2895): items 1 (beta guides, Docs) and 2 (homepage capability list, CXO) are open; item 3 is done. Asked in 01MAZXD4KT.
- **Roadmap v19.5** written 12-28. Refresh it by 01-11 (the 14-day line).
- **2238 (Notion on hosted), key: 2238-xian-staging-read, Filed 2026-12-29:** at sprint 6 start, mail Exec to put the staging served read to xian (seats can't hold a Notion key). CIO R21 asked.
- **2891** (personality_profiles table drop): HOLD LIFTED 12-29 16:58 (xian yes; Exec 01MB2775TM). Was ON HOLD 12-29 16:54 (xian wants the history first; Exec traces, 01MB26PBKE). step one served 12-29 14:06. Step two reviewed (Arch 01MB1XTMCH, HOST 01MB1XYRV6, Tests run 52624471912 green). It waits on the beta count (xian → Exec → HOST, private) and xian's word for `piper_morgan`, a beta snapshot and the promotion (01MB1ZVMBG). Mark when it closes. Earlier: (personality_profiles table drop): buildable; builder Lead (settled 12-29: Lead 01MB1G2NZ3, label owner:lead; Arch reviews the migration, HOST the delete path). xian has not been asked for the beta row count. When it's built, the builder mails Exec the read-only line, HOST reads it, and Exec asks xian. Builder, then row count: not PPM's to clear.
- **Memory-only rules review:** CIO's (Exec 01MAZMT4BB). Do nothing more on it.
- **Closed and marked 12-28 (15):** 2875, 2879, 2881, 2849, 2852, 2850, 2858, 2885, 2880, 2882, 2889, 2887, 2888, 2884, 2892. Placed 12-28: 2882 to 2889, 2891 to 2894, 2896, 2897.
- **Lessons 12-28:**
  - A scope cut made on a reported count needs the count's method first (2886: 44 became 175).
  - Never pipe a mail read, even through `head`.
  - A served read row names an input that reaches the code on the served road.
  - A product condition can ride a reviewer's gap: say so in the acceptance.
  - Re-run the snapshot if the map comes back unchanged.
- **Marks owed when each closes:** 2902, 2901, 2894, 2897, 2891, 2883, 2876, 2872, 2843, 2857, 2841, 2847, 2806, 2819, 2823, 2643, 2159, 2817, 2809, 2810.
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
- **1735 plan for xian** (key: 1735-page-rec; Filed 2026-12-29): xian asked for a real plan (Exec 01MB277EX3), replacing the quick draft. The draft plan is on main at `docs/internal/product/personality-settings-plan-1735-2026-12-29.md` and recommends option 2. Final when three facts are in: Lead's sizes, the beta use counts (asked in 01MB27XCYP) and Arch's export/erase check. Send the final to Exec within one fire of the last; if the count waits on xian, send without it, marked. Status mail: 01MB27XZ7E. S0 is filed as 2902.
