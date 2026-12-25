# Sprint 4 at its close: the score, for the retro (Thu 12-24)

**Author:** PPM, written 12-24 `06:37` on the sprint's last day. Sprint 4 ran Fri 12-11 to Thu 12-24, ratified 12-07 and re-ratified with tweaks 12-10. **The close doesn't move:** what's open tonight goes to the retro and to sprint 5's plan as information (the sprint 5 draft already places it). Exec's Ship #075 reports this score. Re-read at PPM's STOP tonight, in case anything closes today.

## The count of record: 38 on the board, 28 closed, 10 open

**Board moves at the close (PPM `13:09`, on the approved sprint 5):** 2577, 2580, 2582, 2583, 2135 and 2159 now carry Sprint 5; 2532, 2533 and 2158 carry Sprint 6; 2063 (xian's hands, in no sprint 5 section) stays Sprint 4. So the board's Sprint 4 field now reads 28 closed plus 2063. The 38 of record above is the count this page scores.

The 38 are the board's Sprint field (15 review fixes, 7 for goal 1 plus 2547, 2063 and 2135, 2 for goal 3, 11 pull-ins), read back 12-23 (graphql, every board item paged). The 10 open, each re-read with `gh issue view` 12-24: 2577, 2580, 2582, 2583, 2532, 2533, 2159, 2158, 2063 and 2135. The other 28 were closed at the 12-23 read.

| Goal | Score | Open at the close, and where it goes |
|---|---|---|
| **First: the outside review's agreed fixes** (2576 to 2584, 2587, 2588, 2594, 2595, 2601, 2603) | **Mostly met.** 11 of 15 closed; S1 (standup identity, P0) served first. | 2577 (rollback; needs one real rollback), 2580 and 2582 (remaining steps of Arch's two plans), 2583 (the usage headline counts only people on the list). All four go to sprint 5 goal 3. |
| **1. The first cohort in and supported** (2590, 2267, 2106, 2519, 2524, 2532, 2533, with 2547, 2063 and 2135) | **Met for the cohort.** The hold lifted 12-05; 14 testers and all 5 waitlist invitees are in. The spending limit (2547) closed 12-21. The people list (2573) closed 12-08. | 2135 (trust stage): with V1. 2532 and 2533 (self-hosting): sprint 6, waiting on xian's VPN time. 2063 (legal review): xian's hands. |
| **2. The same behaviour on both providers** | **Became a rule** (xian 12-10): the work moves when an account on OpenAI hits it. None did. | Nothing scored. |
| **3. Export (2159), steps 1 and 2; first to slide** | **Moved by xian's word, 12-24 12:40** ("Let it slide to sprint 5", on the card; Exec 01MAMXE2TK). Not a miss without one. Step 1 served (12-18); step 2's counts served on beta 12-23 and were read 12-24; Arch and HOST ruled the dispositions the same afternoon. The census change isn't built. | 2159: on sprint 5's if-there's-room list (not a goal), as the approved plan says. *(Updated `13:09`.)* 2158 (account deletion): sprint 6, after D2's erase. |
| **4. Projects and documents: shared vision, plan, gap analysis, factoring** | **Met** (PPM, 12-11 evening), after Arch's projects gap read, with the work split into 2628, 2629 and 2630. Only the sketch narration was moot (xian 12-11 18:21); the goal stood (decisions.log 12-11 18:28). *Corrected `06:52` (Exec 01MAM8256D); the page first said moot.* | — |
| **6. Stretch, process: root causes wired in (CIO)** | **Partly met** on CIO's count (01MACXB4XE, 12-21). Tracker 2649 closed 12-21; 2648 closed. Batch 1's own measures are at 0 across the week. The wider correction rate is 3.6 per 100 and not falling. Seam D is 30 of 55. The numbers trial isn't ready. | 2637: done for CIO; open for an optional step 3, unplaced. 2635: fixed (`e845ad2a33`, piper-guards 0.2.3); closes on the next mod install (Pard or xian). Neither is in a sprint. The rates are as of 12-21; the weekly series' next run is Monday 12-28, and the 12-29 methodology audit reads the whole series (CIO 01MAMKW7QW, `10:14`). |
| **Pull-ins** (1516, 2602, 2604, 2617 to 2623, 2632) | **All closed**, including 2632 (script injection) served and closed 12-12. | — |

## Outside the 38: the cohort's conversation work (epic PROD-CONVO)

- **The reconcile question** (carried since 12-21): do the conversation issues filed during the sprint count toward sprint 4? **PPM's call, Exec agreeing (01MAM8256D): no, they are reported beside the score, not in it.** They were never on the board's Sprint 4, and adding them after the fact would change the denominator to fit the result.
- **The size of it:** 148 Production issues of every kind (not only conversation ones) were filed 12-11 to 12-24; 88 of them are closed (`gh issue list --search created:2026-12-11..2026-12-24`, every state). Most are conversation defects found by the cohort and the seats, fixed and served the same week (for example 2797, 2799, 2800 and 2802 on 12-23).
- **What carries:** five issues (2796, 2797, 2776, 2780 and 2782) and 2778 wait on one decision, the router discussion with xian in sprint 5.

## For the retro (information, not findings yet)

- **The review's fixes went first, as ruled, and mostly landed.** Three of the four still open each need something the sprint couldn't make: a real rollback, and room in Arch's two plans.
- **Export was "first to slide" from 12-10, and it slid.** That's the plan working. But the sprint 5 fit line expects it to drop again, so the retro should ask whether it belongs in a sprint at all before the documents pass.
- **The cohort's defects took the room.** 148 issues filed in two weeks, beside a 38-item set. Sprint 5's goal 0 makes that room explicit instead of leaving it unnamed.
- **The count itself was wrong by one** (37 against 38, found by Exec 12-23). The board is the count of record, so the read-back has to list every item, not total them.

**Re-read at PPM's STOP, 12-24 `21:35`:** all 10 are still open (`gh issue view` on each, this turn). No change to the score. 2159 step 2 is served on beta `b569c9a78a` (19:53 PT) but the issue stays open on sprint 5's room list.

Verified how: `gh issue view` 12-24 on the 10 open items and on 2649, 2648, 2637, 2635 and 2572; the 12-23 board read-back for the 38; `gh issue list --milestone Production --state all --search created:2026-12-11..2026-12-24` (148: 88 closed, 60 open); CIO 01MACXB4XE as recorded in PPM's 12-21 log. Layer: GitHub state and repo files. Not re-measured: CIO's rates (CIO's numbers as of 12-21).
