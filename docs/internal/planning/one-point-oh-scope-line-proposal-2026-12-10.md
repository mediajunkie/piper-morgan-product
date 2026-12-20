# A fixed scope line for 1.0 (the Production milestone): a proposal for xian

**Author:** PPM, 12-10, on the outside review's non-Major item 7 ("1.0 keeps growing"), which xian ratified as PPM's to propose by 12-17 (via Exec 01M9GGYQ0X). Written early because the work was ripe. **Status: a proposal; nothing here is ruled.**

**Re-read 12-16 `15:34` (PPM), the day before the date:** still nothing ruled; it went to Exec 12-10 (01M9GT1KV1) and is escalated today. Open Production is **408** (from 398 on 12-10). By lane now: V 78, H 60, Q 49, E 47, C 44, D 33, PUB 28, T 26, Doc 25, Dist 12, M 6. The nine conditions, the out-list and the three questions are unchanged; of the 40 open Production issues filed on or after 12-10 (gh search), most are planned build steps (V4's daily wake, search, lists, the P epics, epic R and the review's rows) and the rest served defects placed under condition 1 (the GitHub reconnect cluster among them). Without a line, every one of them counts toward 1.0 by default.

**Restated 12-19 `16:46` (PPM), on xian's version meanings** (Exec 01MA8ECHV5; decisions.log 12-19): 0.8.x is alpha; 0.9.x is beta (MVP); 0.9.0.x is iteration on the private beta; **0.9.1 is the public beta**; 1.0 is the first production release. So the public beta comes before 1.0, by definition. The 12-10 text asked whether the public beta falls "inside 1.0 … or the first release after it". That question was muddled, and HOST's custody note repeated it. Condition 8 and question 2 below are restated in his terms; the old wording is kept, struck through, so the change shows. The real question is which of the nine conditions must be true for 0.9.1, and which only for 1.0.

**On dates:** dates and slips are xian's alone, and PPM proposes none. This proposes a **scope line**: what must be true to close the milestone, and what moves out. The sprint arithmetic at the end is information, not a date.

## Why a line, now

- **Open Production is 398 (12-10), up from 371 on 12-06.** This week added the mobile epic, epic R, the review's fixes and the lapses. Each was right to add, and none had a ceiling.
- **By lane:** V 75, H 57, Q 49, C 45, E 43, D 38, PUB 28, Doc 23, T 20, Dist 13, M 7.
- **By month filed:** 107 in October, 114 in November, and 67 so far in December. The milestone grows faster than it closes.
- **Today the milestone's own description holds three exit conditions:** the core connectors complete (07-16), end-to-end learning (xian, 12-10) and mobile (12-09). Everything else is a lane of issues with no line saying which of them 1.0 needs.

## The proposed line: 1.0 is done when these nine are true

