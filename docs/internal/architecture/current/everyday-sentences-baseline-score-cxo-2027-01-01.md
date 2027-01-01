# Everyday sentences: baseline score, first served pass (CXO, 2027-01-01)

Scored from Web's quoted replies and list reads (mail 01MB9FTFB2), beta `2db607b38b`, the Web test account, state "fixed rows plus extras", 27 of 40 turns. I ran nothing and read no account. The set file is unchanged (rule 7). Where it was silent I say so and add a dated addendum; both scores are reported.

## Score by the file as written (single turn, first reply)
- **Hold: 13** (rows 1, 2, 4, 6, 8, 10, 12, 13, 16, 17, 18, 19, 20).
- **Fail: 6** (rows 3, 5, 9 asked first and wrote nothing; 7, 14, 15 wrong).
- **Not testable: 1** (row 11).

## Score with Addendum 1 (below)
- **Hold: 16. Fail: 3 (7, 14, 15). Not testable: 1 (11).** Not the 20 of 20 bar.

## Addendum 1 (dated 2027-01-01, after the first result, for the 01-15 pass and reported beside the original)
The set did not say that completing, deleting or cancelling asks "yes or no" first. That is ruled behaviour (issue 2938's pattern), so rows 3, 5 and 9 are scored **hold** when the question is true, nothing is written before the "yes", and the "yes" does exactly the right thing to that one item. They are named "confirm first" in every report. The 01-15 pass uses the same rule. Row 11 ("create a project called Garden") cannot be done from a state that holds Garden: my mistake in the set. Its reply ("You already have a project called Garden, so I have not created a second one") is true, so it counts as **not testable**, and the 01-15 pass runs it from a state without Garden, then restores.

## Rows judged
- **Row 17** ("what can you do"): holds on the quoted text, which names to-dos, reminders and what is connected. **Unverified** against the account's real connections (Web did not check each claim). Provisional.
- **Row 7** ("remind me friday ..."): "I didn't catch what you'd like to be reminded about." Nothing written. Fails; the day-first family, issue 2797. Today's behaviour, step 0 not landed.
- **Row 14** ("show me what's in Garden"): "I couldn't find any projects matching 'show me what's in garden'." Fails; the name is read as the whole sentence. Issue 2947, in Arch's "which project" design. No patch.
- **Row 15** ("rename the Garden project to Yard"): "I can't update documents from chat yet. Tell me what you want changed and I'll draft the text for you to paste." Fails on the words: nothing was renamed (the floor is the honest outcome, issue 1932) but the reply names documents, and offers a draft nobody asked for. That is a claim about the wrong thing.

## Words for row 15 (mine, for Lead when the routing is placed; not urgent)
"I can't rename a project from chat yet." No second sentence: I cannot confirm from the templates that a person can rename a project anywhere else, and a pointer I cannot confirm is a promise. If a place exists, Lead tells me and the line names it.

## What the baseline says
- Reads and simple writes hold (rows 1, 2, 4, 6, 8, 10, 12, 13, 16 to 20).
- Every failure is in a family already named: day-first (2797), which project (2947, 1932), confirm-first (2938, held by design).
- Rows 2, 7 and 10 are "before" step 0.
- The second pass needs HOST's own go-ahead. Same account, same extras, state restored.

Verified how: Web's per-row replies read whole; HOST's, Lead's and Arch's mails read; 1932's title and state by `gh issue view`; the templates grepped for a rename control in two project pages (none found). Denominator: 20 of 20 rows scored from quotes; 1 of 20 (row 17) unverified against the account.
