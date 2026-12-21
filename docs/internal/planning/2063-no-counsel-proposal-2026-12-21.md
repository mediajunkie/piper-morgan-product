# 2063 without counsel: PPM's half of the proposal (2026-12-21)

**For:** a sitting with xian, Exec and HOST. Asked by Exec (mail 01MACTG1TK). HOST answers the exposure half: which served promises to narrow. This page answers whether 2063 still gates the public beta, and what xian's longer private beta means for the plan.
**Kind:** a decision only xian can make (a gate and the invite cutoff). PPM proposes; nothing here moves a date.

## xian's word (12-21, relayed by Exec)

No budget for counsel now. He'll likely go without professional advice "at least until we go to production". The outside-US question waits. If it turns out to block the public beta, he'll deal with it then. He prefers to run the private beta for a while first.

## The real decision is the invite cutoff, not the 0.9.1 gate

- **What 2063 gates today** is xian's 10-16 cutoff: the legal review comes "before any outside user beyond the design partners". The issue's own note says "the cutoff is the invitation, not the launch".
- **PDR-009's row G3** also lists "legal review done" as a public-beta gate row.
- So, as written, 2063 blocks **widening the private beta**, not only 0.9.1. That's the same private beta xian wants to run longer to get feedback from people other than himself and the agents.
- **PPM's read:** keep counsel on 0.9.1, and relax the cutoff for private invitations. A public beta is where strangers sign up and rely on the Terms with no relationship to xian, so that is where a lawyer's read earns its cost. A private, invited beta of people who know it's a beta carries less of that risk, and less still with narrower pages (HOST's half).

## Choices for xian

| | Choice | Costs | Leaves open |
|---|---|---|---|
| 1 (PPM recommends) | **Counsel stays a 0.9.1 gate. Private invitations widen now**: US people only, invited by name, after HOST's page narrowing and a self-review | $0 now. Counsel is paid before 0.9.1, when there is budget | Promises during the private beta are read by no lawyer. Outside-US invitations wait |
| 2 | **A self-review replaces counsel for 0.9.1 as well** | $0 | A public product's Terms and /privacy go live unreviewed by anyone qualified. Adding counsel later costs the same fee |
| 3 | **Keep the 10-16 cutoff**: no one beyond the design partners until counsel | $0 | The private beta stays at its current size, so no new outside feedback, which xian says is what's missing |

**The self-review in choice 1 (and 2):** HOST and PPM re-read the packet's 166-row commitment map (`legal-review-packet-2063-DRAFT-2026-12-11.md`, draft 16) against the served Terms and /privacy. Every promise must have a mechanism that is served today, and any that doesn't is narrowed or cut (HOST's list; words go to Comms and CXO). The packet already did most of this on 12-11 to 12-19. The re-read checks it against what's served now. It's no substitute for a lawyer: it catches promises the code doesn't keep, not legal gaps in the wording.

## What a longer private beta means for the plan (a planning signal, not a date)

- **What sets 0.9.1's timing has moved.** The 11-12 gate map put the last build row in sprint 6 or 7 (01-08 to 02-04). With counsel deferred and a private-beta window xian wants first, 0.9.1 waits on two things the team doesn't build: budget for counsel, and enough private-beta feedback. The build estimate stops being what sets it.
- **Sprint 5 (12-25 to 01-07), for Thursday's set:**
  - Drop "the legal review under way (2063)" from the draft.
  - Add HOST's page narrowing and the self-review, if xian picks choice 1 or 2.
  - Rank work that private-beta users feel ahead of rows only strangers need:
    - **Up:** conversation reliability (plan section V); the feedback shortcut (2276), since feedback is the private beta's point; deletion (2158) and export (2159), because invited users are owed them too.
    - **Down:** the waiting list (2164), which exists for strangers after the invited circle.
    - **Kept:** the pause switch (2361) and per-account limits (2165). Their value grows with each wave, so they stay in order but aren't pulled forward.
- **2063 itself:** it stays on Production, with xian's 12-21 word added. If choice 1, its first acceptance row reads "before 0.9.1" and the invite-hold row is reworded to the new cutoff. PPM edits the issue after xian picks. HOST's invite policy changes by HOST's hand.

**Verified how:** the 10-16 cutoff and the re-place note were read from issue 2063 this hour; G3's text from `PDR-009-public-beta-gate.md`; the sprint 6 or 7 estimate from `public-beta-gate-map-2026-11-12.md`; the sprint 5 line from `production-sprint-5-draft-2026-12-07.md`; and issue states for 2158, 2159, 2164, 2165, 2276 and 2361 with `gh issue view` (all open). xian's words are as Exec relayed them in 01MACTG1TK, and they're in decisions.log at the 12-21 09:30 line (xian to Janus). My first check missed it: I ran it before the sync that brought the line.
