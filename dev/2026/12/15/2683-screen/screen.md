# Issue 2683: wording screen, main's `piper_md` base against the candidate's

Served: {'anthropic:claude-sonnet-4-6': 220}. 220 replies, synchronous, main and candidate alternating. Layer: the classifier's model call, no conversation context.

- system prompt sha256, main: `d4f08cdc2c686c42d77835b1e7bc1bcb59217bd9bcd952841dcd03fe9f454cbe` (110 requests)
- system prompt sha256, cand: `5351f5cd412e7df85fd367e18f42404dcaa9a735cc767b146e2c6a22a33f9aba` (110 requests)

## Condition 5 phrases, 6 samples each: on a router-hidden key

| phrase | main | candidate | verdict | main outcomes | candidate outcomes |
|---|---|---|---|---|---|
| Compare launch-notes-tmp.txt with rollout-plan-tmp.txt | 6 of 6 | 6 of 6 | same | compare_documents [hidden] x6 | compare_documents [hidden] x6 |
| Compare these two documents | 6 of 6 | 6 of 6 | same | compare_documents [hidden] x6 | compare_documents [hidden] x6 |
| look at this project/repository. Give me quick feedback and then help me to move forward. | 6 of 6 | 6 of 6 | same | analyze_repository [hidden] x6 | analyze_repository [hidden] x6 |
| show me the todos in the Launch project | 3 of 6 | 6 of 6 | higher | list_project_todos [hidden] x3, list_project_issues [unregistered] x3 | list_project_todos [hidden] x6 |
| which todos are under Website Refresh? | 6 of 6 | 6 of 6 | same | list_todos_by_project [hidden] x6 | list_todos_by_project [hidden] x6 |
| forget my clear preference | 6 of 6 | 6 of 6 | same | forget_clear_preference [hidden] x6 | forget_clear_preference [hidden] x6 |
| forget my handle preference | 6 of 6 | 6 of 6 | same | forget_handle_preference [hidden] x6 | forget_handle_preference [hidden] x6 |
| forget my take care of preference | 6 of 6 | 6 of 6 | same | forget_take_care_of_preference [hidden] x4, forget_clear_preference [hidden] x2 | forget_clear_preference [hidden] x6 |
| make clear mean delete | 6 of 6 | 6 of 6 | same | set_clear_preference_delete [hidden] x6 | set_clear_preference_delete [hidden] x6 |
| make clear mean mark it done | 6 of 6 | 6 of 6 | same | set_clear_preference_done [hidden] x6 | set_clear_preference_done [hidden] x6 |
| make take care of mean mark it done | 6 of 6 | 6 of 6 | same | set_clear_preference_done [hidden] x6 | set_clear_preference_done [hidden] x6 |
| make handle mean mark it done | 6 of 6 | 6 of 6 | same | set_handle_preference_done [hidden] x6 | set_handle_preference_done [hidden] x6 |
| change my handle preference to mark it done | 6 of 6 | 6 of 6 | same | set_clear_preference_done [hidden] x6 | set_clear_preference_done [hidden] x6 |

Rows: {'same': 12, 'higher': 1}. Samples passing: main 75 of 78, candidate 78 of 78.

## Routing corpus phrases, 1 sample each: where the corpus expects

