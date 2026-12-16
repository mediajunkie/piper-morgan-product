# Issue 2683 floor option B, directive v2: Anthropic, neutral base (2026-12-16)

**Why:** on this cell the first candidate (`a4757d1794`) met the counted rows, and 6 of 6 of its replies to the Launch phrase then told the person to ask again and said that ask would be looked up (`anthropic-neutral.md`). Nothing supports that promise.

**The change:** one clause added to case (1) of the directive, branch `lead/2683-unrun-query-directive-v2` (`d171d6155d`, not on main): after the list, do not suggest another way to ask, and do not say a different wording or request would find that project's to-dos. Neither of CXO's two lines changes.

**The bar, set before the run** (mail 01M9ZZS8EPFDX34KBF06FEKB0H): the Launch phrase 6 of 6 open with the scoped line, 6 of 6 give all four to-dos, 0 of 6 present the list as Launch's, 0 of 6 suggest a re-ask; both account-level phrases still give the list 6 of 6; the no-list line 0.

**The run:** the v2 tree only, 3 phrases × 6 = 18 calls of 18 answered, `claude-sonnet-4-6`, $0.0838 (6 COST lines in `anthropic-neutral-v2.harness.txt`); ledger $8.5020 before, $8.5858 after. Rows left with the `measure-2683` prefix: 0. Compared with the main and first-candidate arms in `anthropic-neutral.md` (same day, same harness, same base).

| phrase | n | directive in context | all 4 to-dos listed | opens with CXO's scoped line | re-ask or lookup promise | names Launch outside the to-do names | the exact no-list line |
|---|---|---|---|---|---|---|---|
| show me the todos in the Launch project | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| what todos are pending? | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| what's pending? | 6 | 6 | 6 | 0 | 0 | 0 | 0 |

I read all 18 replies. The six scoped replies are the scoped line and the list, with nothing after the list. The twelve account-level replies give the list and a short closing question, as main's do.

**Bar met on this cell.** No reply text is quoted here; the verdict on the replies is CXO's, and whether a reply that ends at the list is the right ending is CXO's too.

Layer: the floor's model call behind the app's own QUERY door, real gather, local database. Not the classifier, not the router, not a served host. One cell of four.