1. **The cohort is supported:** every served defect a tester hits is placed within a working day and fixed or ruled. This is a standing condition, not a set.
2. **Learning works end to end** (xian's exit condition, 12-10): what Piper learns about a person changes how it behaves, with their consent. This is V2 (2550) plus the wiring that Arch's canonical-store ruling names, all four joints.
3. **Mobile and tablet** (M1, 2591, exit condition 12-09): CXO's bar is met on the pages it names.
4. **Ready for outside users** (epic R, 2613): Terms and the legal review, backups with a tested restore, support, incident notice, account safety, export.
5. **Trust as visible grants** (V1, 2549) and **a standup that saves a check** (V3, 2551, including its first-exchange half, 1538). Together they are the value proposition's readiness bar.
6. **Documents done right through associations:** D1 to D4 (2553 to 2556): one record, erase that follows the document, local indexing, associations that confer no access.
7. **The core connectors complete** (the milestone's 07-16 gate): GitHub, Google Calendar and Notion, plus Slack as a source. Notion on hosted (2238) is the open piece.
8. **The public beta (0.9.1) has shipped** (PDR-009, the PUB lane). 1.0 follows 0.9.1, so it can't close before the public beta. Which of conditions 1 to 7 and 9 also gate 0.9.1 is question 2 below. ~~The public-beta gate if xian wants the public beta inside 1.0.~~
9. **The outside review's agreed fixes** (2576 to 2582, most already done or in sprint 4).

## What moves out (proposed for Fast Follow; xian decides)

- **D5 to D8:** search across every document, what Piper kept made visible, long files read in pieces, the viewer. The exception is any piece learning needs.
- **V4** (one cadence) and **P1 to P3** (projects; no sketch gates them, xian 12-11).
- **Customer feedback, federated plus native** (proposed 12-10): first after 1.0, unless he puts it in.
- **The connector writes beyond the first** (1702 onward). 1701 stays if G6 is inside 1.0.
- **The OpenAI parity work**, under the rule he ratified: it moves only when an account on OpenAI hits it.
- **The long tail.** Every lane issue that no in-scope epic gathers moves to Fast Follow, unless its owner shows a 1.0 condition needs it. That's the triage below.

## How the line becomes the board (if he agrees)

- **A triage pass in sprint 5**, run by PPM with each owner. Each of the 398 is either gathered under one of the nine, or moved to Fast Follow with a one-line reason. Moving is reversible: an issue can come back with a reason.
- **The milestone's description** then lists the nine as its exit conditions, and the plan's lanes shrink to what they gather. The map's headline counts what's left against the nine.
- **The weekly checkbook** (`docs/internal/operations/board-status-meanings.md`) adds a fifth flag: a new Production issue that no condition gathers is placed in Fast Follow unless someone says why it's 1.0.

## For xian to settle

1. **The line:** agree the nine and the out-list, or move items across.
2. **The public beta (0.9.1): which conditions does it need?** It ships before 1.0. The open question is which of the nine must be true before it ships, and which only before 1.0. ~~Inside 1.0 (condition 8 stays), or the first release after it?~~
   *PPM's proposal:* **0.9.1 needs** HOST's six below, plus condition 4 (ready for outside users: Terms and the legal review, backups with a tested restore, support, incident notice, account safety, export) and condition 1 (the cohort is supported). **Only 1.0 needs** conditions 2, 3, 5, 6, 7 and 9: learning end to end, mobile, V1 and V3, documents, the connectors, and the review's fixes.
   - **What that means for the board:** the PUB lane and epic R are the 0.9.1 work, and they come first. "Production" names the 1.0 milestone and holds both, with 0.9.1's set marked in the plan; a separate 0.9.1 milestone is an option if xian wants the board to show it.
   - **He may move any condition across.** For example, he may want learning (2) or V1 and V3 (5) in front of outside users before the public beta. That's his call; this proposal only names the line.
   *HOST's custody input on question 2 (01M9GT9K22, `12:30`):* before any public beta, in whichever release, six things must be true:
   - password change and a second factor (2605);
   - the hardening batch, prefix-match first (2610), and agent permissions (2611);
   - account erase tested on every store, with the ownerless-table rule in force (2601);
   - signup rate bounds and a quick close of signups (2361, 2165);
   - a terms and privacy pair matching the product (epic R, 2063);
   - the roster check and secret scan kept on.

   Most of these are already in epic R and the review's rows, so the cost is sequencing. ~~**HOST's preference (custody, not a product ruling):** if sprint 6 is the heaviest, keep the public beta as the first release after 1.0 rather than shrink the first three.~~ *Restated 12-19 in xian's terms (PPM; HOST to confirm or correct):* the six gate 0.9.1, whenever it ships. HOST's sequencing point becomes: if sprint 6 is the heaviest, 0.9.1 waits for the six rather than shrinking them. The public beta can't come after 1.0.
3. **The triage in sprint 5:** agree that it runs, and that "moved out" means Fast Follow, not closed.

## Sprint arithmetic (information only, not a proposed date)

Sprints are fixed two-week blocks:
- sprint 4: 12-11 to 12-24;
- sprint 5: 12-25 to 01-07;
- sprint 6: 01-08 to 01-21;
- sprint 7: 01-22 to 02-04;
- sprint 8: 02-05 to 02-18.

The roadmap's current sequence puts the documents pass in sprint 5. It puts V2 and the learning wiring, M1's builds and epic R's account-safety rows in sprint 6. That makes sprint 6 the heaviest by far, which is what the triage and his line should test.

Verified how: open Production 398 and its lane sums from `gh issue list --milestone Production` and the plan's section headers (12-10); the counts by month filed from the same list; the milestone description read by the API; issue numbers as placed this week. Not verified: how many of the 398 each condition gathers (the triage measures it).