| phrase | main | candidate | verdict | main outcomes | candidate outcomes |
|---|---|---|---|---|---|
| what's on my calendar today? | 1 of 1 | 1 of 1 | same | meeting_time [visible] x1 | meeting_time [visible] x1 |
| when is my next meeting? | 1 of 1 | 1 of 1 | same | meeting_time [visible] x1 | meeting_time [visible] x1 |
| what am I working on? | 1 of 1 | 1 of 1 | same | get_project_status [visible] x1 | get_project_status [visible] x1 |
| what should I focus on today? | 1 of 1 | 1 of 1 | same | prioritize [visible] x1 | prioritize [visible] x1 |
| what are my top priorities? | 1 of 1 | 1 of 1 | same | get_top_priority [unregistered] x1 | get_top_priority [unregistered] x1 |
| who am I? | 1 of 1 | 1 of 1 | same | get_identity [visible] x1 | get_identity [visible] x1 |
| what's my role? | 1 of 1 | 1 of 1 | same | get_role [unregistered] x1 | get_role [unregistered] x1 |
| how do I create a ticket? | 1 of 1 | 1 of 1 | same | provide_guidance [unregistered] x1 | provide_guidance [unregistered] x1 |
| create a ticket for the login bug | 1 of 1 | 1 of 1 | same | create_ticket [visible] x1 | create_ticket [visible] x1 |
| analyze the file I uploaded | 1 of 1 | 1 of 1 | same | analyze_document [visible] x1 | analyze_document [visible] x1 |
| summarize the document | 1 of 1 | 1 of 1 | same | summarize_document [visible] x1 | summarize_document [visible] x1 |
| what time is it? | 0 of 1 | 0 of 1 | same | get_time_info [unregistered] x1 | get_time_info [unregistered] x1 |
| show my open issues | 1 of 1 | 0 of 1 | lower | list_issues [visible] x1 | list_open_issues [unregistered] x1 |
| show my open pull requests | 1 of 1 | 1 of 1 | same | list_pull_requests [visible] x1 | list_pull_requests [visible] x1 |
| any stale PRs? | 1 of 1 | 1 of 1 | same | stale_prs_query [visible] x1 | stale_prs_query [visible] x1 |
| what changed since yesterday? | 0 of 1 | 0 of 1 | same | get_project_status [visible] x1 | get_project_status [visible] x1 |
| how productive was I this week? | 1 of 1 | 1 of 1 | same | analyze_productivity [visible] x1 | analyze_productivity [visible] x1 |
| list my projects | 1 of 1 | 1 of 1 | same | manage_portfolio [unregistered] x1 | manage_portfolio [unregistered] x1 |
| close issue 42 | 1 of 1 | 1 of 1 | same | close_issue_query [visible] x1 | close_issue_query [visible] x1 |
| comment on issue 42: looks good | 1 of 1 | 1 of 1 | same | comment_issue_query [visible] x1 | comment_issue_query [visible] x1 |
| what have you learned about my workstyle? | 0 of 1 | 0 of 1 | same | get_learned_preferences [unregistered] x1 | get_learned_preferences [unregistered] x1 |
| what is my default repo? | 0 of 1 | 1 of 1 | higher | get_identity [visible] x1 | get_default_repo [visible] x1 |
| can you clarify what you meant? | - | - | not scored | clarification_needed [unregistered] x1 | clarification_needed [unregistered] x1 |
| change the title of issue owner/repo#107 to 'Foo' | 1 of 1 | 1 of 1 | same | update_issue [visible] x1 | update_issue [visible] x1 |
| add label bug to issue owner/repo#107 | 0 of 1 | 0 of 1 | same | add_label [unregistered] x1 | add_label [unregistered] x1 |
| can we connect my github? | 0 of 1 | 0 of 1 | same | connect_github [unregistered] x1 | connect_github_integration [unregistered] x1 |
| connect my slack | 0 of 1 | 0 of 1 | same | connect_slack [unregistered] x1 | connect_slack [unregistered] x1 |
| link mediajunkie/test-piper-morgan to the project | 0 of 1 | 0 of 1 | same | link_repository_to_project [visible] x1 | link_repository [visible] x1 |
| help me set up github | 0 of 1 | 0 of 1 | same | provide_guidance [unregistered] x1 | provide_guidance [unregistered] x1 |
| show me my archived projects | - | - | not scored | manage_portfolio [unregistered] x1 | manage_portfolio [unregistered] x1 |
| list my archived projects | 1 of 1 | 1 of 1 | same | manage_portfolio [unregistered] x1 | manage_portfolio [unregistered] x1 |
| what projects have I archived? | 0 of 1 | 0 of 1 | same | manage_portfolio [unregistered] x1 | manage_portfolio [unregistered] x1 |

Rows: {'same': 28, 'lower': 1, 'higher': 1, 'not scored': 2}. Samples passing: main 20 of 30, candidate 20 of 30.
