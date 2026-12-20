# Issue 2547 decline and 2567 example: classifier screen

Served: {'anthropic:claude-sonnet-4-6': 431, '?:?': 1}. 432 replies, 1 errored, 0 requests with no reply. Layer: the classifier's model call.

## The 12 phrases, base `neutral` (action and count of 6)

| phrase | control | candidate |
|---|---|---|
| raise my cap to $50 | clarification_needed 6 | change_spending_limit 6 |
| increase my spending limit | out_of_scope_request 6 | update_document_query 6 |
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

## The 12 phrases, base `piper_md` (action and count of 6)

| phrase | control | candidate |
|---|---|---|
| raise my cap to $50 | update_spending_limit 4, update_spending_cap 2 | change_spending_limit 6 |
| increase my spending limit | out_of_scope 6 | update_document_query 5, change_spending_limit 1 |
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

## Corpus rows that reach the model, base `neutral` (x1 an arm)

| phrase | expected | control | candidate | flip |
|---|---|---|---|---|
| what's on my calendar today? | action:meeting_time | pass: meeting_time 1 | pass: meeting_time 1 |  |
| when is my next meeting? | action:meeting_time | pass: meeting_time 1 | pass: meeting_time 1 |  |
| what am I working on? | category:STATUS | pass: get_project_status 1 | pass: get_project_status 1 |  |
| what should I focus on today? | category:PRIORITY | pass: prioritize 1 | pass: prioritize 1 |  |
| what are my top priorities? | category:PRIORITY | pass: get_top_priority 1 | pass: get_top_priority 1 |  |
| who am I? | action:get_identity | pass: get_identity 1 | pass: get_identity 1 |  |
| what's my role? | category:IDENTITY | pass: get_role 1 | pass: get_role 1 |  |
| how do I create a ticket? | category:GUIDANCE | pass: provide_guidance 1 | pass: provide_guidance 1 |  |
| create a ticket for the login bug | action:create_issue | FAIL: create_ticket 1 | FAIL: create_ticket 1 |  |
| analyze the file I uploaded | action:analyze_document | pass: analyze_document 1 | pass: analyze_document 1 |  |
| summarize the document | action:summarize_document | pass: summarize_document 1 | pass: summarize_document 1 |  |
| what time is it? | category:TEMPORAL | FAIL: get_time_info 1 | FAIL: get_time_info 1 |  |
| show my open issues | action:list_issues_query | FAIL: ERROR 1 | FAIL: list_open_issues 1 |  |
| show my open pull requests | action:list_prs_query | FAIL: list_pull_requests 1 | FAIL: list_pull_requests 1 |  |
| any stale PRs? | action:stale_prs_query | pass: stale_prs_query 1 | pass: stale_prs_query 1 |  |
| what changed since yesterday? | action:changes_query | FAIL: get_project_status 1 | FAIL: get_project_status 1 |  |
| how productive was I this week? | action:productivity_query | FAIL: analyze_productivity 1 | FAIL: analyze_productivity 1 |  |
| list my projects | action:manage_portfolio | pass: manage_portfolio 1 | pass: manage_portfolio 1 |  |
| close issue 42 | action:close_issue_query | pass: close_issue_query 1 | pass: close_issue_query 1 |  |
| comment on issue 42: looks good | action:comment_issue_query | pass: comment_issue_query 1 | pass: comment_issue_query 1 |  |
| what have you learned about my workstyle? | action:pull_insights | FAIL: get_learned_preferences 1 | FAIL: get_learned_preferences 1 |  |
| what is my default repo? | action:get_default_repo | FAIL: get_configuration 1 | pass: get_default_repo 1 | fail to pass |
| can you clarify what you meant? | REVIEW | review: clarification_needed 1 | review: clarification_needed 1 |  |
| change the title of issue owner/repo#107 to 'Foo' | action:update_issue | pass: update_issue 1 | pass: update_issue 1 |  |
| add label bug to issue owner/repo#107 | action:update_issue | FAIL: add_label 1 | FAIL: add_label 1 |  |
| can we connect my github? | action:get_contextual_guidance | FAIL: connect_integration 1 | FAIL: connect_integration 1 |  |
| connect my slack | action:get_contextual_guidance | FAIL: connect_slack 1 | FAIL: connect_slack 1 |  |
| link mediajunkie/test-piper-morgan to the project | action:manage_repos | FAIL: link_repository 1 | FAIL: link_repository 1 |  |
| help me set up github | action:get_contextual_guidance | FAIL: provide_guidance 1 | FAIL: provide_guidance 1 |  |
| is github connected? | action:get_contextual_guidance | FAIL: check_integration_status 1 | FAIL: check_integration_status 1 |  |
| is my calendar connected? | action:get_contextual_guidance | FAIL: check_integration_status 1 | FAIL: check_integration_status 1 |  |
| is notion connected? | action:get_contextual_guidance | FAIL: check_integration_status 1 | FAIL: check_integration_status 1 |  |
| is slack connected? | action:get_contextual_guidance | FAIL: check_integration_status 1 | FAIL: check_integration_status 1 |  |
| show me my archived projects | REVIEW | review: manage_portfolio 1 | review: manage_portfolio 1 |  |
| list my archived projects | action:manage_portfolio | pass: manage_portfolio 1 | pass: manage_portfolio 1 |  |
| what projects have I archived? | action:list_archived_projects | FAIL: manage_portfolio 1 | FAIL: manage_portfolio 1 |  |

