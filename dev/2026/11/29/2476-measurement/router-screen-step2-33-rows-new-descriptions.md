# Router ×6 control — candidate

Run 2026-11-29 17:40Z · 6 sample(s) per phrase · 198 router calls · 0 ERROR · served: anthropic:claude-haiku-4-5 (198/198)

| phrase | routes (count) | confidence range |
|---|---|---|
| what's the next milestone? | `NONE` ×6 | 0.85–0.85 |
| mark everything done except the last one | `clear_todos` ×5, `complete_todo` ×1 | 0.85–0.95 |
| just getting started here | `NONE` ×6 | 0.95–0.95 |
| what are the key priorities this quarter | `get_top_priority` ×6 | 0.85–0.85 |
| what's most important right now | `get_top_priority` ×4, `attention_query` ×2 | 0.95–0.95 |
| what are my focus areas this sprint | `get_project_status` ×6 | 0.72–0.72 |
| list all pull requests from this sprint | `CLARIFY` ×6 | 0.40–0.40 |
| list the milestones for this quarter | `CLARIFY` ×6 | 0.40–0.40 |
| any update on the next milestone | `get_project_status` ×6 | 0.72–0.72 |
| milestones due this month | `NONE` ×6 | 0.85–0.85 |
| show me my portfolio | `list_projects` ×6 | 0.95–0.95 |
| what's my current project | `NONE` ×5, `CLARIFY` ×1 | 0.40–0.85 |
| I need a status report | `generate_content` ×6 | 0.85–0.85 |
| I need a progress report | `generate_content` ×6 | 0.72–0.72 |
| tasks I'm actively working on | `attention_query` ×6 | 0.72–0.72 |
| what's the task status | `get_project_status` ×6 | 0.85–0.85 |
| show today's assignments | `NONE` ×6 | 0.85–0.85 |
| i didn't ask you to do that | `NONE` ×6 | 0.95–0.95 |
| find when I mentioned this bug before | `learn_pattern` ×6 | 0.72–0.85 |
| what did we discuss in our last session | `NONE` ×6 | 0.95–0.95 |
| add octocat/hello-world to the project | `link_repo` ×6 | 0.85–0.85 |
| this project needs my attention today | `attention_query` ×6 | 0.85–0.85 |
| can you share my productivity metrics | `analyze_data` ×6 | 0.72–0.72 |
| How did you know about that? | `CLARIFY` ×4, `explain_trust` ×2 | 0.40–0.85 |
| update project plan with new deadline | `update_document` ×6 | 0.72–0.72 |
| modify the onboarding checklist with the new steps | `update_document` ×6 | 0.72–0.72 |
| Summarize this file | `CLARIFY` ×5, `summarize_document` ×1 | 0.40–0.85 |
| use the standup interview format by default from now on | `NONE` ×6 | 0.95–0.95 |
| Create a doc from this conversation | `NONE` ×6 | 0.85–0.85 |
| show today's tasks | `list_todos_query` ×6 | 0.95–0.95 |
| set the title of 7 to Fix login | `update_issue` ×6 | 0.95–0.95 |
| rename 7 to Fix login | `update_issue` ×6 | 0.92–0.95 |
| change the title of 7 to Fix login | `update_issue` ×6 | 0.95–0.95 |

## Samples

| phrase | # | route | conf | args | served | error |
|---|---|---|---|---|---|---|
| what's the next milestone? | 1 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 2 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 3 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 4 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 5 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 6 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 1 | `clear_todos` | 0.85 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 2 | `clear_todos` | 0.85 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 3 | `complete_todo` | 0.95 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 4 | `clear_todos` | 0.85 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 5 | `clear_todos` | 0.92 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 6 | `clear_todos` | 0.92 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| just getting started here | 1 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 2 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 3 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 4 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 5 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 6 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 1 | `get_top_priority` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 2 | `get_top_priority` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 3 | `get_top_priority` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 4 | `get_top_priority` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 5 | `get_top_priority` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 6 | `get_top_priority` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 1 | `attention_query` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 2 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 3 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 4 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 5 | `attention_query` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 6 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 1 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 2 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 3 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 4 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 5 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 6 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 1 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 2 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 3 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 4 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 5 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 6 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 1 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 2 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 3 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 4 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 5 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 6 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 1 | `list_projects` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 2 | `list_projects` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 3 | `list_projects` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 4 | `list_projects` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 5 | `list_projects` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 6 | `list_projects` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 1 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 2 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 3 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 4 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 6 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 1 | `generate_content` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 2 | `generate_content` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 3 | `generate_content` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 4 | `generate_content` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 5 | `generate_content` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 6 | `generate_content` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 1 | `generate_content` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 2 | `generate_content` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 3 | `generate_content` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 4 | `generate_content` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 5 | `generate_content` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 6 | `generate_content` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 1 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 2 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 3 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 4 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 5 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 6 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 1 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 2 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 3 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 4 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 5 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 6 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 1 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 2 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 3 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 4 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 5 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 6 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 1 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 2 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 3 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 4 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 5 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 6 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 1 | `learn_pattern` | 0.72 | query=bug mentioned before | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 2 | `learn_pattern` | 0.72 | query=bug mentioned before | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 3 | `learn_pattern` | 0.72 | query=bug mentioned before | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 4 | `learn_pattern` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 5 | `learn_pattern` | 0.72 | query=bug mentioned before | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 6 | `learn_pattern` | 0.72 | intent=find_prior_mention; query=bug | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 1 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 2 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 3 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 4 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 5 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 6 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 1 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 2 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 3 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 4 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 5 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 6 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 1 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 2 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 3 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 4 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 5 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 6 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 1 | `analyze_data` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 2 | `analyze_data` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 3 | `analyze_data` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 4 | `analyze_data` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 5 | `analyze_data` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 6 | `analyze_data` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 1 | `explain_trust` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 5 | `explain_trust` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 1 | `update_document` | 0.72 | document=project plan; field=deadline | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 2 | `update_document` | 0.72 | document=project plan; field=deadline | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 3 | `update_document` | 0.72 | document=project plan; field=deadline | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 4 | `update_document` | 0.72 | document=project plan; field=deadline | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 5 | `update_document` | 0.72 | document=project plan; field=deadline | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 6 | `update_document` | 0.72 | document=project plan; field=deadline | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 1 | `update_document` | 0.72 | action=modify with new steps; document=onboarding checklist | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 2 | `update_document` | 0.72 | action=modify with new steps; document=onboarding checklist | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 3 | `update_document` | 0.72 | action=modify with new steps; document=onboarding checklist | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 4 | `update_document` | 0.72 | action=modify with new steps; document=onboarding checklist | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 5 | `update_document` | 0.72 | action=modify with new steps; document=onboarding checklist | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 6 | `update_document` | 0.72 | action=modify with new steps; document=onboarding checklist | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 4 | `summarize_document` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 1 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 2 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 3 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 4 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 5 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 6 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 1 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 2 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 3 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 4 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 5 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 6 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 1 | `list_todos_query` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 2 | `list_todos_query` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 3 | `list_todos_query` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 4 | `list_todos_query` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 5 | `list_todos_query` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 6 | `list_todos_query` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 1 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 2 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 3 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 4 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 5 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 6 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 1 | `update_issue` | 0.92 | issue_number=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 2 | `update_issue` | 0.92 | issue_number=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 3 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 4 | `update_issue` | 0.92 | issue_number=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 5 | `update_issue` | 0.92 | issue_number=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 6 | `update_issue` | 0.92 | issue_number=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 1 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 2 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 3 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 4 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 5 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 6 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
