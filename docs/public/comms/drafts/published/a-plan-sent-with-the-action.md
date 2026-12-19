---
image: 'a-plan-sent-with-the-action-three-styles-one-shaved-stripe.jpg'
alt: 'A smiling, translucent AI barber offers a startled customer a choice of three hairstyles while already shaving a wide stripe down the middle of his long, wavy hair.'
caption: '"I suggest option two!"'
---

# It's Not a Plan If You Don't Read It First

*November 28–29, 2026*

Testing Piper Morgan requires using my own Anthropic and OpenAI accounts' APIs, which has a cost associated with it. Today, much of the cost is covered by credits (as long as I stay on budget), but there's no guarantee those economics will hold.

For these reasons, when my agents run paid tests (tests that cost my accounts money or credits), every test run starts with a `PLANNED` line that says what it will run, how many calls it will make, and what the test is expected to cost. The idea is that someone could read the plan and decide to stop the tests.

In late November an agent asked me to review and approve paid tests costing around $11. I said that was fine.

# Trying to stop a test

Soon afterward, my chief architect agent (Arch) rejected the approach behind a test that my lead developer agent (Lead) was planning to run. Lead sent along the `PLANNED` line *and* started the test run all in the same command.

At this same time, Arch's rejection already sat in Lead's inbox, thus far unread. Meanwhile, my lead product agent (PPM) indicated the test was not a priority and my chief of staff (Exec) ruled that the team needed to hold off on new paid runs, seeing that the total cost for tests that day was being reported at $20.67.

# Funny money

Lead only read those three messages after sending the results of the test, which cost $3.32, ending the day's test expenses at $23.99. They followed up by promising to check the inbox after writing the `PLANNED` line and before running a planned test, separating the action itself from the pre-checks.

The next morning the team ran the costs by me and I reassured the agents that "the paid figure is fine," told them we were still well within our credit budget, and lifted the hold on further testing. The new procedure came into play and every test run that day included a `PLANNED` line, a fresh check of the inbox, and an `ACTUAL` line after. That day topped out at $8.47, btw.

# Wait for the answer

There's a reason we don't appreciate it when someone knocks on a door they're already opening or signals a lane-change the moment they start cutting you off in traffic. Giving folks a heads-up implies you care about the response and you may change what you plan to do based on the response. Not waiting for a reply before acting reveals the check-in as theater, and a waste of time.

A plan that doesn't get read before being put into action isn't a real plan. Make sure you read the fine print before signing off on anything *and* make sure nothing is allowed until that approval comes first.

---

*Next on Building Piper Morgan: "Second Opinions," in which a fellow experimenter assesses my public repos using their own agent and sends us a bunch of useful feedback, including some security risks in our process (and we ready our terms of service for a legal review).*

*Have you ever asked for input, then taken action anyway, and later found out you should have waited? It's bad when a person does it, but it's downright perilous if you've set it up so your agents end up doing that. Where else might you be following a process designed to put a check on something that just gets a rubber-stamp no matter what? It may be time to do a quick review!*