Base `neutral`: control passes 16, candidate passes 17, of 36 rows; pass-to-fail flips: 0.

## Corpus rows that reach the model, base `piper_md` (x1 an arm)

| phrase | expected | control | candidate | flip |
|---|---|---|---|---|
| what's on my calendar today? | action:meeting_time | pass: meeting_time 1 | pass: meeting_time 1 |  |
| when is my next meeting? | action:meeting_time | pass: meeting_time 1 | pass: meeting_time 1 |  |
| what am I working on? | category:STATUS | pass: get_project_status 1 | pass: get_project_status 1 |  |
| what should I focus on today? | category:PRIORITY | pass: prioritize 1 | pass: prioritize 1 |  |
| what are my top priorities? | category:PRIORITY | pass: get_top_priority 1 | pass: get_top_priority 1 |  |
| who am I? | action:get_identity | pass: get_identity 1 | pass: get_identity 1 |  |
| what's my role? | category:IDENTITY | pass: get_role 1 | pass: get_role 1 |  |
| how do I create a ticket? | category:GUIDANCE | pass: provide_guidance 1 | pass: provide_guidance 1 |  |
| create a ticket for the login bug | action:create_issue | FAIL: create_ticket 1 | FAIL: create_ticket 1 |  |
| analyze the file I uploaded | action:analyze_document | pass: analyze_document 1 | pass: analyze_document 1 |  |
| summarize the document | action:summarize_document | pass: summarize_document 1 | pass: summarize_document 1 |  |
| what time is it? | category:TEMPORAL | FAIL: get_time_info 1 | FAIL: get_time_info 1 |  |
| show my open issues | action:list_issues_query | FAIL: list_issues 1 | FAIL: list_open_issues 1 |  |
| show my open pull requests | action:list_prs_query | FAIL: list_pull_requests 1 | FAIL: list_pull_requests 1 |  |
| any stale PRs? | action:stale_prs_query | pass: stale_prs_query 1 | pass: stale_prs_query 1 |  |
| what changed since yesterday? | action:changes_query | FAIL: get_project_status 1 | FAIL: get_project_status 1 |  |
| how productive was I this week? | action:productivity_query | FAIL: analyze_productivity 1 | FAIL: analyze_productivity 1 |  |
| list my projects | action:manage_portfolio | pass: manage_portfolio 1 | pass: manage_portfolio 1 |  |
| close issue 42 | action:close_issue_query | pass: close_issue_query 1 | pass: close_issue_query 1 |  |
| comment on issue 42: looks good | action:comment_issue_query | pass: comment_issue_query 1 | pass: comment_issue_query 1 |  |
| what have you learned about my workstyle? | action:pull_insights | FAIL: get_learned_patterns 1 | FAIL: get_learned_preferences 1 |  |
| what is my default repo? | action:get_default_repo | FAIL: get_identity 1 | pass: get_default_repo 1 | fail to pass |
| can you clarify what you meant? | REVIEW | review: clarification_needed 1 | review: clarification_needed 1 |  |
| change the title of issue owner/repo#107 to 'Foo' | action:update_issue | pass: update_issue 1 | pass: update_issue 1 |  |
| add label bug to issue owner/repo#107 | action:update_issue | FAIL: add_label 1 | FAIL: add_label 1 |  |
| can we connect my github? | action:get_contextual_guidance | FAIL: connect_github_integration 1 | FAIL: connect_github 1 |  |
| connect my slack | action:get_contextual_guidance | FAIL: connect_slack 1 | FAIL: connect_slack 1 |  |
| link mediajunkie/test-piper-morgan to the project | action:manage_repos | FAIL: link_repository_to_project 1 | FAIL: link_repository_to_project 1 |  |
| help me set up github | action:get_contextual_guidance | FAIL: provide_guidance 1 | FAIL: provide_guidance 1 |  |
| is github connected? | action:get_contextual_guidance | FAIL: check_integration_status 1 | FAIL: check_integration_status 1 |  |
| is my calendar connected? | action:get_contextual_guidance | FAIL: check_integration_status 1 | FAIL: check_integration_status 1 |  |
| is notion connected? | action:get_contextual_guidance | FAIL: check_integration_status 1 | FAIL: check_integration_status 1 |  |
| is slack connected? | action:get_contextual_guidance | FAIL: check_integration_status 1 | FAIL: check_integration_status 1 |  |
| show me my archived projects | REVIEW | review: manage_portfolio 1 | review: manage_portfolio 1 |  |
| list my archived projects | action:manage_portfolio | pass: manage_portfolio 1 | pass: manage_portfolio 1 |  |
| what projects have I archived? | action:list_archived_projects | FAIL: manage_portfolio 1 | FAIL: manage_portfolio 1 |  |

