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

**Last rewritten**: 2026-12-26 21:35 PT (12-26 STOP). Today's detail is in `dev/2026/12/26/2026-12-26-0634-ppm-code-log.md`; older blocks are in the session logs and this file's git history.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-26 STOP `21:35`; sprint 5 runs 12-25 to Thu 01-07)

- **Plan:** Total 435 = heading sum = gh 435 (12-27 closed: 2087, 2861, 2862, 2864, 2865, 2866, 2867, 2868; placed 2867-2874). 2869 and 2871 CLOSED 12-27 13:56 as measured, not fixed (step 2 total 2.963049 of 8.00; HOST's GO closed). Reopen trigger: a served sample, or a routing change shown by the corpus pass (842a100d7f rows). Promotion 114 (2870, 2872) read list sent (01MAWKBZG4). 2873 built 37841ed4bb, all three reviews PASS (Arch 01MAWMS9MZ, HOST 01MAWMV2QK, CXO 01MAWN0G2J); Lead lands it next; Web's close rows in 01MAWH4ZZZ. 2872 landed 05f600be46. Closed 12-27: 2870, 2873, 2846, 2874 (marked). 2877 landed d35e54fecf; Lead closes on green CI, then mark it. Promotion 116 SERVED f082af13f4 (2319, 2878); Web rows h-k and o (2319) and l-n (2878) open; mark the closes after Web's reads and Lead's close. 2875: statement form ruled (Arch 01MAX8GP17, CXO 01MAX8S1DV); acceptance note on the issue; Lead squashes; Web rows p-q. 2879: four questions to CXO, Arch and HOST (Lead 01MAX91E5W); the product bar is stated. 2880 built 9b1f42e2f5; CXO PASS; Arch's review pending; Web row r. 2319 and 2878 served PASS (Web 01MAX9CP7A, CXO 01MAX9K3J8); Lead closes them, then I mark them. 2881 placed (in 2-3 hours), beside 2876. 2879: HOST's conditions (01MAX9BF8Q) and CXO's answers (01MAX9KEVS) are in; Lead builds. 2876 (date parser) owner:ppm. 2872 tied to 2750. 2874: all three PASS; Web's served turn shows its branch is the one served; PPM asks it land first (01MAWVB3TZ); Web rows (f) and (g) for its promotion. 2878: widened to three verbs (acceptance comment 8132519571); Arch's mechanism ruled; CXO confirms the meaning; build on 2874. 2872 stays open (unreached). 2877 placed (PROD-DATA), deletable after 2846. 2319 → lead (the ask, CXO's (a) line); 2875 filed; 2876 filed (owner:ppm). Order 2319, 2875, 2876. 2873 carries the delete-gate fix (Arch 01MAWF94T3: passthrough with no list shown; HOST reads the diff). 2872: clear heading, CXO's words. Step 2 for 2869/2871 PLANNED ~$6, ceiling $8: CXO's example words, then corpus rows land, then HOST's GO. Read-list rule: a completing row completes a scratch row. seat-tester-1 baseline 9/4 open/5 done from 12-27. Beta 10a5c8d640 (promotion 113: 2867, 2866, the 2864 pin); Web's reads per PPM 01MAWBGE5H rows 1-6 (2867 rows 1-5, 2861 ×3 repeats). 2870 landing next, close rows (a)-(c) in PPM 01MAWDGM8H. 2869/2871: corpus rows, then a PLANNED for Arch's bar (01MAWC0DMK). Clear-heading issue: Lead to file, PPM to place. Order: 2864 A + 2868 in one squash (Arch's grouped-line pin first), then 2865, then 2866; 2867 after its trace; 2869 is a router change (rule 7, no paid run). Map v575 `1798427289-5964` is the next base_version.
  - Placed 12-26: 2855, 2856, 2857, 2858, 2860, 2861, 2862, 2864, 2865, 2866.
  - Closed and marked 12-26: 2808 13:20, 2845 13:48, 2853 15:35, 2851 15:49, 2856 18:11, 2860 20:01, 2796 20:04 (into 2810), 2855 20:08.
  - 2859 was closed into 2796. 2863 was filed and closed as decided at 19:38.
- **Beta:** `9b0959cbdc` (promotion 110: 2855, the 2796 date key, 2860; served 19:42 PST).
  - On main, not served: 2862 part 1 `9e9895bb84`. The window closed at 21:00 PT, so it goes in the next window's promotion.
- **Next in the conversation queue, in order:**
  1. 2862 part 1 promotion, then Web's reads: the four phrasings, a yes completing one row, `I finished the thing`, and `complete 2` with no list.
  2. 2862 closes on those reads plus the `X done` road (the generated `I don't see …` line, to 2861 or fixed).
  3. 2864 change A: a fresh 'the overdue one' is never name-matched. With none overdue, `None of your to-dos is overdue.`; with one, it names that row; with several, a pick over the overdue rows. Arch ruled it, CXO set the words, HOST expects a PASS. Not built yet.
  4. 2865 (change B, `one` never carries a loose match): built `88538072ca`, all three PASS. It lands after 2864 A or with it in the same window, never before, because a promotion serves main's tip (Arch 01MATYR0EH; my 'land first' withdrawn, 01MATZW8RF). Trailers: Arch-Review 01MATYR0EH, Custody-Read 01MATYGG9K, CXO-Review 01MATYGGHY.
  5. 2866 (remove `_find_best_matching_todo`): after 2864 and 2865, same file.
  6. 2861, 2857, 2858.
  7. 2809, then 2810 (router choice 4; it now carries 2796's `review prs today` case). Xian's yes is build-and-test only; serving it is a new question through Exec (01MATTZ6W8).
- **Marks owed when each closes:** 2843 (corpus rows served; Lead closes), 2869, 2870, 2871, 2872, 2873, 2874, 2875, 2319, 2864, 2865, 2866, 2861, 2857, 2858, 2841, 2847, 2846, 2849, 2850, 2852, 2806, 2819, 2823, 2643, 2159, 2817.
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
