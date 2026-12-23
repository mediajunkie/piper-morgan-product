# Production sprint 4 (Fri 12-11 to Thu 12-24): draft

**Status: RATIFIED by xian, 12-07 11:53 ("Approved!", via Exec 01M9913XDF; decisions.log), recorded by PPM `12:01`.** Sprint 4 runs 12-11 to 12-24. The map reads this file from 12-11. *Before ratification:* DRAFT for xian, started 12-04 on his ask ("Let's also start the planning process for sprint 4 now to take advantage of our longer cadence", in conversation, relayed by Exec 01M90YMT9PSSC1M9KFZZG00TNJ). The Sprint field isn't touched; as in sprints 2 and 3, the set lives here and on the map.
**Dates:** fixed by xian's 11-26 rule (rigid two weeks, Friday to Thursday; not moved for holidays or slips). The last day is 12-24.
**Ships:** #074 (12-11 to 12-17) reports progress, and #075 (12-18 to 12-24) reports the final score. #073 (12-04 to 12-10) reports sprint 3's score.
**The close doesn't move** (carried): an item not done by 12-24 isn't stretched in. It goes to the retro and to sprint 5's plan as information.
**Rules carried:** no more than one named item behind any single unanswered decision (xian, 11-06). Goals are written as what the team can commit to. Where a goal depends on xian, the goal is the team's prep, and his part is listed under "xian's hands" (xian, 11-27). Editorial is a standing commitment, not a goal.
**Author:** PPM, 12-04. Inputs: Exec 01M90YMT9P (the shape and the questions); Arch 01M90YQ0CEHP99M82E8H6K9JF2 (export readiness, the OpenAI order, carry-overs, the document discussion). CXO's and Lead's inputs will be folded in when they arrive.

## Where sprint 3 stands (12-04, mid-sprint)

- **Goal 1, invitations ready for xian:** 2261 and 2342 are closed. 2282 has two rows left, both on xian's card today (remove the alpha callbacks; Disconnect and Connect with a screenshot). Two conditions were added this week:
  - **2513 turn 3 served.** Since 2506's fix, every tester can reach a confirm followed by an unrelated turn and then "yes". The bare-yes constant closes it. It is on main and waits on CI, then promotion, then Web's served read.
  - **2457's served refusal** can't run inside custody today. If xian mints one code for his own second account, it runs before the lift. Otherwise it is the first step after the lift, before any invitation (PPM 01M90X6SKG, Exec 01M90X4E7B).
- **Goal 2, Paths A and B:** done 11-27.
- **Goal 3, the document-model discussion:** prep done 11-27. Not held.
- **Goal 4, documents tell the truth (2443, 2444):** done 11-28, a week early.
- **Goal 5, deletion prep (2158):** Arch's ruling and HOST's note are in. CXO's flow is still owed.
- **Found this week (12-04):** the OpenAI gap (2505 to 2510). On OpenAI, the classifier misses three of four router-hidden entries, and the router sends "make handle mean mark it done" to complete_todo. 2506's write is closed on beta (R1). The rest is below.

**My expectation:** the team's side of the lift is done inside sprint 3, if xian's 2282 steps land and 2513 turn 3 is served (both this week). The lift itself is his call. So sprint 4 is written for "first cohort in and supported", with a fallback line if the lift hasn't happened by 12-11.

## Proposed main focus

**The first cohort in and supported, and the product's behaviour the same on both providers.**

## Re-ratified with tweaks, 12-10 (xian, about 09:50 in chat with Exec, 01M9GGYQ0X; recorded by PPM `09:50`)

