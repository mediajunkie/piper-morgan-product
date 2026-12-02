---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #071: Signed In

*November 20–26, 2026*

The agent team completed the second week of the first two-week sprint since the project began, falling short of a completing most of the goals, given that so many depended on me to review or complete them when I was not always free to do so.

One major new trend is that the agents are more actively testing the beta software itself and not just describing the code. We activate the recent architectural decision to provide agents the ability to sign into real accounts on Piper Morgan with their own credentials, thus able to read conversations with Piper the same way people do.

As it became clear we would miss goals Exec asked me if we should stretch the sprint to complete them and I made it clear that I would rather we learned what was achievable in a two-week sprint, noting "Missed goals are not a shame but rather useful information to retro and feed into our sprint-planning acuity." Later I reiterated this, writing "The idea of a 'score' isn't as critical to me as us learning to define achievable goals."

I was really only able to sit for focused efforts on the first day of the sprint week (Friday, Nov 20) and then on Thanksgiving morning itself, the last day of the sprint.

Lesson: Write goals in terms of what  the team can commit to (prep, plans, recommendations), not dependent on the outcome of my decisions or final review (don't let the boss's unavailability determine the success or failure of your goal, if you want to have any control over whether it's achievable). Sprint 3's goals are written that way.


# 🚀 Shipped this week

## ⚙️ Engineering & architecture

This week the team closed 45 issues (many closures enabled by this new ability to sign in and test directly instead of waiting for me), and the beta build was updated 22 times. We also deployed the new MCP. Lead closed about 34 issues and determined a router couldn't learn to parse project phrasings from a prompt, so those fixes went into code instead.

The ethics check is the latest system to read meaning now instead of just parsing substrings. CXO made four additions to a new v0.3 prompt tested with both Claude and OpenAI. On beta, 0 of 6 ordinary requests were declined. 

Arch logged about 100 decisions: Fixed refusal lines enforced by code checks, a new bar for the ethics boundary, and new rules for agent accounts. A review of the document-implementation roadmap found that as of now the uploaded-doc store and the document index never meet. Four corrections planned, along with a deeper review of the UX document model to ensure fidelity in our implementation in production.

## 🎯 Product & experience

Here's what a user can do now that they couldn't on November 19:

- **Ask ordinary things without triggering an ethics refusal (false positive).** "Home page", "private repo" and "explicit" no longer trip the ethics check. A personal todo ("add renew passport to my personal list") is no longer refused as off-topic.
- **Tasks go to the project you name,** and "what's in my Launch project?" gets an answer drawn from the actual the project.
- **Honesty about connection status.** "What integrations do I have?" gets an answer limited to only what beta offers). Requests to close or reopen an issue when GitHub is not yet connected trigger a reminder to "connect GitHub first" instead of generating an empty offer to do something that won't actuall work.
- **Status replies read like answers,** not instructions to rephrase the question you just asked.
- **Plain language on refusals and errors:** improved language, a clean page instead of raw JSON, and popup "toast" alerts that clearly describe what failed.
- **GitHub stays connected past 8 hours.** Yes, that's a thin.
- **The Claude connector works on the first try** after a restart.
- **Use the new password rule,** just a length requirement: 15 characters to 72 bytes. Also, added a rest page, but still need to complete sign-up and change pages.
- **Host the Piper Morgan beta on a local device:** your stored key becomes your account's key and a second copy on one machine no longer takes over the first's data.

**▸ Facts: what you can't do yet**
- Get an invitation. Still holding off due to the incomplete items from sprint two, but reopening the beta invitations is the top priority of sprint 3.

## 🔬 Methodology & process innovation

**▸ Write about:** what went wrong and the patterns in it, plus the mail move.