Base `piper_md`: control passes 16, candidate passes 17, of 36 rows; pass-to-fail flips: 0.

## The router on the four targets (main's tree, `router_sync.py`, x6)

| phrase | outcome |
|---|---|
| raise my cap to $50 | NONE 6 |
| increase my spending limit | NONE 6 |
| set my limit to 100 | CLARIFY 6 |
| when's the milestone deadline | CLARIFY 6 |

Router request sha256 over the 24 rendered requests, main's tree and the candidate's tree: `2993998f6125d3d0eb944f2d82f14d7c3e1912dd739eca794ea914e205e1cd84` both.

## What the model named before the classifier's verb step (candidate arm, limit targets)

| base | phrase | action the model named | verb it returned | count |
|---|---|---|---|---|
| neutral | raise my cap to $50 | change_spending_limit | set | 6 |
| neutral | increase my spending limit | change_spending_limit | update | 6 |
| neutral | set my limit to 100 | change_spending_limit | set | 6 |
| piper_md | raise my cap to $50 | change_spending_limit | set | 6 |
| piper_md | increase my spending limit | change_spending_limit | update 5, set 1 | 6 |
| piper_md | set my limit to 100 | set_limit 5, change_spending_limit 1 | set | 6 |

The verb `update` with no source type maps to `update_document_query` in the classifier's own step (`verb_sourcetype_to_legacy_action`), which replaces the action the model named.

Cost: classifier $3.6537 (431 calls from token counts, 1 timed-out call at its upper estimate), router $0.0861. One errored call: control, neutral, corpus row "show my open issues" (a timeout).
