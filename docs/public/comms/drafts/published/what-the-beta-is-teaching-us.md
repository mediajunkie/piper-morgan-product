---
image: 'what-the-beta-is-teaching-us-builders-test-their-first-roller-coaster.jpg'
alt: 'Three hard-hatted builders ride a roller coaster downhill. A human grips the safety bar in delighted terror while one translucent AI agent calmly takes notes and another peers anxiously ahead.'
caption: '"I''m learning a lot!"'
---

# What the Beta Is Teaching Us

*November 17 – December 3, 2026*

After a long, strange winding road, the beta opened October 31. Then new invitations were on hold from November 4 and it was another month before I lifted that hold. Most of the active testers on the beta, even now, are me and the agent team (not to take away from any of the beta testers who have ventured a toe in the water so far!).

But even without too many outside human eyes on the experience yet, I am already learning a lot.

# Unblocking the stream

I've known I was the bottleneck for some time now, so we've put processes in place so that the web-testing agent (Web) can check routine things without waiting for me. But for a few days starting on November 17, after two updates to the beta, no agent read a signed-in page and no tests that would require using API credits ran.

A setup step I'd planned for that Tuesday slipped to Friday. Once it ran, the paid tests began. But Web still couldn't sign in for two more days: a change we made Friday only took effect after an overlooked restart.

After that the beta was updated (or a build was "promoted" to beta, as the team likes to say) five times in one day, and the testing yielded ten new issues opened and six properly closed.

Enabling the agent to work with real pages moves much faster than trying to verify things by reading the code.

For example, the user experience agent (CXO) had proposed thirteen error messages for the setup flow, but the app instead delivered a single generic line it shows for any server error it hasn't been told how to explain. Seeing this on the real page made the problem plain to my lead developer agent (Lead) and led to a series of deeper investigations as each fix exposed the next layer of the problem (a sort of "ad hoc" application of the Five Whys ethos our process favors).

# Oddly productive on a holiday

The morning of Thanksgiving (November 26 this year) I found myself suddenly free of a lot of other busy work and priorities and was able to dedicate a few hours, on and off, to clearing a backlog of items on this project that had been waiting for my attention, the things that really only I can do with my own two hands.

Partway through this sitting the newly rebuilt GitHub connection successfully connected and passed a verification check, the first real end-to-end connect with this architecture.

I also locked down the cadence for our two-week sprints (based on our existing Friday-to-Thursday weeks), and decreed that Piper Morgan passwords would have only a length requirement (a 15-character minimum).

The next day I clarified upcoming priorities (invitations first, then finish the GitHub move) and by that evening we had closed the first of three items keeping beta invitations on hold (narrower GitHub access).

# Battening down the hatches

Testing found some more issues (a test connector that turned out to be signed in as me, for example) and it took a few more days to close the second of those three blockers, the move to Piper's own GitHub App, and until December 3 before we had a fix for two Piper accounts sharing one GitHub login.

At the end of this period, that just left consolidating on the beta address (beta.pipermorgan.ai) and ensuring that the legacy alpha address forwards to it. After we got that done, I would feel comfortable inviting the folks on the waiting list and updating the existing beta testers as to what we had learned so far.

# What we're learning so far

1. There is no substitute for looking at what the user is going to get: the real page, a real account, the actual prompt.
2. My hands set the pace for this project, so the team queues the work up for me to expedite when I have time to sit still.
3. Hosting a multi-tenant site requires a real commitment to data isolation, privacy, and security, and this matters more than any short-term deadline or goal.

In the next installment: what we've learned since the doors opened again. We have beta testers interested in evaluating Piper Morgan for team adoption and I don't know if I'm more overwhelmed by the fear of letting folks down or by my budding suspicion that what I've been working on here for the past year and a half might be getting closer to ready for prime time (seaworthy? street legal?) than I had allowed myself to believe.

More to come!

---

*Next on Building Piper Morgan: "It's Not a Plan If You Don't Read It First," in which a test run's plan goes out in the same breath as the run, and nobody gets a moment to say stop.*

*Where do you draw the line between fully automated tests, agents testing interfaces designed for people, and manual tests conducted by humans with their hands, eyes, and ears?*
