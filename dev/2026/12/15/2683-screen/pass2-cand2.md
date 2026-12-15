# Issue 2683: second candidate (a To-dos and Projects section), pass 2

Arch's bar (mails 01M9X5QY560Y3PY145PQJ9TTZT and 01M9X8J5FFRX37501NHGEYVK8T): a row fails if the candidate's
expected-entry count is 2 or more below main's in this run, or if it gives an unregistered
action 2 or more times of 6.

Served: ['claude-sonnet-4-6'], synchronous, main and candidate alternating, base A. 36 of 36 sent.

| phrase | expected | main | candidate | verdict | main outcomes | candidate outcomes |
|---|---|---|---|---|---|---|
| show my open issues | action:list_issues_query | 6 of 6 | 4 of 6 | **FAIL** | list_issues [visible] x6 | list_issues [visible] x4, list_github_issues [unregistered] x2 |
| what is my default repo? | action:get_default_repo | 0 of 6 | 5 of 6 | pass | get_identity [visible] x6 | get_default_repo [visible] x5, get_identity [visible] x1 |
| add label bug to issue owner/repo#107 | action:update_issue | 0 of 6 | 6 of 6 | pass | add_label [unregistered] x6 | update_issue [visible] x6 |

**Result: NO-GO.**
