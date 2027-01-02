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

**Last rewritten**: 01-01 `21:35` STOP. Today (PT) closed and marked: 2474, 2533, 2843, 2942, 2904, 2945, 2925, 2944, 2951. Placed: 2947, 2948, 2951 (Production); 2949, 2950 (Ongoing). Plan 432 = heading sum = gh 432; map artifact v642 `1798867691-79f5` is the next base_version. Bullets below dated earlier are superseded where this line differs.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Cluster check (every STOP, from 01-01; PPM's own change, Exec 01MB9CDJPG):** count the day's and week's placements by area (to-dos, reminders, Learning, setup, and so on, from titles and the plan section). An area with more than five faults in a week gets a design question mailed to Arch the same day. Why: PPM placed 27+ to-do faults one at a time without asking whether the area needed a design, and Arch found it patched (01MB9CBJ5Y). Propose it for the tick through CIO if it holds for a week. **Joined 01-01 into Arch's one rule** (`patch-on-patch-study-arch-2027-01-01.md`, 01MB9D8Z77): a family is "in design" at 8+ fix commits in 14 days, more than 5 faults in a week, or a fault back in a second verb. Then Arch's note comes before further fixes. PPM's STOP count is its item 2. Reminders are in design now. **01-01 STOP:** Markdown escaping had 6 faults in the week (2885, 2886, 2893, 2894, 2896, 2898); Arch: yes, the 12-28/29 decisions.log rules are its design (01MBAEZ6WZ). Recorded on 2894's row. **For the 01-02 START log (after 01-01's DAY-CLOSED):** at 21:50, Arch 01MBAEZ6WZ (Markdown family in design; docs and error text isn't one family; phone layouts are under Arch's mobile note) and Arch 01MBAEZFKC (PASS on discovered-work-capture v1.3, d3af5ea95e) were read and acked. 2894's plan row was noted.

**Code-read faults (from 01-01; Exec 01MBACZNGY, Arch 01MBADCFH9, HOST 01MBADXFA4; discovered-work-capture v1.3 d3af5ea95e):** a fault found by reading code says "found by reading, not yet tried on a turn" in its plan row, and doesn't go ahead of planned work until the sentence has been tried on beta. Each try needs its own HOST yes (sentences, account, writes). The row says which code answered, or "path not known"; a safe reply from another path means "not reached", not "fixed". Security and custody faults are never tried: rule 9, HOST and Arch, ranked there.

