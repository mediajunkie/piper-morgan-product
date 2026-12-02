---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #071: Signed In

*November 20–26, 2026*

The agent team completed the second week of the first two-week sprint of the Production phase, falling short on half of our goals and both of the sprint's scored targets, given that so many depended on me to review or complete them when I was not always free to do so.

One major new trend is that the agents are more actively testing the beta software itself and not just describing the code. We activated the recent architectural decision to provide agents the ability to sign into real accounts on Piper Morgan with their own credentials, thus able to read conversations with Piper the same way people do.

As it became clear we would miss goals, Exec asked me if we should stretch the sprint to complete them and I made it clear that I would rather we learned what was achievable in a two-week sprint, noting "Missed goals are not a shame but rather useful information to retro and feed into our sprint-planning acuity." Later I reiterated this, writing "The idea of a 'score' isn't as critical to me as us learning to define achievable goals."

I was really only able to sit for focused efforts on the first day of the sprint week (Friday, Nov 20) and then on Thanksgiving morning itself, the last day of the sprint.

Lesson: Write goals in terms of what the team can commit to (prep, plans, recommendations), not dependent on the outcome of my decisions or final review (don't let the boss's unavailability determine the success or failure of your goal, if you want to have any control over whether it's achievable). Sprint 3's goals are written that way.


# 🚀 Shipped this week

## ⚙️ Engineering & architecture

This week the team closed 45 issues (many closures enabled by this new ability to sign in and test directly instead of waiting for me), and the beta build was updated 22 times. And, for the first time, the MCP server was deployed without me. Lead closed about 34 issues and determined a router couldn't learn to parse project phrasings from a prompt, so those fixes went into code instead.

The ethics check is the latest system to read meaning now instead of just parsing substrings. CXO made four additions to a new v0.3 prompt tested with both Claude and OpenAI. On beta, 0 of 6 ordinary requests were declined. 

Arch logged about 100 decisions: Fixed refusal lines enforced by code checks, a new bar for the ethics boundary, and new rules for agent accounts. A review of the document-implementation roadmap found that as of now the uploaded-doc store and the document index never meet. Arch also caught and recorded four of its own mistakes, and a deeper review of the UX document model to ensure fidelity in our implementation in production is planned.

## 🎯 Product & experience

Here's what a user can do now that they couldn't on November 19:

- **Ask ordinary things without triggering an ethics refusal (false positive).** "Home page", "private repo" and "explicit" no longer trip the ethics check. A personal todo ("add renew passport to my personal list") is no longer refused as off-topic.
- **Tasks go to the project you name,** and "what's in my Launch project?" gets an answer drawn from the actual project.
- **Honesty about connection status.** "What integrations do I have?" gets an answer limited to only what beta offers. Requests to close or reopen an issue when GitHub is not yet connected trigger a reminder to "connect GitHub first" instead of generating an empty offer to do something that won't actually work.
- **Status replies read like answers,** not instructions to rephrase the question you just asked.
- **Plain language on refusals and errors:** improved language, a clean page instead of raw JSON, and popup "toast" alerts that clearly describe what failed.
- **GitHub stays connected past 8 hours.** Yes, that's a thing.
- **The Claude connector works on the first try** after a restart.
- **Use the new password rule,** just a length requirement: 15 characters to 72 bytes. Also, added a reset page, but still need to complete sign-up and change pages.
- **Run Piper Morgan on your own machine:** your stored key becomes your account's key and a second copy on one machine no longer takes over the first's data.

**What you can't do yet**
- Get an invitation. Still holding off due to the incomplete items from sprint two, but reopening the beta invitations is the top priority of sprint 3.

## 🔬 Methodology & process innovation

The team reported numerous small lapses, all of which were noticed and rectified and most of the time processes were amended as well. 

The new mail-only repo seems to be working well as nearly all mail has migrated to the v4 (1,743 messages this week on that system versus only 128 on the v3), and the time for an agent to read their inbox went from 55 seconds to 1.9!



## 🌍 External relations & community

We moved to the new publishing cadence this week, and also gave our readers the holiday off, publishing just two pieces:

- Sun 11-22, insight: ["Do I Have To?"](https://pipermorgan.ai/blog/do-i-have-to)
- Tue 11-24, Ship #070: ["No Workarounds"](https://pipermorgan.ai/shipping-news/weekly-ship-070-no-workarounds)

There was no narrative blog post this week.

## 📊 Governance & operations

**Operations numbers**

- Updates to beta: 22 (plus 1 MCP deploy)
- Signed-in reads on beta: the first week with any
- Issues filed / closed: 47 / 45
- Production issues: 41 closed, all completed. Open went from 329 to 331.
- Main CI: red on four days, 12 of 12 green since
- Paid model calls by seats: about $23.47 or more
- Posts published: 2 of 2 slotted
- Sprint 2 score (two weeks, 11-13 to 11-26): Paths 0 of 2, invite-hold P0s 0 of 3
- Product (PPM) ran the sprint 2 close and wrote the sprint 3 plan I ratified

# 🎯 Coming up next week

Sprint 3 runs for two weeks from Friday, November 27 to Thursday, December 10. Its focus is to lift the beta invite hold. 

1. **Open beta invitations** (top priority). Finish moving GitHub connections to Piper's own GitHub app, narrow the permissions it asks for, and settle on one beta web address.
2. **Both first-session paths work for a brand-new account.** A product manager with a GitHub repository can connect it and ask Piper about their issues. One without a repository can create a project in chat and add tasks to it.
3. **Push the completed work on main:** Close out unfinished business from sprint 2 and push to beta.
4. **Document model review prepared:** Arch and CXO to prepare a comparison of the existing code and roadmap with the MUX docs vision, with recommendations, ready for my review and discussion. 
5. Standing editorial goals: Publish "Mark One Eyeball" (Saturday, Nov 28), this Ship (Tuesday, December 1), and the next narrative blog post, "Ready or Not" (Thursday, December 3).

# 🚧 Blockers & asks

- Invitations are still on hold but we hope to lift the hold early in the sprint. The waitlist remains open at pipermorgan.ai/try/beta/

# 🔎 This week's learning pattern

Write a goal you can commit to

- **Discovery:** A goal whose outcome is someone else's decision can't be met by the team, however hard it works.
- **Example:** Sprint 2's goals could only be met with my supplying go-aheads, approval, and manual confirmations. Sprint 3 writes those goals as prep ("prep and recommendations ready for xian", not "review done").
- **Why it matters:** A missed goal should teach something about planning, not just record that the decision hadn't happened yet.
- **Application:** For each goal, ask if the individuals on the hook for the commitment are actually empowered to ensure the work is done as written. If not, recast it to something achievable without external dependencies.
- **Related:** I don't think we have other patterns of this ilk but the ethos permeates the project, where we don't try to hide failure or interpret mistakes as something to be ashamed of but view them as a rich source of information from which to learn and improve.

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #071. Previous: [#070 "No Workarounds"](https://pipermorgan.ai/shipping-news/weekly-ship-070-no-workarounds).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of November 20–26, 2026 | Phase: Production, sprint 2, week 2 of 2 (private beta, invitations on hold).**
