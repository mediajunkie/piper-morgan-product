---
image: 'ready-or-not-fix-the-floor-not-the-chandelier.jpg'
alt: 'A theater director points to a loose floorboard as one luminous AI stagehand repairs it and another proudly presents an ornate chandelier on a trolley.'
caption: '"The chandelier can wait!"'
---

# Ready or Not

*October 20–31, 2026*

With the end of October approaching, I really didn't want to postpone the beta date again. I mean, if I had to, I definitely *would*, but I'd rather not have to, and I was pulling out all the stops: driving the agent team to stay on target, and doing my best not to block things.

On October 20 I realized the two-deploys-a-day cap in our promotion rules made no sense at this stage, and I dropped it, instead prescribing "a readiness based process and no limit to number of deploys per se."

That same day, I was still allowing new issues onto the must-close list, in this case a mouthful called "[UX] Calendar settings 'Refresh List' on an unconnected calendar shows the signed-out modal while the session is valid."

The team closed that one the same day. Our target date to complete the Minimum Valuable Product (MVP) milestone, and move from alpha to beta, was October 30, my birthday.

# What got added to the pile

Over the next three days I admitted a few more issues to our beta blockers list:

* When the production database died inside a running machine and nothing restarted it or raised an alert for over four hours, I ruled it a must-close, and the fix became an outside restarter.
* A fix for GitHub queries that reported success when they had failed, tests that affirmed the false success, and responses claiming "0 issues closed" for the week when the repo showed 19.
* Stopping Piper from interpreting questions referring to "this document" with no document in the chat as a request for repo metrics.
* Correcting a GitHub answer that tangled up the user's calendar events with their repo.
* Making sure a setting doesn't claim "Calendar Connected" when the user has not actually checked the box giving permission to access their Google calendar.

Every addition but one involved the product telling the user something false about their own work or their account. The exception was as mundane as a database outage.

One other must-close issue, already on the pile, would provide in-app feedback for future beta testers.

By the evening of October 23 the list was down to three open issues, none of which were rated a must-close.

# What didn't make the cut

I resisted anything that seemed overbuilt, or that would only be needed for a production release or later (a fast-follow, a dot release, a possible future enterprise milestone).

I wrote to the agent team, "I'm the only human dedicated to this project. It's one thing to design an eventual plan suitable for a product in production with user numbers in the two to three digits or higher, but to require that now, in alpha, with only me here is a recipe for work stoppage."

# Stuff I found testing

In the home stretch I finally had time to focus on manual testing, and I started finding issues that had to be triaged. Did they really need to be handled to hit our goal?

With two days left in the milestone (unless I had to reschedule the deadline once again), the question was whether to rack up a bunch of new must-close issues, or track them and add them to the next milestone.

For example, Piper ignored the word "two" in the phrase "last two new issues." I could tell this sort of error (and the confabulation that came with it) would require more than patching, and I ruled that it needed to be "diagnosed and prioritized in the private beta sprint."

By this I meant the early phase of the production milestone where we'd allow people into the private beta by invitation but not yet make the beta publicly available.

On October 29, the day before the deadline, the issue list wavered, going up from three to four issues and then back down to two.

A few issues were partly complete, with other parts not needed for this milestone yet. In each case I ruled we split the issues so we could close the one in the MVP milestone and track the remainder in the subsequent Production milestone.

One issue I wasn't willing to let slide was a scenario where Piper writes an issue in the incorrect repo. I insisted that Piper should "ask which repo if none is specified yet."

# Hitting the 0.9 mark

On October 30 we were still finding issues, including a situation in which an action could affect the data of the wrong user. I ruled we needed to re-check it on a freshly promoted build before the first beta invitation, rather than invite beta users onto the final alpha build.

I reminded the team that the beta should have basic functionality working but is not guaranteed to be bug-free, and that in fact we would be sharing all the known issues with beta testers, if only to save them the trouble of encountering those problems cold or wasting time reporting them.

The team set up a label to track fixes that are on main but not yet on the served build.

We closed the MVP milestone that afternoon (and there was much rejoicing). The next day we named the new release: "officially 0.9.0.0 (tag v0.9.0.0), and conversationally 0.9." The alpha versions had all been 0.8.x, and when we close the Production milestone we will finally get to the 1.0 version of Piper Morgan.

# Into the beta

It took another day and more to get the beta program started properly, but the wave of relief I felt when the 11-month alpha testing period ended with the MVP milestone made for a happy birthday indeed. Getting there pushed the team to its limits.

---

*Next on Building Piper Morgan: "Writing It Down Is Not Enough," in which the agent team realizes that logging a decision is not the same as telling whoever needs to abide by it.*

*Have you hit any big milestones lately, with or without agentic assistance? If so, congratulations! What tough calls did you have to make to get there?*
