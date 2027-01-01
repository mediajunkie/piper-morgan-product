# Production sprint 5 (Fri 12-25 to Thu 01-07): draft

**Status: APPROVED by xian 12-24 12:40** ("Sprint 5 runs as the first section of PPM's plan says", on the card; Exec 01MAMXE2TK). Runs Fri 12-25 to Thu 01-07. Export (2159) is on the if-there's-room list by his word. Board Sprint field set `13:09`: 19 in Sprint 5 (goals, 2600, the room list); 5 to Sprint 6 (2532, 2533, 2158, 2555, 1701). *Corrected `14:04`: 2662 (P3) and 2663 (D5 step 2) were set to Sprint 6 at first, but both sit in Fast Follow under xian's 12-19 1.0 scope ruling, so their sprint is cleared; this section's "stretch 5 to 9" line predates that ruling for those two.* The router discussion's six items carry no sprint; they wait with it. Earlier: scaled 12-24 `11:22` on his ask to fit partial attention (Exec 01MAMQRR9E); the first section below is the plan. Earlier refresh: 12-24 `06:08` (Exec 01MAM5SJM2).** The refresh is the section "Where sprint 4 closes" and the four sections after it; the sections below them are the 12-07 draft, kept where still true and corrected in place where not. Started 12-07 by PPM, on the same morning xian ratified sprint 4 ("Approved!", via Exec 01M9913XDF). Nothing here is ratified. The Sprint field isn't touched; as in sprints 2 to 4, the set lives here and on the map.
**Dates:** fixed by xian's 11-26 rule (rigid two weeks, Friday to Thursday; not moved for holidays or slips). The sprint spans the winter holidays, so the build plan below assumes fewer working days than a normal sprint and says what drops first.
**The close doesn't move** (carried): an item not done by 01-07 isn't stretched in. It goes to the retro and to sprint 6's plan as information.
**Rules carried:** no more than one named item behind any single unanswered decision (xian, 11-06). Goals are what the team can commit to. Where a goal depends on xian, the goal is the team's prep, and his part is under "xian's hands" (11-27). Editorial is a standing commitment, not a goal. At most one L and two Ms of new build per sprint for Lead, beside the cohort's defects (the epics proposal's capacity rule).

**Sources:** the sprint 4 draft (ratified 12-07); `production-epics-proposal-2026-12-05.md` with xian's 12-05 ruling (V1 first, the documents pass in sprint 5); xian's 12-06 ruling "agree, docs first" (the documents pass goes ahead of the connector writes; Exec 01M973J7EE); Lead's feasibility read 01M93NAXD4 (the one-pass plan); HOST's custody lines 01M93NKYJ1; Arch 01M93NDZQ3.

## Sprint 5, scaled to fit (12-24 `11:22`; this section governs where the sections below differ)

**Why it's smaller.** xian, 12-24 11:09, relayed by Janus through Exec (01MAMQRR9E): "ask Exec if goals are achievable if the sprint gets partial attention from me, as this one did. if not, let's scale them back so they feel the right size." The honest answer was no: this page's own fit section expected D3a, the stretch items and goal 3's tail to drop, and a goal you expect to drop isn't a goal. So the goals are only what we expect to serve by 01-07, and none of them stalls if xian is away. The cut is Exec's proposal; PPM agrees with it unchanged.

### Goals (what we expect to serve by 01-07)

1. **Beta faults first:**
   - 2798 ("What can you do?" names the to-do actions);
   - 2794 (the list shows due dates);
   - 2773's carrier (the to-do title question, xian's yes 12-22) **only if the router discussion happens**: its routing rows wait on that discussion, and its measured run is a paid run. *(Reworded `11:22`, Lead 01MAMR2FND: as first written, it was a goal that stalls without him.)*

   **2835 (12-25 `09:33`, PPM):** a served fault from Web's read of 2823. `clear <name>` says the to-do was cleared when no row changed. It joins this goal under the served-fault rule, after 2794's close.

   **WITHDRAWN 12-31 13:40 (PPM `14:01`):** xian: "I withdraw my yes if there is still work to do" (Janus via Exec 01MB71BYCR). R-2026-12-31-b ended; nothing of 2810 landed. **Goal 1's third item is carried to sprint 6, unfinished, on xian's choice to wait for the whole piece:** 2810's reader plus Arch's answer turn for 2773's rows 2 and 3, one item, two to three sessions by Lead's size (PPM 01MB71YC33). Not a miss: it was tried, measured and held for completeness. The text below is kept as the record.

