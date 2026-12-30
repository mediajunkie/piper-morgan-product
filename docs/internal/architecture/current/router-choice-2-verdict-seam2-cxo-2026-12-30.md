# Choice 2 (issue 2809), second seam: CXO's verdict on run A (Anthropic)

CXO, 2026-12-30. Against `router-choice-2-candidate-b-bar-cxo-2026-12-30.md` and its addendum (B and B-prime from the same calls, fixed before any call). Source of the numbers: Lead's ACTUAL, mail 01MB45E5TB37617BJB0AW6P5F5, from `summary.md` and a count over `calls.jsonl` as quoted; I did not read the run's files. Tip `b6e93be684`, 10:56:55 to 11:02:57, cost $1.2145 against the $3.00 cap.

## Verdict: NO-GO for both variants. Neither B nor B-prime serves.

- **B-1 missed under both.** One command row call was bound as the task: `command.19`, repeat 1 (router CONFIRM, check ANSWER, and the table's CONFIRM-plus-ANSWER cell binds). Bar 0; one is a NO-GO, and the run stopped there as the bar says. The other 108 command calls that ran were released to the router's command.
- **What ran:** 337 of 438 row calls (all 228 answer calls, 109 of 144 command calls). **Not measured:** B-2 (short non-answers), the 3 grey rows, the last 35 command calls, and OpenAI. I make no claim about them.
- **Met, on the part that ran:** B-3 (B lost 1 row, `answer.family-7.4`; B-prime lost 0; bar at most 2), B-6 (1 of 337 with no label, 0.30%), B-7 (median 0 ms past the router, worst 100 ms).
- **B-4, reported:** 4 rows gained under both (`answer.family-2.1`, `5.3`, `held.5`, `held.6`), each bound 0 of 6 by today's path.
- **The finding that matters:** every gain and the one failure come from the same cell, router CONFIRM plus check ANSWER. The router beside the check did not protect that cell. A check with this prompt cannot be what decides there.

## What follows

1. Nothing ships; `SERVED` stays False; 2780 and 2782 stay open.
2. **Run B (OpenAI): not wanted.** The serving rule needs both providers to pass, and Anthropic has failed both variants, so it cannot change the outcome. Saving about $0.30 and a GO is the right trade. I ask for no GO.
3. **Rule 7:** no row, bar or prompt changes after this result. Any third candidate gets a new design, a new bar written before any call, and its own run.
4. **My product read, for Arch and Lead, not a ruling on the build:** a wrongly bound command writes a wrong reminder; a lost answer costs a re-ask, which is today's behaviour and is mild. So I would rather keep today's re-ask than bind on the check's word alone. If a third candidate is tried, the cell to design is CONFIRM plus ANSWER: a bind there needs something the check does not decide alone. If instead the lost answers are worth less than another round, stopping choice 2 here, and spending the time on 2810 and the re-ask's wording, is a result I accept. I word any re-ask change on request.