**Cause class at placement (from 01-01; progress measure 2, 01MB9D2H28):** every new Production fault gets a class in its plan row: *caused by a recent change* (names a commit or issue landed in the last 14 days), *a re-fix in another path* (cites a closed fault for the same behaviour), or *new*. The class is read from the body.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`, PROD-HONESTY `5a50aa31`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (01-01 STOP; sprint 5 runs 12-25 to Thu 01-07; sprint 6 opens Fri 01-08)

- **01-01 day state:**
  - Beta serves 8e1cd337eb (Lead 01MBABFD16): step 0's date module, reader landing A (switch off), 2925's removal, 2951's handler fix.
  - **Goal 1 (sprint 6, 2161's three landings):** step 0 landed e938e832b9; reader A landed 892b3713ae (off). Landing B (switch on) waits on 2773's answer turn (Arch Addendum 3) and the namer at their bars, a priced run with HOST's GO, the once-a-turn test through the rail, the fallback stated and counted, and Exec on the promotion.
  - **Sprint 6 order APPROVED** by xian (R-2027-01-01-i, Exec 01MB9Z22ST): refactors first. Sprint field set on 2939, 2797, 2161. Sprint page `docs/internal/planning/production-sprint-6-draft-2027-01-01.md`. Sprint 7 promises item 1 ("which to-do", 5 to 6 sessions, Arch's 1a/1b/2 split) only.
  - **2951** closed 21:21, fixed at the handler, not seen served. Its open question (which router shapes reach E5 with a pronoun) is step 1a's in `docs/internal/architecture/current/which-todo-row-resolver-design-arch-2027-01-01.md`, and goes into 1a's acceptance when Lead files that issue at sprint 7 item 1's start. Cite that issue on 2951's row then.
  - Learning plan: not before sprint 9 (`learning-counting-plan-2027-01-01.md`).
- **Standing rows with triggers** (`dev/active/ppm-standing-items.md`): sprint6-fields-carry (Thu 01-07: 2810, 2773, 2591 to Sprint 6 `235839f9`); sessions-count (to Exec by 01-21); sprint8-card (sprint 7's close); progress-measures re-measure (01-15).
- **Plan:** Total 432 = heading sum = gh 432 (01-01 STOP). Map artifact v642 `1798867691-79f5` is the next base_version.
- **Marks owed when each closes:** 2909, 2903, 2900, 2901, 2894, 2897, 2876, 2872, 2857, 2841, 2847, 2806, 2823, 2643, 2159, 2817, 2809, 2810, 2939, 2538, 2797, 2161, 2773, 2913, 2947, 2948, 2910, 2911.
- **Lessons 01-01:**
  - Measure a module's size over all of its files, not one (428 became 654).
  - Don't pass on another seat's custody terms without checking them ("HOST's usual yes" didn't exist; corrected in 01MBADXP07).
  - A close that came through no mail shows up as gh below the plan Total: run the closed-today search at each count (2944).

## Durable rows carried from 12-30 and 12-31

- **Sprint opening (xian 12-30, Exec 01MB3VHPHY):** run `docs/internal/planning/sprint-opening-steps.md` on Fri 01-08 for sprint 6. OWED[key: sprint6-opening-mails; to: exec; by: 2027-01-08] **Recurring at every sprint opening** (xian 12-30, Exec 01MB42ESYR): write the sprint page's `## Goal handoffs` lines at the draft, and fill mail and acked on the opening day (format in the steps file). Before each opening, the next sprint's OWED row is written here with its date.: one task mail per sprint 6 goal, acked, ids on the sprint page. Filed 2026-12-30.
- **Planned but not on the roadmap (xian 12-30, Exec 01MB3VHPHY):** list what xian or a ratified doc says Piper will do with no epic, issue or roadmap line; give each a place, or send the drops to Exec as one list. OWED-CLOSED[key: planned-not-placed-pdr-pass]: sent 12-30 as 01MB41R02A (roadmap v19.7; two keep-or-drop questions with xian via Exec). The other sources follow in sprint 6's first week: OWED[key: planned-not-placed-rest; to: exec; by: 2027-01-15]. Filed 2026-12-30.
- **Mobile:** ✅ xian chose (b) on 12-30 (Exec 01MB4352B5): condition 3, the roadmap and 2591's body are changed. CXO's outline is due Mon 01-04 and the proposal Fri 01-08. OWED[key: mobile-1-0-slice-size; to: exec; by: 2027-01-11]: the 1.0 slice (sign-in, create account, chat, and chat's shared templates) sized by Lead after CXO's outline and Arch's structural rulings, and placed in a sprint. Filed 2026-12-30.
- **2809 parked (owner:ppm):** OWED[key: 2809-after-2810; to: exec; by: trigger: 2810's run result read]: decide whether Arch's yes/no-confirm shape is placed as a choice 2 candidate (CXO words; bar before any call). Filed 2026-12-30.
- **Roadmap v19.5** written 12-28. Refresh it by 01-11 (the 14-day line).
- **2238 (Notion on hosted), key: 2238-xian-staging-read, Filed 2026-12-29:** at sprint 6 start, mail Exec to put the staging served read to xian (seats can't hold a Notion key). CIO R21 asked.
- **Memory-only rules review:** CIO's (Exec 01MAZMT4BB). Do nothing more on it.
- **Lessons 12-28:**
  - A scope cut made on a reported count needs the count's method first (2886: 44 became 175).
  - Never pipe a mail read, even through `head`.
  - A served read row names an input that reaches the code on the served road.
  - A product condition can ride a reviewer's gap: say so in the acceptance.
  - Re-run the snapshot if the map comes back unchanged.
- **PPM decisions owed:** 2580 group D, no-objection per family as each proposal arrives. 2806 waits on CXO's learn words and Web's served read.
- **Calendar tester line (from 2087, closed 12-27):** trigger: the first tester pass that names Calendar to a tester. Put one line on its Calendar row: (a) a Calendar connect through the setup wizard's path, and (b) a calendar question answered from an outside Google account. Neither seen by any seat since 10-25; a failure gets its own issue. Filed: 2026-12-27.
- **2764 (Slack):** blocked on the `PIPER_SLACK_INBOUND_ENABLED` line in xian's sitting, or CXO's or Arch's local read.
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
