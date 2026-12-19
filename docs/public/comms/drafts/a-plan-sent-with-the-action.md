---
image: 'a-plan-sent-with-the-action-three-styles-one-shaved-stripe.jpg'
alt: 'A smiling, translucent AI barber offers a startled customer a choice of three hairstyles while already shaving a wide stripe down the middle of his long, wavy hair.'
caption: '"I suggest option two!"'
---

# It's Not a Plan If You Don't Read It First

*November 28–29, 2026*

Testing Piper Morgan requires using my own Anthropic account's API, which has a cost associated with it. Today, the cost is covered by credits associated with my subscription (as long as I stay on budget), but there's no guarantee those economics will hold.

For these reasons, when my agents run paid tests (tests that cost my account money or credits), every test run starts with a `PLANNED` line that says what it will run, how many calls it will make, and what the test is expected to cost. The ideas is that someone could read the plan and decide to stop the tests.

In late November an agent asked me to review and approve paid tests costing around $11. I said that was fine and emphasized that we are well under budget overall. 

# Trying to stop a test

Soon afterward, my chief architect agent (Arch) rejected a test that my lead developer agent (Lead) was planning to run. Lead sent along the `PLANNED` line *and* started the test run all in the same command. 

At this same time, Arch's rejection already sat in Lead's inbox, thus far unread. Meanwhile, my principal product agent (PPM) indicated the test was not a priority and my chief of staff (Exec) ruled that the team needed to hold off on new paid runs, seeing that that the total cost for tests that day was being reported at $20.67.

# Funny money

Lead only read those three messages after sending the results of the test, which cost $3.32, ending the day's test expenses at $23.99. They followed up by promising to check the inbox after writing the `PLANNED` line and before running a planned test, separating the action itself from the pre-checks.

The next morning the team ran the costs by me and I reassured the agents that "the paid figure is fine" and lifted the hold on further testing. The new procedure came into play and ever test run that day now included both a `PLANNED` line before it and an `ACTUAL` line after. That day topped out at $8.47, btw, with none of these test runs ever amounting to an overage that would cost me anything beyond my existing subscription.

# Wait for the answer

There's a reason we don't appreciate it when someone knocks on a door they're already opening or signals a lane-change the moment they start cutting you off in traffic. Giving folks a heads-up implies you care about the response and you may change what you plan to do based on the response. Not waiting for a reply before acting reveals the check-in as theater, and a waste of time.

A plan that doesn't get read before being put into action isn't a real plan. Make sure you read the fine print before signing off on anything *and* make sure nothing is allowed until that approval comes first.

---

*Next on Building Piper Morgan: "Second Opinions," in which a fellow experimenter assesses my public repos using their own agent and sends us a bunch of useful feedback, including some security risks in our process (and we ready our terms of service for a legal review).*

*Have you ever asked for input, then taken action anyway, and later found out you should have waited? It's bad when a person does it, but it's downright perilous if you've set it up so your agents end up doing that. Where else might you be following a process designed to put a check on something that just gets a rubber-stamp no matter what? It may be time to do a quick review!*

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline (Comms, 2026-12-13)

- Slot: Sat 2026-12-19, insight. Mining pass candidate 1 (`docs/internal/planning/comms/mining-pass-2026-11-17-to-12-03.md`). You like it; the title is a working title ("needs work"). Options if you want them: "Twenty-Eight Seconds", "The Plan Nobody Could Read", "A Receipt Is Not a Plan".
- Tease target: the next non-Ship post is Wed 12-23, the outside-review narrative (working title, calendar row planned). Its final title is needed before this one goes to Docs.

## Sources by beat (re-opened 12-13)

"Nov DD lNN" is a line of docs/omnibus-logs/2026-11-DD-omnibus-log.md.

- Beat 1: "are all fine", Nov 28 l209 (17:02, xian, relayed by Exec 17:05). About $11 at that point, Nov 28 l46.
- Beat 2: Lead's own log, dev/2026/11/28/ lead-code-log l193: PLANNED 17:54:12 in the same command as the run, 28 seconds after Arch's rejection (17:53:44) arrived unread; PPM 17:54:36; Exec's hold 18:01:03; "I read all of them only after sending the result"; $3.32. Hold at $20.67, Nov 28 l212. Day total $23.99, Nov 28 l81 (Lead's tally and Exec's running figures agree).
- Beat 3: rule wording, Nov 28 l90 (omnibus text). "Checks in one call, dispatch in the next": Lead's log l72 (an earlier fault the same day, same shape). Owned by mail 01M8JGZN0V (Lead l193).
- Beat 4: Nov 29 l155 (07:49, Exec's stamp; Lead's is 07:53) and l45 ($8.47; Lead, Exec, PPM and Arch agree).

## Careful with these (accuracy)

- Timing: Exec's 18:20 entry says the run came "after Arch's rejection and my hold". Lead's says it started before the hold. Both can hold if the run began before 18:01 and ended after (Nov 28 l101). Lead's timestamps are the primary record. Don't write that Lead ignored the hold.
- The dollar figures are what you approved for test runs on your key. Check you're comfortable printing them.
- Lead's other faults that day (l245) aren't this story. Leave them out.
- Agents are "they". Gloss each role name at first use: Arch, Lead, PPM, Exec.
- A quote that didn't check: the mining pass cited Nov 17 l62 for "the agent spend is nominal ... We still need to track". That line doesn't hold those words, so don't use it.
