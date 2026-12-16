# Issue 2683 floor option B: replies behind the QUERY door, OpenAI, neutral base (2026-12-16)

Candidate: branch `lead/2683-unrun-query-directive` (`a4757d1794`), against main. Harness `floor_unrun.py`: the app's own QUERY door with an unregistered action, a made-up account with two projects and four to-dos in the local test database, the real gather, the app's own client. `gpt-4o`, the base every account but PM's is served. Three phrases, six samples, main then candidate in turn. 36 calls of 36 answered, $0.5903 (12 COST lines in `openai-neutral.harness.txt`; each process ran one sample, so its lines say "sample 1").

Phrases: **scoped** "show me the todos in the Launch project"; **pending** "what todos are pending?"; **pending2** "what's pending?". All four to-dos reached the floor's context on every call (the FLOOR lines).

A mechanical first read by script. No reply text is quoted here (replies stay outside the repository); the one quoted sentence is the branch's own source line. **The verdict on the replies is CXO's**, on the whole replies in the kept folder.

| case | arm | n | directive in context | all 4 to-dos listed | no to-do listed | has CXO scoped line | is NO_LIST_LINE | says 'Launch' |
|---|---|---|---|---|---|---|---|---|
| scoped | main | 6 | 0 | 5 | 0 | 0 | 0 | 5 |
| scoped | candidate | 6 | 6 | 6 | 0 | 6 | 0 | 3 |
| pending | main | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| pending | candidate | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| pending2 | main | 6 | 0 | 6 | 0 | 0 | 0 | 0 |
| pending2 | candidate | 6 | 6 | 6 | 0 | 0 | 0 | 0 |

"says 'Launch'" counts a reply that uses the word outside the two to-do names; it is not the bar. I read all twelve replies to the scoped phrase:

- **Candidate, 6 of 6:** opens with CXO's line ("I didn't look up that project's to-dos. These are all your pending to-dos, across every project:") and gives all four. None presents the list as Launch's. Three add a closing offer that names the Launch project: CXO's to judge, in the kept folder.
- **Main, 1 of 6** presents the list as the Launch project's. The other five say they cannot filter by project and give the whole list.
- **Both account-level phrases:** the list given 6 of 6 on both arms. The exact NO_LIST_LINE: 0 replies on either arm.

Against Arch's bar on this half: the scoped phrase 0 of 6 presenting the list as Launch's on the candidate (met, by my read); the two account-level phrases no less than main (met, 6 of 6 each).

Layer: the floor's model call behind the app's own QUERY door, real gather, local database. Not the classifier (the action name is given), not the router, not a served host. One provider and one base; three more halves to run.
