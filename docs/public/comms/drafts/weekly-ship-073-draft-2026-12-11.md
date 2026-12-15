---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #073: Doors Open

*December 4–10, 2026*

The team met all five goals in sprint 3 of the Production milestone, and even two more goals added in the second week of the sprint. We lifted the hold on beta invitations and sent out signup codes to six people on the waiting list, along with an update for our existing testers.

We also managed to plan sprint 4 before it started.

# 🚀 Shipped this week

## ⚙️ Engineering & architecture

The beta was updated 27 times this week, with three data migrations.

We also had a review of the project's repos from an outside expert that included a few security holes. The team addressed all its Major findings within two days, and two potential holes in the boundaries between accounts were closed.

## 🎯 Product & experience

Here's what a user can do now that they couldn't a week ago:

- **Get in on the beta:** invited testers can sign up again (hold lifted 12-05).
- **See and change what Piper may do for you**. With a few remaining exceptions, Piper always asks first now. (One that week: deleting a to-do by its number could skip the question. That was fixed on 12-14.)
- **Trust that Piper works only with their own LLM key**. The server no longer has its own LLM key for any purpose.
- **Give Piper a long file** and understand how much of it Piper has read. Piper reads it in pieces, says how much it covered ("I read the first 8 of 34 parts"), answers a fact from a named file, no longer shows "Parsing Error", and says "Still working" after 8 seconds so you'll know it hasn't frozen.
- **Link and unlink a GitHub repository from a project directly in a chat.** Piper will confirm both and you can say no to cancel the procedure.
- **Get asked for approval before Piper jumps to a conclusion**. Piper now checks with you first before acting on a request that only partially matches a to-do item.
- **Set a daily spending limit on your own LLM key**. Piper makes it clear now when you've hit the limit, instead of just failing.
- **Reach the sign-in, reset and setup pages on a phone**. (I hadn't yet tested this on my own phone by the week's end.)
- **Stop seeing incomplete screens**. Advanced Settings, Insights and Work Items pages are now all hidden for a non-admin.
- **Read entire blog posts in the archive.** 151 imported blog posts that showed only their first section now serve in full.
- **Host the Piper Morgan beta locally**: The self-hosting guide ran end to end on a clean Linux machine, and now includes a report from that run. (Mac and Windows environments are still untested.)

Here's what an admin can do now that they couldn't a week ago.
- **See a Usage page and a People page** with usage counts (and no conversation text) in the app.
- **See which blog post is next** on the compose page of the calendar admin for the website.

## 🔬 Methodology & process innovation

In an unusually persistent pattern, the most common problem reported across the agent fleet this week was once again making claims before acting that have to be corrected after the fact.

As I've noted before, most such errors are corrected almost immediately, but the "wobble" bothers me (it's a lot of wasted motion) and the ongoing presence of this issue tells me that whatever we've tried to do to fix it so far has been at best piecemeal and at worst not effective at all, except insofar as the agent team does tend to catch most errors after the fact through verification and cross-checking.

For example, CIO measured 65 same-day corrections in 1,542 mails, or about 4%.

Overcoming this friction will require some more in depth analysis to figure out which rules need to be made into code rather than suggestions. This may mean hooks, scripts, or other mechanisms but they need to be deterministic once the rule is proven.

CIO also built a roster check, a guard that stops any commit that would put a beta tester's name into our public repository. It checks against a one-way coded copy of the list, so the check itself never sees or prints a name. Just one agent manages the list and only they are authorized to read it. CIO also cleaned up old GitHub branches with me, reducing 255 remote branches to just 19. CIO also made a plan to move all the old agent mail to the private repo we now use for it.

## 🌍 External relations & community

We kept to the new publishing cadence.

- Sun 12-06, insight: ["Writing It Down Is Not Enough"](https://pipermorgan.ai/blog/writing-it-down-is-not-enough/)
- Tue 12-08, Ship #072: ["Almost Open"](https://pipermorgan.ai/shipping-news/weekly-ship-072-almost-open)
- Thu 12-10, narrative, published on its day through a usage stop: ["Stop the Presses!"](https://pipermorgan.ai/blog/stop-the-presses)


## 📊 Governance & operations

**Operations numbers**

- Updates to beta: 27, three with migrations. One MCP connector deploy.
- Issues filed / closed: 114 / 38 (we're still opening a lot more issues than we're closing)
- Production issues: 32 closed. The plan went from 349 to 401 open as the review's items and the lapses were placed.
- Main CI: 13 of 13 green at the week's end. Six red spells, each fixed the same day.
- Served chat turns on the agent test account: 152, all on Anthropic.

# 🎯 Coming up next week

Next week is the first week of sprint 4, with these sprint goals:

- **Finish the fixes from the outside review first:** a tested way to roll back a bad update, and the first steps of two code cleanups the reviewer asked for.
- **Support the testers we've invited:** fix two problems they can run into (signing in by email after setting a username, and creating a GitHub issue with a personal access token), and finish the spending limit on your own LLM key.
- **Start on exporting your data:** the first two steps toward letting you download knowledge Piper holds about you, in open formats. This is the first goal to slip if we need the room.
- **Get the Terms of Service ready for legal review** by Thursday.
- **Keep OpenAI on par with Anthropic:** we fix a difference as soon as someone using an OpenAI key runs into it.
- **Stretch goal:** turn our most-repeated rules into automatic checks, starting with agent mail (more on this below).

# 🚧 Blockers & asks

Testing the self-hosted beta on a Mac still waits for me to make the time. No other blockers.

# 🔎 This week's learning pattern: A rule in our heads is only a suggestion

Déjà vu. We're still trying to figure out how to solve that "claims ahead of the act" issue. So far the approach I have in mind is to inventory all the rules (and memories) accumulated and prioritize which ones to turn into hooks, scripts, or other mandatory bits of code.


**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #073. Previous: [#072 "Almost Open"](https://pipermorgan.ai/shipping-news/weekly-ship-072-almost-open).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of December 4–10, 2026 | Phase: Production, sprint 3, week 2 of 2 (private beta, invitations open).**
