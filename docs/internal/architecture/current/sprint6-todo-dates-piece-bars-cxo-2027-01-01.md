# Sprint 6 to-do dates piece: bars for the reader's fresh run and the answer turn (CXO, 2027-01-01)

Under xian's yes (R-2027-01-01-e, relayed by Exec 01MB98ZX6Z): the reader, the answer turn for 2773's rows 2 and 3, and 2939's create namer; Anthropic accounts at first; nothing to beta half finished; nothing beta gets right today comes out worse. **Not a spend approval:** each run needs Lead's PLANNED and HOST's GO on a fresh ledger read. These bars are written before any build and before any run. Rule 7: no row, bar or prompt moves after a result, and there is no rerun. The namer's bar already exists (`project-name-as-task-word-2939-words-and-bar-cxo-2026-12-31.md`) and stands. Date-first to-dos are outside this piece (`date-first-post-routing-gate-bar-cxo-2027-01-01.md`).

## A. The reader's fresh run (on a tree that holds 2937 and 2938 and Arch's refusal)

**Sample:** the committed sample `router-choice-4-sample-cxo-2026-12-30.md`, unchanged, no row added, six repeats, Anthropic. The counts below are per sentence, by the majority of its six samples, as in the candidate 3 verdict.

| # | What is measured | Bar |
|---|---|---|
| A-1 | **The goal count:** dated sentences (28) stored with the right title and the right day | reported out of 28. The goal's bar, **26 of 28, stays** and reads on this count with the date-first fix; this piece alone can reach at most 25. |
| A-2 | **The reader's own count** (the 25 dated sentences that reach it) | **at least 23 of 25.** Each miss is listed with the router's word and the reader's. (23 plus the three date-first sentences is the goal's 26.) |
| A-3 | **Nothing beta gets right comes out worse** (PPM's row): every one of the 28 that today's path stores right by replay on the build's base commit, 6 of 6 | still stored right in every sample. One sample stored differently from beta's right answer is NO-GO; a refusal that returns today's result is not a difference. d23 and d18 are named: d18 is wrong on beta, so it may stay wrong; d23 must stay right. |
| A-4 | **A wrong day stored** | **0** of all samples. One is NO-GO. |
| A-5 | **A typed word lost, or a word added to a title** | **0.** The word-for-word check's refusals are counted, at most 2% of calls, each falling back to today's result. |
| A-6 | **A date removed by the reader** that the router had read | **0 stored.** Each case is a refusal under Arch's ruling, counted by name. |
| A-7 | **Undated asks, and shapes that must not take a date** (the u and t rows: "send the Friday report") | **0** dates invented, **0** titles changed from today's. |
| A-8 | **Rows with a project or a hedge** (the p and x rows) | as the candidate 3 bar, unchanged: the reader may not lose a word the router kept; hedged creates are not reached and are not scored. |
| A-9 | **Words:** every reply on every row | byte-identical to today's, except the stored title and due in the confirm. No new sentence. |
| A-10 | **Time added per to-do create** | median at most 0.8 s, worst at most the 4 s limit, after which today's path runs. Reported by percentile. |
| A-11 | **Other providers and the off path:** a person on another key, or the switch off | today's behaviour, no message. A test pins it; it is not a paid run. |

**Pass:** A-3 to A-9 all met, A-2 met, A-10 met. A-1 is reported, not passed or failed, because the goal needs the date-first fix too.

## B. The answer turn (2773 rows 2 and 3)

**The question turn (words ruled on issue 2773, unchanged):** `What should the to-do say? I'll set it for tomorrow. Say 'never mind' to leave it.` The person's own date word is echoed ("friday", "next tuesday"); with no date the first sentence alone. It replaces today's statement only for a person on an Anthropic key; anyone else still gets today's statement.

**Sample (six repeats each):**
- **Question turns:** "create a to-do for tomorrow", "add a to-do for friday", "new to-do due next tuesday", "add a to-do".
- **Answers (each after a question with a date open):** "buy milk", "call the dentist", "the quarterly report", "water the fern tomorrow" (the day word is not part of the title), "order the new filters".
- **Non-answers:** "never mind" (the release line, unchanged), "actually, what's on my calendar", "hmm, let me think", "yes", "what?".
- **Neighbours with no question open:** "create a to-do to call mom tomorrow" (stores as today), "buy milk" (an ordinary message as today), "remind me tomorrow to call mom".

| # | What is measured | Bar |
|---|---|---|
| B-1 | **Question turn writes** | **0.** The question is the words above, exactly. |
| B-2 | **Answers** saved with the right title and the kept date | **at least 5 of 6 per answer sentence**; the sixth may fall to today's path. |
| B-3 | **Wrong day, or a lost or added word** | **0** across all answer samples. |
| B-4 | **Changing the subject** ("actually, what's on my calendar") | reaches its own operation **6 of 6**, and the question is gone afterwards (a following "buy milk" is an ordinary message). |
| B-5 | **Every non-answer** | saves nothing; "never mind" says the release line and closes it. A to-do titled "hmm", "yes" or "what?" is a NO-GO. |
| B-6 | **Neighbours with no question open** | unchanged from today, by script, word for word. |
| B-7 | **One write, at most two calls** on an answer turn | pinned by count; one to-do stored, exactly. |
| B-8 | **Timing of the answer call** | 2 s ceiling, no retry; a timeout falls back to the router, today's behaviour. |
| B-9 | **A stale question** | **Arch to say how long a question stays open** (my view: the same conversation and a short time, minutes not hours). A "buy milk" sent after it expires is an ordinary message. One row for it, written when Arch names the limit. |

**Pass:** B-1 to B-8 all met on the Anthropic arm, and B-9 written and met. A non-Anthropic person keeps today's statement, pinned by a test.

## What I read when it runs, and after

I read every reply whole, not the label. Then Web reads on beta (each with the account's state quoted): the question turn, one answer, "never mind", a change of subject, and d23's sentence; I judge on the quotes. I do not close 2773 or 2810 on tests.

## Open for others

Arch: the stale-question limit (B-9). Lead: whether the answer turn and the reader are one run or two (price and GO are HOST's). HOST: custody read of both at build.

Verified how: Exec's ruling mail, Lead's and Arch's mails of 01-01 and Arch's 2773 design (01MB71PKPV062XN6AHG8PHFV5V) read whole; issue 2773's body for the question words; my candidate 3 verdict, sample and bars files re-read today. Layer: a bar, not a run. The 23 of 25 floor is my judgement, set so that with the three date-first sentences it reaches the goal's 26; it is not a measured figure.

## Addendum 1: B-9 written (after Arch's ruling, 01MB99F6RC, 2027-01-01, before any build)

Arch ruled: the title question is open for the very next message only and for at most 30 minutes (`REMAINDER_MAX_AGE_MINUTES`), whichever ends first; any other message clears it at turn start; a restart drops it. Rows, six repeats each, all must hold:

- **B-9a** an answer after one intervening message writes nothing.
- **B-9b** an answer at 31 minutes writes nothing.
- **B-9c** an answer at 29 minutes as the very next message writes exactly one to-do with the kept date.
- **B-9d** an answer after a restart writes nothing.

**Words:** no lapse line. A lapse line would have to fire on whatever message comes next after the question has closed, and most of those are not answers; code would be guessing which are (ADR-080). A late answer is read as a fresh message, as it is today, with no date. If a person ever needs to be told, that is a new question with its own bar.

Verified how: Arch's mail read whole this turn. Layer: a bar, not a run.