From PPM's read at sprint 3's close (`sprint-4-goals-read-2026-12-10.md`); all ten points as proposed. These **supersede** the goals below where they differ.
1. **Goal 1 adds three served defects:** the 2590 viewport tag (xian: "CXO's view is sound. I concur."), 2267 (email sign-in once a username is set), 2106 (GitHub create on the personal token). "Add."
2. **Goal 2 shrinks to a rule:** the OpenAI parity work moves when an account on OpenAI hits it. "Yes agreed."
3. **Goal 3 (export steps 1 and 2) stays, and is the first to slide.** "yes."
4. ~~**Goal 4 becomes xian's hand only** (the projects sketch); Exec keeps the reminder.~~ **Moot (xian 12-11 evening, via Exec 01M9M0W3XF, PPM `18:22`):** "Not sure there is a project sketch to narrate. I think that was my misunderstanding that we were discussing the document sketch at the time, which was proven moot." Goal 4 has no open hand for xian; Exec has dropped the reminder. Nothing else in sprint 4 rests on it.
5. **The review's fixes stay first:** 2578 and 2577 from the Thu 21:00 reset, then the step 0s of 2580 and 2582, 2588, 2594 and 2595, 2601.
6. **The Terms legal review (2063) starts:** Docs (owner) and PPM prepare the packet by **Thu 12-17**; xian engages the review. "yes agreed."
7. **The board:** xian renames the "Sprint" field to "Epic" and adds a two-week-sprint field; PPM fills it for this sprint's set and reconciles again.
   - **Done 12-21 (PPM `10:04`):**
     - xian renamed the old field "Epic" and named the new iteration field "Sprint" (Exec 01MACW80GB). PPM kept the name (choice b; CIO updates the two skills).
     - PPM renamed the iterations to Sprint 4, 5 and 6 (dates 12-11, 12-25, 01-08, 14 days each), while 0 of 2551 items carried the field.
     - The rename gave the iterations new IDs. **Once items are assigned, renaming an iteration this way would drop their assignments.**
     - Sprint 4 filled with the board items this set names (38; the 12-21 fill set 37, see the correction below):
       - the review fixes 2576 to 2584, 2587, 2588, 2594, 2595, 2601 and 2603;
       - goal 1: 2590, 2267, 2106, 2519, 2524, 2532 and 2533;
       - goal 3: 2159 and 2158;
       - 2063, 2547 and 2135;
       - the pull-ins: 1516, 2602, 2604, 2617 to 2623 and 2632.
     - Goal 6's 2634, 2635, 2637, 2648 and 2649 are Ongoing and not on the board.
     - Left out, as this page moves them out:
       - goal 2's OpenAI set (2149, 2507 to 2510, 2512 and 2514), which became a rule;
       - 2548, 2562 and 2564 (built ahead of the sprint);
       - G6's 1441 and 1701 to 1707 (not ready);
       - the epics 2591 and 2628 to 2630;
       - 2600 (sprint 5);
       - the items that are only xian's decisions or someone's prep (2168, 2242, 2282, 2443, 2444, 2457, 2465, 2471, 2473, 2503, 2504 and 2506).
     - The conversation-reliability issues filed during the sprint (Epic PROD-CONVO) are not in it. Whether they count toward sprint 4 is for Thursday's reconcile.
     - Read back: Sprint 4 = 37.
     - **Corrected 12-23 (PPM `06:12`):** the list above names 38, not 37. 2583 was listed but never got the field (Exec 01MAHKJV5M found the count gap). PPM set Sprint 4 on 2583 and read back Sprint 4 = 38, every listed item on it and nothing extra (graphql, all 2581 board items paged). State that read: 28 closed, 10 open (2577, 2580, 2582, 2583, 2532, 2533, 2159, 2158, 2063, 2135).
8. **The ten lapses** go where PPM proposed (sprints 5 and 6, a readiness epic R), and are "prime items to cherrypick in sprint 4 or 5" if the team runs ahead.
9. **The review's non-Major table** as proposed: in sprint 4, hiding unready links (done 12-10), the README, CIO's size cap and quiet-fire measure, the roster guard (done 12-09).
10. **Q4: option A** (count `--no-verify` pushes; stop code pushes while main is red; migrations land from a green branch): https://github.com/mediajunkie/piper-morgan-product/issues/2603, CIO and Arch, sprint 4.

