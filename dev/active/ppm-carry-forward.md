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

**Last rewritten**: 12-31 `21:35` STOP. Today (PT) closed and marked: 2468, 2905, 2906, 2928 (PPM); 2927, 2930, 2931, 2936, 2934, 2683, 2937, 2938 (Lead). Placed: 2928, 2929, 2930, 2931, 2933 (Fast Follow), 2934, 2936, 2937, 2938, 2939, 2940 (Ongoing). 2935 closed as a duplicate. Plan 434 = heading sum = gh 434; map artifact v628 `1798781695-a91c` is the next base_version. Bullets below dated earlier are superseded where this line differs.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Cluster check (every STOP, from 01-01; PPM's own change, Exec 01MB9CDJPG):** count the day's and week's placements by area (to-dos, reminders, Learning, setup, and so on, from titles and the plan section). An area with more than five faults in a week gets a design question mailed to Arch the same day. Why: PPM placed 27+ to-do faults one at a time without asking whether the area needed a design, and Arch found it patched (01MB9CBJ5Y). Propose it for the tick through CIO if it holds for a week. **Joined 01-01 into Arch's one rule** (`patch-on-patch-study-arch-2027-01-01.md`, 01MB9D8Z77): a family is "in design" at 8+ fix commits in 14 days, more than 5 faults in a week, or a fault back in a second verb. Then Arch's note comes before further fixes. PPM's STOP count is its item 2. Reminders are in design now.

**Cause class at placement (from 01-01; progress measure 2, 01MB9D2H28):** every new Production fault gets a class in its plan row: *caused by a recent change* (names a commit or issue landed in the last 14 days), *a re-fix in another path* (cites a closed fault for the same behaviour), or *new*. The class is read from the body.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`, PROD-HONESTY `5a50aa31`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-31 STOP; sprint 5 runs 12-25 to Thu 01-07)

- **12-31 day state:**
  - Beta served c9d5df719b (promotion 53074706295): 2939's interim line, the year-boundary test fix, 2938.
  - **2939** stays open for the sprint 6 lever (Arch's code-gated create namer, 01MB75H3AA; CXO bar 01MB75T229; HOST conditions 01MB75VDXH). Interim line met served (Web 01MB7HKN6S, CXO 01MB7JG6V1). Mark when it closes.
  - **2810:** xian's yes withdrawn. One sprint 6 item: 2810's reader plus 2773's answer turn plus 2939's create namer (standing row `2773-rows-2-3-sprint6`). Exec writes xian a new question.
  - **2797 (b) stage 2:** tip dee459d986; HOST gives the GO at its first fire after midnight (06:26 on 01-01) after a fresh ledger read (01MB7KMJ9Y). About $4.76 ($5.70 at caps).
  - **2937** closed; its day-first half is carried by 2797 (b). Other time zones owed as a note.
  - **2940** (Secret Scan not run vs failure): Ongoing, PROD-INFRA; reviewers HOST, Arch.
  - **2933:** Fast Follow; trigger is Fast Follow opening or a new CXO warmth test.

- **Sprint opening (xian 12-30, Exec 01MB3VHPHY):** run `docs/internal/planning/sprint-opening-steps.md` on Fri 01-08 for sprint 6. OWED[key: sprint6-opening-mails; to: exec; by: 2027-01-08] **Recurring at every sprint opening** (xian 12-30, Exec 01MB42ESYR): write the sprint page's `## Goal handoffs` lines at the draft, and fill mail and acked on the opening day (format in the steps file). Before each opening, the next sprint's OWED row is written here with its date.: one task mail per sprint 6 goal, acked, ids on the sprint page. Filed 2026-12-30.
- **Planned but not on the roadmap (xian 12-30, Exec 01MB3VHPHY):** list what xian or a ratified doc says Piper will do with no epic, issue or roadmap line; give each a place, or send the drops to Exec as one list. OWED-CLOSED[key: planned-not-placed-pdr-pass]: sent 12-30 as 01MB41R02A (roadmap v19.7; two keep-or-drop questions with xian via Exec). The other sources follow in sprint 6's first week: OWED[key: planned-not-placed-rest; to: exec; by: 2027-01-15]. Filed 2026-12-30.
- **12-30 day state (09:37):**
  - Goal 2 met (2553, 2554, 2465 closed and marked).
  - Goal 3: 2611 closed; the seat inventory is done; 2920, 2921 and 2922 are placed (M; 2922 first); xian's phone checklist went to Exec.
  - Goal 1: 2809's Anthropic arm missed bar 2-B (NO-GO; 2780 and 2782 don't ship); run 3 (OpenAI) as planned; Arch's call next. 2810 is built (ddc3348655) and needs HOST custody, Arch review and the sample check; best run day Thu 12-31; Lead says on Mon 01-04 whether it fits.
  - Closed and marked: 2819, 2902. 2909 stays open for 2909b.
  - Placed today: 2910 to 2922.
  - PDR pass draft: `docs/internal/planning/planned-not-placed-pdr-pass-2026-12-30.md`, due to Exec Mon 01-04.
  - Total 438; map v608 `1798652100-f72c` (the next base_version).
