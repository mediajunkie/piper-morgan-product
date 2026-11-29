# Router ×6 control — only-L,C

Run 2026-11-29 18:04Z · 6 sample(s) per phrase · 54 router calls · 0 ERROR · served: anthropic:claude-haiku-4-5 (54/54)

| phrase | routes (count) | confidence range |
|---|---|---|
| what's the next milestone? | `list_milestones` ×6 | 0.85–0.92 |
| milestones due this month | `list_milestones` ×6 | 0.92–0.92 |
| list the milestones for this quarter | `list_milestones` ×6 | 0.85–0.85 |
| show today's tasks | `attention_query` ×6 | 0.85–0.85 |
| rename 7 to Fix login | `update_document` ×6 | 0.60–0.60 |
| add octocat/hello-world to the project | `link_repo` ×6 | 0.85–0.85 |
| set the title of 7 to Fix login | `update_issue` ×6 | 0.95–0.95 |
| what labels does this repo have | `CLARIFY` ×6 | 0.40–0.40 |
| create an issue about the login bug | `create_issue` ×6 | 0.75–0.75 |

## Samples

| phrase | # | route | conf | args | served | error |
|---|---|---|---|---|---|---|
| what's the next milestone? | 1 | `list_milestones` | 0.92 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 2 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 3 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 4 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 5 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| what's the next milestone? | 6 | `list_milestones` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 1 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 2 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 3 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 4 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 5 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| milestones due this month | 6 | `list_milestones` | 0.92 | timeframe=this month | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 1 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 2 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 3 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 4 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 5 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| list the milestones for this quarter | 6 | `list_milestones` | 0.85 | timeframe=this quarter | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 1 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 2 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 3 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 4 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 5 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| show today's tasks | 6 | `attention_query` | 0.85 | - | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 1 | `update_document` | 0.6 | target=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 2 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 3 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 4 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 5 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 6 | `update_document` | 0.6 | target=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 1 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 2 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 3 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 4 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 5 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| add octocat/hello-world to the project | 6 | `link_repo` | 0.85 | repo=octocat/hello-world | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 1 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 2 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 3 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 4 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 5 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 6 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| what labels does this repo have | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what labels does this repo have | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what labels does this repo have | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what labels does this repo have | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what labels does this repo have | 5 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| what labels does this repo have | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| create an issue about the login bug | 1 | `create_issue` | 0.75 | title=login bug | anthropic:claude-haiku-4-5 |  |
| create an issue about the login bug | 2 | `create_issue` | 0.75 | title=login bug | anthropic:claude-haiku-4-5 |  |
| create an issue about the login bug | 3 | `create_issue` | 0.75 | title=login bug | anthropic:claude-haiku-4-5 |  |
| create an issue about the login bug | 4 | `create_issue` | 0.75 | title=login bug | anthropic:claude-haiku-4-5 |  |
| create an issue about the login bug | 5 | `create_issue` | 0.75 | title=login bug | anthropic:claude-haiku-4-5 |  |
| create an issue about the login bug | 6 | `create_issue` | 0.75 | title=login bug | anthropic:claude-haiku-4-5 |  |