Also in since ratification: mobile epic 2591 (only 2590's tag in sprint 4), the board groomed (12-09), 2600 (the mail move) for sprint 5. Capacity: about one M over Lead's rule; what gives, in order: export steps, then 2577 into sprint 5's first week.

## Goals

### First, ahead of other new work: the outside review's agreed Major findings (added `14:12` 12-08)

**xian, 12-08 14:03** (via Exec 01M9BV0XS9): "We should prioritize any of the 'major' issues called out in [the outside review] that we concur with." Arch agrees with all ten (01M9BV88AK). Eight are ours to build; two are decisions (below). These start now, inside sprint 3's last days where the pace word allows, and carry into sprint 4 ahead of goals 1 onward. Sequence for Lead (Arch's order, adopted by PPM):

1. **S1, standup identity (P0).** Already with Lead and HOST (Exec 01M9BTY9KW); HOST's five conditions are the ruling. Details stay private until it is served.
2. **Exposure and recovery:**
   - https://github.com/mediajunkie/piper-morgan-product/issues/2576 secret scanning (Dependabot alerts only; gitleaks over history once, then on push; HOST and Arch read the workflow);
   - https://github.com/mediajunkie/piper-morgan-product/issues/2577 rollback (promote a known-good commit, Arch's two conditions; a snapshot before a migration release).
3. https://github.com/mediajunkie/piper-morgan-product/issues/2578 **requirements split** **[CLOSED 12-11, served promotion 29, Arch validated; PPM `09:35`]** (shrinks the image and the attack surface; mechanical; Arch reads the split).
4. **Numbers and ceilings, each small:** https://github.com/mediajunkie/piper-morgan-product/issues/2579 coverage number; https://github.com/mediajunkie/piper-morgan-product/issues/2580 the chat-module line ceiling; https://github.com/mediajunkie/piper-morgan-product/issues/2581 the layering ratchet.
5. https://github.com/mediajunkie/piper-morgan-product/issues/2582 **one event loop, then remove the per-call engine.** Arch's plan first; no build until it is read.

**Not ours to decide alone:** Q4 (gates run after the commit is on main): Arch and CIO frame it for xian, measuring hours main spent red first. S2 (what the public repo carries): xian's, with Spec's R-items; HOST lists what's sensitive meanwhile.

**Status `16:11` 12-08:** S1 served (promotion 24) and recorded (2584, closed). After CIO's 16:07 meter read, Exec's word (01M9C26YM4): **go now** on 2576, then 2580 and 2581, then 2579; **hold** 2577 and 2578 until the reset, Thu 12-10 21:00 (blocker: the weekly meter). CIO re-reads at 22:07 and Wed 10:07; over 95% projected, Lead finishes the unit in hand and stops. 2582 waits on Arch's plan. **Added `17:36`:** Dependabot's first list (682 open, 12 critical in `requirements.txt`) brings https://github.com/mediajunkie/piper-morgan-product/issues/2587, a narrow re-pin of the five packages our code imports, ahead of everything else today (Exec 01M9C71W0X); **2578 goes first on Thursday night**, since it clears the rest.

**Arch's plans are in (12-09, recorded `16:29`):** 2582 and 2580 now carry their step lists as rows (one landing each). Order after 2578 (Thu night) and 2577: **2580 step 0** (the test helper) and **2582 step 0** (measure the loop mismatch, a day on beta) are small and go first; then one move or one family per landing beside the cohort's defects. 2580's pipeline step and 2582's auth family carry HOST's or Arch's own reads. The pace word lifted 12-09 16:12 (Exec 01M9EMPGG5); 2578 still waits for Thu 21:00.

**Pace:** S1 goes regardless. The rest follow CIO's meter reads under the pace word (no new coding-agent builds until it lifts); Arch's two plans (A1 extraction, A3) are drafted after CIO's 16:07 read. **What gives way:** these go ahead of other *new* work, so goal 2 onward slides before any of them; the cohort's served defects (goal 1) still get a same-day owner.

