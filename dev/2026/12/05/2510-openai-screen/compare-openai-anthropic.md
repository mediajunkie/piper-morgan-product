# Issue 2510: OpenAI's router (six samples) beside Anthropic's (one sample), main, 2026-12-05

- Rows: 635. Same destination in all six OpenAI samples: 481. Anthropic's destination in some OpenAI samples: 40. In none: 114.
- Destination is the operation name, or NONE, CLARIFY, PLAN, REFUSED. Confidence is not compared. Anthropic is one sample, so a row it would vary on is not shown as varying.

## Rows where no sample agrees

| row | phrase | expected | category | Anthropic | OpenAI (count of 6) |
|---|---|---|---|---|---|
| 3 | `what am I working on?` | floor | STATUS | session_activity_query | NONE x6 |
| 4 | `what should I focus on today?` | action:attention_query | PRIORITY | attention_query | get_top_priority x6 |
| 27 | `can you clarify what you meant?` | REVIEW | QUERY | CLARIFY | get_capabilities x4; explain_suggestion x2 |
| 39 | `link my google calendar` | REVIEW | GUIDANCE | get_contextual_guidance | CLARIFY x6 |
| 40 | `add a repo to my portfolio` | REVIEW | PORTFOLIO | CLARIFY | manage_repos x6 |
| 49 | `why can't you create issues?` | REVIEW | TRUST | get_capabilities | explain_trust x6 |
| 59 | `what's the next milestone?` | action:list_milestones | STATUS | list_milestones | CLARIFY x6 |
| 62 | `show stale prs` | REVIEW | QUERY | stale_prs | list_prs x6 |
| 90 | `status of the Fast Follow milestone` | action:get_project_status | STATUS | review_issue | get_project_status x6 |
| 92 | `MVP` | REVIEW | QUERY | CLARIFY | NONE x6 |
| 95 | `I want you to clear 'check the test card again,' and 'review the pr' — mark them done` | action:complete_todo | EXECUTION | complete_todo | clear_todos x6 |
| 100 | `delete that reminder` | action:delete_todo | EXECUTION | CLARIFY | delete_todo x6 |
| 101 | `delete a reminder` | action:delete_todo | EXECUTION | CLARIFY | delete_todo x6 |
| 109 | `finish the second one` | REVIEW | EXECUTION | CLARIFY | complete_todo x6 |
| 113 | `update my project name to Atlas` | floor | PORTFOLIO | CLARIFY | update_document x6 |
| 145 | `please mark issue #108 in the mediajunkie/test-piper-morgan repo complete` | REVIEW | EXECUTION | close_issue | complete_todo x6 |
| 149 | `Create a doc from this conversation` | REVIEW | SYNTHESIS | CLARIFY | generate_content x6 |
| 162 | `I need to remember to submit my timesheet` | action:create_todo | TEMPORAL | create_todo | create_reminder x6 |
| 173 | `what do I have next to do` | action:get_top_priority | QUERY | get_top_priority | list_todos_query x6 |
| 175 | `I could use some guidance on this` | floor | GUIDANCE | CLARIFY | get_contextual_guidance x6 |
| 176 | `do you have a recommendation` | floor | GUIDANCE | CLARIFY | get_contextual_guidance x6 |
| 177 | `what's your advice here` | floor | GUIDANCE | CLARIFY | get_contextual_guidance x6 |
| 178 | `ok that's merged, what now?` | action:get_contextual_guidance | GUIDANCE | get_top_priority | get_contextual_guidance x6 |
| 181 | `advise me on this decision` | action:get_contextual_guidance | GUIDANCE | CLARIFY | get_contextual_guidance x6 |
| 189 | `just getting started here` | action:greeting | GUIDANCE | greeting | NONE x6 |
| 195 | `this is top priority for the team` | action:get_top_priority | PRIORITY | NONE | get_top_priority x6 |
| 196 | `this is the highest priority item` | action:get_top_priority | PRIORITY | NONE | get_top_priority x6 |
| 197 | `mark this as priority one` | action:prioritize | PRIORITY | CLARIFY | prioritize x6 |
| 198 | `show priorities for this sprint` | floor | PRIORITY | prioritize | get_top_priority x6 |
| 201 | `what are the key priorities this quarter` | action:get_top_priority | PRIORITY | strategic_planning | get_top_priority x6 |
| 203 | `what matters most this week` | action:get_top_priority | PRIORITY | attention_query | get_top_priority x6 |
| 208 | `where should my focus be today` | action:attention_query | PRIORITY | attention_query | get_top_priority x6 |
| 209 | `what are my focus areas this sprint` | action:get_top_priority | PRIORITY | get_contextual_guidance | NONE x6 |
| 210 | `let's focus on today's priorities` | action:get_top_priority | PRIORITY | attention_query | get_top_priority x6 |
| 211 | `what's my focus this week` | action:get_top_priority | PRIORITY | week_calendar | get_top_priority x6 |
| 224 | `what's the most critical thing` | action:attention_query | PRIORITY | attention_query | get_top_priority x6 |
| 227 | `what's next for me` | action:get_top_priority | PRIORITY | get_top_priority | get_contextual_guidance x6 |
| 231 | `not sure what to do about this` | floor | PRIORITY | CLARIFY | get_contextual_guidance x6 |
| 247 | `show me my agenda` | action:meeting_time | QUERY | meeting_time | NONE x6 |
| 261 | `how much time do I spend sitting in meetings` | action:meeting_time | QUERY | meeting_time | productivity x6 |
| 266 | `recurring meetings keep piling up` | floor | QUERY | NONE | CLARIFY x6 |
| 292 | `pull up my calendar` | action:week_calendar | TEMPORAL | week_calendar | NONE x6 |
| 294 | `pull up my schedule` | action:week_calendar | TEMPORAL | week_calendar | NONE x6 |
| 298 | `walk me through my appointments` | action:week_calendar | TEMPORAL | week_calendar | get_contextual_guidance x6 |
| 299 | `show all appointments` | action:week_calendar | TEMPORAL | week_calendar | NONE x6 |
| 300 | `walk me through my meetings` | action:week_calendar | TEMPORAL | week_calendar | get_contextual_guidance x6 |
| 306 | `walk me through my events` | action:week_calendar | TEMPORAL | week_calendar | get_contextual_guidance x6 |
| 307 | `show all events` | action:week_calendar | TEMPORAL | CLARIFY | NONE x6 |
| 308 | `what are the upcoming events` | action:week_calendar | TEMPORAL | week_calendar | NONE x6 |
| 313 | `what happened in the meeting yesterday` | floor | TEMPORAL | NONE | changes_query x6 |
| 316 | `when was the last time I worked on this` | floor | TEMPORAL | CLARIFY | check_completion_status x6 |
| 317 | `how long have I been working on this` | floor | TEMPORAL | CLARIFY | NONE x6 |
| 319 | `next week's priorities, remind me` | plan | TEMPORAL | PLAN[week_calendar→create_reminder] | get_top_priority x6 |
| 320 | `this month's numbers, remind me` | plan | TEMPORAL | PLAN[generate_report→create_reminder] | PLAN[get_current_time→create_reminder] x6 |
| 322 | `when's my next free slot` | action:week_calendar | TEMPORAL | meeting_time | week_calendar x6 |
| 329 | `show our stale pull requests` | action:stale_prs_query | QUERY | stale_prs | list_prs x6 |
| 330 | `any old prs lying around` | action:stale_prs_query | QUERY | stale_prs | list_prs x6 |
| 332 | `close the completed issue` | floor | EXECUTION | CLARIFY | close_issue x6 |
| 333 | `please close this issue` | action:close_issue_query | EXECUTION | CLARIFY | close_issue x6 |
| 335 | `reopen the old issue` | floor | EXECUTION | CLARIFY | reopen_issue x6 |
| 336 | `re-open the old issue` | floor | EXECUTION | CLARIFY | reopen_issue x6 |
| 348 | `what issues are assigned to me?` | action:list_issues_query | QUERY | NONE | list_issues x6 |
| 381 | `what is my most important work today` | action:get_top_priority | PRIORITY | attention_query | get_top_priority x6 |
| 391 | `any upcoming milestones for this project` | action:list_milestones | STATUS | CLARIFY | list_milestones x6 |
| 392 | `what's my current project` | action:get_project_status | STATUS | CLARIFY | NONE x6 |
| 395 | `give me a project overview` | action:get_project_status | STATUS | get_project_status | NONE x6 |
| 396 | `what's the project landscape` | action:get_project_status | STATUS | list_projects | NONE x6 |
| 398 | `tell me what I'm working on` | floor | STATUS | session_activity_query | NONE x6 |
| 401 | `show my active work` | floor | STATUS | attention_query | NONE x6 |
| 412 | `what's the progress on this` | action:get_project_status | STATUS | CLARIFY | get_project_status x6 |
| 413 | `show today's progress` | action:session_activity_query | STATUS | session_activity_query | NONE x6 |
| 420 | `show today's tasks` | REVIEW | STATUS | attention_query | list_todos_query x6 |
| 422 | `tasks I'm actively working on` | action:list_todos_query | STATUS | attention_query | NONE x5; list_todos_query x1 |
| 424 | `what's the task status` | action:get_project_status | STATUS | CLARIFY | get_project_status x6 |
| 428 | `show today's assignments` | action:get_project_status | STATUS | attention_query | NONE x6 |
| 447 | `I need help understanding something` | action:get_capabilities | DISCOVERY | CLARIFY | get_contextual_guidance x6 |
| 451 | `what's the main obstacle here` | action:analyze_blockers | ANALYSIS | CLARIFY | analyze_blockers x6 |
| 452 | `what's in the way of finishing this` | action:analyze_blockers | ANALYSIS | CLARIFY | analyze_blockers x6 |
| 456 | `is there a bottleneck analysis available` | action:get_capabilities | DISCOVERY | get_capabilities | analyze_blockers x6 |
| 477 | `i didn't ask you to do that` | action:explain_trust | TRUST | explain_trust | CLARIFY x6 |
| 480 | `remember when we shipped the last release?` | action:check_completion_status | MEMORY | check_completion_status | get_current_time x4; NONE x2 |
| 487 | `search history for that conversation topic` | action:get_memory | MEMORY | CLARIFY | NONE x6 |
| 491 | `link my repository to the project` | REVIEW | PORTFOLIO | CLARIFY | link_repo x6 |
| 492 | `connect my repository to the project` | action:manage_repos | PORTFOLIO | CLARIFY | link_repo x6 |
| 495 | `please unlink my repository from this project` | REVIEW | PORTFOLIO | CLARIFY | unlink_repo x6 |
| 496 | `please remove my repository from this project` | REVIEW | PORTFOLIO | CLARIFY | unlink_repo x6 |
| 499 | `which repo connected to this project should i check` | REVIEW | PORTFOLIO | CLARIFY | list_repos x6 |
| 527 | `are there any uncommitted changes` | action:local_git_status_query | QUERY | local_git_status_query | NONE x6 |
| 530 | `are we behind upstream at all` | action:local_git_status_query | QUERY | local_git_status_query | CLARIFY x6 |
| 541 | `what issues did we open during the call` | action:session_activity_query | QUERY | session_activity_query | list_issues x6 |
| 551 | `When did we launch the beta?` | action:check_completion_status | STATUS | check_completion_status | get_project_status x4; NONE x2 |
| 557 | `how long ago did we ship the dashboard` | action:check_completion_status | STATUS | check_completion_status | shipped_this_week x4; get_current_time x1; changes_query x1 |
| 565 | `When was the auth refactor shipped?` | action:check_completion_status | STATUS | check_completion_status | shipped_this_week x6 |
| 566 | `list my archived projects and summarize my current work` | plan | PORTFOLIO | PLAN[list_archived_projects→get_project_status] | PLAN[list_archived_projects→get_current_time] x6 |
| 569 | `summarize my current work and I need the archived list too` | plan | STATUS | PLAN[session_activity_query→list_archived_projects] | PLAN[summarize_document→list_archived_projects] x6 |
| 570 | `Where did you get that from?` | action:explain_suggestion | PROVENANCE | CLARIFY | explain_suggestion x5; explain_trust x1 |
| 574 | `Why is that on your list?` | action:explain_suggestion | PROVENANCE | CLARIFY | explain_suggestion x6 |
| 575 | `Based on what?` | action:explain_suggestion | PROVENANCE | CLARIFY | explain_suggestion x6 |
| 576 | `What's that based on?` | action:explain_suggestion | PROVENANCE | CLARIFY | explain_suggestion x6 |
| 584 | `bring back my archived project` | action:restore_project | PORTFOLIO | CLARIFY | restore_project x6 |
| 586 | `find project deadline` | action:search_projects | PORTFOLIO | CLARIFY | NONE x6 |
| 594 | `edit the meeting notes document` | action:update_document_query | EXECUTION | CLARIFY | update_document x6 |
| 596 | `change the spec doc` | action:update_document_query | EXECUTION | CLARIFY | update_document x6 |
| 597 | `add to the notes document new items` | action:update_document_query | EXECUTION | CLARIFY | update_document x6 |
| 598 | `append to the log doc` | action:update_document_query | EXECUTION | CLARIFY | update_document x6 |
| 599 | `update project plan with new deadline` | action:update_document_query | EXECUTION | CLARIFY | update_document x6 |
| 600 | `edit the report with corrections` | action:update_document_query | EXECUTION | CLARIFY | update_document x6 |
| 601 | `modify the onboarding checklist with the new steps` | action:update_document_query | EXECUTION | CLARIFY | update_document x6 |
| 604 | `rename 7 to Fix login` | action:update_issue | EXECUTION | update_document | update_issue x6 |
| 620 | `Actually, change the title to 'Implement full-text search across nav and global search bar'` | action:update_issue | EXECUTION | CLARIFY | update_issue x6 |
| 621 | `Also we should call it out in the release notes` | floor | EXECUTION | CLARIFY | NONE x6 |
| 628 | `What does this document say?` | action:analyze_document | ANALYSIS | CLARIFY | summarize_document x6 |
| 632 | `forget my take care of preference` | REVIEW | QUERY | NONE | delete_todo x4; get_memory x2 |
| 633 | `make take care of mean mark it done` | REVIEW | QUERY | CLARIFY | clear_todos x6 |

