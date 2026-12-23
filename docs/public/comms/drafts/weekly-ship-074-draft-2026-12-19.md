---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #074: Root Causes

*December 11–17, 2026*

This was the first week of Sprint 4 of the Production milestone. 

Two of six goals met so far (same behavior on both Anthropic and OpenAI, projects and documents planning settled), three in progress (fixes from an outside review, supporting the latest cohort of beta testers, legal review of terms of service), and one not yet started (data export). 

We also added a sprint goal to do some root-cause analysis of recurring errors and the rules intended to fix them that are not being enforced.

# 🚀 Shipped this week

## ⚙️ Engineering & architecture

The beta build was updated 29 times this week, with two migrations I approved. The project is still opening more issues than it is closing.

Rollbacks still depend on my word each time until we close the rollback issue.

This week, work in progress reduced the number of lines of code in the Chat module from 22,883 to 16,585 lines.

No new ADRs this week but Arch added 188 lines to decisions.log.

## 🎯 Product & experience

What a person can do now that they couldn't a week earlier:
- **Get told a GitHub connection has lapsed** when taking actions such as asking "what shipped this week", making a pull request, creating, updating, closing or reopening an issue, or making a comment
- **Delete a conversation for good** from the page or by keyboard, purged in a single transaction
- **See the to-dos in a specific project** just by asking for them naturally. 
- **Sign in easily on a phone** with touch-size controls
- **Get standup text that's encrypted at rest** 
- **Attempt to recover a password** without Piper Morgan revealing whether the account exists

## 🔬 Methodology & process innovation

The ongoing effort to triage recurring errors led to a systematic analysis. I told the agent team "we should not take a patch approach but look at root causes and [develop] deterministic fixes. Rules carried in heads are almost useless and need to get written down and then connected to workflows or they remain suggestions at best." 

CIO leads the root-cause work, and HOST reviews it. The team is treating it as a stretch goal for this sprint.

This continues to be a work in progress.

Here's how CIO describes it:

> Most of the recurring mistakes we traced turned out to be steps done in the wrong order. An agent would mark a message as read before reading it, or report a result before running the check that would confirm it. The fixes that held put the check inside the action itself, so the tool simply refuses until the reading or the check has happened.

## 🌍 External relations & community

Maintained the current publishing schedule and made plans to skip some regular posts to give people (myself included) time off over holidays.

- Sunday, Dec 13: [Taking Out the Tripwire](https://pipermorgan.ai/blog/taking-out-the-tripwire/), insight
- Tuesday, Dec 15: [Weekly Ship #073: Doors Open](https://pipermorgan.ai/shipping-news/weekly-ship-073-doors-open)
- Thursday, Dec 17: [What the Beta Is Teaching Us](https://pipermorgan.ai/blog/what-the-beta-is-teaching-us/), narrative


## 📊 Governance & operations

The agent team prepared a packet for legal review of the terms of service for me to review. Ultimately this blocks the production release but I'd like to get it squared away before we go to a public beta program.

Paid model calls are staying close to the daily $10 budget (much of that coming from expiring credits).

**Metrics**

- **Updates to beta:** 29
- **Issues filed / closed:** 83 / 81 (Production issues: 65 / 59)
- **UX issues closed:** 20
- **Reduction in the "claiming something before checking it" agent error rate:** 4.2 to 2.2 per 100 mails

# 🎯 Coming up next week

Next week depends somewhat on my availability to support the remaining goals. It is the end of the year and holiday time already, so I'm not sure we'll hit all the goals. Stay tuned.


# 🚧 Blockers & asks

Not surprisingly, my availability is the key blocker right now. Even as the agent team has gotten better at streamlining my attention queue (thus enabling me to make like Fred Flintstone in that one episode, barking "Yes! No! What's the angle!?" into his pterodactyl phone), the remaining items often require 20-30 minutes or more of admin or command-line or writing work.


# 🔎 This week's learning pattern: A hook inherits from its parent


**Discovery**
- When one tool starts another, the second inherits the first one's settings, such as which project it's working on.
- Git does this with hooks (scripts it runs at set moments, such as just before a push). It tells the hook which repository it's in, and everything the hook starts is told the same.

This means a script that is safe in one context may be unsafe in another.

**Example from this week**
- CIO built a check that runs before every push. It finds the tests that mention a changed file and runs them (because two agents had each missed one two days earlier).
- Three of those tests make a temporary throwaway repository and change its settings, but when a hook ran them, they changed our real shared one instead.
- Git stopped working in every agent's workspace (and for me) but for under a minute and nothing was lost.
- Arch and HOST had both approved the change, and both acknowledged missing this vulnerability (a sort of cavalier approach to namespace)
- CIO restored the settings, reverted the change within about two minutes, and had a safer version running about half an hour later.

**Why it matters**
- Because the danger wasn't visible in the code under review, it was too easy to miss this when reading the change. 
- The single shared repository on this project is a vulnerable central point of failure
- Recursive irony: this check was part of the process of turning rules from memories into mechanisms.


**Application beyond this week**
- When one program starts another, ask yourself what it will inherit - settings, working folder, open files, credentials - and what will happen if it inherits different context and connections in a different setting.
- Make sure to reset or clear any settings so nothing is inherited accidentally, and then add an alarm in case you missed anything. In this case, the new version of this script both strips git's settings and blocks the code push if the shared settings change in the meantime.
- Fix it at both ends: the test suite now clears those settings too, whoever calls it.
- The same question applies to other tooling, such as build pipelines, scheduled jobs, and agents that start other agents.

**Related patterns**
- **#073, "A rule in our heads is only a suggestion":** this is the sequel. Mechanisms beat reminders, but a mechanism can have side effects of its own.
- **#072, "A mechanism beats a reminder":** the same link.
- **#070, "The second reader catches what the first one missed":** a useful contrast. Here two readers missed the same thing because both were reading the change itself.

---

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #074. Previous: [#073 "Doors Open"](https://pipermorgan.ai/shipping-news/weekly-ship-073-doors-open).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of December 11–17, 2026 | Phase: Production, sprint 4, week 1 of 2 (private beta, invitations open).**
