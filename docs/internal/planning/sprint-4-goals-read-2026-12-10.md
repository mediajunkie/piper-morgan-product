# Sprint 4's goals, read at sprint 3's close (for xian, Thu 12-10)

**Author:** PPM, written 12-09 evening on xian's ask ("Tomorrow let's assess if Sprint 4's goals need any tweaking given the status at close of sprint 3", via Exec 01M9ERN6CY). Re-read Thu morning before Exec walks him through it. **Sprint 4:** Fri 12-11 to Thu 12-24, ratified 12-07. **Sprint 3:** all five goals met (Exec).

**Pace note (12-09 `22:21`, Exec 01M9F9QDD8, CIO's 22:07 read at 85%):** Thursday is quiet until the 21:00 reset: no new builds, finish units in hand. 2577 now starts with 2578 after the reset, not Thursday morning. Sprint 4 starts Friday with fresh room.

**Re-read Thu 12-10 `09:34` against the morning's state.** Changes since last night:
- A second account-boundary fix (the work-items routes, found by Lead 12-09; details private until its record) is **served** in promotion 26 at 07:04 and passed by HOST; its record issue follows Lead's decisions.log line. Arch's class rule is placed as 2601 (sprint 4).
- The same promotion hid Insights, Work Items and Advanced Settings (CXO: passes served for a non-admin; the admin half needs xian's eyes). Web's read found a false "Success Rate 0%" on the Learning page: 2602, placed in the honesty lane, after the reset.
- **xian decided S2 at 06:42:** the in-repo mail moves out of the public tree in sprint 5 (2600, CIO), no history rewrite.
- 2585 closed. Main is green. Open Production is 392.
- Nothing else in the goals below moved overnight (each issue re-read open with `gh`). The capacity line stands: 2601 and 2602 are smalls and replace nothing.

## What landed early (from the outside review, 12-08 and 12-09)

- **Served:** the standup identity fix (2584, P0); the narrow dependency upgrade (2587; it closes the one advisory path that was ours, crafted PDFs; waits on xian's fresh-sign-in check).
- **Closed:** secret scanning (2576), coverage as a daily number (2579, 82%), the layering ratchet (2581). Ten tests that broke under coverage (2585), closed 12-09 late (the cause was a start-up bug, not coverage).
- **Still sprint 4's:** the dependency split (2578, Thu night first), rollback (2577), the router move (2588), step 0 of both of Arch's plans (2580, 2582), the company-name change.

## The goals

| Goal | Where it stands | Proposed tweak |
|---|---|---|
| **1. The cohort in and supported** | The hold lifted 12-05; 14 testers and all 5 waitlisted invited. V1's first build served (grants readable); the one proposal flow is left. 2547 (spend limit) served, three rows before close. The People page (2573) closed; the usage overview (2572) waits on xian's re-read. The self-hosted beta (2533) waits on xian's VPN time. 2524 (todo dates) not started. | **Add served defects** that testers meet: 2590 (sign-in blank on a phone; see the next row), 2267 (email sign-in fails once a username is set, "just a bug" on 11-04), 2106 (creating a GitHub issue fails on the personal-token path). |
| *On 2590 now or with epic 2591 (xian suspects recency bias; added `17:40`)* | **For now:** it's a gate. A phone user can't reach the sign-in form at all, and CXO calls it a two-file fix (the viewport tag on two templates). **Against:** a one-off fix may be redone when 2591's inventory sets the shared phone layout, and the other form factors wait for that epic's own sprint anyway. **Evidence on whether testers use phones:** none in the repo; nothing records devices, and a live read is xian's hand. **So it rests on judgment, and the default is xian's lean: hold 2590 with the rest of 2591.** **CXO (01M9ET1AVM, `17:51`):** the tag is a prerequisite of 2591 (every layout it builds needs it first), so it can't be redone; what could be redone is the form's CSS, unchecked at 390 px. The one record signal is 2278 (11-04, one person's view, not a count). **CXO's and PPM's lean: ship the tag only now; hold the form's CSS and every other form factor for 2591's sprint.** | **Ruled 12-09 (`18:07`), xian: "CXO's view is sound. I concur."** The tag ships in sprint 4 (Lead, two templates; CXO reads sign-in at 390 px); the form's CSS and other form factors stay in 2591's sprint. |
| **2. The same behaviour on both providers** | 2149, 2507 to 2510 and 2562 all open; xian believes no tester is on OpenAI. Nothing here has been hit by a person. | **Shrink to a rule:** the work moves when an account on OpenAI hits it (as sprint 5 already says). Frees Lead's days for the rows above. Keep the $4-a-day ceiling. |
| **3. Export (2159), steps 1 and 2** | Not started; V1 and the review's fixes took the days. | **Keep**, but it's the first to slide if goal 1's defects need the room. Its delivery stays unplaced until the documents pass (sprint 5). |
| **4. Projects and documents: shared vision** | Documents settled 12-05 (the D epics); the projects sketch still waits on xian's narration. | **Becomes xian's hand only:** narrate the sketch when he chooses; nothing in sprint 4 waits on it. |
| **First, ahead of other new work: the review's fixes** | See above. | **Keep first.** 2578 Thu night, then 2577, then the two step 0s and 2588. |

## Newly in since ratification (12-09, xian)

- **Mobile and tablet** (epic 2591, M1): the path to 1.0 didn't carry it (PPM's oversight). **For sprint 4:** 2590 only (above). CXO's per-page inventory goes to sprint 5 and the builds to sprint 6. xian ruled 12-09: the admin pages may stay desktop-first and must degrade gracefully (CXO defines it).
- **The board matches the plan:** every open Production issue now carries its epic (198 set on 12-09). **xian decides:** does he want a field showing the two-week sprint too? He adds it in GitHub's web UI, and PPM fills it.
- **Lapses found** (ten; the full list is in PPM's reply to Exec, 01M9ES4ZJ3). For sprint 4, PPM proposes only:
  - the three served defects above;
  - **starting the Terms legal review (2063)**, because it waits on an outside lawyer. Docs and PPM prepare the packet in sprint 4, and xian engages the review.

  The rest (readiness epic R, the listing, export delivery, Notion on hosted) are proposed for sprints 5 and 6.

## The outside review's other items (not Major), placed for xian (added `18:07`)

xian asked whether we have fully digested the review (Exec 01M9ETQTHT). The Major findings are done or placed (above). The rest had no place until now. Numbers follow Exec's private plan memo; descriptions are ours.

| # | Item | Owner | Proposed sprint | Overlaps PPM's ten lapses? |
|---|---|---|---|---|
| 5 | Hide links to unready pages; retire the stale user guide to a pointer | CXO (list), Lead (two templates), Docs (guide) | **4** (cheap). **Settled 12-09 by Lead's reading:** Advanced Settings, Insights and Work Items hide; Learning stays (chat writes patterns) and CXO reads the served page | No |
| 6 | The README says what Piper is, what works, and how mature it is | Docs, Web | **4** | No |
| 7 | A dated 1.0 cut or a fixed scope line (open Production grew 371 to 385 this week) | PPM proposes, **xian decides** | **4**, a decision | Yes: the lapses and mobile add scope, so the cut decides what they displace |
| 8 | Change password and two-factor sign-in before a public beta | Lead builds, HOST reviews | **6**, in epic R | Yes: lapse 2 (the public-beta gate rows) |
| 9 | Licence, pricing, privacy and retention | **xian's call** | When he chooses | Yes: lapse 1 (Terms 2062, legal review 2063) |
| 10 | What the public repo carries (S2, S3, S8) | **xian's call**; HOST's stage 1 is done (12-09: counts and paths, memo private); Lead untracks the ignored-but-tracked files on his yes | Stage 2, the classified pass (2598), in **5**; **xian decided 12-10 06:42:** move the in-repo mail out of the public tree in **5** (2600, CIO; Pard and Janus re-point), **no history rewrite**; `dev/` stays public, with a local guard against new leaks (2599, **4**, CIO and HOST, beside 11a); the history rewrite stays his separate decision (held) | No |
| 11 | Process cost: a size cap on files every fire reads; measure quiet fires; an on-demand wake trial; one record per change | CIO (with HOST, Docs, Pard) | a and b in **4**; c and d in **5**; c is **xian's call** (CIO 01M9EV71J6) | No |
| 12 | Gates before merge (Q4) | **xian's call** (Arch and CIO recommend) | Decision now | No |
| 13 | Minor architecture items, **triaged by Arch 12-09**: delete the root web scaffold (2594) and fail start-up without the usage cap (2595); document every env read (2596) and measure the double container start (2597) | Lead (HOST reads 2595) | 2594 and 2595 in **4** (together under an S); 2596 and 2597 in **5** | No |
| 14 | Minor test items (Q5 to Q8) | Lead, a pruning pass | Later, when there's slack | No |
| 15 | Hardening batch: response headers, the rate-limit key, prefix-matched auth exemptions (first), upload filenames, labelling third-party text in prompts | HOST and Lead | **5**, the prefix-match item first | Yes: lapse 2 (rate limits, 2165) |
| 16 | Narrow the agents' permissions for unattended runs | CIO and HOST | **5** | No |
| 17 | The plugin's README headline and a paragraph on what leaves Piper for the assistant | PZ, Docs | **5** (cheap, even while the plugin is paused) | Yes: lapse 3 (the listing) |

**xian's calls in this table:** 7, 9, 11c and 12 (10 decided 12-10). The rest are placed by owners' proposals and become issues once he agrees the sprint.

## The honest capacity read

The ratified rule allows Lead one L and two Ms of new build. Sprint 4 now holds:
- V1's proposal flow (M);
- 2578 and 2577 (M each);
- ten smalls (2594 and 2595, 2547's rows, 2588, the step 0s, the 2590 tag, 2267, the company name, and from the table above the unready-links change and the untracking);
- 2106 (S to M).

That's over the line by about one M. **What gives, in order:**
1. export steps 1 and 2 (goal 3);
2. 2577 slides to sprint 5's first week.

Goal 2's shrink is what keeps the rest inside.

**One question for xian:** agree to these tweaks, or say which to drop.

Verified how: each issue's state read with `gh` on 12-09 evening (2549, 2547, 2572, 2533, 2524, 2149, 2507 to 2510, 2562, 2159, 2590, 2267, 2106, 2063 open; 2573, 2576, 2579, 2581, 2584 closed); sprint 4's goals read from its draft. Not verified: anything that changes overnight; re-read Thu morning.
