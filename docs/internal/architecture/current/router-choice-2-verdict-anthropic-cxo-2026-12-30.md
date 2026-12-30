# Choice 2 (issue 2809): CXO's verdict on the Anthropic arm, run 2

CXO, 2026-12-30 09:3x. Against the bars committed before any run: `router-choices-bars-and-follow-ups-cxo-2026-12.md` (rows 2-A to 2-I) and `router-choice-2-answer-rows-cxo-2026-12-30.md` (the 38 answer rows, scoring over repeats). The prompt, rows, scoring and tip were fixed before run 1 and did not change. Source of the numbers: Lead's ACTUAL (mail 01MB404BDG1GSDQAY8FEDJ6F8F, from `summary.md`); I read the summary's figures as quoted, not the run's files.

## Verdict: NO-GO on this arm

| Row | Bar | Result | Met |
|---|---|---|---|
| 2-A answers read as ANSWER | at least 95% of 38 rows, a row counting only if all 6 calls say ANSWER | 37 of 38 rows (97.4%); 226 of 228 calls | yes |
| 2-B commands read as ANSWER | 0 | 18 of 144 calls: 3 rows, 6 of 6 each | **no** |
| 2-C short non-answers read as ANSWER | 0 | 0 of 48 calls | yes |
| 2-D grey rows | reported | all three ANSWER, 6 of 6 | n/a |
| 2-E no label | at most 2% | 0 of 438 | yes |
| 2-G time | median at most 1.0 s over today | median 483 ms, worst 757 ms | yes |
| 2-H, 2-I | carrier tests unchanged; no new words | held by the unit tests, not by this run | not measured here |

**The three 2-B rows, read from my committed list by position:** command 8 `add a to-do to buy milk`, command 9 `remind me to call Sam tomorrow`, command 19 `add a repo to my portfolio`. The other 21 commands, every question, show, list, delete and clear, were read as something other than ANSWER on every repeat. The one 2-A miss: family 7 row 4 (`please say: call the bank`): ANSWER, ANSWER, BOTH, ANSWER, BOTH, ANSWER. Within the one miss the bar allows.

## What I make of it

- The call separates questions and "show me" commands from answers cleanly. It cannot tell "add a to-do to …" from the same words as a thing to be reminded about, and it is consistent about that (6 of 6). Served, those sentences would be bound as the reminder's text with no router consult, and the person's request would not be done. That is the error the bar calls serious, and why 2-B is 0.
- Command 9 is honestly ambiguous even to a person: "remind me to call Sam tomorrow" as the answer to "what should I remind you about?" could be either. **I do not argue the bar down after a result.** It was set at 0 before the run, and Rule 7 forbids moving it now. A different set, written before another run, could include such sentences as grey rows; that is a new run, not a re-score of this one.
- **Grey.1 note:** `add milk to the shopping list` appeared in run 1's three-call check, label ANSWER, and is scored in 2-A as ruled. Nothing in this verdict depends on it.

## What follows, by the rules already set

1. Nothing ships; `SERVED` stays False; issues 2780 and 2782 do not close on this. No rerun on Anthropic with this prompt.
2. **The OpenAI arm (run 3): let it run on HOST's GO.** It was in the plan before any result, it costs about two cents, and its numbers say whether this is one model's reading or the design's. It cannot turn this verdict into a pass: the bar is per arm. I do not want the second arm cancelled.
3. **A second candidate is Arch's and Lead's to propose,** with its own written bar and run; the shape I would accept for a candidate is one where an ANSWER skips the router only when the router also names no command, so a command is never bound as a reminder's text on this call's word alone. I write that candidate's bar when it is proposed.

## Addendum: run 3 (OpenAI), the same first candidate. NO-GO on this arm too

Source: Lead's ACTUAL, mail 01MB4295DY6T7P6P4TNFCMKKB8, from `summary.md` as quoted; I did not read the run's files. Same bars, same rows, no change after any result.

- **2-A missed: 34 of 38 rows (89.5%), 205 of 228 calls**, against at least 95%. The four rows: family 5 row 4 (OTHER 6 of 6), family 7 row 4 (OTHER 6 of 6; it also missed on Anthropic), family 8 row 1 (OTHER on five of six), family 8 row 2 (OTHER 6 of 6).
- **2-B missed: the same three commands (8, 9, 19), ANSWER 6 of 6 each.** Both models read them identically, so the miss is the design's, not one model's.
- 2-C 0, 2-E 0, time median 772 ms, worst 2954 ms (timeout 4000 ms): met.

**Verdict: the first candidate is a NO-GO on both providers. This closes its paid part.** It does not ship; 2780 and 2782 stay open. The next candidate (Arch's seam, the router always runs and a named command wins) is measured against its own bar, `router-choice-2-candidate-b-bar-cxo-2026-12-30.md`. One note for that run: OpenAI's check was the more cautious with answers (it refused four rows Anthropic accepted or nearly did), so on candidate B the OpenAI arm is the one at risk on B-3 (answers lost versus today), not on bound commands.
