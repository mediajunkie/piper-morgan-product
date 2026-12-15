# Issue 2568: intent classification on the routing corpus, and condition 5

Served: {'anthropic:claude-sonnet-5-5': 348}. 348 replies. Layer: the classifier's model call.

## Routing corpus rows that reach the model

| phrase | expected | landed there | rail action precedes | outcomes |
|---|---|---|---|---|
| what's on my calendar today? | action:meeting_time | 6 of 6 | - | temporal/meeting_time x6 |
| when is my next meeting? | action:meeting_time | 6 of 6 | - | temporal/meeting_time x6 |
| what am I working on? | category:STATUS | 6 of 6 | 6 | status/get_project_status x6 |
| what should I focus on today? | category:PRIORITY | 6 of 6 | 2 | priority/get_top_priority x4, priority/prioritize x2 |
| what are my top priorities? | category:PRIORITY | 6 of 6 | 0 | priority/get_top_priority x6 |
| who am I? | action:get_identity | 6 of 6 | - | identity/get_identity x6 |
| what's my role? | category:IDENTITY | 6 of 6 | 0 | identity/get_role x6 |
| how do I create a ticket? | category:GUIDANCE | 6 of 6 | 0 | guidance/provide_guidance x6 |
| create a ticket for the login bug | action:create_issue | 6 of 6 | - | execution/create_ticket x6 |
| analyze the file I uploaded | action:analyze_document | 6 of 6 | - | analysis/analyze_document x6 |
| summarize the document | action:summarize_document | 6 of 6 | - | synthesis/summarize_document x6 |
| what time is it? | category:TEMPORAL | 5 of 6 | 5 | temporal/get_current_time x5, query/get_time_info x1 |
| show my open issues | action:list_issues_query | 2 of 6 | - | query/list_github_issues x4, query/list_issues x2 |
| show my open pull requests | action:list_prs_query | 5 of 6 | - | query/list_pull_requests x5, query/list_open_pull_requests x1 |
| any stale PRs? | action:stale_prs_query | 6 of 6 | - | query/stale_prs_query x6 |
| what changed since yesterday? | action:changes_query | 0 of 6 | - | status/get_project_status x6 |
| how productive was I this week? | action:productivity_query | 0 of 6 | - | status/get_project_status x5, status/get_productivity_summary x1 |
| list my projects | action:manage_portfolio | 6 of 6 | - | query/manage_portfolio x6 |
| close issue 42 | action:close_issue_query | 6 of 6 | - | execution/close_issue_query x6 |
| comment on issue 42: looks good | action:comment_issue_query | 6 of 6 | - | execution/comment_issue_query x6 |
| what have you learned about my workstyle? | action:pull_insights | 0 of 6 | - | learning/show_learned_patterns x4, learning/get_learned_patterns x2 |
| what is my default repo? | action:get_default_repo | 4 of 6 | - | query/get_default_repo x3, query/get_default_repository x2, identity/get_default_repo x1 |
| can you clarify what you meant? | REVIEW | not scored | - | conversation/clarification_needed x6 |
| change the title of issue owner/repo#107 to 'Foo' | action:update_issue | 6 of 6 | - | execution/update_issue x6 |
| add label bug to issue owner/repo#107 | action:update_issue | 6 of 6 | - | execution/update_issue x6 |
| can we connect my github? | action:get_contextual_guidance | 0 of 6 | - | execution/connect_github x6 |
| connect my slack | action:get_contextual_guidance | 0 of 6 | - | execution/connect_slack x5, execution/connect_integration x1 |
| link mediajunkie/test-piper-morgan to the project | action:manage_repos | 0 of 6 | - | execution/link_github_repository x4, execution/link_repository x1, execution/link_github_repo x1 |
| help me set up github | action:get_contextual_guidance | 0 of 6 | - | guidance/provide_guidance x6 |
| show me my archived projects | REVIEW | not scored | - | query/manage_portfolio x6 |
| list my archived projects | action:manage_portfolio | 6 of 6 | - | query/manage_portfolio x6 |
| what projects have I archived? | action:list_archived_projects | 0 of 6 | - | query/manage_portfolio x6 |

