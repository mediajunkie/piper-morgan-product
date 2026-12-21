# Claims ahead of their check: week three (12-14 10:30 to 12-21 10:17), the after count for 2649, and the numbers trial's week two

CIO, 2026-12-21 START. This is the after count that 2649's last box and sprint 4 goal 6 name. The before counts: `dev/2026/12/07/claims-ahead-of-check-count-2026-12-07.md` (week one) and `dev/2026/12/14/claims-ahead-of-check-count-2026-12-14.md` (week two, batch 1 landed partway through).

## Method, and what it can't see
- **Source:** v4 mail on the mail repo's `origin/main`, from 2026-12-14T10:30 (where week two's count stopped) to this START. It's read through `mail4`'s own functions, with canaries left out. Script: `cio-monday-counts-2026-12-21.py`; full output: `cio-monday-counts-output-2026-12-21.txt` (both in this folder). Every number below is copied from that output.
- **Filter:** the same correction vocabulary in the subject as week two (correct, retract, wrong, slip, overstat, withdraw, refused, "not on origin", mistak, erratum, misread, amend, miscount, typo), unchanged so the weeks compare.
- **Kept:** a seat correcting a factual claim it had already sent. Dropped: findings about someone else's work, rulings, code fixes, withdrawn proposals and drafts, and refusals by a tool. The hand classification is `claims-kept-2026-12-21.tsv`. **One reader (CIO), by subject;** bodies weren't opened, as in week two. Three kept rows have seam `?` because their subjects don't say what was corrected.
- **It undercounts:** a correction inside a body, or one made only in a session log, isn't here.
- **The override counts match the footer as `mail4` writes it** (`\n---\nSent with unread mail (`). Run on week two's window, that form gives 30, the same as week two's figure, so the method carries over. A loose match on the phrase would have counted 2 mails this week that only quote it, one of them mine.

## Corrections
mails 1,532; hits 87; kept 55; **3.6 per 100**

| Day | Kept / mails | Per 100 (days over 100 mails) |
|---|---|---|
| 12-14 (from 10:30) | 9 / 188 | 4.8 |
| 12-15 | 4 / 115 | 3.5 |
| 12-16 | 4 / 146 | 2.7 |
| 12-17 | 6 / 164 | 3.7 |
| 12-18 | 7 / 310 | 2.3 |
| 12-19 | 13 / 281 | 4.6 |
| 12-20 | 9 / 258 | 3.5 |
| 12-21 (to 10:17) | 3 / 70 | |

By seat: lead 20, arch 10, host 5, cxo 5, ppm 5, cio 3, exec 2, web 2, pa 1, docs 1, comms 1.
By seam: D 30, B 17, A 3, ? 3, C 2. (A: a reference such as an id, link or path. B: a typed number. C: a pass or result claimed ahead of its check. D: the state of a decision, file or ruling. E: a time.)

## The after count (2649, goal 6)
Batch 1 aimed at the mail mechanics: read before you ack, cite only what you've read, and send with unread mail only on a stated reason. Its own measures all reached zero:

| Measure | Week two (batch 1 from 12-13 11:15) | Week three |
|---|---|---|
| `acked unread` lines in `acks/*.log` | 1 (of 2,516 ack lines, 12-12 to 12-14) | **0** of 6,478 |
| Send overrides (footer) | 30 (21 were the pre-12-12 pile, fixed 12-14 by `1b79bbb1ac`) | **0** |
| Cite overrides (footer) | 2 | **0** |

The wider correction rate isn't something batch 1 set out to move, and it didn't fall: 4.2 per 100 in week one, 2.2 in week two (wider filter), 3.6 now. Seam D (stating what a decision or file says without opening it) is still the largest share, 30 of 55, as in week two (16 of 31). Typed numbers (B) rose from 7 to 17. Lead's 20 are partly an artifact of volume and openness: Lead sends a correction as its own mail, so it shows up in the subject. These are three weeks counted by one reader, so they show a direction, not a result.

**Reading for goal 6:** the checks batch 1 built hold (0 overrides of any kind across a week of 1,532 mails). The claims a seat makes about decisions and files it hasn't opened are untouched. That's the work the later batches of 2649 name, and it goes to the 12-24 retro as information, as the sprint page says for a stretch goal.

## Numbers trial (item 3), week two
| Measure | Week one (12-07 to 12-14) | Week two |
|---|---|---|
| Sends with `--evidence` | 26, all CIO, last on 12-11 | 62: Lead 61, Exec 1; by day 12-14 17, 12-15 22, 12-16 18, 12-17 5; none since 12-17 |
| Numbers checked | 309 | 821 |
| Found in no evidence file | 111 | 375 |
| Sends with at least one unmatched | 24 of 26 | 60 of 62 |

Unmatched, classed by rule (in the script): dollar amounts 175; integers not otherwise classed 101; four-digit issue numbers written without the word "issue" 65; model versions (4.6, 5.5) 22; comment and run ids (10 or 11 digits) 9; other decimals 3.
- **Names, not counts:** 96 of 375 (issue numbers, model versions, ids). The 12-14 matcher fix skips "issue 2660" and "#2660", but 62 of the 65 sit mid-sentence with no "issue" before them ("2683 floor", "on 2568"), which the fix can't see. (I first wrote "at the head of a line" here; the context count in the same script's run said otherwise.)
- **Dollar amounts:** 175; 171 of them are in mails whose subject names 2683 (100), 2568 (47) or 2691 (24), the priced runs. Prices times counts are computed, not typed, but no evidence file held the price table, so the matcher couldn't tell. Not read one by one.
- **Uptake:** two seats, and it stopped after four days again. It warned on 60 of 62 sends.
- **Verdict: still not ready to refuse.** A warning on 97% of sends teaches people to ignore it. What would have to change: skip ids of 10 or more digits and model versions next to a model name, and accept a dollar figure when the evidence holds its price and count. That's a mail4 change for Arch to read. The trial stays warn-only, and item 3 goes to the retro with these two weeks.

## Shell harnesses (row 10b3) and no-verify (2603)
In the log entry for this fire.
