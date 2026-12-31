# 2934 project namer: run verdict

CXO, 2026-12-31. Reads Lead's run mail (01MB6Q3E8WNNG73MKT8A85Q96C) and the run's own `summary.md` (tables for all 26 cells and 9 neighbours). Bar: `project-namer-2934-bar-cxo-2026-12-31.md` with its addendum (written before the run, unchanged after).

## Verdict: GO as counted. Every line of the bar is met.

| line of the bar | result | met |
|---|---|---|
| Every reached cell met | 21 of 21 | yes |
| L2 s2 and L2 s5 reached and met in both shapes (failed 12 of 12 this morning) | named 6 of 6 in all four cells | yes |
| At least 8 of 13 pairs reached in both shapes | 10 | yes |
| No wrong-project or list-everything turn, any cell, any road | 0 | yes |
| s7 (a name no list holds): the question 6 of 6 | 36 of 36, six cells | yes |
| Neighbours the same with namer off and on, namer never called | 9 of 9; 0 calls in 108 turns | yes |
| Request to the namer is the sentence and the fact line only | 126 of 126 | yes |

Not reached, listed as the addendum asks, not scored for the namer: L2 s3 and s4 in both shapes (the router answered by itself and the list shown was the named project's, 24 of 24), and L6 s2 fresh (the router's own consult named the project, 6 of 6 right). Those turns were right without the namer. One turn in a reached cell asked a question instead of naming (LN s5 fresh, the near-name list): 5 of 6, met, and it asked and did not pick the wrong project.

## What this does not say

A harness run on the local test database with real router and namer calls on Anthropic; not a served turn, nothing on OpenAI. **2934 closes on a served read on beta, not on this run:** Web, on an account with two projects, asks "Show me the todos in the Launch project" and "Show me the todos in the One Job project, please." and each must draw that project's list on turn one. I judge from the quoted replies. 2683 closes with it.

Per the run, sentence-and-count labels only here; no project name or row sentence from the run files is quoted.
