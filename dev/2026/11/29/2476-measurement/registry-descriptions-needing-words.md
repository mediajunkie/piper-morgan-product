# Wired operations whose router-grammar description is a handler name or three words or fewer

Printed from `derive_routing_grammar()` on main at `cfc52fa231`, 2026-11-29 (Lead). 33 of 72 wired operations. The last column is for CXO's words: one short plain line saying what the operation does, as an instruction, naming nothing Piper cannot do. The same text is what the router sees in its catalog, so each edit goes through the rule-7 screen (Arch 01M8M37C22).

| Operation | Description today | Example today | CXO's line |
|---|---|---|---|
| `changes_query` | What-changed-since query | What changed since yesterday? | Say what changed since a given time, such as yesterday, in the person's projects and GitHub |
| `get_current_time` | get_current_time | What time is it? | Tell the person the current time |
| `close_issue` | Close-issue query |  | Close a GitHub issue |
| `reopen_issue` | Reopen-issue query |  | Reopen a closed GitHub issue |
| `comment_issue` | Comment-issue query |  | Add a comment to a GitHub issue |
| `update_issue` | Update-issue | Change the title of issue #42 to 'Fix login bug' | Change an existing GitHub issue's title, body, state (open or closed), labels or assignees |
| `create_issue` | Create-issue | Create an issue in owner/repo about the login bug | Create a new GitHub issue with a title, and optionally a body, labels or assignees; it cannot set a milestone |
| `prioritize` | Prioritization |  | Rank issues, features or tasks by a scoring method (impact, urgency and effort; RICE; or urgent versus important) and say the order |
| `generate_content` | Content generation |  | Write a text draft in the reply: a status report, a README section or an issue template; it does not save or file it |
| `create_reminder` | Create-reminder | Remind me tomorrow at 9am to follow up with Sam | Set a reminder for the person at a time they give |
| `create_todo` | Create-todo | Add a todo to review the Q3 roadmap | Add a todo to the person's own todo list |
| `set_default_repo` | Set-default-repo | set my default repo to mediajunkie/piper-morgan-product | Remember which GitHub repository the person means when they don't name one |
| `get_default_repo` | Get-default-repo | what is my default repo? | Say which GitHub repository is remembered as the person's default |
| `set_timezone` | Set-timezone | set my timezone to Europe/Helsinki | Remember the person's timezone |
| `list_archived_projects` | Archived-projects list query |  | List the projects the person has archived |
| `shipped_this_week` | _handle_shipped_this_week |  | List what was shipped this week in a GitHub repository |
| `stale_prs` | _handle_stale_prs |  | List open GitHub pull requests that have had no activity for more than a week |
| `list_prs` | _handle_list_prs_query |  | List the pull requests in a GitHub repository |
| `list_milestones` | _handle_list_milestones_query |  | List the milestones a GitHub repository has; it only reads them |
| `list_labels` | _handle_list_labels_query |  | List the labels a GitHub repository has; it only reads them |
| `list_branches` | _handle_list_branches_query |  | List the branches of a GitHub repository, default branch first |
| `recurring_meetings` | _handle_recurring_meetings_query | Show me my recurring meetings | List the person's recurring calendar meetings |
| `analyze_commits` | _handle_analyze_commits |  | Summarise the commits in a GitHub repository over a period |
| `generate_report` | _handle_generate_report |  | Write a markdown report from a GitHub repository's recent activity |
| `analyze_data` | _handle_analyze_data |  | Analyse a GitHub repository's data and report its metrics, activity trends or contributor statistics |
| `local_git_status_query` | local-git-status | What branch are we on? | Say which branch the person's local checkout is on and its state |
| `search_documents` | search-documents (Notion) |  | Search the person's connected Notion for documents |
| `productivity` | productivity query |  | Add up the person's todos, and optionally their GitHub issues, to say how their week went |
| `show_standup` | standup query |  | Show the person's standup summary |
| `list_projects` | projects query |  | List the person's Piper projects |
| `list_todos_query` | todo list/next query | Show me my todos | List the person's todos, or say which is next |
| `strategic_planning` | strategic-planning |  | Draft a plan as text, in phases: a sprint plan, a feature roadmap or a plan for resolving an issue; it creates nothing in GitHub |
| `learn_pattern` | learn-pattern |  | Look through past issues for similar ones, for how problems were resolved before, or for how things were tagged |
