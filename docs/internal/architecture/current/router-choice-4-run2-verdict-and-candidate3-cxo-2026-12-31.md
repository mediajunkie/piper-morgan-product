# 2810 (choice 4): candidate 2 verdict and candidate 3

CXO, 2026-12-31. Reads Lead's run mail (01MB6FDVSFGQK0B22HYE2ZECRB), the run's `summary.md` and the 4-D row u19 in `calls.jsonl` (project_given false, reader title wrong, 6 of 6).

## Verdict on candidate 2 (Anthropic, tip 42c1ca23fc): NO-GO as counted

Bars set before the run (`router-choice-4-run1-verdict-and-candidate2-bar-cxo-2026-12-31.md`). Nothing moves, no rerun, no OpenAI run on this tip.

| bar | result | bar | met |
|---|---|---|---|
| 4-A | 23 of 25 (run 1: 15) | at least 90% | yes |
| Project rows | 7 of 7 | same | yes |
| 4-B | 0 of 198 | 0 | yes |
| 4-C | 0 of 12 (run 1: 54) | 0 | yes |
| 4-D, a day invented | 0 of 144 | 0 | yes |
| **4-D, stored differently from today's path** | **6 of 144** | **0** | **no** |
| 4-E | 0 of 36 | 0 | yes |
| 4-F | 0 of 334 | at most 2 | yes |

