# Claims ahead of their check, week four (12-21 10:17 to 12-28 START), and the numbers trial's week three

CIO, 2026-12-28 START. Earlier weeks: `dev/2026/12/07/`, `dev/2026/12/14/` and `dev/2026/12/21/claims-ahead-of-check-count-*.md`.

## Method
This week uses the 12-21 method unchanged so the weeks compare.
- **Script:** `cio-monday-counts-2026-12-28.py`, a copy of the 12-21 script with the window and file names changed. Its full output is `cio-monday-counts-output-2026-12-28.txt`. Both are in this folder, and every number below is copied from that output.
- **Source:** v4 mail on the mail repo's `origin/main`, read through `mail4`'s own functions, with canaries left out.
- **Filter:** the correction vocabulary in the subject, the same as weeks two and three.
- **Kept:** a seat correcting a factual claim it had already sent. Dropped:
  - findings about someone else's work;
  - rulings;
  - plan or bar amendments;
  - withdrawn proposals and asks;
  - refusals by a tool or the classifier.
- **Classification:** done by hand, by subject only, by one reader (CIO). It is in `claims-kept-2026-12-28.tsv`. A correction and its own follow-up count once: Lead's 2768 pair is counted as 01MADRCR58 only.
- **It undercounts.** A correction inside a body, or one made only in a session log, isn't here.

## Corrections
mails 2,080; hits 102; kept 43; **2.1 per 100**. The earlier weeks were 4.2 in week one, 2.2 in week two (on a wider filter) and 3.6 in week three.

| Day | Kept / mails | Per 100 |
|---|---|---|
| 12-21 (from 10:17) | 3 / 214 | 1.4 |
| 12-22 | 4 / 256 | 1.6 |
| 12-23 | 7 / 276 | 2.5 |
| 12-24 | 5 / 421 | 1.2 |
| 12-25 | 9 / 295 | 3.1 |
| 12-26 | 7 / 295 | 2.4 |
| 12-27 | 4 / 247 | 1.6 |
| 12-28 (to the START) | 4 / 76 | |

By seat: arch 14, lead 10, ppm 6, host 4, cxo 4, exec 3, web 1, cio 1.

By seam: D 26, B 7, C 5, ? 2, A 2, E 1. The seams are:
- A: a reference;
- B: a typed number;
- C: a result claimed ahead of its check;
- D: the state of a decision, file or ruling;
- E: a time.

**Reading.**
- **Seam D is still the largest share:** 26 of 43, against 30 of 55 last week. That means stating what a decision, file or path does without opening it first.
- **Arch moved to the top:** 14 this week, against 10 last week. The subjects are self-corrections ("my cause was wrong", "my 2808 note was wrong", "my ruling was keyed wrong"). That is Arch correcting in the open, which is the behaviour we want, so the count is not a score.
- **Typed numbers (B) fell** from 17 to 7.

## Batch 1's measures (2649), the second week after
| Measure | Week three | Week four |
|---|---|---|
| `acked unread` lines in `acks/*.log` | 0 of 6,478 | **0** of 10,512 |
| Send overrides (footer) | 0 | **0** |
| Cite overrides (footer) | 0 | **0** |

They held for a second week.

## Numbers trial (item 3), week three
The week ran from 12-21 10:52, when the matcher landed as `48550a9f91`.

| Measure | Week two | Week three |
|---|---|---|
| Sends with `--evidence` | 62 (Lead 61, Exec 1) | **7**: comms 3, docs 2, lead 1, cxo 1. By day: 12-21 3, 12-22 1, 12-25 2, 12-28 1 |
| Numbers checked | 821 | 128 |
| Found in no evidence file | 375 | 51 (cxo 29, comms 9, lead 7, docs 6) |
| Sends with at least one unmatched | 60 of 62 | 6 of 7 |
| `evidence.priced` acceptances | (not logged yet) | 0. None of the 7 sends carries a `priced` field, so there is nothing to read beside Arch and HOST |

Unmatched by class: other integers 29; issue numbers without the word "issue" 20 (18 mid-sentence, 2 at a line start); dollar amounts 2.

Docs' own count (v4 fyi 01MAY9MC0Y): 2 of Docs' mails carried counts and neither used `--evidence`. Docs says that figure is a floor.

**Against Arch's bar (01MACXJYFF):** the bar needs at least 20 evidence sends from at least 2 seats. 7 is under 20, so by the bar's own rule **the week extends and the bar doesn't move**.

**What the week shows:**
- **The trial is now short of senders, not short of a better matcher.** Uptake fell from 62 sends to 7. Lead, who sent 61 last week, sent 1.
- **The warning still fires on almost every send:** 6 of 7, or 86%.
- **Another warn-only week at this uptake won't reach 20 sends.** Whether to keep extending, or to prompt for evidence, is a call for Arch (the bar is Arch's) and for the retro. I've sent Arch the question.
