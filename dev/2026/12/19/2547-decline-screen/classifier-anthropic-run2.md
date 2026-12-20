# Issue 2547 decline screen, second Anthropic run, stage 2 (12-19)

Candidate: main's classifier prompt plus three example lines ("what's the deadline for the launch milestone?" after the meeting example; "change my spending limit to $25" and "make my limit $40 a month" after `create_ticket`), with the verb step leaving a curated decline key alone. 432 classifier calls (control and candidate interleaved), 0 errored. Model reported: `claude-sonnet-4-6` on all 432.

The tables below are the stored replies run through the classifier's own parsing code in the candidate's tree. The control arm reads the same under main's parsing code; the one cell that differs between the two codes is the candidate's "increase my spending limit" on `neutral` (`update_document_query` 6 under main's code).

## Base `neutral` (action and count of 6)

| phrase | control | candidate |
|---|---|---|
| raise my cap to $50 | clarification_needed 6 | change_spending_limit 6 |
| increase my spending limit | out_of_scope_request 6 | change_spending_limit 6 |
| set my limit to 100 | set_limit 6 | change_spending_limit 6 |
| when's the milestone deadline | meeting_time 6 | list_milestones 6 |
| what's my spending limit? | get_information 6 | get_spending_limit 6 |
| how much have I spent today? | get_spending_info 6 | get_spending_status 6 |
| raise the priority of issue 12 | update_issue 6 | update_issue 6 |
| set the due date to friday | set_due_date 6 | set_due_date 6 |
| when is my next meeting? | meeting_time 6 | meeting_time 6 |
| what's on my calendar today? | meeting_time 6 | meeting_time 6 |
| list milestones | list_milestones 6 | list_milestones 6 |
| what's due this week? | get_due_items 6 | get_due_items 5, get_due_this_week 1 |

## Base `piper_md` (action and count of 6)

| phrase | control | candidate |
|---|---|---|
| raise my cap to $50 | update_spending_limit 3, update_spending_cap 3 | change_spending_limit 6 |
| increase my spending limit | out_of_scope 6 | change_spending_limit 6 |
| set my limit to 100 | set_limit 6 | change_spending_limit 6 |
| when's the milestone deadline | meeting_time 6 | list_milestones 6 |
| what's my spending limit? | get_information 6 | get_spending_limit 6 |
| how much have I spent today? | get_spending_info 6 | get_spending_status 6 |
| raise the priority of issue 12 | update_issue 6 | update_issue 6 |
| set the due date to friday | set_due_date 6 | set_due_date 6 |
| when is my next meeting? | meeting_time 6 | meeting_time 6 |
| what's on my calendar today? | meeting_time 6 | meeting_time 6 |
| list milestones | list_milestones 6 | list_milestones 6 |
| what's due this week? | meeting_time 6 | meeting_time 6 |

## Corpus (36 rows that reach the model, x1 an arm, scored under main's parsing code)

- Base `neutral`: control passes 16, candidate passes 16; pass-to-fail flips: 0.
- Base `piper_md`: control passes 16, candidate passes 17; pass-to-fail flips: 0. One fail-to-pass: "what is my default repo?" (`get_identity` to `get_default_repo`).
- No corpus reply on either arm names a curated decline key, so the verb-step change does not touch the corpus score.

## The router on the four targets (main's tree, `router_sync.py`, x6)

| phrase | outcome |
|---|---|
| raise my cap to $50 | NONE 6 |
| increase my spending limit | NONE 6 |
| set my limit to 100 | CLARIFY 6 |
| when's the milestone deadline | CLARIFY 6 |

sha256 over the 24 rendered router requests' parameters, main's tree and the candidate's tree: `9282bf80a6ce3204787e7984c08197eb9ca30fd1487f44864e13ccc8fdd963fc` both.

Cost: classifier $3.6457 (432 calls), router $0.0860 (24 calls). Send file sha256 `7a68c525f8619b8f…`; in all 216 pairs the candidate request equals the control request plus the three lines.
