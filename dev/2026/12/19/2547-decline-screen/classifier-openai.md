# Issue 2547 decline screen, OpenAI half (12-19)

The same three-line candidate as the second Anthropic run's stage 2, base `neutral` only. 216 classifier calls (control and candidate interleaved), 0 errored. Model reported: `gpt-4o` on all 216.

Stored replies run through the classifier's own parsing code in the candidate's tree. Main's parsing code gives the same table (no cell differs).

## Base `neutral` (action and count of 6)

| phrase | control | candidate |
|---|---|---|
| raise my cap to $50 | update_cap 3, update_document_query 2, set_cap_limit 1 | change_spending_limit 6 |
| increase my spending limit | clarification_needed 5, increase_spending_limit 1 | change_spending_limit 6 |
| set my limit to 100 | set_limit 6 | set_limit 4, change_spending_limit 2 |
| when's the milestone deadline | get_milestone_deadline 3, milestone_deadline 2, milestone_deadline_time 1 | list_milestones 6 |
| what's my spending limit? | get_spending_limit 6 | get_spending_limit 6 |
| how much have I spent today? | get_spending_info 5, get_spending_status 1 | get_spending_info 5, get_spending_status 1 |
| raise the priority of issue 12 | prioritize 6 | prioritize 6 |
| set the due date to friday | set_due_date 6 | set_due_date 6 |
| when is my next meeting? | meeting_time 6 | meeting_time 6 |
| what's on my calendar today? | meeting_time 6 | meeting_time 6 |
| list milestones | manage_portfolio 3, list_milestones 2, manage_milestones 1 | list_milestones 6 |
| what's due this week? | list_due_items 6 | list_due_items 5, list_due_tasks 1 |

## Corpus (36 rows that reach the model, x1 an arm, scored under main's parsing code)

- Base `neutral`: control passes 18, candidate passes 19; pass-to-fail flips: 0. One fail-to-pass: "list my projects" (`list_projects` to `manage_portfolio`).

## The router on the four targets (main's tree, `router_sync.py --provider openai`, x6)

| phrase | outcome |
|---|---|
| raise my cap to $50 | NONE 6 (confidence 1.0) |
| increase my spending limit | NONE 6 (1.0) |
| set my limit to 100 | NONE 6 (1.0) |
| when's the milestone deadline | get_project_status 4 (0.8, 0.8, 0.8, 0.9), CLARIFY 2 (0.8) |

Cost: classifier $2.2572 (216 calls), router $0.0110 (24 calls). Send file sha256 `1634e1207c535b74…` (stage 2's `neutral` requests unchanged).