- **Mobile:** ✅ xian chose (b) on 12-30 (Exec 01MB4352B5): condition 3, the roadmap and 2591's body are changed. CXO's outline is due Mon 01-04 and the proposal Fri 01-08. OWED[key: mobile-1-0-slice-size; to: exec; by: 2027-01-11]: the 1.0 slice (sign-in, create account, chat, and chat's shared templates) sized by Lead after CXO's outline and Arch's structural rulings, and placed in a sprint. Filed 2026-12-30.
- **Sandbox (PDR-001):** ✅ kept for later (xian 12-30 10:36), and the roadmap line is written. The PDR pass is closed.
- **2809 parked (owner:ppm):** OWED[key: 2809-after-2810; to: exec; by: trigger: 2810's run result read]: decide whether Arch's yes/no-confirm shape is placed as a choice 2 candidate (CXO words; bar before any call). Filed 2026-12-30.
- **Plan:** Total 434 = heading sum = gh 434. Map v628 `1798781695-a91c` is the next base_version.
- **Tomorrow (Thu 12-31):** 2810's run (goal work first; xian 12-30: prioritize planned goals). Promotion of 2906 and 2905 (Lead asks Exec); then Web's served read, CXO's judgment, and the closes to mark. Sprint 6 page draft before Fri 01-08 (blockers: 2810's run, CXO's mobile outline Mon 01-04).
- **2909**, key: 2909-measure, Filed 2026-12-29. **For the 12-30 START log, after the 12-29 DAY-CLOSED:** at 21:51 mails Lead 01MB2QD7D6, Arch 01MB2QMKGF and CXO 01MB2QW42X were read. Auto-apply can't fire from chat: the 0.9 substring rules sit in uncalled methods. The live part is the card at 50%. There is no person-reachable export of `upm`. PPM's miss: my 0.9 note read an uncalled method. PPM placed: **two landings, (a) the card's hold first**, then (b) the write's removal and the Rule 0 cuts. Row 5 counts accepts; row 6 is a pin row; row 7 is a served "explain more please" turn after (a). Body edited, plan row noted, mail 01MB2R4RMJ sent. No export tonight. HOST's count is batched with the 1735 counts, after 2891 is served.
- **2902:** lead/2902 48fc68a9f8 has Arch and CXO PASS. It lands after 2891's migration is served; then Web reads the page (CXO's row list in 01MB2MTHGR).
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
- **Marks owed when each closes:** 2909, 2904, 2903, 2900, 2901, 2894, 2897, 2876, 2872, 2843, 2857, 2841, 2847, 2806, 2823, 2643, 2159, 2817, 2809, 2810, 2925, 2939.
- **2426 regression watch** (key: 2426-regression; Filed 2026-12-30): ✅ cleared 12-30 18:50: not a regression (Lead 01MB4Z77FA, Arch 01MB4ZBTTG); 2426 stays closed; the fix is on 2683 (Arch ruled yes, bar set, behind goal work). 2904's run is done: reach 5 of 12 against a bar of 6; CXO's blind read and verdict next, then 2905, 2906, 2903.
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
- **1735** (key: 1735-page-rec; Filed 2026-12-29): xian chose option 2 at 18:36 (01MB2CXHST). Recorded on the issue, the plan and the plan row. Children in order: 2902, 2904, 2905, 2906, 2903. The confidence exploration is 2907 (Dot Releases). No paid run without xian's word on Lead's price. The use counts are still to follow after 2891 (01MB27XCYP); fold them in as a note when they arrive.
