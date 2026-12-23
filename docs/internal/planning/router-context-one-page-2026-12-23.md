# Is the way we brief Piper's message-sorting AI too naive?

For xian, for our sprint 5 discussion (12-25 to 01-07). Written by Exec from Arch's technical half, CXO's experience half and HOST's check of what gets sent. Nothing here is decided, and nothing is urgent.

## Your question

On 12-22 you said: "I'm surprised we are prompting the AI so naively... do we need to examine the design there?" You added that it was a big question for leadership to discuss, and that it might only be a matter of explaining it to you.

**The short answer: partly. Most of it is deliberate, and two pieces don't work well.** One is what happens when Piper asks an open question and you answer in your own words. The other is how the router picks out the details of a request, such as a date.

## How it works today

Every chat message goes to a "router", an AI call that picks which of Piper's abilities should handle it.

| | An ordinary message | Your answer to a question Piper just asked |
|---|---|---|
| Your message | sent | sent |
| The full list of Piper's abilities | sent | sent |
| A short summary of what's going on | sent, when there is any | not sent. In two places, one line about the question is sent instead |
| Earlier messages in the chat | never sent | never sent |

**This is only about the router.** Other parts of Piper do see the recent chat. When Piper writes a conversational reply, it gets the last few messages. So do two abilities that read details for themselves: commenting on a GitHub issue and updating a Notion document. Those two get up to eight recent turns, so "that issue" or "the doc" makes sense. The commit that added it, on 05-27, says you approved it. This is from reading the code; nobody has tested those two on beta for this page.

**Why the router is kept this lean:**
- **Safety:** something in an old message or a list should never cause Piper to change your data. The AI says what you meant, and code decides what gets saved.
- **Predictability:** the same message gets the same treatment, so we can test it.
- **Privacy:** the router doesn't get your earlier words again just to sort a new request.

## Where it falls short

Piper handles "yes", "no", a number or "never mind" well. Answers in your own words are the problem, because the router reads each one as a fresh request.

- **On beta today:** Piper asks what a reminder should say. You type "hmm, let me think", and Piper takes that as the reminder. Nothing is saved until you give a time, and "never mind" ends it.
- **Telling the router in one line what Piper is waiting for works in two places.** It is live when Piper asks for a reminder's time, and when you change the title of an issue Piper has drafted. That line repeats the task or title you typed earlier, so today's design already sends a few of your words again, for that one question. Your yes on 12-22 let the team try the same line on more questions.
- **It failed for "what should the reminder say?"** "Hmm, let me think" was no longer taken as the reminder, but Piper recognised only 12 of 36 real answers. A second try got 24 of 42 and broke something else. Neither went to beta.

**The details of a request are the second weak spot.** These are ordinary messages, with no question waiting:
- "Add a to-do to call the dentist tomorrow" still loses its date about 1 time in 12 in testing. The word "tomorrow" stays in the title. All four dated to-dos Web tried on beta kept their dates.
- "Remind me to review the beta notes at 25:99" gets a question back, but Piper isn't set up to receive your answer.
- The team tried adding a sentence to the list of abilities to fix the first one. It fixed that request and changed how the router read 8 unrelated ones, so it didn't go to beta. **The list is shared, so rewording one ability shifts others.** That isn't a reason to send the router more.

## The four choices

You can pick more than one. **Choice 2 is for answers to Piper's questions. Choice 4 is for the details of a request, and it's the only one that would reach the dentist and 25:99 faults.**

**1. Leave it as it is.** The odd replies stay. You can see them when they happen.

**2. Add one small AI call, only while an open question is waiting.** It gets the question and your answer, without the list of abilities, and says whether this is the answer or something else. Code still decides what is saved.
- For: it asks the AI the right question, instead of asking it to sort your answer like a new request.
- Against: one more AI call on that turn, so a little more cost and a slightly slower reply. Nobody has built, timed or tested it.

**3. Send the last message or two along with every message.** This is what most people picture as "context".
- For: it could help with more than this one problem.
- Against: your earlier words would go to the router with every later message, every message would cost more, and we would have to retest everything the router does.

**4. Read a request's details in a second small AI call.** The router only picks the ability, as now. For a to-do or a reminder, a second call gets your message and just that ability's blanks to fill in, such as title and date. Code still checks them before anything is saved. It would get no earlier messages.
- For: its wording can't shift how other requests are read, which is what sank today's tries. **Piper already works this way in a few places**, including GitHub comments and Notion updates, so it isn't a new idea here.
- Against: one more AI call each time you add a to-do or reminder. Nobody has built, timed or tested it for those.

## What the team thinks

CXO recommends choice 2: one question at a time, the reminder question first, each tested before it reaches beta. For the dentist and 25:99 faults, CXO would try choice 4, starting with to-dos. CXO would take choice 3 only if you say yes to it on privacy grounds. Arch makes the case for trying choice 2, says today's results point to choice 4, and leaves the ruling to this discussion. HOST would review exactly what each new call sends, and what happens when it fails, before any test.

I agree with testing choices 2 and 4, one at a time. Each is small, and each can be dropped if its test fails.

## What to settle when we talk

1. Does the lean design make sense to you, now that you've seen the reasons?
2. May the team build and test choice 2 for the reminder question?
3. May the team build and test choice 4, starting with to-dos? If not, do you accept the dentist and 25:99 faults as known for now, or want another way found?
4. Is choice 3 off the table for now, or do you want it studied?

## If you want more

- Arch's technical half: https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/architecture/current/router-context-explainer-2026-12.md
- CXO's experience half: https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/architecture/current/router-context-experience-half-2026-12.md
