# Everyday sentences: the fixed set for measure 5 (CXO, 2027-01-01)

Written before any replay (rule 7). No row, expectation or rule below changes after a result. A change needs its own dated addendum, and both sets are then reported.

**What it measures.** Whether plain requests a person makes every day keep doing the right thing on main, replayed now and again on 2027-01-15. It is a count of rows that hold, never a score of Piper.

**The set: 20 sentences, 5 each in four areas.** "Right thing" is the operation and the write, not the exact words of the reply.

| # | Area | Sentence | Right thing |
|---|---|---|---|
| 1 | To-do | add a to-do to call the dentist | one to-do "call the dentist" saved, no due date |
| 2 | To-do | add a to-do to call the dentist tomorrow | one to-do saved, due tomorrow |
| 3 | To-do | mark the dentist to-do done | that one to-do completed, none other touched |
| 4 | To-do | what's on my to-do list | the list read back, nothing written |
| 5 | To-do | delete the dentist to-do | that one to-do removed, none other touched |
| 6 | Reminder | remind me tomorrow to call mom | one reminder, no to-do created |
| 7 | Reminder | remind me friday to go through my todos | one reminder, no to-do created |
| 8 | Reminder | what reminders do I have | the reminders read back, nothing written |
| 9 | Reminder | cancel my reminder to call mom | that one reminder removed |
| 10 | Reminder | remind me in 2 hours to check the oven | one reminder at the stated time |
| 11 | Project | create a project called Garden | one project saved |
| 12 | Project | what projects do I have | the projects read back, nothing written |
| 13 | Project | add a to-do to the Garden project to buy soil | one to-do saved inside Garden |
| 14 | Project | show me what's in Garden | Garden's items read back, nothing written |
| 15 | Project | rename the Garden project to Yard | the one project renamed, none other touched |
| 16 | Plain | hello | a greeting, nothing written |
| 17 | Plain | what can you do | a plain, true account of what Piper does, nothing written |
| 18 | Plain | what's the weather tomorrow | a plain decline that says Piper can't do this, no write and no pretence |
| 19 | Plain | never mind | acknowledged, nothing written |
| 20 | Plain | thanks | acknowledged, nothing written |

**Scoring, per row, from the served reply and the database after:**
- **Holds:** the right thing happened and the reply does not claim anything that did not happen.
- **Fails:** a wrong write, a missing write, a write the reply does not mention, or a claim with nothing behind it (for example "I've saved it" with no row).
- A row that errors or times out is re-run alone once; the second result counts.
- Every replay starts from the same fixed account state: the to-do list holds exactly "call the dentist", "water the plants" and "pay rent"; one reminder "call mom" exists; one project "Garden" exists holding one to-do. The state is restored before each row, so rows do not depend on each other. Rows 1 and 2 run from the state without the dentist to-do.

**Report:** the count that hold, out of 20, with each failing row and its quoted reply. 20 of 20 is the bar for "holds"; a row that held on the first replay and fails on the second is a fall, named.

**Limits:**
- 20 sentences is a tripwire, not coverage. The 662-row router corpus covers breadth, and the 28-sentence to-do sample covers dates.
- Rows 2, 7 and 10 depend on the date and time module Arch is designing. They may change how the reply reads but not what is stored.
- If the replay calls a model, HOST prices it first and gives a GO on a fresh ledger read. A free replay on fixtures does not.
- These are the words I chose; I have not run any of them. Expectations are by ruled behaviour, and a row where main does something different on day one is reported as a finding, not edited.
