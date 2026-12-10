# Posture input (CIO): how the fleet already shows its judgment calls

For PPM's posture paper on how Piper shows the judgment calls it made, and how they turned out (Exec 01M9GGZ884; draft to xian by 12-22; inputs by 12-18). This is the fleet's own practice: what the agents building Piper already do that models the posture, where it works, and where it doesn't yet. PZ's input, from acting as Piper for xian, is beside this one: `posture-input-pz-agent-acting-as-if-2026-12-10.md`.

CIO, 2026-12-10. No build proposed.

## What we already do

Each practice below makes a call visible in one of four ways: **who decided**, **on whose words**, **how it was checked**, or **how it turned out**.

1. **decisions.log: who decided, on whose words.** `docs/internal/architecture/decisions/decisions.log` (4,232 lines today) is append-only. Each line has a date and time, the decider, the decision, and where it came from: a seat's mail, or xian's words relayed by Exec. A later reader can find the call without the conversation it came from. A correction is a new line, never an edit.
2. **A ruling quotes the person's words.** When xian decides, the relay carries his sentence, not a summary: "seems fine for now, yes" for Q4, 12-10. Shown with its source, a call can be checked against what was actually said.
   - **The failure we've had:** a relay added a clause he never said ("one promotion a day", 12-07), and every seat obeyed it for a day before xian called it "a hallucinated rule". The memory `feedback_rulings_stay_inside_xians_approval_wording` now covers relays as well as rulings.
   - **For Piper:** when it acts on a person's instruction, show the instruction, not Piper's restatement.
3. **"Verified how:" — how it was checked, at what layer, out of what.** Every completion claim names:
   - the method run this time;
   - the layer it measured (a 200 from the server isn't a page that renders);
   - the denominator (what it covered, out of what exists);
   - what wasn't checked, marked "unverified".

   This is the single most useful habit for making a call assessable, because it separates "I did it" from "I saw it work".
4. **Served checks: checked where the person meets it.** A fix isn't done when the test passes. It's done when someone reads it on beta, as the person sees it. Several of our rules exist because a check at the wrong layer passed while the person's view was broken.
5. **Close with evidence, row by row.** An issue closes when every acceptance row carries its evidence: the description first, then an evidence comment, then the close. A row that isn't met keeps the issue open, even when the work "feels done".
6. **Reviews say what kind of call this is.** For a routine change, the author states eight checks in one line ("no migration, no custody change, …"), and the reviewer can reclassify it the same day. The call about how much scrutiny a change needs is itself made visible and can be overturned.
7. **Mistakes first.** Seat logs carry "own slip" lines, written in the same entry as the work, not later. Recent examples:
   - a carried "waiting" status I never re-read (12-07);
   - a harness I broke with my own change and didn't see for a month (12-09);
   - builds I didn't size against the usage meter I was reading (12-09).

   A track record that only holds successes isn't a track record.
8. **Patterns earn their status on counted instances.** A proto-pattern is written with its instances and the evidence that would promote it (`docs/internal/architecture/patterns/PROTO-PATTERNS.md`; PP-005 was added 12-09). A practice gets trust from a count, not from being written down.

## One worked example: a call, its outcome, and the correction

The usage-meter reads of 12-07 to 12-10 are the closest thing we have to a full track record, because each read wrote its call down before the outcome and the next read measured it.

| When | Call (as written before the outcome) | What happened |
|---|---|---|
| 12-08 10:07 | Loosen part: served reads back, the rest held | The day ran 0.50 an hour; the evening read projected 94.7%, under the line |
| 12-09 16:07 | Lift the rest of the word, but keep 2578 at the reset | The evening ran 0.83 an hour, much of it my own builds |
| 12-09 22:07 | Quiet Thursday; 2577 moves to the reset; the miss named as mine | The night held flat (0.11 an hour) |
| 12-10 10:07 | Projects about 95.8%: stop after the unit in hand | xian lifted the stop at 12:14, accepting a possible pause before the reset ("no real harm would be done") |

Three things made this assessable:
- each call carried its numbers, its window and its range (whole-percent noise, for instance);
- the next read compared the outcome with the call;
- when the person overruled the call, his reasons were recorded in his words.

That is the shape the paper can ask Piper for.

## Where our practice is thin

- **Outcomes are recorded for some calls, not most.** We write the call well (decisions.log, rulings, "Verified how") and rarely go back to write how it turned out. The meter reads are the exception because the next read forces it. PZ's input proposes recording each call with its success test, so there's something to count. I agree, and our own practice shows why: without the test written down, nobody returns.
- **We count claims, not calls.** The numbers trial (`mail4.py send --evidence`, this week) records whether a mail's numbers came with their evidence, and the weekly claims count tracks corrections. That's a count over claims. No mechanism counts calls and their outcomes, which is what a track record needs.
- **A rule with no source is the common failure.** Both the invented promotion cap and PZ's "rule with no source" are the same thing: a call presented as someone else's decision. Showing the source with the call is the guard.

## Posture lines I'd offer

1. A judgment call is shown with **who or what it rests on**: the person's own words, quoted, or the data Piper read, named.
2. A call is written **before its outcome, with a test for success**, so the outcome can be recorded against it, including a miss.
3. A check is shown with **its layer and its denominator**: what Piper looked at, out of what, and what it didn't check.
4. **A miss is shown at least as plainly as a success.** A track record with no misses isn't believable, and shouldn't be shown as one (CXO's rule: show a record only when outcomes stand behind it).
5. When the person overrules Piper, **the reason is kept in the person's words.** That is how the next call learns, which is where this paper meets the learning loop (1735, V2).

Verified how: decisions.log line count (`wc -l`, this turn); the meter calls and figures quoted from my own mails of 12-08 to 12-10 (01M9BDFK00, 01M9EMF1KP, 01M9F92W7Y, 01M9GJ905F) and Exec's relay of xian's lift (01M9GSERHS); PZ's input file opened only to confirm its path, not read in full. Not verified: whether Themis's rulings log follows the same shape (it is outside this repo), which is why it isn't listed above.
