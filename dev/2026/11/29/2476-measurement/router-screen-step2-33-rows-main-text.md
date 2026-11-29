# Router ×6 control — baseline

Run 2026-11-29 17:36Z · 6 sample(s) per phrase · 198 router calls · 0 ERROR · served: anthropic:claude-haiku-4-5 (198/198)

| phrase | routes (count) | confidence range |
|---|---|---|
| what's the next milestone? | `list_milestones` ×6 | 0.85–0.85 |
| mark everything done except the last one | `complete_todo` ×6 | 0.95–0.95 |
| just getting started here | `greeting` ×6 | 0.85–0.85 |
| what are the key priorities this quarter | `strategic_planning` ×6 | 0.85–0.85 |
| what's most important right now | `get_top_priority` ×6 | 0.95–0.95 |
| what are my focus areas this sprint | `get_contextual_guidance` ×6 | 0.72–0.72 |
| list all pull requests from this sprint | `list_prs` ×6 | 0.85–0.85 |
| list the milestones for this quarter | `list_milestones` ×6 | 0.85–0.85 |
| any update on the next milestone | `get_project_status` ×5, `analyze_blockers` ×1 | 0.72–0.72 |
| milestones due this month | `list_milestones` ×6 | 0.92–0.92 |
| show me my portfolio | `manage_portfolio` ×6 | 0.95–0.95 |
| what's my current project | `NONE` ×4, `CLARIFY` ×2 | 0.60–0.85 |
| I need a status report | `get_project_status` ×6 | 0.85–0.85 |
| I need a progress report | `generate_report` ×6 | 0.85–0.85 |
| tasks I'm actively working on | `list_todos_query` ×6 | 0.85–0.85 |
| what's the task status | `CLARIFY` ×5, `get_project_status` ×1 | 0.40–0.72 |
| show today's assignments | `attention_query` ×4, `NONE` ×2 | 0.72–0.85 |
| i didn't ask you to do that | `explain_trust` ×6 | 0.85–0.85 |
| find when I mentioned this bug before | `get_memory` ×6 | 0.85–0.85 |
| what did we discuss in our last session | `get_memory` ×6 | 0.92–0.92 |
| add octocat/hello-world to the project | `CLARIFY` ×5, `link_repo` ×1 | 0.40–0.75 |
| this project needs my attention today | `attention_query` ×5, `NONE` ×1 | 0.85–0.95 |
| can you share my productivity metrics | `productivity` ×6 | 0.95–0.95 |
| How did you know about that? | `CLARIFY` ×6 | 0.40–0.40 |
| update project plan with new deadline | `CLARIFY` ×6 | 0.40–0.40 |
| modify the onboarding checklist with the new steps | `CLARIFY` ×6 | 0.40–0.40 |
| Summarize this file | `summarize_document` ×6 | 0.85–0.85 |
| use the standup interview format by default from now on | `get_contextual_guidance` ×6 | 0.72–0.72 |
| Create a doc from this conversation | `CLARIFY` ×6 | 0.40–0.40 |
| show today's tasks | `list_todos_query` ×6 | 0.92–0.92 |
| set the title of 7 to Fix login | `update_issue` ×6 | 0.95–0.95 |
| rename 7 to Fix login | `update_document` ×6 | 0.60–0.60 |
| change the title of 7 to Fix login | `update_issue` ×6 | 0.95–0.95 |

## Samples

