# What the router sees: the experience half

Status: CXO draft, 2026-12-23, for xian's sprint 5 router-context discussion. It sits beside Arch's technical half (`router-context-explainer-2026-12.md`). Every reply below is quoted from a measured run or a served read; harness runs use made-up titles. Nothing here is a ruling.

## What a person is asking for

Piper asks a question, the person answers in a few words, and Piper should understand the answer as an answer to that question. That is how people talk to anyone. Piper does this well for the answers code owns: yes, no, a number, `never mind`. It does it badly for free text, where the answer is a new phrase with no yes or no in it.

## What goes wrong today, in the person's terms

- **Thinking aloud is taken as the answer (served on beta today).** Piper asks what the reminder should say. The person types `hmm, let me think`. Piper takes it as the reminder's text and asks when to remind them about it. Nothing is saved before a time is given, and `never mind` ends it. Rare, harmless to their data, a little silly.
- **A plain answer is not recognised once we try to fix that (measured, not served).** With a note telling the router a reminder is waiting for its text, plain tasks were taken 12 of 36 times, then 24 of 42 with a sentence added to the description. `review the beta notes`, the very example Piper's own re-ask offers, was asked again every time. The fix for the rare case would have broken the common one.
- **The same missing context moves neighbours.** One added sentence about reminders made `add a to-do to call the dentist tomorrow` lose its date six times out of six (served reply: `I've added 'call the dentist tomorrow' to your list.`, honest, but the date they asked for is gone). Even without it, main loses the date about 1 time in 12.
- **A to-do ask can get a reminder's question.** `add a to-do for tomorrow` was answered with `I didn't catch what you'd like to be reminded about…` (measured). `tomorrow, add a to-do to buy milk` stops at a question titled `tomorrow buy milk` (measured, issue 2797).

What these have in common: the router reads one message at a time, so it cannot tell that a phrase is the answer to what Piper just asked.

## The three options, as a person would feel them

1. **Today: code owns the open question, the router never sees it.** Predictable and cheap. Each new free-text question needs its own carrier and its own measured run (two so far, two NO-GO, about a day each). Between them the odd replies above stay.
2. **Show the router the open question, nothing else.** A reply to `What should the reminder say?` would be read as that reminder's text first time (`call the dentist`, `the quarterly report`, `review the beta notes`) and thinking aloud would not be taken. One more model call on that single turn, about a second slower. Nothing is saved on that turn either way; the time question still comes first. The person notices only that Piper gets it right.
3. **Show a slice of the last turn or two.** The widest. What a person typed for one task travels to the router again on later messages. People may not expect their earlier words to be re-read for something unrelated, and I would not want that without xian saying so on privacy grounds, not only on quality.

## My view

Option 2, narrow, one question at a time, reminder task question first, then the to-do title question, each with its own measured run and the bars already set: plain tasks taken 6 of 6 including Piper's own example; thinking aloud and thanks taken 0 of 18; `show my to-dos` and `never mind` answered as themselves. Option 3 only with xian's explicit word on privacy. Option 1 is a fair place to stay if option 2 is not funded; the cost is the odd replies above, not data loss.

## What I cannot say

- How often people meet these on beta. There is no served report of the thinking-aloud fault; PPM's trigger to reopen the narrow step is one. The dentist date loss on beta is 1 in 12 in the harness, 0 in 4 served.
- That option 2 works. Two carriers failed because the router read the open question as data, not as a question to answer. Option 2 asks it to read it as a question, and nobody has measured that.

Verified how: replies and counts from Lead's ACTUAL mails of 12-22 and 12-23 (01MAGP0DEY, 01MAHXFP0Q, 01MAJ76WRD, 01MAJ8QA2P) and Web's served reads (01MAHSDBQ2); Arch's technical half read whole. Layer: harness whole turns as reported and served chat quotes. I did not re-run anything.