1. **The first cohort in and supported.**
   - On lift day, before the first invitation: 2457's served refusal, unless it already ran on xian's own second account. The self-host clean-machine run moved into sprint 3 on xian's ask (12-04, sprint 3 item 4b, Linux path). If the outside team is on Macs, a macOS run is this sprint's, on xian's hand.
   - Each tester's first-week issue is placed within a working day of being filed. A served defect a tester can hit gets a named owner the same day.
   - Path A and Path B are re-read served on the cohort's build at least once in the sprint (Web; CXO judges).
   - **2524's real fix** (added `18:32` 12-04): todos store the due date the router lifts ("next friday call mom" loses its date today, a named known issue for the cohort). Lead sketches the shape for Arch; the reminder path's resolver is reused; CXO words how a date shows. Served on beta with CXO's pass. **Status 12-18 `09:37` (PPM): met at (c) when its rows serve: leading date only; option (b) NO-GO; trailing forms moved to 2704; no exception asked (01MA53HNJK).** Earlier, 12-18 `08:37`: not met. It landed on main (`d10e790023`) and was promoted (`3b300a8928`), but Web's served read stored no due date on 5 of 5 asks (01MA4ZM6ZM). The router lifts `due` only for a leading date, and only on Anthropic (Lead 01MA4ZYWBZ, 72 samples). Arch is ruling on reading the date from the title (option a); PPM's product position is 01MA50759Y. It isn't counted as landed until row 1 is served.
   - **The self-hosted beta (added `08:55` 12-05, xian in conversation with PPM; Exec 01M93HVJ3K holds his 11-28 priority and 12-04 ASAP).** Get the waitlisted evaluator's team onto a **self-hosted beta**, which can allow multiple logins at the host's discretion, "and no more than that". Hosted-for-a-team is enterprise and out of scope (xian, 12-05). The parts:
     - 2519 lands, and Docs' key re-run passes (the invitation trigger);
     - https://github.com/mediajunkie/piper-morgan-product/issues/2533: a supported, custody-checked way for others to reach the owner's copy, plus one tested second login;
     - https://github.com/mediajunkie/piper-morgan-product/issues/2532: tagged 0.9.x releases and a tested update;
     - a clean-Mac run if either candidate is on a Mac (xian doesn't know yet).

     xian mints the codes, including for the whole waitlist "when we are ready" (HOST's four custody asks, 01M93HVMHJ). The readiness bar for the whole waitlist is proposed in the value-proposition v2.
   - **The value work from the value-proposition v2 (xian 12-05: learning and trust are "100%" the next real value work):** trust as visible grants, learning from correction, and a standup that saves a check. Arch, CXO and Lead sketch the first two before 12-11. See `docs/internal/product/value-proposition-v2-2026-12-05.md`.
   - **Fallback, if the lift hasn't happened by 12-11:** the goal is "the lift's last rows served", with each named, and nothing else in this goal.
2. **The same behaviour on both providers (the OpenAI gap), measured.**
   - **Order (PPM, 12-04 `09:51`):** at least three non-xian, non-seat accounts hold an OpenAI key, so this goal's work starts in sprint 3's week 2 and comes before goal 3's step 1 (sprint 3 item 4c). What's left of it carries here.
   - 2510: the router's write ops screened under rule 7 on `gpt-4o-mini`, in one run that also carries 2512's create-text candidate.
   - 2507, 2508, 2509: each hidden entry meets ADR-085's condition 5 on both providers, through the lever Arch rules as Lead reads each one. Or Arch makes a named ruling.
   - The measurable end: **2149 closes.** That needs every hidden entry passing condition 5 on both providers, or Arch's named ruling (Arch 01M90YQ0CE).
   - **Spend:** OpenAI runs sit under a $4-a-day and $20-a-month ceiling across seats. It is enforced in `dev_key_binding.py`, proposed by Lead (01M9103G1PMT5G06V8F9KN6C7A) and approved with conditions by Arch (01M9105BQZVZ2W1KVXYMGGNA1X), on xian's 12-04 concern (relayed by Exec 01M90ZS2APAJHBAX387YBZDYMS) ("no free credits"). This goal's paid runs plan within it.
   - **Who is on OpenAI (R4(b)):** xian believes no tester is. He confirms it by reading `https://beta.pipermorgan.ai/api/v1/admin/active-keys` as admin (Arch 01M91081RC; HOST: no seat grant).
   - Not in this goal: 2514 (set a new word directly). It waits on this goal's results and stays Fast Follow.
3. **Lead's build: export (2159), from Production's D lane.** Arch says it's ready on one structural step first:
   - Step 1, shared with 2158: move the owner-id inventory (`erase_user.py` `PLAN`) into a services module both builds read, with the census unchanged.
   - Step 2: every inventory entry gets an export disposition (exported, or excluded with a reason; credentials and ciphertext always excluded). A census test fails on a missing one.
   - **Delivery ruled by Arch on 12-04** (01M90ZZ4H9FB4CYNAZEBGMS73W):
     - streamed, nothing at rest, measured first;
     - rows about the person are exported after a per-table read for other people's data;
     - knowledge-graph nodes are exported as JSON;
     - vector chunks are excluded as derived;
     - HOST's six lines are build conditions.
     
     Order: the inventory move, then the disposition census, then the measurement, then the delivery. Each diff goes to Arch.
   - The detail below is Lead's sketch (01M90ZATJDNZ2462W19AGH6Q6S), kept for the record.
     - Lead and HOST recommend building the zip on request and streaming it, keeping nothing at rest. That means no stored bundle, lifetime, cleanup job or new table, so no migration.
     - The cost: the request stays open while the bundle is built, and Lead measures that before the choice. If a real account takes too long, the stored bundle is the fallback, with its own custody read first.
     - HOST's custody lines for the streamed shape (01M90ZCR58ECGZDB3XCAD8JFN3):
       - owner-only, behind 2158's password re-check, rate-limited like login;
       - no content in logs, the audit row or errors;
       - `Cache-Control: no-store`;
       - a named exclusion list (session records and GitHub App grant fields added), held by a test;
       - uploads decrypted only into the stream;
       - one export at a time.
     - Four questions wait for Arch: streamed or stored; whether rows about the person export, after a census read for other people's data; knowledge-graph nodes; 2465's shared chunks.
   - **The goal:** built, landed and served on beta for a seat account by 12-24. Web downloads the bundle and reads it against the inventory, and CXO judges the words.
   - The risk is said up front: the sprint's last day is 12-24. If delivery's ruling moves the build past that, the honest fallback is steps 1 and 2 landed with their census green, and that is reported as the score, not stretched.
4. **Projects and documents: shared vision, then a plan (xian, 12-04).** *Revised `10:26`.* The six near-term document decisions stand, as xian read them ("all seem reasonable"). The larger job is his four steps, relayed by Exec 01M914GYSD22AGVAYTMMPASW4X:
   1. a shared understanding of his projects vision, from the MUX documents and discussion (step 1 started 12-04: Arch's reading list plus three independent half-page reads);
   2. a plan, architecture, roadmap and design that capture it (the leadership team);
   3. a gap analysis against what's built;
   4. the work factored into the Production milestone and sketched into sprints.
   
   **Sprint 4's commitment:** steps 1 to 3 done, and step 4 drafted for xian. The builds it produces are later sprints'.

   **Where it stands (PPM `18:38` 12-11):** documents: steps 1 to 4 done 12-05 (the D epics). Projects: step 1 is xian's 12-05 answers. On 12-11 the narration was dropped as a blocker ("proceed on the understanding developed in the documents chat", Exec 01M9M1B7AC). Step 4 is drafted as three epics: P1 https://github.com/mediajunkie/piper-morgan-product/issues/2628, P2 https://github.com/mediajunkie/piper-morgan-product/issues/2629 and P3 https://github.com/mediajunkie/piper-morgan-product/issues/2630, in E, not in a sprint. Step 3, the projects gap read, is done (Arch, `18:47`, 01M9M2CKQZ, in `document-epics-candidates-2026-12-05.md`). Each epic's acceptance was revised from it (PPM `18:50`), and the sequence went to xian through Exec. **Goal 4 is met** on its sprint 4 commitment. What's left on projects is design inside the epics (CXO's room reading on P2) and later sprints' builds.
   
   *The text below is the earlier version of this goal, kept for the record:*
   **The document-model discussion: refreshed and held.**
   - Prep refreshed against what 2443 and 2444 shipped (Arch's map and comparison; CXO's person-side page).
   - Held with xian in week 1, on a date he picks. It no longer gates a build. It sets compare_documents' hidden-entry fate (ADR-085) and the next documents build.
   - The team's commitment is the prep, ready by 12-11. Holding it is his hour.
   - **Beside it, the value-proposition talk** (xian, 12-04): PPM's one-page read is at `docs/internal/product/value-proposition-read-2026-12-04.md`. Thirty minutes. What comes out is one line for the cohort note's "what Piper is for", and an agreed stopping test for todo work.

## xian's 12-05 ruling on the build (recorded by PPM `16:48`)

**V1 first** (trust as visible grants): its design and first build are sprint 4's value work. The documents pass (D1, D2 schema, D3a, Lead's one pass) is sprint 5's. D2's erase fix can go in sprint 4 if there's room. See `production-epics-proposal-2026-12-05.md`. Export (2159) is held to steps 1 and 2 so V1 gets the build days (PPM's recommendation, not yet ruled).