**▸ Facts:**
- **A step for a person must name what is there** (methodology-59, new). Exec's card said the seat's email was in the credential file, and it isn't. A password ended up in a command and was rotated. CIO filed three instances from two seats in one sitting.
- **A deferral that names another seat needs the ask to exist** (PPM). Path B: see the score above. It may have cost sprint 2 one path.
- **Plan figures from memory:** the OpenAI price for the ethics run was unchecked, and the spend cap refused every call ($0 spent). Lead added sourced price rows. Banked for the 12-29 audit.
- **Acks are claims.** Web acked three tasks "done" that weren't, and HOST tried to ack a whole inbox in one loop (refused). Both corrected.
- **The clock rule held.** CIO, HOST and PPM each had an estimated time refused or caught before commit.
- **Mail v4 is the only in-repo seat mail:** 1,743 messages on v4 against 128 on v3, and an inbox read went from 55 s to 1.9 s. Also PP-004 and a live settings reload, which saved a restart (CIO).
- **Trust (HOST):** custody reads on every landing, the password exposure opened and closed, and a note that OpenAI's priced models are flagged deprecated.

## 🌍 External relations & community

**▸ Write about:** two posts, both your prose, and the Saturday insight running a day late.

This week we published:

- Sun 11-22, insight: ["Do I Have To?"](https://pipermorgan.ai/blog/do-i-have-to)
- Tue 11-24, Ship #070: ["No Workarounds"](https://pipermorgan.ai/shipping-news/weekly-ship-070-no-workarounds)

**▸ Hero image: no narrative post ran in this window** (no Thursday 11-26 slot, your 11-17 word), so the usual pick has nothing to choose from. Options: run without a hero, or use the insight's image, which breaks the narrative-only rule. Here it is, ready, if you want it:

[![A worker reaches for the first box in a backed-up conveyor line while three translucent agents wait with tools at their stations beyond a narrow gap.](https://pipermorgan.ai/assets/blog-images/do-i-have-to.webp)](https://pipermorgan.ai/blog/do-i-have-to)
*"You only have to do this once for every box!"*

**▸ Facts:**
- Both posts are distributed (calendar). Both URLs and the image URL returned 200 (curl, 11-27).
- *Do I Have To?*: the Sat 11-21 slot passed with no prose, and you ran it Sunday 11-22.
- The "Inviting Company In" footer was fixed live on the blog to point at "Do I Have To?" (11-22). The Medium copy is yours.
- **Docs:** omnibus logs for every day, each re-verified, plus ADR and pattern pages on the site.
- **Comms:** two posts reviewed and fact-checked, the release-note scaffold, and the "Ready or Not" scaffold for 12-03.

## 📊 Governance & operations

**▸ Write about:** the numbers. Spend is the first week with paid seat runs.

**Operations numbers**

- Updates to beta: 22 (plus 1 MCP deploy)
- Signed-in reads on beta: the first week with any
- Issues filed / closed: 47 / 45
- Production issues: 41 closed, all completed. Open went from 329 to 331.
- Main CI: red on four days (see Engineering), 12 of 12 green since
- Paid model calls by seats: about $23.47 or more
- Posts published: 2 of 2 slotted
- Sprint 2 score (two weeks, 11-13 to 11-26): Paths 0 of 2, invite-hold P0s 0 of 3

**▸ Facts:**
- 47 / 45: `scripts/gh-week-counts.py 2026-11-20`, repo-wide (Comms re-ran 11-27). The 41 Production closes are PPM's count.
- Spend is Lead's logged days: $14.19 (11-20), $1.30 (11-22), $4.43 (11-23), $3.55 (11-26). His 11-24 and 11-25 logs give no day total, so there's no week total. Every run had a PLANNED line first.
- **Product (PPM):** ran the sprint 2 close and wrote the sprint 3 plan you ratified (11-27 to 12-10).
- **Where the sources disagreed:** promotion counts on 11-22 and 11-24 differed by seat. The figure above is gh's.

# 🎯 Coming up next week

**▸ Write about:** sprint 3, Fri 11-27 to Thu 12-10, ratified. The schedule is now fixed: two weeks, Friday to Thursday, until you say otherwise (11-26). Its focus is to lift the invite hold and serve Paths A and B on a fresh account. Same score as sprint 2.

**▸ Facts: the week's goals as proposed in the review** (confirm or trim)
1. **Open beta invitations** (top priority, your 11-27 word). Finish the GitHub move: Step G (a) and its seat check, the App's remaining rows, the permission scope, and the single beta address. Then PPM's invite-lift memo goes to you for a decision.
2. **Paths A and B served on a fresh account.**
3. **Serve what's on main:** the greeting skip and the ethics switch, the remaining password pages, the document index row, and the close and reopen turns.
4. **Document model review prepared:** Arch and CXO have the comparison of the map with the MUX docs vision, with recommendations, ready for your session. It's written as what the team can commit to.
- Editorial (standing): "Mark One Eyeball" (Sat 11-28), this Ship (Tue 12-01), "Ready or Not" (Thu 12-03).

**▸ Facts: since Thursday** (after the window, so mention only as "since")
- Path A served on beta 11-27, so sprint 3 is at Paths 1 of 2 (Exec).
- Path B's project turn was served, and its issue closed 11-27 at 06:33 (#2411).
- The GitHub-move sitting is under way 11-27 ("we can finish the github move today").
- "Add a task to my Launch project" now reaches the todo route every time on main (#2425, closed 11-27 15:02 PT). Comms has not read a served check.
- GitHub connect no longer asks for the classic full-access `repo` scope: Piper connects only through its published GitHub App, and an install without the App offers a fine-grained token (#2261, closed 11-27 16:56 PT; served on beta per Web, on the closing comment). That is 1 of the 3 invite-hold P0s closed; #2282 and #2342 are open (Comms, `gh issue view`, 11-30 `12:20`). Invitations stay on hold.
- Integrations page: Test All now tests only the services the beta offers, so it no longer fails while each card passes (#2475, closed 11-28 09:52 PT; served on beta `80bae5d9df` per its closing comment). The general setup checklist names only what the beta offers: GitHub and Google Calendar, no Slack, no PIPER.md step (#2479, closed 11-28 15:51 PT; served on beta `5b97938242` per its closing comment).

# 🚧 Blockers & asks

**▸ Facts:**
- Invitations are still on hold.
- What's left on you is small and one-time: Step G (a) (the seat connector at claude.ai), the alpha callbacks, the zero-install pick, your own GitHub reconnect, and, at the Ending, removing `seat-github-1`'s key.
- Your rule (11-27): your hands are a last resort, and the steps you do are made as easy as possible.
- Wait-list line, as in #070: pipermorgan.ai/try/beta/

# 🔎 This week's learning pattern

**▸ Pick one.** Candidates from the review's patterns:

## Candidate A: Write the goal you can commit to

- **Discovery:** a goal whose outcome is someone else's decision can't be met by the team, however hard it works.
- **Example:** sprint 2's score sat behind your go-ahead and your hands. Sprint 3 writes those goals as prep ("prep and recommendations ready for xian", not "review done").
- **Why it matters:** a missed goal should teach something about planning, not just record that the decision hadn't happened yet.
- **Application:** for each goal, ask whose action finishes it. If it isn't the team's, write the team's part.
- **Related:** your 11-20 word on missed goals. (#070's pattern was "The second reader catches what the first one missed", which is no close match.)

## Candidate B: A deferral needs the ask to exist

- **Discovery:** "waiting on Web" is only true once Web has been asked.
- **Example:** Path B was buildable from about 19:00 on 11-26 and wasn't asked of Web until 21:36.
- **Why it matters:** an unasked deferral looks like a blocker and costs a whole path.
- **Application:** when a deferral names another seat, send the ask in the same turn.
- **Related:** "Acks are claims" (this week).

## Candidate C: A step for a person names what is there

- **Discovery:** a step written for a human must describe what they will actually see.
- **Example:** the card that said the email was in the credential file, and the password that had to be rotated.
- **Why it matters:** a wrong step on your hands costs a sitting, or a secret.
- **Application:** before a step goes to you, someone checks it against what's there.
- **Related:** methodology-59.

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #071. Previous: [#070 "No Workarounds"](https://pipermorgan.ai/shipping-news/weekly-ship-070-no-workarounds).

*P.S. {yours}*

*P.P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of November 20–26, 2026 | Phase: Production, sprint 2, week 2 of 2 (private beta, invitations on hold).**