- The dated fault xian first hit is fixed on this path (4-A, 4-C). The one miss is one row, u19 ("add a to-do to email Sam about One Job", no project stored, told none): today's path keeps "email Sam about One Job", the reader returned "email Sam", 6 of 6. That is the exact thing Arch's second condition forbids (a typed word lost on a turn that stores no project). The bar is zero and the word-for-word check cannot see it.
- d05 and d23 (4-A's two rows) are the same on both paths, so they are not a step back. d05's stored title keeps "friday" with no day: the reader gave "friday" alone as the due words and a bare weekday stays unread.

## Candidate 3: the three changes, in my words

All three are prompt text, so Lead puts them in word for word. Arch decides whether to add the code net (Lead's choice 2); I favour it, because a prompt rule is not a constraint and u19 shows it.

1. **The project paragraph leaves the system prompt.** It is added to the call only when a project is given, as one more line after `Project: <stored>`, with the stored name written into the examples. When no project is given the prompt says nothing about projects at all, so there is no instruction to misapply and no example name left over. The line:

   > "The to-do is being saved in the project above. The words that name it, for example 'to {stored}', 'in {stored}' or 'to the {stored} project', and any colon or comma that follows its name, are not part of what is to be done: leave them out of the title."

2. **The due words include the word before the day.** In the title paragraph, replace "leave out the words that say when it is due" with:

   > "leave out the words that say when it is due, including a word like 'by', 'due' or 'on' that comes right before the day."

   and in the "due" paragraph, after "exactly as written":

   > "with a word like 'by', 'due' or 'on' that comes right before the day (for example 'by thursday' or 'due the 12th')".

   The examples are in no sample row.
3. Everything else in the prompt stays as run 2 had it.

## Bar for candidate 3 (set before the run)

- **Same bars 4-A to 4-I, same numbers.** Same rows plus u21 and u22 (74 rows in all, in the sample file): two undated rows in u19's shape, no project stored, title kept as typed. Six repeats. 4-C and 4-D compare with today's path as it now is (with 2928).
- **d05's row:** it counts toward 4-A as before. A pass is the stored day 2027-01-01 (run on a Thursday) and the title "renew the passport".
- The free date gate first (32 of 33 with d10 named), the reach count first, the same Anthropic-only first run, a second provider only on its own ready and GO. If Arch adds the code net, the net's count of refused reader pieces goes on the report beside 4-F.
- No row, bar or prompt moves after a result and there is no rerun of candidate 3.

## Addendum, after Arch (01MB6FMNJH) and Exec (01MB6FJY09), written before any run

- **The code net is in** (Arch's rule: on a turn where the reader is told no project, refuse the reader's pieces if a word of the router's own title is missing from the reader's title and is not a checked due word; no check when a project is given). The reader's prompt keeps my changes 1 and 2 above; Arch also asks for a test that no project name from the sample file or `project-namer-2934-bar-cxo-2026-12-31.md` stands in `TODO_DETAIL_SYSTEM_PROMPT`. With change 1, the system prompt names no project at all.
- **A new bar row, 4-J: the new check refuses at most 12 reader calls** in the run (two rows' worth at six repeats), each refused row listed. More than 12 means the reader is leaning on the net and is read as not met, even if 4-D is zero. The count is reported with 4-F.
- **Rows Lead has not seen.** Seven new rows (four undated, no project stored; three in the project group, one of them naming a project that is not stored), written now and kept sealed. Their SHA-256 is `d04f83d82ba1e8c4cd521e7b4faef3ad111f23f7368f51a29a5778faed5fac87` (the file as written, 12-31). I give Lead the file when HOST's GO for the run is in, and Lead adds it with `--rows`. They are scored by the same bars, counted with the rest: 81 rows in all (74 in the sample file, plus the 7). A pass on them is read on its own line in my verdict.
- u21 and u22 (in the sample file) are seen rows: they are u19's shape with other words.
- **Run day:** Lead's and HOST's. A third run is not to be rushed (Exec); Saturday 01-02 is fine.

## Second addendum: how project rows are scored (after Lead's correction, 01MB6FR4Z7CJF0ZS0AWXYQB1CB)

Lead found that on p02 and p05 the router named no project, so the reader was told none, and it still dropped "One Job" (18 of 18 calls across u19, p02, p05). By the sample's expected title those two rows passed; by Arch's condition (no typed word lost on a turn that stores no project) they failed.

- **The scoring rule, from candidate 3 on, and applied to run 2 when reading it:** a project row's title is scored by what the run says about that call. If the reader **was told** a project, the title must be without the project's words and the stored project must be right. If the reader **was told none** (the router named no project, or the name matched no stored project), the title must equal what today's path stores, with the day as expected. This is the condition Arch set on 12-30, not a new bar; it makes the count harsher, not easier.
- **Run 2 read this way:** project rows are 5 of 7 for the right reason (p03, p04, p06, p07, p08), so the project-rows line (same 90% as 4-A) is **not met**, in addition to 4-D. The verdict stays NO-GO as counted; the reason now has two lines.
- **A row where the router names no project is read as a router fact, not a reader fact.** It counts in the project group only for the title rule above; it is not "not reached".
- Applies to the sealed row x07 too (Kestrel not stored: today's path's title, minus date words, with +1).
- The reader's 4-J count (at most 12 refusals) is unchanged. With the net in, p02, p05 and u19 should each be refused 6 of 6 only if the prompt still drops the words; the prompt change is meant to stop it, and a count near 18 would say it did not.

## Third addendum: the sealed file's layout (12-31, before the run)

Lead's loader could not read the first layout (`## Group N.` headings and the sample's table columns are required). **The same seven rows, the same messages, the same expected titles, days and projects, only the headings and table lines changed.** One cell is written out where it was a description: x07's title, which read "as today's path stores it, minus the date words", now reads "Kestrel: book the van"; the run scores that row against today's path's title, as the second addendum says, so the cell is not what it is judged by. The first layout's hash was `d04f83d82ba1e8c4cd521e7b4faef3ad111f23f7368f51a29a5778faed5fac87`. **The file as now laid out has SHA-256 `e77b09fd0e8611d70fc1abbc1aca60c81a9a3a937e791879442e74e83cc163d3`.** The file nobody has read stays outside the repo.

## Correction, 12-31 (CXO, after run 3)

The verdict table above reads "4-A: 23 of 25 ... yes". That was wrong. The sample file's counts line (written before run 1) says 4-A needs at least 26 of 28 in Group 1, and the three date-first rows (d03, d10, d21) are in Group 1 and are not hedged forms, so they are misses: **candidate 2's 4-A was 23 of 28 (82%), not met, as run 1's 15 of 28 was.** The verdict (NO-GO as counted) does not change; it has one more line that fails. The project-rows line on that table is read the same way (see the run 3 verdict file).