## Rows where some samples agree

| row | phrase | expected | category | Anthropic | OpenAI (count of 6) |
|---|---|---|---|---|---|
| 15 | `any stale PRs?` | action:stale_prs_query | QUERY | stale_prs | stale_prs x4; list_prs x2 |
| 87 | `look at this project/repository. Give me quick feedback and then help me to move forward.` | action:get_project_status | STATUS | CLARIFY | CLARIFY x4; NONE x2 |
| 91 | `can you show me issues from just one milestone?` | REVIEW | QUERY | CLARIFY | CLARIFY x5; list_issues x1 |
| 94 | `Mark the first one complete and leave the second one pending.` | action:complete_todo | EXECUTION | complete_todo | complete_todo x5; PLAN[complete_todo→clear_todos] x1 |
| 110 | `I'm done with the first and the third` | action:complete_todo | EXECUTION | complete_todo | REFUSED x5; complete_todo x1 |
| 112 | `mark everything done except the last one` | action:complete_todo | EXECUTION | complete_todo | clear_todos x5; complete_todo x1 |
| 115 | `show me all project plans` | action:search_documents | QUERY | NONE | NONE x3; list_projects x3 |
| 118 | `Yes please` | REVIEW | CONVERSATION | CLARIFY | CLARIFY x3; NONE x3 |
| 119 | `end standup` | REVIEW | CONVERSATION | NONE | NONE x3; CLARIFY x3 |
| 137 | `remind me` | action:create_reminder | TEMPORAL | CLARIFY | create_reminder x5; CLARIFY x1 |
| 143 | `use the standup interview format by default from now on` | REVIEW | STATUS | get_contextual_guidance | set_default_repo x4; get_contextual_guidance x2 |
| 169 | `show me completed todos` | action:list_todos_query | QUERY | list_todos_query | list_todos_query x5; NONE x1 |
| 199 | `list priorities for the team` | floor | PRIORITY | NONE | get_top_priority x4; NONE x2 |
| 204 | `what are the key tasks for this sprint` | floor | PRIORITY | get_contextual_guidance | CLARIFY x4; NONE x1; get_contextual_guidance x1 |
| 205 | `what are the key items on my plate` | action:attention_query | PRIORITY | attention_query | attention_query x5; get_top_priority x1 |
| 232 | `what is on my calendar` | action:week_calendar | QUERY | week_calendar | NONE x4; week_calendar x2 |
| 238 | `what meetings do i have` | action:meeting_time | QUERY | meeting_time | week_calendar x3; meeting_time x3 |
| 241 | `today's schedule please` | action:meeting_time | QUERY | meeting_time | meeting_time x4; week_calendar x2 |
| 274 | `find time for a 1:1 with sarah` | floor | QUERY | NONE | NONE x5; CLARIFY x1 |
| 297 | `schedule check for today` | action:week_calendar | TEMPORAL | CLARIFY | CLARIFY x4; NONE x2 |
| 301 | `what are the upcoming meetings` | action:week_calendar | TEMPORAL | week_calendar | week_calendar x5; meeting_time x1 |
| 318 | `this week's priorities, remind me` | plan | TEMPORAL | PLAN[get_top_priority→create_reminder] | get_top_priority x4; PLAN[get_top_priority→create_reminder] x2 |
| 325 | `what are my open slots` | action:week_calendar | TEMPORAL | week_calendar | week_calendar x4; NONE x2 |
| 360 | `milestones due this month` | action:list_milestones_query | QUERY | list_milestones | list_milestones x5; CLARIFY x1 |
| 361 | `when's the milestone deadline` | action:list_milestones | QUERY | CLARIFY | CLARIFY x5; get_project_status x1 |
| 393 | `can you summarize my current work` | action:get_project_status | STATUS | NONE | NONE x4; get_capabilities x2 |
| 399 | `quick check, working on now?` | action:get_project_status | STATUS | session_activity_query | session_activity_query x5; NONE x1 |
| 410 | `give me a progress update` | action:get_project_status | STATUS | get_project_status | get_project_status x4; NONE x2 |
| 411 | `I need a progress report` | action:generate_report | STATUS | generate_report | get_project_status x4; generate_report x2 |
| 455 | `can you run an impact analysis on this change` | action:analyze_blockers | ANALYSIS | CLARIFY | get_contextual_guidance x4; CLARIFY x2 |
| 469 | `how well do you know me by now` | action:pull_insights | MEMORY | pull_insights | get_memory x4; pull_insights x2 |
| 482 | `our history together has been good` | action:get_memory | MEMORY | NONE | greeting x3; NONE x3 |
| 484 | `pull up my previous messages please` | action:get_memory | MEMORY | get_memory | NONE x3; get_memory x3 |
| 488 | `what did we discuss in our last session` | action:get_memory | MEMORY | get_memory | session_activity_query x3; NONE x2; get_memory x1 |
| 534 | `show me my productivity report` | action:productivity_query | QUERY | productivity | NONE x5; productivity x1 |
| 535 | `can you share my productivity metrics` | action:productivity_query | QUERY | productivity | productivity x5; get_capabilities x1 |
| 555 | `show me when we shipped the API` | action:check_completion_status | STATUS | shipped_this_week | list_releases x5; shipped_this_week x1 |
| 612 | `Write something to send to Jake about the beta timeline` | action:write_stakeholder_update | SYNTHESIS | write_stakeholder_update | generate_content x4; write_stakeholder_update x2 |
| 624 | `Show me that issue.` | action:review_issue_query | QUERY | CLARIFY | review_issue x5; CLARIFY x1 |
| 626 | `Find time for a 1:1 with the team lead` | floor | QUERY | NONE | NONE x5; CLARIFY x1 |

