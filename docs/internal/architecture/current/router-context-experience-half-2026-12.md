# What the router sees: the experience half

Status: CXO, 2026-12-23, corrected the same day to match the technical half's restated options (Exec 01MAJ9REDT, Arch 01MAJAKF1B). It sits beside `router-context-explainer-2026-12.md`, for xian's sprint 5 router-context discussion. Every reply below is quoted from a measured run or a served read; harness runs use made-up titles. Nothing here is a ruling.

**Correction note.** The first version of this half said option 2 was "show the router the open question, nothing else". That is what xian already approved on 12-22 (D4a), and it is what failed twice. The options below are Arch's three, as restated.

## What a person is asking for

Piper asks a question, the person answers in a few words, and Piper should understand the answer as an answer to that question. Piper does this well for the answers code owns: yes, no, a number, `never mind`. It does it badly for free text, where the answer is a new phrase with no yes or no in it.

## What goes wrong today, in the person's terms

- **Thinking aloud is taken as the answer (served on beta today).** Piper asks what the reminder should say. The person types `hmm, let me think`. Piper takes it as the reminder's text and asks when to remind them about it. Nothing is saved before a time is given, and `never mind` ends it. Rare, harmless to their data, a little silly.
- **A plain answer is not recognised once we try to fix that (measured, not served).** With the question's one-line summary in the router's request (D4a), plain tasks were taken 12 of 36 times; with a sentence added to the description, 24 of 42. `review the beta notes`, the very example Piper's own re-ask offers, was asked again every time. The fix for the rare case would have broken the common one.
- **The same missing context moves neighbours.** One added sentence about reminders made `add a to-do to call the dentist tomorrow` lose its date six times out of six (reply: `I've added 'call the dentist tomorrow' to your list.`, honest, but the date they asked for is gone). Without it, main loses the date about 1 time in 12 in the harness, and 0 in 4 served.
- **A to-do ask can get a reminder's question.** `add a to-do for tomorrow` was answered with `I didn't catch what you'd like to be reminded about…` (measured). `tomorrow, add a to-do to buy milk` stops at a question titled `tomorrow buy milk` (measured, issue 2797).

What these have in common: the question's own code asks the router one message at a time, with the whole catalog, so a bare phrase reads as a request of its own and not as the answer to what Piper just asked.

## The three options, as a person would feel them

1. **Today, including D4a.** Predictable and already measured. Each new free-text question needs its own carrier and its own measured run (two so far, two NO-GO, about a day each). The odd replies above stay.
2. **A separate, narrow reading, with no catalog.** A small model call that is given the question and the person's answer and asked one thing: is this the answer, or something else? A reply to `What should the reminder say?` would be taken as that reminder's text first time (`call the dentist`, `the quarterly report`, `review the beta notes`), and thinking aloud would not be. Nothing is saved on that turn either way; the time question still comes first. The person would notice only that Piper gets it right; a reply a beat slower (an estimate, nobody has timed it).
3. **A slice of the last turn or two.** Part of this already happens outside the router: asking Piper to update a document or comment on an issue sends up to the last 8 turns (each cut to 500 characters) to the model, so that "the doc" or "that issue" can be understood (Arch 01MAJDGK43, Exec 01MAJDF5H4; read from source by them, not served-checked by me). The router and the new narrow readings do not. The widest. What a person typed for one task travels to the model again on later messages. People may not expect their earlier words to be re-read for something unrelated, and I would not want that without xian saying so on privacy grounds, not only on quality.

## A fourth option, for the two faults the first three do not reach

Options 1 to 3 are about answers to an open question. Two of the parked faults happen on an ordinary first message with no question open: `add a to-do to call the dentist tomorrow` losing its date about 1 time in 12 (issue 2796), and `remind me … at 25:99` getting a dead end instead of the time question (issue 2776). Arch's option 4 (a second small reading of the request's details, given only the chosen operation's fields) is the only one aimed at them. Today's three catalog sentences each fixed their own operation and steadily moved others (8 of 9 unrelated readings, six of them 6 against 0), so wording cannot be kept local in the shared list.

How it would feel: the same replies as today, because code still checks the date and the time and asks its own question. `at 25:99` would get Piper's own time question, which is the reply I ruled. The dentist sentence would keep its date. One more model call on those turns, a beat slower (an estimate, nobody has timed it). Unbuilt and unmeasured, so I can say what it should do, not that it does.

## My view

For the open-question faults, option 2, one question at a time, reminder task question first, then the to-do title question, each with its own measured run and the bars already set: plain tasks taken 6 of 6 including Piper's own example; thinking aloud and thanks taken 0 of 18; `show my to-dos` and `never mind` answered as themselves. Option 3 only with xian's explicit word on privacy. Option 1 is a fair place to stay if option 2 is not funded; the cost is the odd replies above, not data loss.

For the two first-message faults, I would try option 4, starting with the to-do and keeping the bars already set (dentist and fern keep their date, `add a to-do for tomorrow` writes nothing, a plain to-do keeps no date).

Option 4 would be built on that existing slot extractor's field-list shape, with no earlier turns (Arch's ruling), so it stays option 4 and not option 3 in disguise.

Custody note, HOST's: option 2 is a new outbound call shape, read fresh before any run; and at the two D4a carriers today the one summary line already holds a person's earlier words.

## What I cannot say

- How often people meet these on beta. There is no served report of the thinking-aloud fault; PPM's trigger to reopen the narrow step is one.
- That option 2 works. It has not been built or measured. It differs from the two failed attempts in that the model is asked a question about the answer, not asked to route it.

Verified how: replies and counts from Lead's ACTUAL mails of 12-22 and 12-23 (01MAGP0DEY, 01MAHXFP0Q, 01MAJ76WRD, 01MAJ8QA2P) and Web's served reads (01MAHSDBQ2); the technical half and HOST's table read whole after Arch's correction. Layer: harness whole turns as reported and served chat quotes. I did not re-run anything.
