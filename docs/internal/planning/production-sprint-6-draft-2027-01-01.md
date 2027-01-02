# Production sprint 6 (Fri 01-08 to Thu 01-21): draft

**Status: ORDER APPROVED by xian ("Yes to all three; refactors first", Fri 01-01 17:00 PT, R-2027-01-01-i, relayed by Exec 01MB9Z22ST). Sprint field set `17:15` on 2939, 2797 and 2161. 2810, 2773 and 2591 still carry Sprint 5 while their work goes on, and move to Sprint 6 at sprint 5's close, Thu 01-07 (key: sprint6-fields-carry).** Started by PPM 01-01 `10:45`; ordered `15:54`.** One goal is set by xian's word (below). The order of everything else is in "The order" below, sent to Exec for xian. Nothing on this page sets a board Sprint field; that waits for xian's confirmation, as in sprints 2 to 5.
**Dates:** xian's 11-26 rule: rigid two weeks, Friday to Thursday, not moved for holidays or slips.
**Rules carried from sprint 5:** the close doesn't move. No more than one named item behind any single unanswered decision (xian, 11-06). Goals are what the team can commit to. At most one L and two Ms of new build for Lead, beside the cohort's defects. A new tester fault goes ahead of everything, the same day.
**Sources:** the sprint 5 page's "To sprint 6 now" section (`production-sprint-5-draft-2026-12-07.md`), where each candidate's size and rulings are recorded; Exec 01MB98ZX6Z (xian's yes, R-2027-01-01-e).

## Goal 1: the to-do dates work, as one piece (xian's yes, R-2027-01-01-e)

**xian's word:** "Yes, as a sprint 6 goal", Fri 01-01 10:36, on Janus's rollup. The card asked "Finish the to-do dates work as one piece in sprint 6?" (relayed by Exec 01MB98ZX6Z; Exec read the ruling entry whole). The 12-31 yes (R-2026-12-31-b) stays ended; cite only the new ID.

**What it is:** 2810's reader, the answer turn for 2773's rows 2 and 3, and 2939's create namer, on the same machinery. Anthropic accounts at first, behind the provider gate. Design: Arch 01MB71PKPV (reader and answer turn), 01MB75H3AA (namer). Size (Lead 01MB8YEV4Y, an estimate): three to four sessions and two measured runs, about $4 to $5 in all.
- https://github.com/mediajunkie/piper-morgan-product/issues/2810
- https://github.com/mediajunkie/piper-morgan-product/issues/2773 (rows 2 and 3)
- https://github.com/mediajunkie/piper-morgan-product/issues/2939

**Step 0, before the parts (PPM `11:43`, on Arch 01MB9CBJ5Y; recommended to xian through Exec 01MB9CDJPG):** one to-do date decision. A domain module with one function that decides a create's due date. Every create path calls it, including the reader and the answer turn, and the reader's date rule moves there. A ratchet counts the modules that set a due date on create. Arch's design note comes first, then the breaking tests by a separate agent, then the build. Size (Lead 01MB9D3QKD, `11:58`, an estimate): one session end to end, or one and a half if the confirm path needs untangling. No paid run. One dispatch of a separate agent for the breaking tests, briefed with the note, the issue and the acceptance rows only. It adds to goal 1's three to four sessions. Lead built two goal 1 parts on `lead/2810-piece` this morning (unreviewed, switched off) after PPM's early-start ruling; the refusal moves into the module under Arch's note. Arch finds the to-do area patched, not designed (`docs/internal/architecture/current/todo-domain-designed-or-patched-arch-2027-01-01.md`). **xian said yes (Exec 01MB9DS7KT, `12:07`):** "Yes, I agree with that decision re the four routes." Step 0 comes first and the hold on it is lifted. The order: a separate agent's breaking tests from Arch's note, committed and failing; then the build; then reviews, landing and a beta read. The rest of goal 1 stays held until step 0 lands.

**Step 0 landed (PPM `14:59`):** on main as e938e832b9 (ancestor checked). Arch-Review 01MB9KKW9E, Custody-Read 01MB9K4EHV. The breaks: 10 of 12 caught by the separate agent's tests, 12 of 12 with Lead's two. Replay: 0 differences over 3,126 cases, accepted by Arch (01MB9N4W0P); the recordings hold no router arguments. Nothing served changes. Next: the reader (2810) in two landings, switch off then on; the plan gate is asked of Arch (Lead 01MB9QH1JC).

**Reader landing A landed (PPM `17:57`):** on main as 892b3713ae, switch off (ancestor checked). Arch's landing check CLEAN (01MBA1T5XW). The breaks: 13 of 16, then 16 of 16 with three pins. Differential identical over 3,126 cases. Landing B's list is in Lead 01MBA1QSKE. Next for Lead: 2951, then 2925 on HOST's zero, then the answer turn (Addendum 3).

**Done means (acceptance, PPM):**
1. **Nothing to beta half finished.** The reader and the answer turn serve together or not at all. The Launch part (2939's namer) joins them if its test passes. If it fails, the other two still go, Piper keeps today's honest line about the project, and PPM tells xian through Exec that part didn't make it. *(Reworded `10:56`, Exec 01MB99GR7N: as first written it contradicted row 5 and the card, which called Launch "built and tested separately, so it's promised only if its test passes".)*
2. **Nothing beta gets right today comes out worse.** Every one of the 28 sample sentences that today's path stores right, by replay on the build's base, still stores right with the reader on (d18 and d23 named). How the build guarantees that is Lead's and Arch's to say. **Step 0's Addendum 1 (Arch 01MB9EQ0EP, PPM `12:35`):** when both the router and the reader read a date, the router's stands and the reader never replaces it (Arch's 2810 "replace" half is withdrawn), so this row is met by construction for that case. An unreadable router date counts as none, so the reader fills it ("this friday" gets stored). If replacement was carrying any of the 23, the fresh run names those rows. **Addendum 2 (Arch 01MB9QQGKP, PPM `15:02`):** the reader's reading is taken whole or not at all. When it's refused or overruled, both its title and its date are dropped and today's path goes on. So row 2 holds by construction for the title too. This reverses Addendum 1's "title kept under the router's date". Landing A (the reader on main, switch off) comes first. Landing B (switch on) waits until the answer turn (2773) has met its bar too (Exec 01MB9QMBKM), which is row 1.
3. **The reader meets its own bar** on the 25 rows it can reach, reported apart from the 26-of-28 goal number. **CXO's bar A** (01MB998JKY, `docs/internal/architecture/current/sprint6-todo-dates-piece-bars-cxo-2027-01-01.md`): at least 23 of 25, each miss listed; 0 wrong days; 0 lost or added words; a date the router read is never removed; replies byte-identical to today's; at most 0.8 s median added. The 23 is CXO's judgement, not a measured figure. The first run is on a tree that holds 2937 and 2938, so 23 of 28 is measured fresh, not carried (Exec 01MB98ZX6Z).
4. **The answer turn meets CXO's bar B** for 2773's rows 2 and 3 (same file): the question's words as ruled on 2773, 0 writes on the question, answers 5 of 6 per sentence with the right title and kept date, a change of subject reaches its own operation, one write and at most two calls. **How long the question stays open (B-9, Arch 01MB99F6RC):** the very next message only, and at most 30 minutes (`REMAINDER_MAX_AGE_MINUTES`), never surviving a restart. A late answer reads as a fresh message; a lapse line is CXO's to word if wanted. Lead's four pins are in Arch's mail.
5. **The Launch part** is promised only if its test passes. When Piper is unsure, it saves outside the project and says so, as it does today.
6. **Reviews:** Arch's seam review at build, named apart from the bars (01MB8ZNKXC), including the rule that the reader may not remove a date (built as a refusal to today's path, 01MB90J918). HOST's custody read at build. CXO judges Web's served read.
7. **Spend:** xian's yes is not a spend approval. Each paid run needs CXO's bar, Lead's PLANNED and HOST's GO on a fresh ledger read.

**It ends** when sprint 6 ends or the piece is on beta, whichever is first.

**Not covered:** to-dos that start with the date (2797). That is Arch's follow-on design (01MB9193BE), with its bar written (CXO 01MB920ZX8) and HOST's plan read (01MB91T57N). It may be built after the piece is on main, but **serving it needs its own word from xian** (Exec 01MB98ZX6Z). Without it, goal 1's 26-of-28 bar can't be reached: the piece's ceiling on the sample is 25. If the follow-on passes its bar, PPM asks Exec to card it for xian the same day.

### HOLD on goal 1's build (01-01 `11:41`, Exec 01MB9C6WY2, on xian's question about rigor)

Lead builds nothing further on goal 1 until Arch answers whether the to-do area is designed or patched, and what to change before goal 1 is built on it. Then goal 1 is the trial of the `audit-cascade` skill: issue, plan, then build, with a gate at each. A separate agent, who hasn't seen Lead's approach, writes the tests meant to break it before the build. Found faults and 2944's words go on as now. PPM's early-start ruling below stands only as "may start once that hold lifts".

### May building start before Fri 01-08? Yes (PPM ruling, `10:45`)

Nothing in xian's words sets a start date, and starting work isn't a date change. Sprint 5's own goal work for Lead is done: 2794 and 2835 are closed, and goal 2 (the documents) was met 12-30 (GitHub read this turn). Sprint 5's remaining goal item, 2591, is CXO's and Web's inventory with no build. The piece was sprint 5 goal 1's third item before it was carried, so building it now finishes that thread rather than jumping a queue. Two conditions:
- A new tester fault still goes first, the same day.
- No paid run without the bar, PLANNED and GO above. Nothing in this page approves spend.

## The order (PPM `15:54`, six days early: both inputs arrived today)

Inputs: CXO's mobile outline (01MB9SJX2G), Lead's 1.0 slice size (01MB9TE313: about 6 to 7 sessions, range 5 to 9), Arch's template structure (01MB9T963X) and Exec's read of the outline (01MB9T4QFF). Sizes are Lead's estimates. **The planned share I'm fitting to:** about 7 to 8 Lead sessions a sprint, the rest held for found work (the room section below). That's PPM's working figure, taken from the 73% found-work share; Lead is asked to confirm or correct it. **`16:07`:** Lead has no measurement either (01MB9V0X6E). On one day's evidence, a holiday, Lead would plan 6 and treat 7 to 8 as the ceiling, but reasoned from a seven-day sprint, and sprint 6 is fourteen days (Exec 01MB9V26Z3). Whether Lead meant 6 a week or 6 a sprint is asked. The order doesn't change either way. **`16:19`, Lead 01MB9VMNWW:** Lead meant about 6 a week, withdraws "plan 6", and says the 7 to 8 for 14 days stands. Lead will log each landing's size beside its actual span, for the count. PPM counts planned and found sessions from Fri 01-08, so sprint 7 is sized on a real number (key: sessions-count).

**Sprint 6, in order:**

| # | Item | Size (Lead) | Why here |
|---|---|---|---|
| 1 | **Goal 1**: the reader (landing A, then B), the answer turn, 2939's namer; two measured runs | 3 to 4 sessions (step 0 done) | xian's yes |
| 2 | **2797, date-first to-dos**: built after goal 1; serving needs xian's own word | 1 session, one run under $1 | finishes the same family; Arch's design and CXO's bar are written |
| 3 | **2161, the planned-update banner**: its three landings only | about 3 units | xian's aim for sprint 6; the one item outside to-dos |
| 4 | **Mobile 1.0, design stage only**: CXO's proposal (Fri 01-08), drawings of the three screens at phone and tablet widths for xian to react to (Exec's step), Lead's half-session reading of chat's page script, Arch's and HOST's read of Web's render job | 0.5 Lead session; CXO and Web | the build can't start before xian has seen the drawings |
| if room | Reminder times join step 0's module (sprint 7 item 3) | 1 session | same module, fresh in hand |
| if room | 2913's page and code-written lists (no paid run) | part of 9 to 10 units | visible, no run |
| found fault, ahead of the "if room" lines | 2951: delete with only "it" as its target can confirm the wrong to-do, and a quick yes removes it. Fixed in sprint 6's found-work room with Arch's guard (PPM `17:42`, Exec 01MBA0ECGD). Its tests stay for sprint 7's refactor to pass. **`17:56`:** it may go sooner, in sprint 5's found-work room after reader landing A (Exec 01MBA16NYA; Lead sets the order). Arch 01MBA11KED: fixing it first means step 1 freezes the fixed behaviour. xian: "both sound fine to me" (Exec 01MBA1P9YW) | small | a person can lose a to-do they didn't mean |
| if room | 2948: the project consent question shows and binds the date it will store (found 01-01 building goal 1) | not sized | same road as 2797's question |

**What drops, and where it goes:**
- **2910 and 2947** go to sprint 7 item 4 ("which project"), not patched. **2911** (to-dos landing on GitHub handlers) goes to sprint 7 beside item 1, or sprint 6 if room. **2913's model-written lists** and the shared priced run follow 2911 and 2910.
- **D3a, D3b, V3's build, 1701, 2532 and 2158** stay on the plan, not in sprint 6.

**Mobile's build: sprint 8, after the refactors.** Sprint 7's refactors (about 6 to 8 sessions) fill sprint 7's planned share, and the mobile build (6 to 7) doesn't fit beside them. Doing the refactors first means fewer of the faults that take three quarters of each week. Also, the mobile drawings need time for xian to react before any build. **This is the one choice for xian:** mobile's build in sprint 8 as above, or ahead of refactor items 2 to 5 in sprint 7. PPM recommends sprint 8. Dates are xian's; this is an order, not a date.

## Candidates (as carried before the order; sizes on the sprint 5 page)

Inputs still owed for the order: CXO's mobile outline (Mon 01-04) and Lead's 1.0 slice size for mobile. What's already fixed:
- **Date-first to-dos (2797), directly after goal 1** (build only; serving waits on xian's word). About one session and one run under $1 (Lead 01MB91FT46).
- **One to-do row resolver** shared by complete, delete and clear (Arch 01MB9CBJ5Y, item 3), design note first; in the held room.
- **2913, 2910, 2911 together** (to-do faults from xian's 12-30 session): about 9 to 10 units plus one shared priced run (Lead 01MB3TDF9S). Order inside: 2913's page and code-written lists, then the shared measurement, then 2911 and 2910, then 2913's model-written lists.
- **2161, the planned-update banner:** xian's aim ("let's shoot for sprint 6", 12-30), not a commitment. The three planned-update landings, about 3 units (Lead 01MB3S9ZP4). If it doesn't fit, PPM tells xian through Exec at planning, saying what it would displace.
- **D3a (local embeddings)** and the rest of sprint 5's stretch (D3b, V3's build, 1701), as carried.
- **2532, 2533 (closed 01-01) and 2158**, as carried.

These won't all fit beside goal 1. The order on 01-07 says what drops and why.

## Room for found work (xian, 01-01: "let's plan the next sprint to allow some room for ad hoc or found issues along the way"; Exec 01MB9C6WY2)

**The real numbers (PPM `11:41`, graphql search on the Production milestone, UTC dates; an issue later moved out of Production isn't counted):**

| Week | Filed in Production | Closed | Closed that were filed the same week |
|---|---|---|---|
| 12-11 to 12-17 | 53 | 56 | 35 (63%) |
| 12-18 to 12-24 | 111 | 64 | 54 (84%) |
| 12-25 to 12-31 | 100 | 92 | 71 (77%) |

**Weighed by work, not issue count (PPM `11:47`):** code commits on main touching `services/`, `web/`, `templates/` or `alembic/` (any seat, merges excluded), keyed by the first issue number in the subject and its filing date:

| Week (PT) | Code commits | On an issue filed that week | On an issue filed earlier | No number |
|---|---|---|---|---|
| 12-11 to 12-17 | 118 | 83 (80% of numbered) | 21 | 14 |
| 12-18 to 12-24 | 133 | 77 (58%) | 55 | 1 |
| 12-25 to 12-31 | 75 | 67 (89%) | 8 | 0 |

Across the three weeks, 227 of 311 numbered commits (73%) went to work filed that same week. The one week with a large planned share (12-18 to 12-24) is the documents pass (D1 and D2), a goal built on purpose. Limits: a subject can name an issue other than the one worked, and "filed earlier" includes some older faults, not only planned goals.

**What it says:** most of what closes each week is work found that same week. In the last week, 21 of 92 closes were planned work from before it. So far, the plan has been the smaller part of each week, not the larger one.

**What this page will hold (PPM's proposal; the hold size and what comes off come with the order, Thu 01-07):** the goals are sized as if only about a quarter to a third of the team's capacity goes to them. The rest is held for found work and named as such, so a week of faults reads as the sprint working, not the plan slipping. Candidates beyond goal 1 are listed as "if room", with the order saying what drops first.

## Sprint 7: refactors (xian's suggestion, not a ruling; Exec 01MB9DS7KT)

xian: "I suggest we may want to plan for sprint 7 to be dedicated to other analogous refactors that may have accumulated in need." PPM brings what it would look like with the sprint 6 order on Thu 01-07, built from Arch's list: what's decided in too many places, the evidence and a rough size, ordered by what matters first to people using Piper. Known so far: reminders (in design under Arch's rule), the chat module (2580), and the to-do row resolver if it doesn't fit sprint 6's room.

**Draft shape (PPM `12:10`, from Arch's list 01MB9DY8QT, `docs/internal/architecture/current/decided-in-too-many-places-list-arch-2027-01-01.md`; firmed with the order on 01-07):**

| Order | Refactor | What people feel | Arch's size (estimate) |
|---|---|---|---|
| 1 | Which to-do: one row resolver (42 functions in 6 files; Arch's note found 11 entry points in 9 files, `docs/internal/architecture/current/which-todo-row-resolver-design-arch-2027-01-01.md`). 2951 is its first behaviour ruling | "done" or "delete" hits the wrong to-do | **5 to 6 sessions** (Lead 01MBA01JTX; Arch 01MBA07FDT split step 1: 1a about 1.5, then 1b the delete gate, then 2; frozen steps about 4 to 4.5; step 3 counted by rulings). Was 2 to 3 |
| 2 | Follow-up questions and confirms: one lifetime and release rule (35 files, 4 confirm modules) | rare, but the answer writes: the highest harm per fault (CXO 01MB9E4GRK: the questions' words and releases are worded in 35 places; Arch's note lists them and CXO writes one set with the rule) | 2 sessions after a note |
| 3 | Reminder times: join step 0's module (3 writers; 21 reminder fixes in 14 days) | "on friday" read two ways (2929) | 1 session; rides in sprint 6 if step 0 leaves room |
| 4 | Which project: one resolver (17 functions in 8 files). Cases: 2910, 2939, 2947 (everyday row 14) and 1932's resolve half (row 15). Arch corrected "builds with 2915": 2915 is to-dos | a to-do lands outside its project (2910, 2939) | 1 session |
| 5 | 2615, one store for what Piper learns | nothing until V2 uses it | 1 session plus a migration; if room |
| — | The chat path's remaining mass (2580) | broad | large; only if room |

**Re-sized `17:29`:** item 1 alone is about 5 to 6 of the sprint's 7 to 8 planned sessions (Lead 01MBA01JTX). So sprint 7 promises **item 1 only**. Items 2 to 4 are "if room", in that order, with 2911 beside item 1 if room. Item 3 (reminder times) may still ride in sprint 6's room. This changes what sprint 7 holds, not xian's yes to "refactors first"; Exec is told. **Firmed `15:54`:** items 1 to 4, with 2911 beside item 1 and 2615 if room. Sprint 8 is mobile's build. Learning counting goes beside it only if room, else sprint 9. **PPM's read:** about 6 to 8 sessions (7 to 9 with 2615), which is most of a sprint's planned share once found work is held. So sprint 7 is mostly this, with the same found-work room as sprint 6 and no new feature goal. Each item runs the light cascade: Arch's note, breaking tests by a separate agent, then the build. Each item's note recounts before the build, because name patterns can over- or under-count. Learning counting needs item 1, so it follows item 1 and 2615, provisionally sprint 8. **This is xian's suggestion made concrete, not a ruling;** his yes on the sprint 7 shape goes through Exec.

## Process lines (not goals)

- **2609, the one-record-per-change trial** (Ongoing; Docs and CIO): runs 01-08 to 01-14, read on 01-15. No Sprint field.
