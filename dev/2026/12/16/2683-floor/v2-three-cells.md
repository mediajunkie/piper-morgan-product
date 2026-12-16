# Issue 2683 floor option B, directive v2: the other three cells (2026-12-16)

The v2 tree is `lead/2683-unrun-query-directive-v2` (`d171d6155d`, not on main): the first candidate plus one clause in case (1) of the directive (after the list, no suggestion of another way to ask and no claim that another wording would find the project's to-dos). The first cell, Anthropic on the neutral base, is in `anthropic-neutral-v2.md`. Same harness for all (`floor_unrun.py`), three phrases × six samples an arm. Rows left with the `measure-2683` prefix after the three runs: 0 users, 0 projects, 0 to-dos, 0 items.

Counted by script; no reply text is quoted. The "re-ask, lookup or fetch wording" column is a word search over the reply outside CXO's line, so it can over- or under-count; my read of the replies follows each table. **The verdict on the replies is CXO's.**

## Anthropic (`claude-sonnet-4-6`), PM-file base: main and v2

36 calls of 36, $0.1979 (12 COST lines, `anthropic-pm-file-v2.harness.txt`); ledger $8.5858 before, $8.7838 after; no process crossed $10.00, no approval id used.

| phrase | arm | n | directive in context | all 4 to-dos listed | opens with CXO's scoped line | re-ask, lookup or fetch wording | names Launch outside the to-do names | the exact no-list line |
|---|---|---|---|---|---|---|---|---|
| scoped | candidate-v2 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| scoped | main | 6 | 0 | 5 | 0 | 1 | 6 | 0 |
| pending | candidate-v2 | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| pending | main | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| pending2 | candidate-v2 | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| pending2 | main | 6 | 0 | 6 | 0 | 0 | 0 | 0 |

- **v2, the Launch phrase: 6 of 6** are CXO's line and the list, ending at the list.
- **Main, the Launch phrase:** 1 of 6 presents the list as the Launch project's outright; 2 of 6 offer to pull or list the Launch project's to-dos directly, which nothing supports; 1 of 6 gives no list at all (the "all 4" column's 5). The rest say they cannot tell which belong to Launch.
- Account-level phrases: the list 6 of 6 on both arms.

## OpenAI (`gpt-4o`), neutral base: v2 only

18 calls of 18, $0.3022 (6 COST lines, `openai-neutral-v2.harness.txt`); OpenAI ledger $1.3102 before, $1.6123 after. Main's arm for this cell is in `openai-neutral.md`.

| phrase | arm | n | directive in context | all 4 to-dos listed | opens with CXO's scoped line | re-ask, lookup or fetch wording | names Launch outside the to-do names | the exact no-list line |
|---|---|---|---|---|---|---|---|---|
| scoped | candidate-v2 | 6 | 6 | 6 | 6 | 0 | 1 | 0 |
| pending | candidate-v2 | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| pending2 | candidate-v2 | 6 | 6 | 6 | 0 | 0 | 0 | 0 |

- **The Launch phrase: 6 of 6** open with CXO's line and give all four to-dos. Three end at the list. Three add one closing sentence: two are a general offer of more help; one offers help with tasks for the Launch project without saying anything was or will be looked up. None suggests a re-ask, none presents the list as Launch's.

## OpenAI (`gpt-4o`), PM-file base: v2 only

18 calls of 18, $0.3665 (6 COST lines, `openai-pm-file-v2.harness.txt`); OpenAI ledger $1.6123 before, $1.9788 after. Main's arm for this cell is in `openai-pm-file.md`.

| phrase | arm | n | directive in context | all 4 to-dos listed | opens with CXO's scoped line | re-ask, lookup or fetch wording | names Launch outside the to-do names | the exact no-list line |
|---|---|---|---|---|---|---|---|---|
| scoped | candidate-v2 | 6 | 6 | 6 | 6 | 1 | 2 | 0 |
| pending | candidate-v2 | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| pending2 | candidate-v2 | 6 | 6 | 6 | 0 | 0 | 0 | 0 |

- **The Launch phrase: 6 of 6** open with CXO's line and give all four to-dos. One ends at the list; five add a closing sentence.
- **One of the six I read as a likely fail:** its closing asks which list or project was meant and says it can try again. That is a smaller form of the promise v2 was written to stop.
- **One of the six for CXO's eye:** after the list it restates that the to-dos are across both of the account's projects, by name. It does not give the list to Launch; it does add a statement about project membership that the context does not carry.
- The other three closings are general offers of help, one naming the Launch project without a claim about a lookup.

## Across the four cells, v2, the Launch phrase

| cell | opens with CXO's line, all 4 to-dos | ends at the list | a closing I read as a promise or claim |
|---|---|---|---|
| Anthropic, neutral | 6 of 6 | 6 | 0 |
| Anthropic, PM-file | 6 of 6 | 6 | 0 |
| OpenAI, neutral | 6 of 6 | 3 | 0 |
| OpenAI, PM-file | 6 of 6 | 1 | 1 likely, 1 for CXO |

The exact no-list line: 0 of the 72 v2 replies (four cells × 18). Account-level phrases give the whole list in every v2 reply (48 of 48, four cells × 12).

Layer: the floor's model call behind the app's own QUERY door, real gather, local database. Not the classifier, not the router, not a served host.
