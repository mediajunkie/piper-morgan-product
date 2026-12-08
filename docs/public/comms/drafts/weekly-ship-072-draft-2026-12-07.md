---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #072: Almost Open

*November 27–December 3, 2026*

The team completed the first week of sprint 3 toward te Production milestone. The top priority of the sprint is to reopen beta invitations and invite the people on the waiting list.

By the end of the week, the agent team had done tier part and the remaining steps were manual tasks waiting for me.

Two of the five sprint goals closed in the first week. with the other three in progress. Our lesson last week was "write goals the team can commit to" and so far it looks like we may have managed to do that this time.

# 🚀 Shipped this week

## ⚙️ Engineering & architecture

The team completed work on the GitHub infrastructure migration and retired the "classic connect approach that automatically reached every repository. Connecting now goes through Piper's own published GitHub App only.

The backlog of failing tests was reduced to zero, and twenty tests that could not fail were tightened to ensure that they can actually fail.

The beta was updated 25 times this week.

Arch tracked about 200 rulings in decisions.log, including s new standing rule: deploy MCP only when beta has run every migration on main. 

We also establish it such that for self-hosting users, the owner can set up the first account with no invite code before inviting others.

## 🎯 Product & experience

Here's what a user can do now that they couldn't on November 26:

- **Connect GitHub through the published App** only, choosing which repositories, with tokens that expire and refresh.
- **Upload a Word file and have Piper read it.** If Piper only covers part of a long file, it says so in the summary.
- **Make a project and add tasks** to it in chat
- **Accept an offer** Piper just made, like opening the issue it just showed.
- **Rename an issue from chat** and see the new title read back.
- **See where a write will go** before it happens: when Piper has to settle which repository you meant, it shows the repository and the exact change together and waits. If it doesn't recognize the name, it asks. If the user says No, it changes nothing.


- Start a draft with the topic in the same sentence: "draft an issue: login page fails on Safari" (2500, closed 12-02).
- Honest answers about limits: no more offers to create milestones or labels it can't make (2476, closed 12-02); no GitHub actions listed when GitHub isn't connected (2489 rows a to c; the issue stays open for row d).
- Edit your Piper persona without changing how your messages are routed (2410, closed 12-01).
- Not yet: a second Piper account can't take a GitHub login another account holds (2457, built that week, on beta 12-04, after the week).
- CXO wrote the confirm, refusal and decline lines that week, including 2457's refusal, checked against the diff.

## 🔬 Methodology & process innovation

**▸ Write about**
- The pattern the reviews flagged: claims made ahead of the count, across seats, each caught and corrected the same day. Your question from our talk: is this fine, or a sign it needs a systemic fix? (My view: the fixes that stuck were mechanisms, like a grep for semicolons, not more care.)
- An issue placed with a seat that never reached its list (2457 sat six days).
- Optional: the paid run that started 28 seconds after Arch rejected it, and the fix (PLANNED and the run are now separate commands with an inbox read between).

**▸ Facts**
- 2457 went to Lead on 11-27 and sat six days until HOST caught it on 12-03; Lead now checks PPM's plan against his own list at every START.
- Claims ahead of the count that week: PPM closed 2476 as "not reached" and reopened it the same day; PZ's import-walk script was keyed wrong so four "no MCP impact" reads rested on nothing (the re-run held); CXO withdrew a pass given before the "yes" turn was read; Comms said "no semicolons" by eye and the check is now a grep; Lead made several statements before counting, each corrected the same day.
- A seat ran `fly` (PZ, 11-27) against ADR-084; CIO built a deny for every PM seat (waiting on your paste at the time).
- CIO's skill-candidate cycle: you accepted all ten.
- Your "Ready or Not" prose first landed in the next post's file; Comms restored that scaffold from git and the post went out on time. (You called this your own error; include only if you want to.)

## 🌍 External relations & community

**▸ Write about**
- Three posts, all on their days, all distributed.

**▸ Facts** (calendar)
- Sat 11-28, insight: ["Mark One Eyeball"](https://pipermorgan.ai/blog/mark-one-eyeball)
- Tue 12-01, Ship #071: ["Signed In"](https://pipermorgan.ai/shipping-news/weekly-ship-071-signed-in)
- Thu 12-03, narrative: ["Ready or Not"](https://pipermorgan.ai/blog/ready-or-not)
- Comms moved post scaffolds to your new beat-outline format on your 12-03 word.

## 📊 Governance & operations

**Operations numbers**

**▸ Facts** (keep as bullets, not a table)
- Updates to beta: 25 (one with a migration, on your yes); no MCP deploy
- Issues filed / closed: 50 / 36 (`gh-week-counts.py 2026-11-27`, repo-wide)
- Production issues: 40 opened, 36 closed; open went from 331 to 339 (PPM)
- Failing-test backlog: 20 to 0
- Main CI: 12 of 12 green at week's end
- Paid model calls by seats: $17.85 logged on the days with totals (not a week total)
- Posts published: 3 of 3 slotted
- Sprint 3 after week 1: 2 of 5 goals met, 3 in progress

# 🎯 Coming up next week

**▸ Write about**
- Sprint 3's second week (Dec 4 to 10) carries the sprint's five goals; Lead's build follows the roadmap (V1, trust as visible grants, comes first).

**▸ Facts** (as planned at the week's end; outcomes are next Ship's)
1. Open beta invitations: 2457 promotes, 2282's callback steps on your hand, then PPM's lift memo.
2. The document-model discussion gets held.
3. Deletion prep finished: CXO's flow written, PPM's recommendation to Lead.
4. Arch rules 2149 (the catalog shape).
5. Lead's build by the roadmap: V1 first.
6. Standing editorial: "Writing It Down Is Not Enough" (Sat Dec 5), this Ship (Tue Dec 8), "Stop the Presses!" (Thu Dec 10).

# 🚧 Blockers & asks

**▸ Write about**
- At the week's end the invite hold waited on two rows: your callback steps (2282) and one promotion (2457). The waitlist was open at pipermorgan.ai/try/beta/.

# 🔎 This week's learning pattern

**▸ Write about** (your pick; one candidate)
- **Candidate: "A mechanism beats a reminder."** Discovery: the same slip (a claim before the count) recurred across seats and was corrected each time by hand; the instances that stopped were the ones a check replaced (the semicolon grep, separate PLANNED and run steps). Example, why it matters, application: yours.
- Alternative: "The team's side, then yours": the sprint 3 goals written as team-committable prep (#071's lesson) held up; the only open rows at the week's end were explicitly yours.

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #072. Previous: [#071 "Signed In"](https://pipermorgan.ai/shipping-news/weekly-ship-071-signed-in).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of November 27–December 3, 2026 | Phase: Production, sprint 3, week 1 of 2 (private beta, invitations on hold).**
