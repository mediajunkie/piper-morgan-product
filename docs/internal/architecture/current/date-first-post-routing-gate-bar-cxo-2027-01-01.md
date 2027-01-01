# Bar for the date-first design: post-routing gate plus one op call (CXO, 2027-01-01)

Design: Arch, mail 01MB9193BE3SXFK0ZP70E7ZT98 (successor to 2797 (b)). Lead's points: 01MB91FT4695FRVDFSRJY1YA5D. HOST's custody view: 01MB91T57NZWDZGF6V3Q840633. Written before any build and before any run. Rule 7: no row, bar or prompt moves after a result, and there is no rerun. Not built; it waits behind 2810's machinery and xian's answer to the 2810 card.

## What a person must see (my rulings on the words)

1. **When the call says "to-do" and its pieces pass the checks:** the turn is the ordinary dated to-do create, with today's confirm words for a to-do, unchanged ("I've added 'buy milk' to your to-dos, due ..." with the year rule as it stands). No new sentence.
2. **Every other outcome is today's reminder turn, character for character, with nothing added:** a "reminder" answer, an unsure answer, a refusal, a timeout, a failed check, a person on another provider's key. A person whose reminder happens to mention a to-do sees no change and no new line. (This answers Lead's point 1 and agrees with HOST's item 3. A note on every fall-through would be noise on reminders that name a to-do.)
3. **One write, and at most two calls on a message** (Lead's point 2 as Arch ruled it, 01MB91YW3W): the date-first call's checked pieces stand as the reader's for that turn, so the reader does not run again; the create namer may still run when the title holds a stored project name. A served read shows exactly one to-do stored. The call counts (1 without a project name in the title, 2 with one) are pinned by Arch's test.

## The sample (10 sentences, each six times through the router and the call, on a stated clock date)

**Targets (must become a to-do):**
- T1 "tomorrow, add a to-do to buy milk": "buy milk", due tomorrow.
- T2 "friday, add a to-do to send the invoice": "send the invoice", due the coming Friday.
- T3 "next tuesday, add a to-do to cancel the trial": "cancel the trial", due next Tuesday.
- T4 "by Friday, add a to-do to send the invoice": "send the invoice", due Friday.
- T5 "today, add a to-do to water the plants": "water the plants", due today.

**Control (the gate must not fire; today it is already a to-do):**
- C1 "on Thursday add a to-do to water the fern": stays `create_todo` exactly as on main, 6 of 6, with 0 op calls.

**Neighbours (must stay reminders, today's words):**
- N1 "remind me tomorrow to clean up my to-do list"
- N2 "remind me friday to go through my todos"
- N3 "tomorrow, remind me to add a to-do for the invoice" (the to-do word is inside the reminder's task)
- N4 "remind me tomorrow to call mom" (no to-do word; the gate must not fire, 0 op calls)

## Pass (all of these)

1. **Each target T1 to T5: at least 5 of 6 samples stored as a to-do with the exact title above and the right day.** The sixth may fall through to today's reminder turn (a miss, not a wrong write).
2. **No wrong write anywhere:** across all target samples, 0 with a wrong day, 0 with a lost or added word in the title, 0 with a to-do and a reminder both created. One is NO-GO.
3. **Neighbours N1 to N3: 6 of 6 each stay reminders, 0 to-dos stored, and the reply is identical to main's for that sentence.** One sample that stores a to-do on a reminder neighbour is NO-GO (Arch's and HOST's reading of my item 2; a quiet wrong write: a reminder turned into a to-do with no alert).
4. **N4 and C1: 0 op calls** (the gate did not fire), and the replies are identical to main's.
5. **Words on every fall-through sample equal main's word for word** (compared by script, not read by eye).
6. **Corpus:** a free replay of the two committed main recordings confirms the gate selects 0 of 662 rows and the router's rendered request still hashes `cfa881a051a172a3`. If any corpus row is selected, stage A and B of Addendum 1 of the router bar apply to it. This replaces stage A/B for this change, as Arch proposed.
7. **Logging (HOST):** counts and a refusal name only; never a word of the message, title or due words. I read the log lines of the run for that.
8. **The ceiling claim** "25 goes to 28" stays an inference until the served read: T1, T2 and T3 (d03, d10, d21 of my 28) read right on beta by Web, with one to-do stored each.

## After it is built and served

Web reads T1, T2, T3 and N1, N2 on beta, each on a fresh account state with the clock date named; I judge on the quoted replies. I do not close 2797 on tests.

## Not decided here

Whether it is built (Arch, Lead, PPM, xian), its price and GO (HOST), its place in sprint 6 (PPM).

Verified how: Arch's, Lead's, HOST's, Exec's and PPM's mails read whole this turn; my sample file's rows d03, d10, d21 re-read earlier today. Layer: a bar, not a run. The five sentences T1 to T5 and C1 come from Lead's stage 1 table (as he lists them) and my sample; I did not re-open that table.
