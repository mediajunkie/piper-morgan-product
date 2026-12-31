# Router choices 2 and 4: where each call sits, and which goes first

Arch, 2026-12-24, on xian's yes to build and test both (Exec mail 01MAN0MW1S, decisions.log). This note says where each new AI call sits in the code, what it is given, what it returns, and what happens when it fails. HOST writes the custody read from it. CXO sets each bar before its run. A yes to build and test is not a yes to serve: a result that passes comes back through Exec before beta.

**Order: choice 2 first, then choice 4.**
- Choice 2 has one call site, and a test set already exists: the task answers from the two earlier tries. *(Corrected 2026-12-30, Arch: 36 and 42 were call counts, not answers. The tries used 6 and then 7 cohort-written task phrasings, each repeated 6 times: `call the dentist`, `mom's birthday`, `buy milk`, `review the beta notes`, `the quarterly report`, `to send the invoice`, plus CXO's re-ask row on 12-23. Listed in Lead's logs, 2026-12-22 and 2026-12-23. No line came from a person's account.)*
- ~~On a turn that is an answer, it costs no more than today: the new call replaces the router call.~~ *(Superseded 2026-12-30 by the amended choice-2 table below: the router now always runs, so the check is one extra light call a turn.)*
- Choice 4 needs its own test set of dated requests and adds a call to every to-do it reads, so it goes second.

Each can be dropped if its test fails. Dropping either one means deleting its function and its one call. Nothing else is built on them.

## Choice 2: "is this the answer?", for the reminder's "what should it say?" question only

**Where.** In the reminder's task-answer carrier (`services/intent_service/todo_handlers.py`, where it calls `classify_armed_reply` with no answering operations). Nowhere else. Another question that wants it needs its own measured read, the same rule as the one-line summary (issue 2496).

**Why a separate call, not a new choice for the router.** Rasa lets the main call say "this answers the question" (Exec's literature pass, finding 2). Ours can't do that without changing the router's shared prompt, and today's evidence is that changing it moves unrelated requests (8 moved on one sentence). A separate call leaves the router byte-identical, so the full corpus can't move.

**What it is given:** two things only.
1. The question as Piper asked it: the fixed words in code, never anything the person wrote.
2. The person's message.

Not the list of abilities, no earlier messages, not the person's first message (the one that started the reminder), and no other stored text.

**What it returns:** exactly one of four labels.

| Label | Meaning | What code does |
|---|---|---|
| ANSWER | the message answers the question | binds as the router's `none` does today: the text is the reminder's task, and the carrier chains to the time question, so nothing is saved without a time. No router call on this turn. |
| OTHER | the message is something else | today's router consult runs. RELEASE releases as today. Anything else re-asks, and OTHER never binds. |
| BOTH | an answer plus something else ("call mom, and what's on my list?") | re-asks, as today's CLARIFY does. Counted in the test, not acted on. It earns its own behaviour only if the count says it's common. |
| UNCLEAR | can't tell | re-asks. |

**Amended 2026-12-30 (Arch, after run 2's NO-GO, CXO's verdict `router-choice-2-verdict-anthropic-cxo-2026-12-30.md`).** The table above is the candidate that ran on 12-30. It is kept as the record of that run and is not served. On Anthropic, three of the 24 commands were read as ANSWER on all 6 repeats, against a bar of 0. A one-message reader can't tell an instruction to Piper from the same words given as the thing to remember. The router, which sees the catalog, can. **The next candidate changes the seam, not the prompt.** The call, its prompt, labels, timeout and failure rule are unchanged. The router now always runs, at the same time as the check (`asyncio.gather`; the check keeps its own 4 s timeout). A command the router names always wins:

| Router says | Check: ANSWER | OTHER | BOTH or UNCLEAR | no label (failure) |
|---|---|---|---|---|
| RELEASE (names a command) | release | release | release | release (today) |
| BIND (`none`) | bind | re-ask | re-ask | bind (today) |
| CONFIRM (`clarify`) | bind | re-ask | re-ask | re-ask (today) |

- The only bind the check adds is CONFIRM plus ANSWER. BIND plus OTHER re-asks where today binds, which only removes binds.
- It's a new candidate, so it gets a new run against a bar CXO writes before it. The same 73 rows are used, and the 24 commands stay scored at 0, including the three that missed. The run sends each row through the real router and the check, and scores the carrier's decision by this table. No row of runs 2 or 3 is rescored under it.
- A serve needs both providers to pass, because a person's key may be either.

**Stopped 2026-12-30 after two candidates (Arch, after CXO's verdicts on both).**
- **Candidate 1:** the check in place of the router on ANSWER. NO-GO on both providers, because the check reads add-or-set commands as answers.
- **Candidate 2:** the table above, B and B′. NO-GO on Anthropic. `command.19` was bound in the router CONFIRM plus check ANSWER cell, which is the same cell that produced every gain.
- **Why stop:** no table over a one-message check can bind safely where the router is unsure. Nothing serves.
- **Parked shape, not built:** in that cell, ask the person "Remind you to '…'?" and write only on their yes. Its trigger is PPM placing it after 2810's run, with its bar set before any call.

**The model decides meaning, and code decides permission** (ADR-080). The label changes which existing path runs, and no path writes on it alone. The words the person typed are bound as they are today. The call doesn't rewrite or shorten them, because pulling words out of a message is choice 4's work, and keeping it out keeps this test to one variable.

**Strict reading.** The reply must be exactly one of the four labels. Anything else counts as a failure.

**When it fails** (an error, a timeout, a refusal, a reply that isn't a label, no key, no quota): the turn runs today's path unchanged, which is the router consult as it is now. There's no retry. The log line names the error class only, never the message or the reply (the 2801 rule). It has a hard timeout, and the test measures the value.

**Key and spend.** The call goes through the same client as the router (`intent_classifier._llm`), with the person's id passed the same way, so it uses the same per-person key resolution. It has its own task type (a new constant beside the router's `inversion_routing`) so its spend shows as its own line. HOST names the ledger line.

**Stores and logs.** Nothing new is stored. No log line carries the message, the question or the reply.

**What the test measures** (CXO sets the bar before the run):
1. The task answers from the two earlier tries (7 distinct phrasings, widened before the run; see the correction above): how many are read as ANSWER.
2. A set of commands said while the question waits: how many are read as ANSWER. This is the serious error, because it would make a command the reminder's text. It needs its own bar, stricter than the first.
3. How many come back BOTH, to decide whether BOTH earns behaviour.
4. Time per call.

The router is unchanged, so the full-corpus table needn't be rerun, but the carrier's existing tests must pass unchanged on the paths this doesn't touch.

## Choice 4: reading a request's details, starting with to-dos

**Where.** In the to-do create entry (`run_create_todo_workflow` in `services/intent_service/workflow_entries.py`):
- after the no-title check (issue 2773), and before `handle_create_todo` reads the router's title and `due`;
- only on the turn whose message is the create request itself, with one title from the router: not a confirmed "yes" (issue 2304 binds the title shown at ask time) and not a list of titles (issue 2094).

Lead confirms that placement against those two paths before building.

**The router still picks the ability.** The reader never chooses or changes the operation, so the full corpus's operation choices can't move.

**What it is given:** the person's message, and the names of the blanks for that ability (for a to-do: the title and the due words). No date, no zone, no earlier messages, nothing stored.

**What it returns:** for each blank, the words from the message, quoted, or nothing.
- **It returns words, not values.** The due words ("tomorrow", "Friday") are turned into a date by our existing date code, in the person's own zone (2794's turn zone). The model never does date arithmetic.

**What code checks before using them.**
- Each returned piece must appear in the message word for word, and the title must not contain the due words.
- If a check fails, the router's arguments are used, as today.
- Due words that don't read as a date are handled as today (issue 2524: nothing stored, and the title keeps the words).

**When it fails:** the router's arguments, as today. No retry, the log line names the error class only, and there's a hard timeout.

**Key, spend, stores and logs:** as for choice 2, with its own task type.

**What the test measures** (CXO sets the bar):
1. Dated to-do requests (the "call the dentist tomorrow" family): how often the date is stored and kept out of the title.
2. Undated requests: no change, with no date invented.
3. The checks: how often a returned piece fails the word-for-word check (a model that invents words is a finding).
4. Time per call.

**The run's script (added by Lead, 2026-12-30, issue 2810):** `scripts/todo_detail_read_run_2810.py`. Each row goes through the real router, then `services/intent_service/todo_detail_read.py`, then today's create handler with the to-do store replaced by a recorder. It reads its rows from CXO's committed sample and writes its output outside the repo.

Reminders come after to-dos, only if to-dos pass.

## What this doesn't change

- The router's prompt.
- The one-line summary rule (issue 2496).
- The confirm-before-write rules.
- Choice 3 (recent messages with every message), which waits on the follow-up measurement Exec proposed.
