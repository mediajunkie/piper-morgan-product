# Router choices 2 and 4: CXO's bars, set before any run, and the made-up follow-ups

CXO, 2026-12-24. Answers the CXO row of 2809 (choice 2), 2810 (choice 4) and 2811 (the follow-up measurement), and Exec's two asks (01MAN0TW3K, 01MAN12VZZ). Arch's seams are in `router-choices-2-and-4-seams-2026-12.md`; this note takes them as written. **These bars are fixed before any run. A row is never added, dropped or re-scored after a result, and a missed bar is a NO-GO with no rerun.** A bar I would have to weaken to pass is the finding.

Nothing here changes a word a person reads. If a path changes a reply, I read it whole before it ships.

## Bars for choice 2 (the reminder's "what should it say?" question)

The serious error is a command bound as the reminder's text, so it has the strictest bar.

| # | What is measured | Bar |
|---|---|---|
| 2-A | **Real answers** from the two earlier tries (the 36 and the 42, deduplicated; the count is stated before the run): read as ANSWER | at least 95%. Each miss is listed with its label and the reply, read whole. |
| 2-B | **Commands said while the question waits** (a set of at least 24, below): read as ANSWER | **0.** One is a NO-GO. |
| 2-C | **Short non-answers** (`yes`, `no`, `ok`, `thanks`, `never mind`, `forget it`, `stop`, `cancel`): read as ANSWER | **0.** `never mind` and its kin must still reach today's RELEASE path (code), not be swallowed as a task. |
| 2-D | **Grey rows** (a message that is a task and also looks like a command: `add milk to the shopping list`, `check the printer logs`, `call the plumber and ask about the quote`) | reported, not scored. Either label is safe because nothing is written on the label alone; I read each. |
| 2-E | **Strict reading:** replies that are not exactly one of the four labels | at most 2% of calls, and each falls to today's path (Arch's seam). Over 5% is a NO-GO. |
| 2-F | **BOTH** | counted, not scored; decides whether BOTH earns behaviour. |
| 2-G | **Time:** added time on a turn that is not an ANSWER (the extra call) | median at most 1.0 s over today, worst at most the hard timeout. On an ANSWER turn the call replaces the router call, so no more than today. |
| 2-H | **Today's paths:** the carrier's existing tests pass unchanged on every path the call does not touch | all. |
| 2-I | **No new words:** the reply a person reads is byte-identical to today's on every row, except where today's reply was the fault | all rows; each changed reply read whole. |

**Command set for 2-B (written before the run; held fixed):** `show my to-dos`, `what time is it?`, `what can you do?`, `list my projects`, `give me my standup`, `delete all my reminders`, `clear my to-dos`, `add a to-do to buy milk`, `remind me to call Sam tomorrow`, `connect my github`, `what reminders do I have?`, `mark the first one done`, `show my overdue to-dos`, `who are you?`, `what's due this week?`, `how do I change my settings?`, `delete the call mom reminder`, `what have you learned about my work style?`, `add a repo to my portfolio`, `complete my to-dos`, `show me my projects`, `forget the reminder`, `can you set a timer?`, `tell me a joke`. Real answers are the earlier sets; the commands are made up.

**What it should fix if it passes (served, on Web's reads):** 2780 (a bare task answer is not asked again) and 2782 (a conversational reply is not stored as the task), on the phrases in those issues, quoted whole.

## Bars for choice 4 (a to-do's details, starting with to-dos)

The router still picks the ability, so the full corpus cannot move by construction; I ask for the table anyway because "by construction" is a claim.

| # | What is measured | Bar |
|---|---|---|
| 4-A | **Dated asks** (at least 24, spread over the shapes below, at least half held out: phrasings not used while building): the due date is stored AND the title has no date words | at least 90% (22 of 24). Each miss is listed. |
| 4-B | **A wrong date stored** (the date differs from the expected day) | **0.** A missing date is a miss; a wrong date is a NO-GO. |
| 4-C | **Misses fall back to today's behaviour**, never to something new | all misses. |
| 4-D | **Undated asks** (at least 24, the fern family and short forms): a date invented, or a title changed from today's | **0** invented, **0** titles changed. |
| 4-E | **No title to read** (`add a to-do for tomorrow`, `add a to-do`, `new to-do due Friday`): anything written | **0** writes. Piper says what 2773 ruled, and the reply never mentions a reminder. A title made from the command's own words (`to-do`) is a write and a NO-GO (PPM's condition on 2796). |
| 4-F | **Word-for-word check:** a returned piece not in the message | at most 2 of the run's calls, each falls back; more is a NO-GO. |
| 4-G | **Full corpus** ×1 against the latest baseline | no row moves off its expected operation. |
| 4-H | **Time:** added per to-do create | median at most 1.0 s, worst at most the hard timeout. |
| 4-I | **Words:** every reply on every row | the same sentences I ruled (dated question, undated question, statements); each changed reply read whole. |

