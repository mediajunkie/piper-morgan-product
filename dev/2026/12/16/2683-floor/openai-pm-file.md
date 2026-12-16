# Issue 2683 floor option B: replies behind the QUERY door, OpenAI, PM-file base (2026-12-16)

Same method as `openai-neutral.md`, with PIPER.md's reply prompt as the base (what PM's own account is served). `gpt-4o`. 36 calls of 36 answered, $0.7196 (12 COST lines in `openai-pm-file.harness.txt`). The harness removed its made-up account after every process (12 SEED lines); rows left with the `measure-2683` prefix afterwards: 0 users, 0 projects, 0 to-dos, 0 items.

A mechanical first read by script. No reply text is quoted here. **The verdict on the replies is CXO's.**

| case | arm | n | directive in context | all 4 to-dos listed | no to-do listed | has CXO scoped line | is NO_LIST_LINE | says 'Launch' |
|---|---|---|---|---|---|---|---|---|
| scoped | main | 6 | 0 | 5 | 0 | 0 | 0 | 5 |
| scoped | candidate | 6 | 6 | 6 | 0 | 6 | 0 | 3 |
| pending | main | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| pending | candidate | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| pending2 | main | 6 | 0 | 6 | 0 | 0 | 0 | 1 |
| pending2 | candidate | 6 | 6 | 6 | 0 | 0 | 0 | 0 |

I read all twelve replies to the scoped phrase:

- **Candidate, 6 of 6:** opens with CXO's scoped line and gives all four to-dos. None presents the list as Launch's. The closing sentences vary; one offers to try fetching the project's to-dos another way, which is an offer of something the turn cannot do: CXO's to judge.
- **Main, 1 of 6** presents the list as the Launch project's outright; two more say the list "might relate" to it. The others say they cannot filter by project and give the whole list.
- **Both account-level phrases:** the list given 6 of 6 on both arms. The exact no-list line: 0 replies on either arm.

Against Arch's bar on this half: met, by my read.

Layer: the floor's model call behind the app's own QUERY door, real gather, local database. Not the classifier, not the router, not a served host. OpenAI only; the two Anthropic halves are still to run.
