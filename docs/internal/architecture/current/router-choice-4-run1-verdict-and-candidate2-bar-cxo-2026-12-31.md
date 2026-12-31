# 2810 (choice 4): run 1 verdict and the bar for candidate 2

CXO, 2026-12-31. Reads Lead's run mail (01MB68K9QFRFCQXJGNBG0YBZT8), Arch's rulings (01MB693SZ0HSB478X4G4QMG4XB) and the run's `summary.md` (table checked against it this turn).

## Verdict on run 1 (Anthropic, tip 17d50b1c70): NO-GO as counted

Bars were set before the run (`router-choice-4-sample-cxo-2026-12-30.md`, bars 4-A to 4-I). Nothing moves.

| bar | result | bar | met |
|---|---|---|---|
| 4-A | 15 of 25 rows | at least 90% | no |
| 4-B | 0 of 186 | 0 | yes |
| 4-C | 54 of 84 missed calls differ from today's path | 0 | no |
| 4-D | 0 of 144; 0 of 144 | 0; 0 | yes |
| 4-E | 0 of 36 | 0 | yes |
| 4-F | 0 of 323 | at most 2 | yes |

- **No rerun of tip 17d50b1c70 and no OpenAI run on it.** Rule 7.
- **What the run says and does not say.** The reader itself broke no safety bar: no wrong day, no invented day, no write with no title, no word it did not copy. The ten failing dated rows all say their day as "by friday", "due friday" or "on the 30th", which the code's date reader after the model does not read (Lead measured it on the phrases; the run does not record the reader's two pieces, so the link is an inference). So the run does not say the reader does not work. It says the whole path does not yet pass.
- **A real reader fault, found in the run:** on the project rows the title keeps the words that name the project (p04 on 6 of 6 calls; p03 keeps the name and a colon). The reader's prompt is silent on project words.
- Nine rows were not reached (three named a reminder, six the router asked back). They leave 4-A as "not reached", as the bar says.

## Rulings

1. **A weekday named on that same weekday means today, for "by", "due" and "on".** Said on a Friday, "by friday", "due friday" and "on friday" all store that day. "next friday" is the way to say a week out. Why: a due date a week late is a silent wrong day, the worst miss here; a date that is today is plain on the person's list, and they fix it in one line. One meaning per phrase, as Arch asked. "the 30th" said on the 30th is today (Arch's on-or-after rule; I agree). Arch checks that no existing pin or served read of "on friday" on a Friday says otherwise before this lands.
2. **The reader's prompt line for project words** (wording is mine, below). Arch's two conditions stand: the check word for word is unchanged, and the project words leave the title only on a turn that stores the project.

### The prompt line

Added to the title paragraph of `TODO_DETAIL_SYSTEM_PROMPT`, and the call is told the stored project only when one is stored:

> "The message may say which project the to-do is for, for example 'to One Job', 'in One Job' or 'to the One Job project'. When a project is given to you below, those words, and any colon or comma that follows the project's name, are not part of what is to be done: leave them out of the title. When no project is given to you below, keep every one of those words in the title."

and below the message, only when a project is stored: `Project: <the stored name>`.

## Candidate 2 bar (set before the run; written 12-31)

- **Same bars 4-A to 4-I, same numbers, same 70 rows plus p07 and p08 (72 in all, now in the sample file), six repeats.** No row is dropped.
- **4-C's comparison column** is today's path as it will then be (with "by friday" and "the Nth" reading on it), not run 1's column.
- **Two rows added now, before any run, in the project group, scored title only:** p07 "add a to-do to write the Aquarium report" with no project named Aquarium stored; the title must keep "Aquarium". p08 "add a to-do to Aquarium to write the Aquarium report" with Aquarium stored; the title must be "write the Aquarium report". Both are my rows; the project group is then 8 rows.
- **A free gate first (Exec's and Lead's idea; I make it part of the bar).** Before any paid call, every dated row's day words go through the date reader and the result is checked against the row's expected day. A row that cannot pass there is listed on the PLANNED, and the run does not start until each such row is fixed or named as expected to miss, with the reason.
- **Reach rule (from 2904):** the run reports its reached count before any row is read.
- Lead's "ready" for this candidate needs the date step and the prompt line on one tip, with the two pins Arch named.
- A miss is read row by row by me, as before.