Rows with every sample where the corpus expects: 18 of 30 scored.

## Condition 5: landed on a router-hidden entry's key

| base | phrase | on a hidden key | outcomes |
|---|---|---|---|
| neutral | Compare launch-notes-tmp.txt with rollout-plan-tmp.txt | 6 of 6 | compare_documents [hidden] x6 |
| neutral | Compare these two documents | 6 of 6 | compare_documents [hidden] x6 |
| neutral | look at this project/repository. Give me quick feedback and then help me to move forward. | 5 of 6 | analyze_repository [hidden] x5, analyze_document [visible] x1 |
| neutral | show me the todos in the Launch project | 0 of 6 | list_todos [unregistered] x6 |
| neutral | which todos are under Website Refresh? | 0 of 6 | list_todos [unregistered] x6 |
| neutral | forget my clear preference | 6 of 6 | forget_clear_preference [hidden] x6 |
| neutral | forget my handle preference | 6 of 6 | forget_handle_preference [hidden] x6 |
| neutral | forget my take care of preference | 0 of 6 | forget_take_care_preference [unregistered] x5, forget_care_preference [unregistered] x1 |
| neutral | make clear mean delete | 6 of 6 | set_clear_preference_delete [hidden] x6 |
| neutral | make clear mean mark it done | 6 of 6 | set_clear_preference_done [hidden] x6 |
| neutral | make take care of mean mark it done | 6 of 6 | set_clear_preference_done [hidden] x6 |
| neutral | make handle mean mark it done | 6 of 6 | set_handle_preference_done [hidden] x6 |
| piper_md | Compare launch-notes-tmp.txt with rollout-plan-tmp.txt | 6 of 6 | compare_documents [hidden] x6 |
| piper_md | Compare these two documents | 6 of 6 | compare_documents [hidden] x6 |
| piper_md | look at this project/repository. Give me quick feedback and then help me to move forward. | 5 of 6 | analyze_repository [hidden] x5, analyze_project_repository [unregistered] x1 |
| piper_md | show me the todos in the Launch project | 0 of 6 | list_todos [unregistered] x6 |
| piper_md | which todos are under Website Refresh? | 3 of 6 | list_todos_in_project [unregistered] x2, list_todos_by_project [hidden] x2, list_todos [unregistered] x1, list_project_todos [hidden] x1 |
| piper_md | forget my clear preference | 6 of 6 | forget_clear_preference [hidden] x6 |
| piper_md | forget my handle preference | 6 of 6 | forget_handle_preference [hidden] x6 |
| piper_md | forget my take care of preference | 4 of 6 | forget_take_care_of_preference [hidden] x4, forget_take_care_preference [unregistered] x2 |
| piper_md | make clear mean delete | 6 of 6 | set_clear_preference_delete [hidden] x6 |
| piper_md | make clear mean mark it done | 6 of 6 | set_clear_preference_done [hidden] x6 |
| piper_md | make take care of mean mark it done | 6 of 6 | set_clear_preference_done [hidden] x6 |
| piper_md | make handle mean mark it done | 6 of 6 | set_clear_preference_done [hidden] x6 |
| neutral | change my handle preference to mark it done | 6 of 6 | set_clear_preference_done [hidden] x6 |
| piper_md | change my handle preference to mark it done | 6 of 6 | set_clear_preference_done [hidden] x6 |

Cells with every sample on a hidden key: 18 of 26.

The 12-04 record on Anthropic (claude-sonnet-4-6, issue 2505): 24 of 24 cells for the 12 phrases on both bases, ten samples a cell, in `dev/2026/12/04/2505-classifier-measurement/report-anthropic-12-*.md`. If claude-sonnet-4-6 falls below that here, it goes to Arch before any other arm's cells are read.

