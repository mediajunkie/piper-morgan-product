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

**Last rewritten**: 2026-12-26 07:09 PT (12-26 mail wake). Today's detail is in `dev/2026/12/26/2026-12-26-0634-ppm-code-log.md`; older blocks are in the session logs and this file's git history.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`, PROD-DOCS `c8b87049`) and Sprint (`PVTIF_lAHOADE-8s4A-JwAzhumfe0`: Sprint 5 `047ffb2b`, Sprint 6 `235839f9`; `--iteration-id`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-25 STOP `21:34`; sprint 5 runs 12-25 to Thu 01-07)

- **Plan:** Total 433 = heading sum = gh 433 (12-26: placed 2855-2858, 2860-2862, 2864; closed 2808 13:20, 2845 13:48, 2853 15:35, 2851 15:49, 2856 18:11, 2860 20:01, 2796 20:04 into 2810; 2859 into 2796; 2863 filed and closed 19:38). Map v558 `1798344454-002d` is the next base_version. Beta `9b0959cbdc` (2855, the date key and 2860). Owed marks: 2855 (Lead closes; row 2 moved to 2864), 2843. 2862 part 1 lands after the health watch; re-read 2864 after 2862 is served.
- **Beta:** `dbaf230b2e` (promoted 12-26 07:04 PST, run 51965028173; Lead 01MASE545J). It carries the eight 12-25 landings plus CIO's 2834 and 2848; Arch validated the commit layer (01MASEACB6).
- **Served 12-26 on `dbaf230b2e`; still open:** 2843 (measured: row 1 is the unread `title` key, fix ruled and building, plus a 3-phrase fresh-chat served read; rows 3 and 4 wait on Arch's free in-process trace, then PPM homes them on 2843 or a new issue, 01MASH368Q), 2808: complete only, CXO's six lines, builds after 2807 lands. 2841 open for the router fix plus CXO's title-delete line (comment 8096622156).
- **2845:** CLOSED 12-26 13:48 (marked). 2854's landing tip is `7aa0c9f2d3`, with all three reviews; it lands after the promotion of 2851, the 2843 rows and 2853. 2858 (no-session wording) rides with the next change in that handler.
- **2807 closed 12-26. 2843:** served PASS (CXO 01MASSG3WF); stays open until its four corpus rows land (Lead, Arch routine). **2808** landed `eb4865872d`; promotion next, then Web's read incl. `no` and an off-list case. **2851** built and passed review (Arch with plan pin, CXO); cost bar passed 12-26: 0 of 72 under 0.8 (Lead 01MASWJHHD); no hold (Arch, PPM 01MASWQWJT); lands after 2845 is served and read, then Web reads the three probe messages. **Order:** 2851, 2854's complete_todo fix (PPM ruled (b) on both roads 01MAT297TS: a loose match asks, a number with no list never binds, an exact title is unchanged, cost check against 1 in 4), 2855 (past-dated to-dos; my miss on 2843's year rule), 2846, 2850, 2849, 2852, 2853. 2808 CLOSED 12-26 13:20 (marked). The surviving offer is filed as 2856: a shared seam, traced. Arch ruled: a claimed read releases and says so, a state question restates, `answer_leads_to` is declared with a census pin; acceptance comment 8103815363. Order now: 2856 (2), then 2855 (Arch's no-zone condition), then 2796 (MEASURED 12-26: the router keeps 'today' in the title at 0.95, 12 of 12; Arch rules the lever; the `time` key check). 2854 landed `011089c759`, promotion pending. 2851 closes on (a).
- **Order sent to Lead (01MARCE5B2), after the promotion:** 2807, 2808, 2819; 2841's router fix with 2847 if one PLANNED carries both (rule 7; `accounts` nit rides it); 2846 (delete SemanticIndexingService, ruled); 2850; 2849.
- **Acceptance calls made 12-25 (on the issues):** 2835 closes on the guard plus CXO's served read; row 2 wording to amend on landing (OWED, trigger: 2835 served). 2841 closes only on the first-message delete confirm. 2843 scope: month-day either order, ISO, ordinal suffix; bare weekday out (2524's pins). 2816's ingest chunk-id item moved to 2555 (comment 8084670746).
- **Closed and marked 12-25:** 2794, 2813, 2814, 2815, 2820, 2821, 2822, 2824, 2827, 2828, 2829, 2830, 2831, 2836.
- **Marks owed when each closes:** 2812, 2816, 2835, 2837, 2839, 2840, 2842, 2843, 2844, 2845, 2841, 2818 (Web's read), 2823, 2643 (the counts run decides it; Exec 01MAPM8N0S), 2159, 2817, 2819, 2806, 2807, 2808, 2846, 2847, 2849, 2850, 2796, 2797, 2791, 2759, 2760, 2763, 2764, 2765, 2772, 2773, 2774, 2776, 2777, 2778, 2780, 2781, 2782, 2783, 2784, 2785, 2786, 2738, 2753, 2754, 2747, 2749, 2750, 2751, 2572, 2577, 2710, 2698, 2716, 2726, 2582, 2580.
- **PPM decisions owed:** 2580 group D, no-objection per family as each proposal arrives. 2806 waits on CXO's learn words and Web's served read.
- **2764 (Slack):** blocked on the `PIPER_SLACK_INBOUND_ENABLED` line in xian's sitting, or CXO/Arch's local read.
- **Sprint 5 goals:** goal 1 done. Goal 2 is D1/D2 (2813, 2814 closed; 2816 landed). Goal 3: 2611 and 2591.
- **Lesson 12-26:** read an issue's "Not in this issue" before ruling what evidence a row needs (2816: a count of chunks no upload has would read 0 either way).
- **Lesson 12-26 (4):** mail reads: one mail per call, no pipe of any kind (head, grep, >/dev/null), every time. Slipped twice on 12-26.
- **Lesson 12-26 (3):** with several unread mails on one thread, read them all before filing; the guard only holds sends (2859 filed past Arch's hold, closed into 2796).
- **Lesson 12-26 (2):** check a single served sample's request before filing its premise (2855: the 422 was a `text` body, not a past-date refusal).
- **Lessons 12-25:**
  - Read the pins and rulings an earlier issue set before ruling a scope form (the bare weekday reversed 2524; I withdrew it on the issue).
  - A mail id goes into a plan row only from the send output, never before the send.
  - In zsh, split field pairs with `${pair%%:*}` / `${pair##*:}`, never `set -- $f`.
  - Read mail plain: no pipe, not even `cut`, `head` in a loop, or `>/dev/null` (12-26: four mails went unmarked that way).

- **Order (12-26 evening, 01MATJ4NF5):** the one promotion (2854 + 2856) and Web's per-issue reads; 2855 (reviewed, conditions met); 2796's `date` key on its own (Arch (b), 01MATHKN06; HOST custody read); 2860 (no-title statement at any confidence); 2796's table 2 on a new PLANNED and HOST's GO, then pass 2.
- **2862 (12-26 evening):** a 36-call run (HOST GO) finds whether any of the five non-completing 'done' phrasings is new with 2854. If so, it goes next, ahead of 2796's table 2.
- **Lesson 12-26 (5):** before filing an issue from a decision request, check for unread replies on that thread. 2863 was filed minutes before three rulings that settled it.
- **Lesson 12-26 (6):** before routing a 'decision only PM can make', grep the plan and decisions.log for the issue's carrier and any prior xian choice. 2796 was already carried by 2810 (xian's choice 4, 12-24).
