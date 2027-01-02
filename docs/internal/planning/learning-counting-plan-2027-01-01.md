# Learning page: a plan for real counting (PPM, 01-01 `11:51`)

**Asked by xian** (01-01, in Exec's session, relayed in 01MB9BJTKE): "I'd like a plan for wiring it back in too." A plan, not a build; no date set. This page is the plan. It sits beside 2944, which makes the two cards read "Not counted" now (CXO's words, in review).

**Why the cards show nothing:** no handled chat turn has ever recorded an outcome. The record call sits after the function's 16 returns and has since it was added on 2025-11-12. That was neglect, not a decision (Lead's trace, 01MB9AEMAZ; issue 2944).

**Timing (PPM `17:42`, replacing the `17:1x` line; Exec 01MBA0ECGD):** **not before sprint 9.** Its place is set in the card at sprint 7's close. Here's why:
- Counting needs 2615's store, which was sprint 7's last refactor and only "if room". Sprint 7 now promises only "which to-do" (5 to 6 sessions).
- Sprint 8 is mobile's build, about 6 to 7 of its 7 to 8 planned sessions.
- At sprint 7's close it competes with refactors 2 to 4 for sprint 9, and PPM brings that choice to xian in one card (Exec's ask).
- The two cards read "Not counted" (2944) until then. No date is set; dates are xian's.

## The answer to each of Exec's six questions

1. **What counts as "it worked":** the person's act, never Piper's own report (CXO 01MB9BNA1N).
   - A correction is the main signal: the person edits, undoes or says "no, I meant…". That counts as "didn't work".
   - An explicit yes or no on the reply is optional.
   - Silence counts as "not rated", never as a success.
   - "The handler finished" doesn't count: a wrong to-do stored is still "finished".
2. **Where it's recorded:** at the person's signal, in that signal's handler, against the pattern of the turn being corrected. That's one write per signal, not per turn (Arch 01MB9BNAZR).
   - The usage capture that runs today stays as it is.
   - The dead fallback call is removed in the same change.
   - Turns don't keep their pattern id today (Lead 01MB9C2ANP). **Way 1:** the id rides the in-memory turn the person sees. No migration; a restart loses a count but never invents one. Arch ruled way 1 for the first slice (01MB9C53QK).
3. **What Piper does with it:** a pattern corrected again and again becomes a visible proposal to the person ("you've changed this three times; stop doing it this way?"). The person accepts or declines it, and it never changes anything silently. No number goes on the page unless something changes because of it.
4. **How it fits Epic V2 (2550):** it's part of V2, not separate and not ahead of it (CXO, Arch 01MB9BRM15).
   - `learned_patterns` holds the evidence: confirmed, corrected and not-rated counts per pattern, per person. It never reaches a prompt.
   - 2615's `learned` section holds what the person accepted, and only that shapes replies.
   - The page reads both, each for its own job.
   - Much of this is already owed under Arch's 12-10 ruling, section 4 ("its success counts come from real outcomes").
5. **What's stored, for how long, and erase** (HOST 01MB9CFEG5):
   - The counts are columns on `learned_patterns`, which the owner erase inventory already names, and which already goes in the person's export.
   - Way 1 stores nothing new.
   - The correction log entry is V2's design, and HOST reads it when it's built; any of the person's words in it are user data with the same erase and export reach.
   - **Retention:** none is stated today. The plan proposes "kept with the account until the person erases it", for HOST to confirm.
   - Counts are per person. The page shows only the person's own. No number leaves the store into any seat's read, log or mail.
6. **Size, cost and place:**
   - About half a session on top of V2's correction-log writer (Lead, an estimate).
   - No model call, so no paid run.
   - It comes after 2615's store and the correction-log writer exist, so it takes nothing from sprint 6 goal 1.
   - The page change: counts shown as "Confirmed 12, corrected 3, not rated 140". A percentage appears only beside the count it rests on, once there are enough rated turns; CXO suggests 10, and PPM and Lead set it at build. "Avg Confidence" is ruled by CXO when this is built.

## Options for xian

- **A (recommended): counting arrives with V2's first slice.** The order: 2615's store, the correction-log writer, then this half-session slice. The cards read "Not counted" until then. V2 is in Production already (xian's 12-10 ruling: end-to-end learning is an exit condition of Production). **Where it goes (re-timed `12:07`, after xian suggested sprint 7 for refactors):** 2615 is itself a refactor of the same kind: one store for what Piper learns, in place of several. So PPM proposes it as a sprint 7 candidate on Arch's list, judged against the others by what matters first to people. The correction-log writer and this counting slice are new behaviour, so they follow in the sprint after 2615 lands, provisionally sprint 8. The final timing comes with the sprint 6 order and the sprint 7 shape on Thu 01-07. *(Earlier text: "2615 and the correction-log writer for sprint 7"; withdrawn because sprint 7 may be refactors only.)*
- **B: a yes or no on replies now, counted ahead of V2.** It's buildable sooner, but it builds a number before anything uses it, which is how this page got here. It would also be a second record V2 has to reconcile. Not recommended.
- **C: take the two cards off the page until V2 lands.** The cards' removal is xian's call (his 12-29 rule asks why a thing is unused first; Lead's trace answers it). CXO recommends keeping the cards with the honest line, because the page is the only place a person sees what Piper has learned. PPM agrees.

**Not in this plan:** anything that writes on every turn, and any change to 2944's words.
