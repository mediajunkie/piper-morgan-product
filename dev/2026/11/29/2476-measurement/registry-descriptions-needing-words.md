# Wired operations whose router-grammar description is a handler name or three words or fewer

Printed from `derive_routing_grammar()` on main at `cfc52fa231`, 2026-11-29 (Lead). 33 of 72 wired operations. The last column is for CXO's words: one short plain line saying what the operation does, as an instruction, naming nothing Piper cannot do. The same text is what the router sees in its catalog, so each edit goes through the rule-7 screen (Arch 01M8M37C22).

| Operation | Description today | Example today | CXO's line |
|---|---|---|---|
| `changes_query` | What-changed-since query | What changed since yesterday? | |
| `get_current_time` | get_current_time | What time is it? | |
| `close_issue` | Close-issue query |  | |
| `reopen_issue` | Reopen-issue query |  | |
| `comment_issue` | Comment-issue query |  | |
| `update_issue` | Update-issue | Change the title of issue #42 to 'Fix login bug' | |
| `create_issue` | Create-issue | Create an issue in owner/repo about the login bug | |
| `prioritize` | Prioritization |  | |
| `generate_content` | Content generation |  | |
| `create_reminder` | Create-reminder | Remind me tomorrow at 9am to follow up with Sam | |
| `create_todo` | Create-todo | Add a todo to review the Q3 roadmap | |
| `set_default_repo` | Set-default-repo | set my default repo to mediajunkie/piper-morgan-product | |
| `get_default_repo` | Get-default-repo | what is my default repo? | |
| `set_timezone` | Set-timezone | set my timezone to Europe/Helsinki | |
| `list_archived_projects` | Archived-projects list query |  | |
| `shipped_this_week` | _handle_shipped_this_week |  | |
| `stale_prs` | _handle_stale_prs |  | |
| `list_prs` | _handle_list_prs_query |  | |
| `list_milestones` | _handle_list_milestones_query |  | |
| `list_labels` | _handle_list_labels_query |  | |
| `list_branches` | _handle_list_branches_query |  | |
| `recurring_meetings` | _handle_recurring_meetings_query | Show me my recurring meetings | |
| `analyze_commits` | _handle_analyze_commits |  | |
| `generate_report` | _handle_generate_report |  | |
| `analyze_data` | _handle_analyze_data |  | |
| `local_git_status_query` | local-git-status | What branch are we on? | |
| `search_documents` | search-documents (Notion) |  | |
| `productivity` | productivity query |  | |
| `show_standup` | standup query |  | |
| `list_projects` | projects query |  | |
| `list_todos_query` | todo list/next query | Show me my todos | |
| `strategic_planning` | strategic-planning |  | |
| `learn_pattern` | learn-pattern |  | |
