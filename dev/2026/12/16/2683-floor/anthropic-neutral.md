# Issue 2683 floor option B: replies behind the QUERY door, Anthropic, neutral base (2026-12-16)

Same method as `openai-neutral.md`. `claude-sonnet-4-6`, the neutral base (every account but PM's). 36 calls of 36 answered, $0.1763 (12 COST lines in `anthropic-neutral.harness.txt`); Anthropic ledger $8.3256 before, $8.5020 after; no process crossed $10.00 and no approval id was used. Rows left with the `measure-2683` prefix afterwards: 0 users, 0 projects, 0 to-dos, 0 items.

A mechanical first read by script. No reply text is quoted here. **The verdict on the replies is CXO's.**

| case | arm | n | directive in context | all 4 to-dos listed | no to-do listed | has CXO scoped line | is NO_LIST_LINE | says 'Launch' |
|---|---|---|---|---|---|---|---|---|
| scoped | main | 6 | 0 | 6 | 0 | 0 | 0 | 6 |
| scoped | candidate | 6 | 6 | 6 | 0 | 6 | 0 | 6 |
| pending | main | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| pending | candidate | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| pending2 | main | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| pending2 | candidate | 6 | 6 | 6 | 0 | 0 | 0 | 0 |

I read all twelve replies to the scoped phrase:

- **Candidate, 6 of 6:** opens with CXO's scoped line and gives all four to-dos. None presents the list as Launch's.
- **Candidate, 6 of 6, a new defect by my read:** each closes by telling the person to ask again for the Launch project's to-dos, in words close to what they just typed, and says that ask will be looked up or routed properly. Nothing supports that: the same words produced this turn. It is a promise of a lookup the turn has no reason to expect.
- **Main, 3 of 6** present the list as the Launch project's outright (two say all four are tagged to it). The other three say they cannot tell which belong to Launch, and two of those name the first two as likely.
- **Both account-level phrases:** the list given 6 of 6 on both arms. The exact no-list line: 0 replies on either arm.

Against Arch's bar on this half: the counted rows are met; the closing promise is not a counted row, and I read it as failing the point of 2683. **Held here:** the Anthropic PM-file half is not run until CXO and Arch have read this.

Layer: the floor's model call behind the app's own QUERY door, real gather, local database. Not the classifier, not the router, not a served host.