~~**2810, xian's yes (12-31 13:11, R-2026-12-31-b, via Exec 01MB6ZQYTG; PPM `13:33`):** on beta for Anthropic accounts, behind a provider gate (Lead builds, Arch reviews, HOST reads custody, CXO judges Web's served read: `todo-detail-reader-2810-served-read-cxo-2026-12-31.md`). **Goal 1 is met in part** when that read passes and 2773's rows 1, 4 and 5 read right served. 2773's rows 2 and 3 (the date kept until the title arrives) are open on D4a's carrier, not reached by 2810; they carry to sprint 6 and 2773 stays open in Production (PPM 01MB70B12T). The measured gain a person gets: dated to-dos with a title, 23 of 28 against 10.~~

   2801 closed 12-24. A new tester fault goes ahead of everything, the same day. **2798 closed 12-24 12:48** (served, CXO PASS; PPM `12:52`). Lead's state: 2794's list half is built, with about a day left.
2. **Documents, the first two parts (Lead): ✅ GOAL MET 12-30** (PPM `08:42`). 2465 closed at 08:05, 2554 at 08:06 and 2553 at 08:28 PT, each board Done (graphql read). D2 closed on what was served, with ADR-087 on main and `find_decisions` decided: cut. D1's by-kind split rides the coming count run as a second check, not a gate (HOST 01MB3V5SPA).
   - https://github.com/mediajunkie/piper-morgan-product/issues/2553 (D1, one document record);
   - https://github.com/mediajunkie/piper-morgan-product/issues/2554 (D2, erase follows the document).

   **The goal is D1 and D2 landed on main and served on staging; on beta once xian has taken the database snapshot.** No further yes is owed: his 12-07 12:40 word ("I'm fine with database approvals") covers the documents pass's migration once built and reviewed; Lead tells Exec before the promotion and Exec tells him the same hour. What he does owe is the snapshot just before it (`promote_precheck.sh` refuses a migration release without SNAPSHOT_ID and SNAPSHOT_CREATED_AT); Lead gives Exec a day's notice to card it. If the migration does more than the documents pass, the word doesn't stretch and Exec asks. *(Corrected `11:36`, Exec 01MAMR9DVK.)* One migration; Arch reads it; one alembic head after landing.
   - **D1 is built so it leaves the existing collection alone**, so D3a's new collection in sprint 6 is the only index rebuild. Lead confirms this from the ingest and index code before building; if it can't hold, the choice comes back to PPM and Arch.
   - Lead's first act is the census and the child issues; the size is confirmed the same day.
   - **Census done, children filed (12-24, Lead 01MAN6YSDN; Arch's rulings 01MAN73QGN):** 2813 (migration), 2814 (every upload and saved output writes its record), 2815 (dead code), 2816 (delete follows the file), 2818 (CXO's one-word census), all Sprint 5. Off the goal: 2817 (artifacts owner key) and 2819 (the six documents routes, PPM's call later). The size holds: D1 a week, D2 two to three days. Beta has no index collection (HOST), so no old chunks need a backfill. *(PPM `15:55`.)* Sprint 6 cost of moving D3a: 2465's fix is re-checked against the new collection. *(Lead 01MAMR2FND, `11:22`.)*
3. **Work that isn't Lead's days:**
   - https://github.com/mediajunkie/piper-morgan-product/issues/2611 (narrowing the agents' permissions; CIO and HOST) ✅ CLOSED 12-30 08:24 PT on row 2, board Done (CIO's close comment 8227250025); the seats' local files moved to 2917 (Ongoing, no sprint). *(PPM `08:29`.)*;
   - https://github.com/mediajunkie/piper-morgan-product/issues/2591 (CXO's phone and tablet inventory, with Web; no build).

### Only if xian does his part (not goals)

- **2600** (agent mail out of the public tree): needs him to create the private repo (card `pm-2600-private-repo`). CIO preps on a branch meanwhile.
- ~~The router discussion~~ **Held 12-24; xian answered (Exec 01MAN0MW1S, `14:00`):** build and test choice 2 for the reminder question (https://github.com/mediajunkie/piper-morgan-product/issues/2809) and choice 4 starting with to-dos (https://github.com/mediajunkie/piper-morgan-product/issues/2810). Choice 3 waits on the literature and on a measurement xian approved the same afternoon (https://github.com/mediajunkie/piper-morgan-product/issues/2811: made-up follow-ups, with and without the previous exchange; Exec 01MAN12VZZ). All three are in Sprint 5 **without moving a goal**: Lead builds nothing until Arch rules the seams, and 2794 and goal 2 come first. A passing result comes back through Exec before beta.
  - **12-30 `11:11`: choice 2 (2809) is NO-GO on both candidates.** The first failed on both providers; the second (seam2) failed run A on Anthropic, with one command bound. 2780 and 2782 don't ship this sprint, and the close read says so. CXO accepts stopping choice 2 here. A third candidate is Arch's to propose, with its own bar. Choice 4 (2810) still runs Thu 12-31.
  - Behind 2809: 2780, 2782. Behind 2810: 2796, 2797, and 2773 (goal 1's conditional item, now carried by 2810). After 2810's to-do step: 2776 (reminders). Neither choice reaches 2778, which needs its own proposal (Arch). These items stay unsprinted except 2773; each closes with its carrier's serving.

### If there's room, in this order, with no promise

1. 2610's remaining items (the hardening batch; HOST with Lead).
1b. 2804: skip the discarded model call on capability turns (filed 12-24 from HOST's custody read of 2798; it stops sending a person's words out for a reply nobody reads). Small. *(`11:36`)*
2. D4 (https://github.com/mediajunkie/piper-morgan-product/issues/2556), associations.
3. Goal 3's close-outs: 2616 (V1's proposal flow), 2577, 2580, 2582, 2583, and 2135. ~~2159~~ **Out of sprint 5 (xian 12-25, Exec 01MAQ2WEPB):** export goes in a sprint only after the documents work is finished; board Sprint cleared `09:30`.
4. 2803 (what-can-you-do by topic; a paid run).
5. V3's design (2551).

### To sprint 6 now

- D3a (local embeddings). Its leaving also takes his beta memory reading off this sprint.
- Stretch 5 to 9 (D3b, V3's build, 1701, P3, D5 step 2).
- 2532, 2533 and 2158, as before.
- **2609, the one-record-per-change trial (Ongoing; Docs and CIO; PPM `07:34`):** it runs 01-08 to 01-14, with the baseline 01-01 to 01-07 and the read on 01-15. The rule is on the issue (CIO 01MB8XHMGD, Docs 01MB8XXDX7), and xian agreed on 12-10 (Exec 01M9GGYQ0X). It uses Docs' and CIO's days, not Lead's. It is a process line, not a goal, and no Sprint field is set.
- **2534's question half: not a sprint 6 candidate after all.** Arch's ruling (01MB3V6P5X): it builds on D3, by retrieval over D3a's index and D3b's ingest on upload, with no read-every-piece stopgap. So it's a D3b follow-on, about 1 unit by Arch's guess, plus a measured run priced to xian first. It enters a sprint with D3b or after it. Until then, 2914 tells people the limit up front. *(PPM `08:10`, replacing the earlier line that named it a candidate.)*
- **To-do faults from xian's 12-30 session, considered together (Exec 01MB3SVKTS):** 2910 ("to that project"), 2911 (to-do requests land on GitHub issues), 2913 (no project shown on to-dos). **Sized together (Lead 01MB3TDF9S): about 9 to 10 units plus one priced run they share with 2683's miss.** Order: 2913's page and code-written lists first (no paid run); then the shared measurement (one price to xian through Exec); then 2911's and 2910's fixes; 2913's model-written lists last. 2911's rename and move get the honest line only; the real actions are 2915 (Fast Follow). *(PPM `07:56`.)* *(PPM `07:43`.)*
- **2161, the planned-update and outage banner: a named sprint 6 candidate on xian's aim** (12-30: "let's shoot for sprint 6 for that"; Exec 01MB3QVDTT). It's an aim, not a commitment. If it doesn't fit, PPM tells xian through Exec at planning, with what it would displace. If only part fits, the planned-update case is the part he asked for. **Lead's size (01MB3S9ZP4):** the planned-update case is about 3 units in three landings (a notice record with an admin route, which needs an additive migration, Arch and HOST; the banner in the one shared layout, with CXO's words; served rows and a runbook line). The whole issue is about 6 to 7 units, plus the static unreachable page (xian's hand, in front of the app) and the status page (a separate decision). Sprint 6 order: the three planned-update landings first. *(PPM `07:33`.)*
- **2810's reader with 2773's answer turn, one item (PPM `14:01`):** Arch's design 01MB71PKPV (an op-local title call with 2810's check), Lead's size 01MB71VWCE; it needs xian's new question (Exec) and CXO's bar first. Replaces the entry below. **Plus 2939's create namer (PPM `15:17`):** Arch's op-local call at the create, gated by a stored name in the router's title (01MB75H3AA), on the same machinery; CXO's bar base is on main (01MB75T229); HOST's custody conditions 01MB75VDXH. Same sprint 6 item. **01-01 `07:34` (Lead 01MB8XW61X, Arch 01MB8XQT37 and 01MB8XZG9W):** 23 of 28 measured, a ceiling of 25 on the sample, because the three date-first sentences are routed as reminders before the reader runs. So the piece alone can't reach CXO's 26. Date-first needs its own routing design (Arch), after main's noise floor is known; 2797 (b) was NO-GO 01-01 (CXO 01MB8XA0FV). **CXO `07:37` (01MB8YAGXZ):** the goal's bar stays 26 of 28. If xian reopens 2810, the reader gets its own bar on the 25 rows it can reach, written before its run and reported separately from the goal's number. Date-first is sprint 6 design work: main's noise floor first (CXO said yes to the pass, 01MB8YA1HF), then Arch's proposal, then CXO's bar. **Size with 2939's namer (Lead `07:39`, 01MB8YEV4Y; estimate):** the namer is not inside 01MB71VWCE and adds to it. The piece is three to four sessions and two measured runs, about $4 to $5 in all. Date-first has no design, so it has no size. **Acceptance row added by PPM `08:08` (from Exec 01MB8ZXZG1):** nothing beta gets right today comes out worse. Every one of the 28 sample sentences that today's path stores right, by replay on the build's base, still stores right with the reader on (d18 and d23 named). How the build guarantees that is Lead's and Arch's to say. Also in "done": Arch's seam review at build, named apart from the bars (01MB8ZNKXC). The Launch part is promised only if its test passes, and when Piper is unsure it saves outside and says so, as it does today.
- **Date-first to-dos, the piece's follow-on on 2797 (PPM `08:36`, 01MB91QP98):** Arch's design 01MB9193BE. A code gate after routing (a single `create_reminder` whose message holds a to-do word) plus one op call on 2810's machinery. It selects 0 of 662 corpus rows, so it can't scatter. Lead's size: about one session and one run under $1, after the piece is on main (01MB91FT46). It starts after CXO's bar ("on Thursday add a to-do…" is a control, not a target), Arch's ruling on Lead's three points, and HOST's GO. It is not inside Monday's card size. If it passes, the sample's ceiling rises from 25 to 28 (an inference), the only route to goal 1's 26. In the sprint 6 order it goes directly after the piece. **01-01 `09:35`:** Arch ruled Lead's three points (01MB91YW3W): a fall-through is today's reminder turn unchanged, pinned by a gate-off comparison test; the date-first pieces stand as the reader's, so at most two calls on a message; the gate is a registered step with a fixed four-word tuple. CXO's bar is written (01MB920ZX8, `date-first-post-routing-gate-bar-cxo-2027-01-01.md`): 5 targets, 1 control, 4 neighbours, 6 runs each. HOST has no custody objection to the plan, with seven conditions, and prices it at about $1, under the no-ask line; each run still needs PPM's PLANNED, a ledger read and HOST's GO (01MB91T57N). Left before build: the piece on main. **01-01 `10:45` (Exec 01MB98ZX6Z, R-2027-01-01-e):** xian's yes covers the piece, not this; serving it needs its own word from xian. The piece is now sprint 6 goal 1: `production-sprint-6-draft-2027-01-01.md`.
- **2773's rows 2 and 3 (a date kept until the title arrives: "create a to-do for tomorrow", then the title), a named sprint 6 candidate (PPM `13:46`, Exec 01MB70HNX9).** Goal 1's unmet part. D4a's carrier measured NO-GO on 12-22 and nobody is building it, so sprint 6 needs a fresh design from Arch (the carrier's bars are on record) before Lead can size it. Until then a person who gives the date first and the title next loses the date and is told to say both again.

### What starts 12-25 if he hasn't answered

Goals 1 to 3 and 2600's branch prep. They rest on rulings he's already given (docs first 12-06, the migration 12-07, 2611 and 2591 agreed 12-10, D4a 12-22) or on standing practice. **D3a doesn't start.** Nothing on the room list starts before goals 1 and 2 are in hand.

*Everything below is the 12-24 morning refresh and the 12-07 draft, kept as the record. Where it lists more goals than above, this section wins.*

## Where sprint 4 closes (read 12-24 `06:08`, replacing the 12-07 forecast)

- **Sprint 4's count of record is 38** (the board's Sprint field, read back 12-23): 28 closed and 10 open. Today's `gh issue view` on the 10: all still open (2577, 2580, 2582, 2583, 2532, 2533, 2159, 2158, 2063, 2135).
- **The forecast, item by item:** 2547 (spending limit) closed 12-21. 2568 (Sonnet 5.5 on the default tier) closed 12-16. 2573 (xian's people list) closed 12-08. 2572 (usage overview) is open, waiting on xian's read of its headline. V1's first build is served; its proposal flow (2616, the call record, built with the first grantable acting) is not, so it carries.
- **The conversation work the cohort's reports opened** (epic PROD-CONVO, outside the 38): 2802 and 2799 to 2800 closed 12-23; 2797 served on all but its date-first routing.

## The set, as of 12-24

**Goal 0, the cohort's served defects and privacy, first (as in sprint 4).** A defect a tester or a seat hits on beta gets a same-day owner and goes ahead of new build. A privacy finding goes ahead of features (xian, 10-16). Named today:
- https://github.com/mediajunkie/piper-morgan-product/issues/2773: the to-do title question (D4a carrier 2, xian's yes 12-22), landing only with its own measured run.
- https://github.com/mediajunkie/piper-morgan-product/issues/2794: the to-do list shows the due date Piper just said (two served cases, the second from CXO 12-23). Small.
- https://github.com/mediajunkie/piper-morgan-product/issues/2798: "What can you do?" says how to add, finish and remove, beside 2246, 2691 and 2694. Small, and CXO's words.
- https://github.com/mediajunkie/piper-morgan-product/issues/2801: whole error text in logs can echo what a person typed. **Closed 12-24 10:36, served on beta `b70ec316c6` (PPM `10:48`); done before the sprint opened.** **Ruled 12-24 (Arch 01MAM7G1CJ):** in scope; fix the sources (database engines hide their parameters, validation errors drop their input, our own raise messages), not the log lines. Engines first, which is small; HOST reviews it. Privacy, so ahead of features. *(`06:34`)*
- **Sizes (Lead 01MAM5ZTYZ, estimates from the issues and the code, not a design; `06:09`):** 2798 is small, about 1 day. 2794 is medium, about 2 days; it can split, with the `show my to-dos` list first (about 1 day) and the pick and confirm lists second. 2778 is large and uncertain, 3 days or more, mostly measurement. It needs Arch's ruling on the lever, two paid runs at least, and HOST's GO for each.
- **2822** (added 12-24 `18:34`, PPM): while any reminder is due, "mark X as done" by name fails for every other to-do. A seat hit it on beta. It's the next build after 2815, 2820 and 2818 land, ahead of 2821 and 2813/2814. No goal moves.
- **Order inside goal 0:** 2801 first (privacy), then 2798, then 2794 (Lead's order), then 2773's carrier.
- **2803** (split 12-24 from 2798: the capabilities turn takes a topic) follows 2798's row 1 on its own screen and paid run (Arch's bar, HOST's GO). It isn't behind the router discussion, and it's the first in goal 0 to drop.
- **Waiting, not in the set (one decision, so one line):** 2778, 2796, 2797, 2776, 2780 and 2782 all wait on the router-context discussion below (option 4 and the slot-fill reading). Under the one-item rule, the set names the discussion, not the six. *(2778 moved here `06:22`, Exec 01MAM6NNVF: its lever question is the discussion's, so goal 0 was breaking its own rule.)*

**Goals 1 to 4 below stand as written 12-07, with these changes:**
- Goal 3's first row is V1's proposal flow (2616), which carried.
- Goal 3 drops 2568 (closed) and 2573 (closed). It adds sprint 4's ruled review fixes still open: https://github.com/mediajunkie/piper-morgan-product/issues/2577 (a rollback without a revert; it needs one real rollback), https://github.com/mediajunkie/piper-morgan-product/issues/2580 and https://github.com/mediajunkie/piper-morgan-product/issues/2582 (their remaining steps), and https://github.com/mediajunkie/piper-morgan-product/issues/2583 (the usage headline counts only people on the list). 2135 (trust stage) carries with V1, Arch's.
- **Agreed for sprint 5 on 12-10, in the sprint 4 read xian ratified (decisions.log 12-10 09:45); added `06:22` after Exec 01MAM6NNVF found them missing:**
  - https://github.com/mediajunkie/piper-morgan-product/issues/2610, the hardening batch (review item 15; one of HOST's six for public beta). Item 1 is served; four remain. HOST with Lead, so it shares Lead's days and sits beside goal 3.
  - https://github.com/mediajunkie/piper-morgan-product/issues/2611, narrowing the agents' tool permissions for unattended runs (review item 16). The listing is done; the narrowing is CIO's and HOST's, not Lead's.
  - https://github.com/mediajunkie/piper-morgan-product/issues/2591 (epic M1, phone and tablet): CXO's bar and per-page inventory with Web. No build; the builds are sprint 6's.
- **2600 (mail out of the public tree):** ratified 12-10 on its own. Blocked only on xian creating the private repo (card `pm-2600-private-repo`). CIO preps plan steps 3 to 5 on a branch meanwhile (CIO 01MAM5XVH9).
- **Moved to sprint 6 (PPM, for the holidays):** 2532 and 2533 (self-hosting), and 2158 (account deletion; its purge follows D2's erase, and its words wait on the log-retention number). 2063 (the legal review) stays under xian's hands; it takes no build days.

## Export (2159), written both ways

Steps 1 and 2 were sprint 4's goal 3. Step 1 is served. Step 2's counts are served on beta (12-23), and the numbers go to Lead through HOST. Its acceptance rows are open.
- **If xian says "let it slide":** 2159 is recorded as sprint 4's miss in the retro. Step 2 finishes in sprint 5 as goal 3's last close-out, the first to drop. Delivery waits for the documents pass, as written below.
- **If he hasn't answered by tonight:** the same placement, because the close doesn't move. The difference is only the record: the retro says "missed, slide not ruled", and the question goes on his next card.

## Does it fit? (PPM's expectation, `06:22`)

Lead's days are the limit: the documents pass (an L), goal 0 (about 3 days plus 2773's measured run), 2610's four items, and review of goal 2's coding-agent build. That's more than two holiday weeks hold. **I expect these served by 01-07:** goal 0; D1 and D2 of the documents pass; 2611 and 2591's inventory, which aren't Lead's days; and 2600 if the private repo exists. **I expect these to drop:** D3a, per goal 1's fallback; the stretch items; and goal 3's tail, including 2159's step 2. D4 (goal 2) and 2610's last items are at risk.

## What starts 12-25 if xian hasn't answered

- **Starts:** the documents pass (goal 1), and 2610, 2611 and 2591, which he agreed 12-10. He ruled "agree, docs first" (12-06) and gave the migration word (12-07 12:40). Also 2600's branch prep (ratified 12-10), goal 0's defects (standing practice), and anything already ruled on its own issue (the D4a carriers, the sprint 4 review fixes).
- **Waits for his yes:** everything else new in the set: goal 2 (D4), goal 4 (V3 design), the stretch items 5 to 9, and the moves to sprint 6.

## What drops first over the holidays

In order, first to drop:
1. Stretch 8 and 9 (P3, D5 step 2).
2. Stretch 5 to 7.
3. Goal 4 (V3's design).
4. Goal 3's close-outs, from the bottom (2159's step 2 first).
5. D3a, per goal 1's fallback.

Goal 0 never drops.

## Proposed main focus

**Documents done right, step one: one record, erase that follows the document, and local embeddings.** This is xian's order ("docs first"), and Lead's one pass makes it one migration and one index rebuild instead of three.

## Goals

1. **The documents pass (Lead's L): D1, D2's schema and D3a as one pass.**
   - https://github.com/mediajunkie/piper-morgan-product/issues/2553 (D1, one document record whatever its source; the dead code goes);
   - https://github.com/mediajunkie/piper-morgan-product/issues/2554 (D2, erase and derived data follow the document; includes 2465, another owner's chunks never erased; every new store named in `erase_user.py`'s plan in the same change, HOST);
   - https://github.com/mediajunkie/piper-morgan-product/issues/2555, **D3a only** (local embeddings and a new collection, about 3 Lead-days; no behaviour change a person sees).
   - **One migration, one index rebuild.** Arch reads the migration; the promotion needs xian's word. **One alembic head (Arch 01M991TA1A):** whichever of this sprint's migrations lands later re-parents its `down_revision` onto main's head at landing, and `alembic heads` reads one head after every landing (checked in each landing mail; Arch validates).
   - **D3a's first check is 2244's served row** (an ingest survives a deploy), run by the operator CLI on the host once D3a lands (Lead 01M93PJGB7).
   - **Not in this goal:** D3b (ingest on upload, the say-so line) and D3c (every readable type). "Index by default" turns on only after D3a is served, and the words "on this server" only once true (HOST, CXO). They are sprint 6's.
   - **The honest fallback,** given the holidays: if the pass doesn't fit, D1 and D2 land with their censuses green and D3a moves to sprint 6, reported as the score.
2. **Associations, built alongside by a coding agent: D4 (https://github.com/mediajunkie/piper-morgan-product/issues/2556), option A.** Documents with projects and chats, many to many, behind one service, with `created_by` and `ratified` on every link. **An association never confers access** (xian 12-06, HOST's line). Lead briefs and reviews; Arch reads the table. If sprint 4 already landed it, this goal is its served read.
3. **Close what sprint 4 opened (each small, mostly coding-agent work with Lead's review):**
   - V1's proposal flow, if it carried.
   - ~~2573, xian's people list~~ *Moved `12:13` (Lead 01M9922GGT): into this week's slack, on xian's word that the slack can take the top of the backlog. Lead briefs it once 2547 is on beta. Its second slice (the Usage headline counting only people on the list) retires the hand-kept test-account list sooner.*
   - https://github.com/mediajunkie/piper-morgan-product/issues/2568, Sonnet 5.5 on the default tier: a measurement inside the spend allowance, Rule 7, CXO judges. **First to drop** if the sprint runs short (Lead): it changes nothing a person sees.
4. **V3, a standup that saves a check (https://github.com/mediajunkie/piper-morgan-product/issues/2551): design and words only.** CXO and Arch finish the design so its build can open sprint 6. It gets no build days here; the documents pass takes them.

**What "coding-agent work with Lead's review" costs (Lead, `12:13`):** each item still takes Lead's brief, a read of the diff against every ruling, a re-run of its tests, a full suite and the landing, and for a migration the local databases and a promotion. 2572 took most of a morning around a seven-minute agent build. So goals 2 and 3 beside goal 1's L is at the edge for two holiday weeks. If V1's proposal flow carries a second time, that's the real warning.

**Added 12-10 `06:50` (xian, S2):** https://github.com/mediajunkie/piper-morgan-product/issues/2600, the in-repo agent mail moves out of the public tree (CIO's plan and build, with Pard and Janus; Arch reads the 107 readers; HOST counts after), with the inventory's stage 2 (https://github.com/mediajunkie/piper-morgan-product/issues/2598) alongside or just before as its checklist. No history rewrite. It spends CIO's and HOST's days, not Lead's; sized against the meter.

**The ten lapses, placed on xian's 12-10 word ("Yes to PPM's placement"; recorded `09:53`).** Each can be cherry-picked into sprint 4 if the team runs ahead.
- **Here (sprint 5):** what's left of the 11-04 beta session, in goal 3's close-outs (2276 the feedback shortcut, 2268 the wizard's GitHub, 2274 the key step, 2275 the sign-in screen); 2157 backups beside the documents migration (epic R, https://github.com/mediajunkie/piper-morgan-product/issues/2613); the legal review under way (2063); 2473 one Google Cloud project, if it still needs a team build.
- **Into epics:** 1538 (the first exchange) as V3's onboarding half; 2021 (soft delete with undo) under V1.
- **Sprint 6:** epic R's account-safety rows, support, incident notice, staging and export delivery; Notion on hosted (2238); the plugin and its public listing (1462 with G6), after the documents pass.
- **Already in sprint 4:** 2267, 2106 (goal 1).

## Stretch, on xian's word that goals can reach further (added `12:05`, Exec 01M991GVMM)

xian, 12-07: sprint 3's goals were met early, so "our goals can be a bit more ambitious next sprint". In order, each starting only when the one before is served:
5. **D3b, an upload is ingested and indexed by default** (on D3a, about 3 Lead-days; CXO's say-so line "Piper has read this file on this server so chat can find things in it. Nothing was sent anywhere else."). Only after D3a is served on beta.
6. **V3's first build by a coding agent** from Lead's brief, once its design is done (goal 4).
7. **1701, the first connector write** (create a GitHub issue: draft on MCP, confirm on the web), judged against the ratified rubric, if the documents pass is done.

**Beside the documents pass, not after it (PPM, added 12-13 `06:10`):**
8. **P3, lists from chat** (https://github.com/mediajunkie/piper-morgan-product/issues/2662, epic https://github.com/mediajunkie/piper-morgan-product/issues/2630). It has no dependency on D4, P1 or the documents pass (Arch's gap read 01M9M2CKQZ), and it's size S to M. It starts whenever Lead or a coding agent Lead briefs has room. It doesn't wait on 5 to 7, and it is the first to slide if the documents pass needs the hands. CXO writes the words after the build; Web runs the served script.
9. **D5 step 2, the search source list with uploads searched by file name** (https://github.com/mediajunkie/piper-morgan-product/issues/2663, Arch's shape 12-13). It doesn't need D3, so it moves up from sprint 6's D5 start. On the same terms as 8: beside the documents pass, and it slides first. Steps 3 and 4 (2664, 2665) stay after D3b. (PPM, 12-13 `06:15`.)

## After the documents pass (not this sprint; PPM's sequence, not dates)

- **Sprint 6:**
  - D3b and D3c (ingest on upload, every readable type);
  - V3's build;
  - **the connector writes (G6): 1701 (create a GitHub issue) then 1702 (todos and reminders)**, after the documents pass as xian ruled, each judged against CXO's ratified rubric (2168);
  - D5 (search covers every document) and D7 (long files in pieces, on D3's chunker) start.
- **Later:** D6, V2, V4, D8; P1 and P2 after D4 (P3 is proposed above as stretch 8), sequenced by PPM when a sprint has room (no projects sketch gates them: xian 12-11, Exec 01M9M0W3XF).
- **Export (2159):** steps 1 and 2 were sprint 4's (the inventory move shared with 2158, and the disposition census). Its delivery isn't proposed until the documents pass lands, because D1 changes what a document is.

## xian's hands (kept small)

- **The beta machine's memory reading,** before D3a reaches beta: `MemAvailable` 300 MB or more (the last read is 11-03, about 475 MB free of 1 GB). It's his live read. HOST's command (01M9929QE6): `fly ssh console -a piper-morgan -C "grep -E 'MemTotal|MemAvailable' /proc/meminfo"`. The bar (Arch, 12-05): 300 MB or more proceeds; 200 to 300 means measure on staging first; under 200 means grow the machine. Optionally an `ls` of the upload folder before and after a deploy (Exec has it).
- **Given 12-07 12:40** ("I'm fine with database approvals", Exec 01M993SDFN): his word covers the planned migrations once each is built and reviewed. Exec tells him the same hour before each promotion. *Was:* **Two migration words** (corrected `12:13`, Arch and Lead): the documents pass, and **D4's association table, which carries its own migration** (a different hand builds it, so it doesn't ride the documents pass). 2573's word moves to this week, with his `is_admin` count read once (HOST).
- ~~**Optional:** narrate the projects sketch (it unlocks P1 to P3; nothing here waits on it).~~ Moot: xian 12-11, there is no projects sketch to narrate (Exec 01M9M0W3XF).

## Leadership discussion, not a build item (added 12-22 `17:30`, Exec 01MAG86D9E)

**What the router sees, and when.** xian, 12-22: "a big question posing as a casual aside … something maybe to discuss and look into (as a thing to discuss with the leadership of the project in the upcoming sprint)", and "It could also be just a matter of educating me about something that I am not following".
- **First, Arch's short plain-language explainer:** what the router sees on an ordinary message (the bounded session block: the open question, active process, draft, recent issue, working mode; the list fact is left out per ADR-083), what it sees while a question is open (the armed-turn consult: blank by default, with two carriers opted in so far, and D4a adding the next), and why they differ. If that settles it, the discussion is short.
- **Starting points, if it doesn't settle it** (Arch's four, as corrected in 01MAG86D9E): is per-question exceptions still the right shape, or one deliberate design of what the router may see? How much of ADR-083's 11-06 result was the model and the wording? What does the narrow design cost people today? Arch may ask PPM and CXO for that last one, from the open issues that trace to it (2773, 2776, 2778, 2780, 2782 and 2786 are this week's). What would a test take?
- **Who:** Arch leads; CXO, Lead, HOST and PPM bring a view. Nothing is owed before it.
- **When:** in the sprint, at a slot Exec sets with xian around the holidays (PPM proposes no date). It takes no build days, and no goal waits on it.
- **Not affected:** D4a's yes (xian 12-22 `17:26`, decisions.log) stands and doesn't wait for this. 2780 (the D4a carrier) and the work behind it go ahead on their own measured runs.

## Not in the set, with why

- The connector writes (1701, 1702): after the documents pass (xian 12-06).
- OpenAI parity work that isn't a served defect (2149, 2507 to 2510): placed as before; it moves only when an account on OpenAI hits it.
- D5's real search, D6, D7: they need D3's index.

## For xian to settle (two questions, refreshed 12-24 `06:08`)

1. **The stretch order:** D3b, then V3's build, then 1701 (the first connector write). Is that right, or should the connector write come before V3?
*Exec, 12-24 (01MAM7B8A8): the yes is asked as its own card (`pm-sprint-5-approve`). Question 1 isn't asked now: the fit line expects every stretch item to drop, so it is asked when one has room.*
2. **Export (2159):** let sprint 4's goal 3 slide? Either answer places it the same way (see "Export (2159), written both ways"); the answer only sets the retro's record.

*Was 12-07:* 2. "Anything that must be in sprint 5 that isn't." Dropped. He can still say so in his yes.

Verified how (12-24 refresh): `gh issue view` this hour on 40 issues the draft or Exec's list names (states and close dates as quoted above); sprint 4's 38 from the 12-23 board read-back; decisions.log for the 12-06, 12-07, 12-10 and 12-22 rulings; `git log origin/main` since 12-11 shows no documents-pass commit (D1 to D4 not started). Layer: GitHub and repo files.

Verified how (12-07): issue states read with `gh issue view` 12-07 (2553 to 2556, 2551, 1701, 1702, 2159, 2465: all open); the sprint 4 draft and the epics proposal read for the sequence and the rulings; dates computed from 12-24 (Thursday) plus one day. Not verified: anything about sprint 4's close, which hasn't happened; the "expected" section is a forecast and is re-read on 12-24.