| phrase | # | route | conf | args | served | error |
|---|---|---|---|---|---|---|
| what's the next milestone? | 1 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 2 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 3 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 4 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 5 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 6 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 1 | `complete_todo` | 0.95 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 2 | `complete_todo` | 0.95 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 3 | `complete_todo` | 0.95 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 4 | `complete_todo` | 0.95 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 5 | `complete_todo` | 0.95 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| mark everything done except the last one | 6 | `complete_todo` | 0.95 | exclude=['last']; targets=['all'] | anthropic:claude-haiku-4-5 |  |
| just getting started here | 1 | `greeting` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 2 | `greeting` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 3 | `greeting` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 4 | `greeting` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 5 | `greeting` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| just getting started here | 6 | `greeting` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 1 | `strategic_planning` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 2 | `strategic_planning` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 3 | `strategic_planning` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 4 | `strategic_planning` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 5 | `strategic_planning` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what are the key priorities this quarter | 6 | `strategic_planning` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 1 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 2 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 3 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 4 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 5 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's most important right now | 6 | `get_top_priority` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 1 | `get_contextual_guidance` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 2 | `get_contextual_guidance` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 3 | `get_contextual_guidance` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 4 | `get_contextual_guidance` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 5 | `get_contextual_guidance` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what are my focus areas this sprint | 6 | `get_contextual_guidance` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 1 | `list_prs` | 0.85 | filter=sprint | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 2 | `list_prs` | 0.85 | filter=sprint | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 3 | `list_prs` | 0.85 | filter=sprint | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 4 | `list_prs` | 0.85 | filter=sprint | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 5 | `list_prs` | 0.85 | filter=sprint | anthropic:claude-haiku-4-5 |  |
| list all pull requests from this sprint | 6 | `list_prs` | 0.85 | filter=sprint | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 1 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 2 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 3 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 4 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 5 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 6 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 1 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 2 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 3 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 4 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 5 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| any update on the next milestone | 6 | `analyze_blockers` | 0.72 | target=next milestone | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 1 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 2 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 3 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 4 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 5 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 6 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 1 | `manage_portfolio` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 2 | `manage_portfolio` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 3 | `manage_portfolio` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 4 | `manage_portfolio` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 5 | `manage_portfolio` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| show me my portfolio | 6 | `manage_portfolio` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 1 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 2 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 3 | `CLARIFY` | 0.6 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 4 | `CLARIFY` | 0.6 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 5 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's my current project | 6 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 1 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 2 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 3 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 4 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 5 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a status report | 6 | `get_project_status` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 1 | `generate_report` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 2 | `generate_report` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 3 | `generate_report` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 4 | `generate_report` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 5 | `generate_report` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| I need a progress report | 6 | `generate_report` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 1 | `list_todos_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 2 | `list_todos_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 3 | `list_todos_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 4 | `list_todos_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 5 | `list_todos_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| tasks I'm actively working on | 6 | `list_todos_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 4 | `get_project_status` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what's the task status | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 1 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 2 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 3 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 4 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 5 | `NONE` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's assignments | 6 | `attention_query` | 0.72 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 1 | `explain_trust` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 2 | `explain_trust` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 3 | `explain_trust` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 4 | `explain_trust` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 5 | `explain_trust` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| i didn't ask you to do that | 6 | `explain_trust` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 1 | `get_memory` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 2 | `get_memory` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 3 | `get_memory` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 4 | `get_memory` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 5 | `get_memory` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| find when I mentioned this bug before | 6 | `get_memory` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 1 | `get_memory` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 2 | `get_memory` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 3 | `get_memory` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 4 | `get_memory` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 5 | `get_memory` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| what did we discuss in our last session | 6 | `get_memory` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 6 | `link_repo` | 0.75 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 1 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 2 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 3 | `NONE` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 4 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 5 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| this project needs my attention today | 6 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 1 | `productivity` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 2 | `productivity` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 3 | `productivity` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 4 | `productivity` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 5 | `productivity` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| can you share my productivity metrics | 6 | `productivity` | 0.95 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| How did you know about that? | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| update project plan with new deadline | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| modify the onboarding checklist with the new steps | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 1 | `summarize_document` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 2 | `summarize_document` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 3 | `summarize_document` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 4 | `summarize_document` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 5 | `summarize_document` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| Summarize this file | 6 | `summarize_document` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 1 | `get_contextual_guidance` | 0.72 | topic=standup interview format configuration | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 2 | `get_contextual_guidance` | 0.72 | topic=standup interview format configuration | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 3 | `get_contextual_guidance` | 0.72 | topic=standup interview format configuration | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 4 | `get_contextual_guidance` | 0.72 | topic=standup interview format configuration | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 5 | `get_contextual_guidance` | 0.72 | topic=standup interview format configuration | anthropic:claude-haiku-4-5 |  |
| use the standup interview format by default from now on | 6 | `get_contextual_guidance` | 0.72 | topic=standup interview format configuration | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| Create a doc from this conversation | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 1 | `list_todos_query` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 2 | `list_todos_query` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 3 | `list_todos_query` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 4 | `list_todos_query` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 5 | `list_todos_query` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 6 | `list_todos_query` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 1 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 2 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 3 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 4 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 5 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 6 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 1 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 2 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 3 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 4 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 5 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 6 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 1 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 2 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 3 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 4 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 5 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 6 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
