# Issue 2683: wording screen, main's `piper_md` base against the candidate's

Served: {'anthropic:claude-sonnet-4-6': 48}. 48 replies, synchronous, main and candidate alternating. Layer: the classifier's model call, no conversation context.

- system prompt sha256, main: `d4f08cdc2c686c42d77835b1e7bc1bcb59217bd9bcd952841dcd03fe9f454cbe` (24 requests)
- system prompt sha256, cand: `d4f08cdc2c686c42d77835b1e7bc1bcb59217bd9bcd952841dcd03fe9f454cbe` (24 requests)

## Condition 5 phrases, 6 samples each: on a router-hidden key

| phrase | main | candidate | verdict | main outcomes | candidate outcomes |
|---|---|---|---|---|---|

Rows: {}. Samples passing: main 0 of 0, candidate 0 of 0.

## Routing corpus phrases, 1 sample each: where the corpus expects

| phrase | main | candidate | verdict | main outcomes | candidate outcomes |
|---|---|---|---|---|---|
| show my open issues | 6 of 6 | 0 of 6 | lower | list_issues [visible] x6 | list_open_issues [unregistered] x6 |
| what is my default repo? | 4 of 6 | 1 of 6 | lower | get_default_repo [visible] x4, get_identity [visible] x2 | get_identity [visible] x5, get_default_repo [visible] x1 |
| add label bug to issue owner/repo#107 | 0 of 6 | 6 of 6 | higher | add_label [unregistered] x6 | update_issue [visible] x6 |
| what projects have I archived? | 0 of 6 | 6 of 6 | higher | manage_portfolio [unregistered] x6 | list_archived_projects [visible] x6 |

Rows: {'lower': 2, 'higher': 2}. Samples passing: main 10 of 24, candidate 13 of 24.

## Verdict (pass 2 of the classifier-example screen, base A)

This is pass 2: the four corpus rows that differed at x1 in `example-baseA.md`, x6 on each arm. The candidate is one example line in `services/intent_service/prompts.py` ("what to-dos are in the Website project?" teaching `list_project_todos`), so the system prompt hashes above are equal by design; the arms differ in the user message.

Bar (Arch, mail 01M9ZQYSVY36AGHKJS05FYH8QZ, set before the run): a row fails if the candidate is 2 or more below main, or lands on an unregistered action 2 or more times of 6; "show my open issues" moving at all is a fail; any failing row on either base is NO-GO with no re-measure.

**NO-GO on base A.** "show my open issues": main 6 of 6, candidate 0 of 6, `list_open_issues` (unregistered) six times. "what is my default repo?": main 4 of 6, candidate 1 of 6. Base B was not run.

The same two rows flipped the same way under this morning's unrelated candidate (a section in `config/PIPER.md`, `pass2-cand3.md`): "show my open issues" 6 of 6 to 0 of 6, "add label bug to issue owner/repo#107" 0 of 6 to 6 of 6.