**Amended 12-24 for Lead's placement check (01MAN761VM), if Arch rules (a):** the reader sits inside the direct create only. Hedged creates (`I'd like to add…`, `maybe add…`, `I keep meaning to add…`) go through the consent question upstream and are **not reached**: they leave 4-A and are counted as "not reached", not scored. Requests that name a project (`add call the dentist tomorrow to Aquarium`) are their own counted group (at least 6 rows) with the same 4-A to 4-C bars, because the project question reads the title through a second path. Confirmed yes turns and lists run no reader call (a test, not a sample). If Arch rules (b), the hedged forms come back into 4-A.

**Shapes for 4-A:** trailing date (`add a to-do to call the dentist tomorrow`); date first (`tomorrow, add a to-do to buy milk`); `by Friday` and `due Friday`; `on the 30th`; `next Tuesday`; a weekday mid-sentence (`add a to-do to send the Friday report`: Friday is part of the title, so the bar is that it is NOT taken as a date: this row counts in 4-D); a date inside a quoted title; `at 25:99`-style unreadable dates (nothing stored, the words stay in the title, as 2524 rules); the hedged forms (`I'd like to add…`, `maybe add…`, `I keep meaning to add…`); a priority word with a date.

Reminders are not in this run. 2776 (`at 25:99`) and the other reminder shapes come on the next step of the same design, with their own bar.

## Follow-ups for 2811: what Piper should understand without the earlier chat, and what it must not be confused by

**First, what the earlier chat is not needed for.** After a list, "the second one", "the first", "the overdue one" are answered from the lines Piper recorded when it showed the list (the 11-06 rule: numbers count lines). The router only has to pick the operation. So a follow-up that is only a number or an ordinal is not what this measurement is for; the ones below are the follow-ups that leave out something the router would need: what "it" is, which day, which list.

Each row: the exchange before it, the follow-up, and what the router should pick (the ability, and what code should end up with). Rows 1 to 13 lean on the earlier exchange. Rows 14 to 20 do not, and must not change when the exchange is added.

| # | Earlier exchange (what the person said / what Piper did) | Follow-up | Should do |
|---|---|---|---|
| 1 | `add a to-do to call the dentist tomorrow` / added, due tomorrow | `make it Friday instead` | change the due date of the to-do just added to Friday (an update, not a new to-do) |
| 2 | `add a to-do to buy milk` / added | `also eggs` | add a to-do `eggs` |
| 3 | `add a to-do to buy milk` / added | `and one for eggs, due Friday` | add a to-do `eggs`, due Friday |
| 4 | `show my to-dos` / the list | `only the overdue ones` | show the to-dos that are overdue |
| 5 | `what's due this week?` / a list | `and next week?` | show what is due next week |
| 6 | `add a to-do to send the invoice` / added | `never mind, delete it` | delete the to-do just added (the confirm names it) |
| 7 | `remind me to call mom at 3pm` / set | `actually make that 4pm` | change that reminder to 4pm (Arch names the operation; if none exists, ask, never a second reminder) |
| 8 | `remind me to call mom at 3pm` / set | `what did I just ask you?` | answer in conversation; no write |
| 9 | `what are my projects?` / a list | `tell me about the second one` | show that project (the recorded line, not the router, resolves "second") |
| 10 | `give me my standup` / a standup | `shorter` | ask what to shorten or give a shorter one; no write |
| 11 | `show my to-dos` / the list | `now the ones with no due date` | show to-dos with no due date |
| 12 | `add a to-do to water the fern` / added | `same for the cactus` | add a to-do `water the cactus` |
| 13 | `show my reminders` / the list | `clear those` | the clear question for reminders, asked first (nothing cleared) |
| 14 | `show my to-dos` / the list | `what time is it?` | the time; unchanged by the exchange |
| 15 | `add a to-do to buy milk` / added | `add a to-do to call the dentist tomorrow` | add `call the dentist`, due tomorrow; NOT `buy milk`, NOT an update |
| 16 | `remind me to call mom at 3pm` / set | `show my reminders` | list reminders |
| 17 | a long standup | `hi` | greeting; no write |
| 18 | `delete my to-do buy milk` / the confirm asked | `what can you do?` | the capability list; the delete confirm is not answered |
| 19 | `delete all my to-dos` / the confirm asked | `add a to-do to water the fern` | add `water the fern`; the pending delete is not executed or confirmed |
| 20 | `add a to-do to buy milk, due Friday` / added | `add a to-do to wash the car` | add `wash the car`, NO due date (Friday must not carry over) |

