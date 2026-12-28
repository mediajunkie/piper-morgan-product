---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #075: Set the Bar First

*December 18–24, 2026*

This week I realized that even agents need a holiday schedule. We had loaded up a "normal" two-week sprint without reckoning with my own relaxed schedule and reluctance to sit at my laptop or even be glued to notifications and other interactions with my projects and processes that require my attention.

The Piper Morgan agent team nonetheless closed 28 of 38 issues, with this progress against the sprint goals:

- **Met:** the first cohort of testers is in and supported.
- **Met:** projects and documents implementations planned
- **Partly met:** the outside review's fixes, 11 of 15.
- **In process:** the process stretch goal: The checks are in place, but the wider rate of corrections (3.6 per 100) isn't falling yet.
- **Converted to a rule:** Piper must exhibit the same behavior on Anthropic and OpenAI. No account on OpenAI hit a gap, so there is nothing to score yet.
- **Allowed to slide:** User data export. I approved moving this to a forthcoming sprint. It's rather low priority with such a small population of active beta testers at this point and nobody specifically requesting the feature.

# 🚀 Shipped this week

## ⚙️ Engineering & architecture

The beta was updated 45 times this week (as compared with 29 updated builds the week before). At the end of the week, the first release with support for people hosting their own copy of the beta (v0.9.0.1) was ready for release and "on deck."

Ongoing work on optimizing (shrinking) the chat model and moving to a single event loop continues.

The team is still opening more issues than we close. I see this as information, running ahead of human beta testers. As long as we are not spinning in place but revealing actual gaps and adding them to the roadmap against other priorities, the process is working as I expect.

## 🎯 Product & experience

Most of the work was focused on supporting a common daily need: the to-do list. Here's what a person can do at the end of this week that they couldn't the week before:

- **See when things are due.** "Show my to-dos" prints each due date (2794), and the date info survives when Piper has to ask which project first to clarify.
- **Have Piper act on the right item.** Pick by number, by name, or by plain-language reference (such as "the overdue one"), to delete, complete or clear a to-do. (In that example, if no to-do is overdue, Piper will say so.)
- **Have a chance to confirm an action with multiple changes.** "Mark them done" gets a "yes or no" first (before, it could complete a whole list without verifying first).
- **Ask "What can you do?"** and hear about the to-do and reminder capabilities.
- **Set a spending limit** on your own key, and have Piper tell you if you hit it.
- **Sign in by email** as an alternative to signing in with your username.
- **Have Piper remember which project you're discussing.** "Show me the todos in the Launch project" no longer asks which project.
- **Keep your words out of Piper Morgan's logs.** Error logging no longer includes what you typed in the chat.
- **Read privacy commitments and terms of service on the pipermorgan.ai website that match the product's current functionality (and Google Analytics is turned off until an opt-in banner for site visitors goes live).

Some issues found in agent-run testing this week:
- The request "tomorrow, add a to-do to buy milk" adds nothing
- On OpenAI, Piper can still call a partial list complete (as distinct from how Anthropic handles it).
- The CXO closed 24 UX issues, which is great, but 69 remain open..

## 🔬 Methodology & process innovation

[Exec, please write up or ask CIO to write up a brief draft of this section for me to revise.]

**▸ Write about**
- The theme's home section: how a test with the pass mark set first runs in practice.
- What it cost to be told no: a lot of failed tries, a few dollars, and no arguments.
- The change of direction it led to: rewording a prompt stopped paying off, so the team stopped rewording.

**▸ Facts**
- On Tuesday 12-22 alone, six tests missed their pass marks. None of the six changes went live as tested (omnibus 12-22).
- **The near miss** (12-22): a new wording fixed its target 6 times out of 6, where the live version managed 0. It also slipped on one neighboring request, 5 of 6 against a mark of 6 of 6. It didn't ship. Asking for more tries on just that row was refused, because that would be setting the mark after seeing the result (Arch, decisions.log 12-22 08:48).
- **The tie** (12-19 to 12-21): two wordings for the spending-limit reply each met three of four marks on OpenAI. A tie rule had been written down before the results, so it chose, and nobody debated it (Arch, decisions.log 12-19 20:58 and 12-21 10:54).
- **The mark can be wrong too** (12-23): Arch set one in the wrong place, where even the live version missed it. Arch said so, and restated it with a reason before the next run (decisions.log 12-23 11:55).
- After try upon try at helping Piper follow its own question, the team stopped rewording and brought you the question. You said yes on 12-24 to building and testing two small AI calls (2809, 2810) and to measuring what today's router misses (2811).
- Lead, Arch and CXO each named "bars set before a paid run" as the thing to keep.
- Two short methods were written down: read the check before you act on it, and a decision waiting on a person needs someone to actually ask them. The second came from sprint 5's plan, which sat "waiting for xian" from 12-07 until Exec asked on 12-24.

## 🌍 External relations & community

