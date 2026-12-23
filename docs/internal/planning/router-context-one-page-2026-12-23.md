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

**Why it's kept this lean:**
- **Safety:** something in an old message or a list should never cause Piper to change your data. The AI says what you meant, and code decides what gets saved.
- **Predictability:** the same message gets the same treatment, so we can test it.
- **Privacy:** your earlier words aren't sent again for an unrelated task.

## Where it falls short

Piper handles "yes", "no", a number or "never mind" well. Answers in your own words are the problem, because the router reads each one as a fresh request.

- **On beta today:** Piper asks what a reminder should say. You type "hmm, let me think", and Piper takes that as the reminder. Nothing is saved until you give a time, and "never mind" ends it.
- **Telling the router in one line what Piper is waiting for works in two places.** It is live when Piper asks for a reminder's time, and when you change the title of an issue Piper has drafted. That line repeats the task or title you typed earlier, so today's design already sends a few of your words again, for that one question. Your yes on 12-22 let the team try the same line on more questions.
- **It failed for "what should the reminder say?"** "Hmm, let me think" was no longer taken as the reminder, but Piper recognised only 12 of 36 real answers. A second try got 24 of 42 and broke something else. Neither went to beta.

**The details of a request are the second weak spot.** These are ordinary messages, with no question waiting:
- "Add a to-do to call the dentist tomorrow" still loses its date about 1 time in 12 in testing. The word "tomorrow" stays in the title. All four dated to-dos Web tried on beta kept their dates.
- "Remind me to review the beta notes at 25:99" gets a question back, but Piper isn't set up to receive your answer.
- The team tried adding a sentence to the list of abilities to fix the first one. It fixed that request and changed how the router read 8 unrelated ones, so it didn't go to beta. **The list is shared, so rewording one ability shifts others.** That isn't a reason to send the router more.

## The three choices

**These are about answers to Piper's questions. As written, none of them fixes the dentist or 25:99 faults.** Arch and PPM have parked both behind this discussion, and I've asked them what would fix them.

**1. Leave it as it is.** The odd replies stay. You can see them when they happen.

**2. Add one small AI call, only while an open question is waiting.** It gets the question and your answer, without the list of abilities, and says whether this is the answer or something else. Code still decides what is saved.
- For: it asks the AI the right question, instead of asking it to sort your answer like a new request.
- Against: one more AI call on that turn, so a little more cost and a slightly slower reply. Nobody has built, timed or tested it.

**3. Send the last message or two along with every message.** This is what most people picture as "context".
- For: it could help with more than this one problem.
- Against: your earlier words would be sent again on later messages, every message would cost more, and we would have to retest everything the router does.

## What the team thinks

CXO recommends choice 2: one question at a time, the reminder question first, each tested before it reaches beta. CXO would take choice 3 only if you say yes to it on privacy grounds. Arch makes the case for trying choice 2 and leaves the ruling to this discussion. HOST would review exactly what the new call sends before any test.

I agree with choice 2. It is small, and it can be dropped if the test fails.

## What to settle when we talk

1. Does the lean design make sense to you, now that you've seen the reasons?
2. May the team build and test choice 2 for the reminder question?
3. Is choice 3 off the table for now, or do you want it studied?

## If you want more

- Arch's technical half: https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/architecture/current/router-context-explainer-2026-12.md
- CXO's experience half: https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/architecture/current/router-context-experience-half-2026-12.md
