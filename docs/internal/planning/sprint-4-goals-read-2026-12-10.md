# Sprint 4's goals, read at sprint 3's close (for xian, Thu 12-10)

**Author:** PPM, written 12-09 evening on xian's ask ("Tomorrow let's assess if Sprint 4's goals need any tweaking given the status at close of sprint 3", via Exec 01M9ERN6CY). Re-read Thu morning before Exec walks him through it. **Sprint 4:** Fri 12-11 to Thu 12-24, ratified 12-07. **Sprint 3:** all five goals met (Exec).

## What landed early (from the outside review, 12-08 and 12-09)

- **Served:** the standup identity fix (2584, P0); the narrow dependency upgrade (2587; it closes the one advisory path that was ours, crafted PDFs; waits on xian's fresh-sign-in check).
- **Closed:** secret scanning (2576), coverage as a daily number (2579, 82%), the layering ratchet (2581). **Landed, closing after its promotion:** ten tests that broke under coverage (2585).
- **Still sprint 4's:** the dependency split (2578, Thu night first), rollback (2577), the router move (2588), step 0 of both of Arch's plans (2580, 2582), the company-name change.

## The goals

| Goal | Where it stands | Proposed tweak |
|---|---|---|
| **1. The cohort in and supported** | The hold lifted 12-05; 14 testers and all 5 waitlisted invited. V1's first build served (grants readable); the one proposal flow is left. 2547 (spend limit) served, three rows before close. The People page (2573) closed; the usage overview (2572) waits on xian's re-read. The self-hosted beta (2533) waits on xian's VPN time. 2524 (todo dates) not started. | **Add served defects** that testers meet: 2590 (sign-in blank on a phone; see the next row), 2267 (email sign-in fails once a username is set, "just a bug" on 11-04), 2106 (creating a GitHub issue fails on the personal-token path). |
| *On 2590 now or with epic 2591 (xian suspects recency bias; added `17:40`)* | **For now:** it's a gate. A phone user can't reach the sign-in form at all, and CXO calls it a two-file fix (the viewport tag on two templates). **Against:** a one-off fix may be redone when 2591's inventory sets the shared phone layout, and the other form factors wait for that epic's own sprint anyway. **Evidence on whether testers use phones:** none in the repo; nothing records devices, and a live read is xian's hand. **So it rests on judgment, and the default is xian's lean: hold 2590 with the rest of 2591.** **CXO (01M9ET1AVM, `17:51`):** the tag is a prerequisite of 2591 (every layout it builds needs it first), so it can't be redone; what could be redone is the form's CSS, unchecked at 390 px. The one record signal is 2278 (11-04, one person's view, not a count). **CXO's and PPM's lean: ship the tag only now; hold the form's CSS and every other form factor for 2591's sprint.** | Default: hold with 2591, unless xian takes the tag-only split. |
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

## The honest capacity read

The ratified rule allows Lead one L and two Ms of new build. Sprint 4 now holds:
- V1's proposal flow (M);
- 2578 and 2577 (M each);
- six smalls (2547's rows, 2588, the step 0s, 2590, 2267, the company name);
- 2106 (S to M).

That's over the line by about one M. **What gives, in order:**
1. export steps 1 and 2 (goal 3);
2. 2577 slides to sprint 5's first week.

Goal 2's shrink is what keeps the rest inside.

**One question for xian:** agree to these tweaks, or say which to drop.

Verified how: each issue's state read with `gh` on 12-09 evening (2549, 2547, 2572, 2533, 2524, 2149, 2507 to 2510, 2562, 2159, 2590, 2267, 2106, 2063 open; 2573, 2576, 2579, 2581, 2584 closed); sprint 4's goals read from its draft. Not verified: anything that changes overnight; re-read Thu morning.