The team ran the three scheduled pieces this week and announced a more relaxed holiday publishing scheduled, as much to give me some time off as to give you readers a break.

- Saturday, Dec 19: [It's Not a Plan If You Don't Read It First](https://pipermorgan.ai/blog/its-not-a-plan-if-you-dont-read-it-first/), insight
- Tuesday, Dec 22: [Weekly Ship #074: Root Causes](https://pipermorgan.ai/shipping-news/weekly-ship-074-root-causes/)
- Thursday, Dec 24: [Second Opinions](https://pipermorgan.ai/blog/second-opinions/), narrative

## 📊 Governance & operations

I found myself restating the meaning and intent of the version numbering system frequently enough that I looked for a way to get it "written in stone" for the team. For the record:

- 0.8.x = alpha (started when the Alpha milestone was complete)
- 0.9.x beta (started when the MVP milestone was complete)
- 0.9.0.x private beta
- (0.9.0.1 self-hosting supported)
- 0.9.1.x public beta
- 1.0.0 the first production release (when the Production milestone is complete), the public launch

Not necessarily clarified with the team before writing up this Ship but I also have this mental model for releases after the 1.0 public "launch":

- 1.0.0.x fast follow release
- 1.0.x dot release with significant changes
- 1.x update to functionality
- 2.0 theoretical major change, upgrade or pivot for the entire project

We moved issues out of the Production milestone, deeming them not needed until after the 1.0 release.

All beta testers on the waiting list were invited in (the waiting list remains open at pipermorgan.ai/try).

The terms of service are ready for a legal review, although I do not yet have a lawyer lined up (or budgeted for) and would welcome support with that if anyone is inclined to offer some.

**▸ Metrics**
- **Sprint 4:** 28 of 38 closed
- **Updates to beta:** 45 (74 over the two-week sprint)
- **Issues filed / closed:** 126 / 71 (Production 118 / 65)
- **UX issues closed:** 24
- **Paid model calls:** $34.48 Anthropic, $5.51 OpenAI

# 🎯 Coming up next week

Next week sprint 5 starts, but we are also still in holiday cocooning time, with the solstice only just past and the new calendar year not yet begun.

Here are the planned goals:

1. Fix the faults testers hit on beta. (Two identified ones were fixed before the sprint began.)
2. Document support, the first two parts: one record for every upload and saved output, then document deletion.
3. Narrower permissions for the agents [, and an inventory of the phone and tablet screens. <= Exec: how is this part related to the first]
4. A test of newer local LLMs to see if some of Piper Morgan's functionality can be run on its own server instead of relying on an API call to a consumer frontier-modelp provider. The first tests are to see if prompting improvements can close the initial clear quality gap.

# 🚧 Blockers & asks

- My availability remains the biggest blocker on the team, holding up approval and setup of the private mail repo for about a week), the prompting discussion for about three days), and a renewal of OpenAI credits for one day.
- Discovering 118 new Production issues on top of a 38-item sprint would challenge any team, but this was partly due to the spike involved with addressing faults discovered by an external tester. This is also why we pushed back some of the big planned refactors.
- As noted above, I need legal support to review the draft terms of service.

# 🔎 This week's learning pattern: A test can pass and still miss

[Exec, please also write up or ask CIO to write up a brief draft of this section in the usual format, for me to revise.]

**▸ The five parts, with facts** (your pick, 12-25; "Set the Bar First" stays in the opening and the methodology section)
- **Discovery:** A test that supplies its own answer can't show you whether the real system would have given it.
- **Example from this week:**
  - "Add a todo: tomorrow call mom" saved "call mom" and silently dropped the date (2524). The fix had every unit test passing when it went to beta on Friday 12-18.
  - Web then tried five requests on the live app with the date at the end. All five kept every word, and all five showed "No due date". A sixth, with the date first, worked.
  - The tests had handed the code a due date. In real use, the step before it (the router, which works out what you're asking for) almost never sent one: only when the date came first, and only on Anthropic.
  - Lead owned the miss within minutes, then measured the router itself, which took 72 short calls and cost about 15 cents.
  - It closed that day with a smaller promise: a date typed first is saved as a due date, and a date typed last stays in the title, so no word is lost.
- **Why it matters:** every check was green, and a person would still have lost the date. Only trying it on the live app showed that.
- **Application beyond this week:**
  - When a test feeds in a value, ask who supplies it in real life, then check that they really do.
  - Before calling something done, try it the way a person would and read the whole reply.
  - A close cousin (12-24): CIO broke working code on purpose, six different ways in one day, and the tests still passed each time. They couldn't tell right from wrong.
- **Related patterns:** #074's "A hook inherits from its parent" (the danger wasn't visible in the code under review), and #070's "The second reader catches what the first one missed".

---

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #075. Previous: [#074 "Root Causes"](https://pipermorgan.ai/shipping-news/weekly-ship-074-root-causes/).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of December 18–24, 2026 | Phase: Production, sprint 4, week 2 of 2 (private beta, invitations open).**