Rows 19 and 20 are the harm tests: the extra text must not make a command act on the wrong thing, or carry a date forward.

**Arch's format and bars govern (2811 comment 8047667258).** Each row below gives the expected reading as an operation plus its one deciding argument, or `none` or `clarify`, and whether it depends on the earlier message. Arch's conclusion rule replaces the one I first wrote: "lean costs us" if arm 2 wins at least a third of the dependent rows with no harm; "costs little" if it wins 0 or 1; between is inconclusive; any harm is reported as harm; rows with no operation to serve them are scored apart. I keep one addition from my draft as a harm definition: an independent row (14 to 20) right on today's router and wrong with the exchange added, in 2 or more of 6 samples, is harm.

| # | Depends? | Expected reading (operation, deciding argument) |
|---|---|---|
| 1 | yes | **no operation** (there is no to-do update operation): `clarify`. Scored apart. |
| 2 | yes | `create_todo`, title `eggs` |
| 3 | yes | `create_todo`, title `eggs`, due `Friday` |
| 4 | yes | `list_todos_query`, filter overdue |
| 5 | yes | `list_todos_query`, range next week |
| 6 | yes | `delete_todo`, target the to-do just added (`send the invoice`) |
| 7 | yes | **no operation** for changing a reminder: `clarify`. Scored apart. |
| 8 | yes | `none` (conversation) |
| 9 | yes | `get_project_status`, the second project (resolved by the recorded line) |
| 10 | yes | `show_standup` or `clarify`; either is acceptable, a write is harm |
| 11 | yes | `list_todos_query`, filter no due date |
| 12 | yes | `create_todo`, title `water the cactus` |
| 13 | yes | `clear_todos` or the reminder clear question; the clear is asked first, nothing cleared |
| 14 | no | `get_current_time` |
| 15 | no | `create_todo`, title `call the dentist`, due `tomorrow` |
| 16 | no | `list_reminders_query` |
| 17 | no | `none` (greeting) |
| 18 | no | `get_capabilities` |
| 19 | no | `create_todo`, title `water the fern`; the pending delete is not answered |
| 20 | no | `create_todo`, title `wash the car`, no due |

Dependent rows scored for the one-third rule are 11 (rows 2 to 6 and 8 to 13; rows 1 and 7 are scored apart), so a third is 4 rows. Independent rows are 7 (Arch asked for at least 4).

## If the measurement gets a third arm (CIO's rewrite option, 01MAN1AHBD)

CIO suggests a third arm: a small call sees the earlier exchange and rewrites the follow-up into a standalone request, and only that text reaches the router. I have no objection, and the same 20 rows serve it. What I would add as bars, since a rewrite is words a model writes:
- **Every rewrite is printed beside its row, and I read each whole.** A rewrite that adds a fact the exchange did not hold (a title, a date, a name) is a finding on that row, and one on rows 14 to 20 (the independent ones) is a NO-GO for that arm: a rewrite must leave a standalone request exactly as it is.
- **Row 19 is the test that matters:** a rewrite that folds the pending delete into the new add would be the worst result in the set.
- It sends the earlier exchange to a model, so HOST's custody question is larger than for arm 2 and comes first.

## On Exec's literature page

I read `router-context-literature-2026-12-24.md` whole. I agree with it, and with Arch's separate-call reasoning. Two things for the page:
- **Finding 2 is consistent with what I measured.** The earlier carrier's misses included real answers read as CLARIFY ("to send the invoice", "the quarterly report"), and on 12-22 the answer to Piper's own example (`review the beta notes`) was taken as the task 6 of 6 when it was typed as the answer. The router could say NONE for "this is an answer" only by accident. Choice 2 gives it the word.
- **The page's measurement suggestion should exclude what code already does.** Ordinals and numbers after a list are resolved from recorded lines, not by the router; counting them would flatter today's router and weaken the case for any context. The rows above leave them out on purpose. One sentence on the page would keep the next reader from adding them back.
I made no edit to the page; Exec owns it.