### Open: the hosted connector's increments (G6) against V1 first (PPM, 12-06, on PZ's question 01M95WPTD6)

- **The collision:** the public-beta gate map (`public-beta-gate-map-2026-11-12.md`, an estimate, not a ratified schedule) put G6's 1705 and 1703 in sprint 4 for the same builder as V1. The epics proposal didn't count them. That was PPM's omission.
- **PPM's recommendation:** V1 keeps sprint 4's build days (xian's ruling). G6's increments go after it, in the sprint 5 draft, beside the documents pass. That pushes the public beta's G6 row later than the 11-12 estimate. The date is xian's, so this only says the order.
- **For xian, via Exec:** agree, or put G6 ahead of the documents pass in sprint 5. Separately, 2242 (who may connect beyond his own account) stays his call.
- **Updated `07:15` (PZ's readiness read, 01M95YC7BF; `g6-mcp-increments-readiness-2026-12-06.md`):** none of 1701 to 1707 is ready to build, so the collision mostly dissolves.
  - 1705 becomes a read of V1's grants, after V1's table.
  - 1703 returns V3's payload, after V3.
  - 1704 becomes a read over D's record, after D1, D3 and D5.
  - 1701 and 1702 wait on Arch's write-tool ruling (with HOST).
  - 1706 waits on 1441. 1707 may close as answered by ADR-086 (Arch).
  - PPM rewrote the bodies of 1705, 1703 and 1704 on 12-06, pending Arch's yes.
  - **What sprint 4 holds for G6 needs no build days:** that ruling, CXO's rubric v0.2 for xian's ratification (2168), and Arch's answers on 1707 and UQ-13. xian's remaining G6 choice is narrower: whether the writes (1701, then 1702) go ahead of the documents pass in sprint 5.

### Since the ruling (12-06, PPM `09:34`): built while V1 waits on xian's migration word

Lead had room while V1 is held, so these moved ahead of the sprint. None of them takes V1's days.
- **2548 (model choice per task):**
  - the top tier's two unused entries are deleted (on beta since promotion 15);
  - the router has its own `routing` tier and stays on Haiku 4.5;
  - Anthropic's light tier moves to Haiku 5.5 (thinking off) with a logged fallback to 4.5 for a key that's refused it. Arch, HOST and CXO have passed it; it lands next, then Web's served read.
  - Haiku 5.5 is about an eighth of the cost on the router's own test set, and the long-file summary costs half.
  - *Closed 12-06 (PPM): served on promotion 16, CXO passed 5 of 5 turns. Split out: 2568 (the default tier on Sonnet 5.5, Production) and 2569 (a person's cheaper setting, Dot Releases).*
- **2547 (per-account spend cap):** ruled, worded and censused. The build follows V1. It needs xian's two numbers; PPM backs CIO's $10 a day.
- **2562 (OpenAI file questions):** a known OpenAI miss, recorded by three corpus rows. The next look comes with a change to OpenAI's router.
- **2564:** the CLI document commands are to be removed (PPM's call; Arch confirms).
- **G6:** 1707 is closed as answered by ADR-086. The bodies of 1703, 1704 and 1705 are rescoped. The write shape for 1701 and 1702 is ruled: draft on MCP, confirm on the web.

**Added to xian's hands:** 2547's default cap and period (PPM: $10 a day); ratify 2168's rubric (CXO's v0.1 plus four checks).

### xian's rulings, 12-06 `17:56` (Exec 01M973J7EE and 01M973JTVN; decisions.log; recorded here by PPM `18:06`)
- **V1:** the `user_grants` table may go to beta. `lead/v1-user-grants` and migration `y2135grants` land and ride the next promotion (recipe 14, Arch validates).
- **2547:** the default per-account limit is **$10 a day**. Its build starts once V1 lands.
- **The team's Anthropic $10-a-day stop:** a lift is a same-day Exec mail for one named run, up to $25. No code change.
- **Sprint 5 order: documents first.** The documents pass goes ahead of the connector writes (1701, then 1702). This settles the G6 order question above.
- **2168's rubric is ratified** ("good work by CXO, approved"). Connector pieces can now close against it.

So the two items added to xian's hands above are answered, and the G6 question is closed.

## Pull-ins (small, added after the set was ratified; goals unchanged)

- **[CLOSED 12-11, served promotion 28; PPM `09:35`]** **2602 (Learning page: "No ratings yet" instead of a false 0%)**, added 12-11 `04:40` on Lead's yes (01M9JHMKSY): one template and a render test, CXO's words already ruled. Order: after 2578 and the review fixes. Why now: 2604's README sends people to that page. Owner Lead.
- **[CLOSED 12-11, served promotion 28; PPM `09:35`]** **2620 (Learning page export: check the answer before saying "exported")**, added 12-11 `04:52` on Lead's yes (01M9JJAVPM): same template, lands with 2602; waits only on CXO's failure line. Owner Lead.
- **[CLOSED 12-11, served promotion 28; PPM `09:35`]** **2623 (privacy settings page: 'Documents' and 'Learning', not 'the Files page' and 'the learning dashboard')**, added 12-11 `05:45` on CXO's ask: two words, beside 2602 and 2620, or on its own. Owner Lead.
- **[CLOSED 12-11, served promotion 31; PPM `12:34`]** **2617 (Learning page: remove the four switches that store nothing, the Save button and the toast; delete the two unrouted functions)**, added 12-11 `06:30` on Arch's ruling (CXO's replacement line, HOST: no path exists). Same template as 2602: beside it, or right after. Owner Lead.
- **[CLOSED 12-11; PPM `19:55`]** **2621 (standup turns, standup text and its context stored plain; the Terms say conversations are encrypted)**, added 12-11 `04:52`, filed by Arch from the 2063 packet. A ratified promise (T04) is false today, so it comes before other backlog. One migration: Arch's and HOST's review. Order: after 2602 and 2620. Owner Lead.
- **[CLOSED 12-11, both halves served, promotion 31; PPM `12:49`]** **2619, the repositories half (unlink removes the repository row with its last link; the delete route deletes, not deactivates)**, added 12-11 `04:52` on Arch's ruling. A delete path: HOST and Arch read it. Order: after 2621. The settings half is words (Comms, CXO, Web) in the /privacy fixes. Owner Lead.
- **2622 (deleting a conversation for good: purge at delete in one transaction, census test)**, added 12-11 `13:38` on Lead's room (01M9KGGCCC) after the step 0s of 2580 and 2582. It backs a ratified Terms promise. HOST and Arch read it; the one-off purge of rows already DELETED is xian's hand. Owner Lead.
- **2618 (phone sign-in, reset and setup controls below touch size; epic 2591)**, added 12-11 `13:38`, after 2622. Three templates; CXO reads. Owner Lead.
- **[CLOSED 12-11, served promotion 36; PPM `19:25`]** **1516 (delete reachable from the nav rail, with CXO's dialog; archive and rename optional)**, added 12-11 `16:00` on Lead's question (01M9KRQ8FC): 2622 isn't usable without it. Lands after 2622 (same promotion, or just after), ahead of 2618. Web runs the served click; CXO reads the dialog. Owner Lead (PPM 01M9KRST45).
- **CLOSED 12-12 (Lead, on HOST's "close"). 2632 (script injection: five pages write stored or third-party text unescaped; the standup page takes calendar and pull-request titles)**, added 12-11 `19:23` as Lead found and built it (01M9M4BC3J). A security defect comes ahead of other backlog and doesn't slide. HOST reads it for custody and Arch reads the code; it promotes when both pass. Owner Lead.
- **If the goals are at risk,** these pull-ins slide first, behind goal 3, in reverse order (2618, then 1516 with 2622, then 2621). PPM records any slide here.

## Prep, across both weeks

5. **Account deletion (2158): ready to build.** CXO's flow and words are written (`docs/internal/design/account-deletion-flow-cxo-2026-12-04.md`, 12-04). PPM's two calls on it are in decisions.log (12-04): no trash window and no completion email in the first version, either of which xian may overturn. Step 1 (the shared inventory move) is done by whichever of 2158 and 2159 goes first. Lead answered on 12-04 (01M90Z90JVPWVAQSZC51PAZNDS). Sync or async is a build decision, and CXO's "is being deleted" line is true either way. `verify_password` is reused behind a new small route. HOST answered on 12-04 (01M90ZB3QGSBM40WS494MA44FV): "up to about five days" can ship, since it rests on Fly's recorded default. Still owed before the words ship: the log-retention number N, which is xian's live read, and Terms and `/privacy` matching. 2465 (shared chunks) gets Arch's ruling. The build is a later sprint's.

## Goal 6 (stretch, process): root causes wired into the workflow (xian 12-12)

6. **CIO's root-cause proposal, as sprint 4's optional process goal.** Owner: CIO. xian, 12-12 13:31 (Exec 01M9P2TMBC, decisions.log): "it should be a process goal, an optional one called a stretch goal, but a process goal owned by CIO." The plan is https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/operations/recurring-patterns-root-cause-proposal-2026-12-11.md: root causes and deterministic checks in place of rules carried in heads. HOST reviews every check that touches a hook, gate or what a seat may do. Its issues (CIO 01M9P3MHFP), all in the Ongoing milestone and not in the Production plan: **2649**, the first batch and the goal's tracker (https://github.com/mediajunkie/piper-morgan-product/issues/2649); 2637; 2648; 2635; 2634 (closed). Item 10, the guard install route, finished before the goal started (xian's separate yes, 12-11). **As a stretch goal it slides before goals 1 to 5**, and what isn't done by 12-24 goes to the retro as information. This fits the weekly-goals rule (xian 12-11): a week's goals are drawn from the sprint's, plus at most one optional process goal. Added by PPM `13:36`.

## xian's hands (kept small; each is a decision or a step only he can take)

- 2282's two rows, if they aren't done in sprint 3.
- One invite code for his own second account (2457's served refusal), yes or no. HOST's six custody conditions are in 01M90XCE6DGQ31Y7ABKCTXP87D.
- Whether any beta account is on OpenAI (2506 R4(b)). That decides whether the OpenAI served reads need an account.
- The document discussion's hour.
- One live read for 2158's words: Fly's log retention (N). HOST brings the exact thing to read on the next card.
- Optional: overturn either of PPM's 2158 calls (no trash window; no completion email). Silence leaves them as recorded.
- Carried, with no team build behind them: 2473 (which Google project is home), 2503 step 1 (the cut-over dry run), 2504 (yes to push the MCP deploy guard), and the MCP dispatch (2471).

## Not in the set, with why

- 2461, 2467: Production backlog. If goal 1 has room, 2467 first, because a fresh tester meets it on Path B.
- 2512 (a create drops a leading word): its lever rides goal 2's 2510 run, so it isn't a separate item.
- 2513's follow-ons (the one-item completion line; the seam's two shapes): built, and conforming by Arch's read, 12-04. They are expected to land and be served inside sprint 3; anything not served by 12-10 is listed here at the sprint 3 close.
- 2515 (wall-clock bounds in gating tests): Ongoing, ruled by Arch 12-04.
- 2491, 2494, 2497, 2498, 2499, 2514: Fast Follow, on their triggers.
