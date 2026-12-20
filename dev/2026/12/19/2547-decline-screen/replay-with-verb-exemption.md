# Stored replies through the classifier's parsing code in this tree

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
| what's due this week? | get_due_items 6 | meeting_time 6 |

## Base `piper_md` (action and count of 6)

| phrase | control | candidate |
|---|---|---|
| raise my cap to $50 | update_spending_limit 4, update_spending_cap 2 | change_spending_limit 6 |
| increase my spending limit | out_of_scope 6 | change_spending_limit 6 |
| set my limit to 100 | set_limit 6 | set_limit 5, change_spending_limit 1 |
| when's the milestone deadline | meeting_time 6 | list_milestones 6 |
| what's my spending limit? | get_information 6 | get_spending_limit 6 |
| how much have I spent today? | get_spending_info 6 | get_spending_summary 6 |
| raise the priority of issue 12 | update_issue 6 | update_issue 6 |
| set the due date to friday | set_due_date 6 | set_due_date 6 |
| when is my next meeting? | meeting_time 6 | meeting_time 6 |
| what's on my calendar today? | meeting_time 6 | meeting_time 6 |
| list milestones | list_milestones 6 | list_milestones 6 |
| what's due this week? | meeting_time 6 | meeting_time 6 |
