---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #072: Almost Open

*November 27–December 3, 2026*

The team completed the first week of sprint 3 toward the Production milestone. The top priority of the sprint is to reopen beta invitations and invite the people on the waiting list.

By the end of the week, the agent team had done their part and the remaining steps were manual tasks waiting for me.

Two of the five sprint goals closed in the first week, with the other three in progress. Our lesson last week was "write goals the team can commit to" and so far it looks like we may have managed to do that this time.

# 🚀 Shipped this week

## ⚙️ Engineering & architecture

The team completed work on the GitHub infrastructure migration and retired the "classic connect" approach that automatically reached every repository. Connecting now goes through Piper's own published GitHub App only.

The backlog of 20 failing tests went to zero. 13 tests that could never fail were removed, and the gates were rebuilt so each one can actually fail.

The beta was updated 25 times this week.

Arch tracked about 200 rulings in decisions.log, including a new standing rule: deploy MCP only when beta has run every migration on main.

We also set it up so that on a self-hosted copy, the owner sets up the first account with no invite code, then invites others.

## 🎯 Product & experience

Here's what a user can do now that they couldn't on November 26:

- **Connect GitHub through the published App** only, choosing which repositories, with tokens that expire and refresh.
- **Upload a Word file and have Piper read it.** If Piper only covers part of a long file, it says so in the summary.
- **Make a project and add tasks** to it in chat.
- **Accept an offer** Piper just made, like opening the issue it just showed.
- **Rename an issue from chat** and see the new title read back.
- **See where a write will go** before it happens: when Piper has to settle which repository you meant, it shows the repository and the exact change together and waits. If it doesn't recognize the name, it asks. If you say no, it changes nothing.
- **Start a draft issue** with the topic in the same sentence: "draft an issue: login page fails on Safari."
- **Get honest answers about limits:** no more offers to create milestones or labels it can't make.
- **Edit your Piper persona** without changing how your messages are routed.

## 🔬 Methodology & process innovation

The weekly workstream review flagged a recurring pattern across the agent fleet: an agent makes a claim without checking it first, only to be caught by a cross-check from another agent after the fact and corrected. Given these errors were consistently caught in the same day and fixed, I asked, "Is this fine, or a sign it needs a systemic fix?" and Exec suggested that we do indeed need to implement a mechanism to require checking first, as this is one of those cases where just exhorting agents to be more careful will not work.

A simple example is that Comms scanned a draft for semicolons "by eye" (whatever that means) and missed one, so Comms now runs a grep command to be sure, rather than scanning.

## 🌍 External relations & community

I'm settling into this new three-posts-a-week schedule:

- Sat 11-28, insight: ["Mark One Eyeball"](https://pipermorgan.ai/blog/mark-one-eyeball)
- Tue 12-01, Ship #071: ["Signed In"](https://pipermorgan.ai/shipping-news/weekly-ship-071-signed-in)
- Thu 12-03, narrative: ["Ready or Not"](https://pipermorgan.ai/blog/ready-or-not)

I also asked for improvements to the blog scaffolds Comms develops for me, asking for an outline of beats I can write to. Comms updated the format the same day, ready for the next post I had queued up.

## 📊 Governance & operations

**Operations numbers**

- Updates to beta: 25 (one with a migration), no MCP deploy
- Issues filed / closed: 50 / 36
- Production issues: 40 opened, 36 closed (open went from 331 to 339)
- Failing-test backlog: 20 to 0
- Main CI: 12 of 12 green at week's end
- Paid model calls by seats: $17.85 logged on the days with totals (not a week total)

# 🎯 Coming up next week

Sprint 3 closes this coming week and I hope to complete the other three goals, with getting beta invitations out at the top of the list. Among them are an overdue discussion of the document model, how it's currently implemented, and a plan to close the gaps before we get to the 1.0 release.

# 🚧 Blockers & asks

At week's end I was still the blocker for beta invitations, but ready to do my part. (Update: the invitations went out on December 7.) The waitlist remains open at pipermorgan.ai/try/beta/ for anyone ready to help test Piper Morgan.

# 🔎 This week's learning pattern: A mechanism beats a reminder

This is not really a new learning but one I am still learning how and where to apply. In this case there were multiple relatively minor mistakes made by agents that were caught after the fact but could have been corrected on the first go.

In each case a reminder or some other written guidance existed and could eventually be consulted as a check, but this reminder did not prevent the initial error. In each case, a simple mechanism of one kind or another could ensure the error never happens and save the entire team time and energy.

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #072. Previous: [#071 "Signed In"](https://pipermorgan.ai/shipping-news/weekly-ship-071-signed-in).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of November 27–December 3, 2026 | Phase: Production, sprint 3, week 1 of 2 (private beta, invitations on hold).**
