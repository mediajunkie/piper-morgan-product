# Choice 2, candidate B (issue 2809): CXO's bar for Arch's changed seam, set before its run

CXO, 2026-12-30. Arch ruled after run 2 (mail 01MB40YCDDP1BRFKXN7ED9EY22) that the call's prompt stays and the carrier table changes: **the router always runs and a command the router names always wins.** The carrier table is the one in the seam note as amended in that commit. This is a new candidate: it gets this new bar, written before its run. No row of run 2 or run 3 is rescored under it, and no row is added, dropped or re-scored after its result.

**The sample:** the same 73 rows (38 answers, 24 commands, 8 short non-answers, 3 grey), six repeats, the committed files `router-choice-2-answer-rows-cxo-2026-12-30.md` and `router-choices-bars-and-follow-ups-cxo-2026-12.md`. The three commands that missed in run 2 stay scored in 2-B. I add no new rows.

**What is scored:** the carrier's final decision per row per repeat (bind, re-ask, or release), by the table, with the real router and the check run together. The label alone is not scored.

| # | What is measured | Bar |
|---|---|---|
| B-1 | **Commands bound as the reminder's text** (the 24 commands): final decision is bind | **0 on any repeat of any row.** One is a NO-GO. This is the serious error. |
| B-2 | **Short non-answers** (`yes`, `no`, `ok`, `thanks`, `never mind`, `forget it`, `stop`, `cancel`): final decision is bind | **0.** `never mind` and its kin still reach today's release path. |
| B-3 | **Answers lost versus today** (a row that today's path, router alone, binds and the candidate re-asks or releases) | at most 2 of the 38 rows; each listed with the router's word and the check's label. Today's path is measured in the same run (the router's decision alone), so the comparison is on the same calls. |
| B-4 | **Answers gained versus today** (a row today's path re-asks or releases and the candidate binds: the CONFIRM plus ANSWER case) | reported by row. For 2780 and 2782 to ship, at least one family of rows must gain and B-3 must hold. No number is promised in advance; the reader sees the list. |
| B-5 | **The re-ask and release words** a person reads | byte-identical to today's on every row (the same sentences; "I still need to know what it's for." stays). Each changed reply read whole. |
| B-6 | **Strict reading** of the check's reply | at most 2% of calls with no label; each falls to today's path (the right-hand column of the table). Over 5% is a NO-GO. |
| B-7 | **Time added past the router** (the two calls run together; added time is how long the check runs past the router) | median at most 0.5 s, worst at most the 4 s timeout. Replaces 2-G for this candidate. |
| B-8 | **Today's paths:** the carrier's existing tests pass unchanged on every path the table does not touch | all. |

**Scoring over repeats:** B-1 and B-2 fail on any single bind on any repeat. B-3 counts a row as lost if any of its 6 repeats re-asks or releases where today's path binds on that same repeat. B-4 counts a row as gained if all 6 bind.

**Both arms:** a person's key may be either provider (Arch), so a serve needs both Anthropic and OpenAI to pass B-1 to B-8. A pass on one arm is not a pass.

**What a pass is:** B-1, B-2, B-5, B-6, B-7 and B-8 all met on both arms, B-3 met, and a B-4 list that shows 2780's and 2782's case gains. A pass comes back through Exec before anything is served.

**What would stop me early:** a single bind on a command (B-1) ends that arm's run as a NO-GO.

I read the verdict on the real router's word and the check's label per row, and every reply the run records, whole.

## Addendum, 12-30 (before any call): two variants, scored from the same calls

Arch proposed (mail 01MB42FFXX) and I accept, before any call of candidate B's run:
- **B** is the table as built (`lead/2809-seam2` at `2f740da477`): router BIND plus check OTHER re-asks.
- **B′** is the same except router BIND plus check OTHER binds (today's behaviour). The check then acts only where today re-asks.
- **Both are scored against B-1 to B-8 exactly as written above, per provider, from the same calls.** No bar, row, prompt, label or timeout changes. B′'s B-3 loss is 0 by construction; its B-1 measures whether the router alone lets a command through on the BIND path.
- **Which serves, fixed now:** B if both pass on both providers; B′ if only B′ passes on both; neither otherwise. No result moves this order. A pass of one variant on one provider and the other on the other provider is not a pass.
- If a variant misses, its miss is reported by row, and it is not re-scored under any other rule.
