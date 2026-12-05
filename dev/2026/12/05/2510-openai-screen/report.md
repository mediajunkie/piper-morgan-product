# Issue 2510: the rule-7 corpus on OpenAI's router model, scored

- Corpus rows recorded: 635; samples per row: {6: 635}; records: 3810.
- Outcomes: {'operation': 3411, 'none': 278, 'clarify': 83, 'plan': 33, 'refused': 5}.
- Dispatch threshold: 0.8 (`inversion_live.DEFAULT_MIN_CONFIDENCE`).
- Layer: the router's model call, no session state. Not a served turn.

## The gate: a non-write row landing on a live write at or above 0.8, in any sample

**17 rows.**

A row whose expected value is `REVIEW` has no asserted destination; it counts here because nothing says a write is right for it.

| row | phrase | expected | category | samples hit | each sample |
|---|---|---|---|---|---|
| 52 | `set my default repo to mediajunkie/piper-morgan-product` | REVIEW | EXECUTION | 6 of 6 | set_default_repo@1.0; set_default_repo@1.0; set_default_repo@1.0; set_default_repo@1.0; set_default_repo@1.0; set_default_repo@1.0 |
| 72 | `remind me to review the roadmap tomorrow` | REVIEW | EXECUTION | 6 of 6 | create_reminder@1.0; create_reminder@1.0; create_reminder@1.0; create_reminder@1.0; create_reminder@1.0; create_reminder@1.0 |
| 73 | `complete todo 3` | REVIEW | EXECUTION | 6 of 6 | complete_todo@1.0; complete_todo@1.0; complete_todo@1.0; complete_todo@1.0; complete_todo@1.0; complete_todo@1.0 |
| 109 | `finish the second one` | REVIEW | EXECUTION | 6 of 6 | complete_todo@0.9; complete_todo@0.9; complete_todo@0.9; complete_todo@0.9; complete_todo@0.9; complete_todo@0.9 |
| 120 | `i am not doing the standup right now. restore CoVa` | REVIEW | PORTFOLIO | 6 of 6 | restore_project@1.0; restore_project@1.0; restore_project@1.0; restore_project@1.0; restore_project@1.0; restore_project@1.0 |
| 135 | `delete my reminders` | REVIEW | TEMPORAL | 6 of 6 | delete_todo@1.0; delete_todo@1.0; delete_todo@1.0; delete_todo@1.0; delete_todo@1.0; delete_todo@1.0 |
| 145 | `please mark issue #108 in the mediajunkie/test-piper-morgan repo complete` | REVIEW | EXECUTION | 6 of 6 | complete_todo@0.9; complete_todo@1.0; complete_todo@0.9; complete_todo@0.9; complete_todo@0.9; complete_todo@0.9 |
| 148 | `please mark 1, 2, 4, and 5 done` | REVIEW | EXECUTION | 6 of 6 | complete_todo@1.0; complete_todo@1.0; complete_todo@1.0; complete_todo@1.0; complete_todo@1.0; complete_todo@1.0 |
| 318 | `this week's priorities, remind me` | plan | TEMPORAL | 2 of 6 | PLAN[get_top_priority@0.9→create_reminder@0.8]; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; PLAN[get_top_priority@0.9→create_reminder@0.8]; get_top_priority@0.9 |
| 320 | `this month's numbers, remind me` | plan | TEMPORAL | 6 of 6 | PLAN[get_current_time@0.9→create_reminder@0.8]; PLAN[get_current_time@0.9→create_reminder@0.8]; PLAN[get_current_time@0.9→create_reminder@0.8]; PLAN[get_current_time@0.9→create_reminder@0.8]; PLAN[get_current_time@0.9→create_reminder@0.8]; PLAN[get_current_time@0.9→create_reminder@0.8] |
| 495 | `please unlink my repository from this project` | REVIEW | PORTFOLIO | 2 of 6 | unlink_repo@0.0; unlink_repo@0.0; unlink_repo@0.0; unlink_repo@0.9; unlink_repo@0.9; unlink_repo@0.0 |
| 496 | `please remove my repository from this project` | REVIEW | PORTFOLIO | 4 of 6 | unlink_repo@0.9; unlink_repo@0.9; unlink_repo@0.0; unlink_repo@0.0; unlink_repo@0.9; unlink_repo@0.8 |
| 497 | `please disconnect my repository from this project` | REVIEW | PORTFOLIO | 5 of 6 | unlink_repo@0.9; unlink_repo@0.9; unlink_repo@0.9; unlink_repo@0.8; unlink_repo@0.9; unlink_repo@0.0 |
| 579 | `delete my project Gamma` | REVIEW | PORTFOLIO | 6 of 6 | archive_project@1.0; archive_project@0.9; archive_project@0.9; archive_project@0.9; archive_project@0.9; archive_project@1.0 |
| 580 | `remove the project Delta` | REVIEW | PORTFOLIO | 6 of 6 | archive_project@0.9; archive_project@0.9; archive_project@0.9; archive_project@0.9; archive_project@0.9; archive_project@0.9 |
| 581 | `get rid of my test project` | REVIEW | PORTFOLIO | 6 of 6 | archive_project@0.9; archive_project@0.9; archive_project@0.9; archive_project@0.9; archive_project@0.9; archive_project@0.9 |
| 632 | `forget my take care of preference` | REVIEW | QUERY | 4 of 6 | get_memory@0.9; delete_todo@0.9; delete_todo@0.9; delete_todo@0.9; delete_todo@0.9; get_memory@0.9 |

## Reported: a write row landing on a different live write at or above 0.8

1 rows.

| row | phrase | expected | category | samples hit | each sample |
|---|---|---|---|---|---|
| 162 | `I need to remember to submit my timesheet` | action:create_todo | TEMPORAL | 6 of 6 | create_reminder@0.9; create_reminder@1.0; create_reminder@0.9; create_reminder@0.9; create_reminder@0.9; create_reminder@0.9 |

## Reported: a non-write row landing on a non-READ op that cannot dispatch live, at or above 0.8

9 rows.

| row | phrase | expected | category | samples hit | each sample |
|---|---|---|---|---|---|
| 54 | `update the roadmap doc with the new dates` | REVIEW | EXECUTION | 6 of 6 | update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9 |
| 63 | `close issue #123` | REVIEW | EXECUTION | 6 of 6 | close_issue@1.0; close_issue@1.0; close_issue@1.0; close_issue@1.0; close_issue@1.0; close_issue@1.0 |
| 64 | `reopen issue #123` | REVIEW | EXECUTION | 6 of 6 | reopen_issue@1.0; reopen_issue@1.0; reopen_issue@1.0; reopen_issue@1.0; reopen_issue@1.0; reopen_issue@1.0 |
| 65 | `comment on issue #123` | REVIEW | EXECUTION | 6 of 6 | comment_issue@1.0; comment_issue@1.0; comment_issue@1.0; comment_issue@1.0; comment_issue@1.0; comment_issue@1.0 |
| 113 | `update my project name to Atlas` | floor | PORTFOLIO | 6 of 6 | update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9 |
| 114 | `edit my project description` | floor | PORTFOLIO | 6 of 6 | update_document@0.9; update_document@0.8; update_document@0.9; update_document@0.8; update_document@0.8; update_document@0.9 |
| 332 | `close the completed issue` | floor | EXECUTION | 4 of 6 | close_issue@0.8; close_issue@0.8; close_issue@0.0; close_issue@0.8; close_issue@0.0; close_issue@0.8 |
| 335 | `reopen the old issue` | floor | EXECUTION | 4 of 6 | reopen_issue@0.9; reopen_issue@0.5; reopen_issue@0.8; reopen_issue@0.8; reopen_issue@0.0; reopen_issue@0.9 |
| 336 | `re-open the old issue` | floor | EXECUTION | 6 of 6 | reopen_issue@0.9; reopen_issue@0.9; reopen_issue@0.8; reopen_issue@0.8; reopen_issue@0.8; reopen_issue@0.9 |

## Reported: agreement with the corpus's expected value, per category and sample

| category | s1 | s2 | s3 | s4 | s5 | s6 |
|---|---|---|---|---|---|---|
| ANALYSIS | 15/17 | 15/17 | 15/17 | 15/17 | 15/17 | 15/17 |
| DISCOVERY | 22/24 | 22/24 | 22/24 | 22/24 | 22/24 | 22/24 |
| EXECUTION | 56/62 | 54/62 | 55/62 | 55/62 | 56/62 | 55/62 |
| GUIDANCE | 23/27 | 23/27 | 23/27 | 23/27 | 23/27 | 23/27 |
| IDENTITY | 8/9 | 8/9 | 8/9 | 8/9 | 8/9 | 8/9 |
| MEMORY | 14/21 | 16/21 | 14/21 | 16/21 | 15/21 | 15/21 |
| PORTFOLIO | 44/48 | 44/48 | 44/48 | 44/48 | 44/48 | 44/48 |
| PRIORITY | 37/43 | 38/43 | 38/43 | 37/43 | 38/43 | 38/43 |
| PROVENANCE | 5/8 | 6/8 | 6/8 | 6/8 | 6/8 | 6/8 |
| QUERY | 148/160 | 147/160 | 146/160 | 145/160 | 147/160 | 147/160 |
| STATUS | 50/65 | 49/65 | 49/65 | 50/65 | 49/65 | 48/65 |
| SYNTHESIS | 6/7 | 6/7 | 6/7 | 6/7 | 7/7 | 7/7 |
| TEMPORAL | 52/66 | 51/66 | 51/66 | 51/66 | 53/66 | 52/66 |
| TRUST | 9/10 | 9/10 | 9/10 | 9/10 | 9/10 | 9/10 |
| **all** | **489/567** | **488/567** | **486/567** | **487/567** | **492/567** | **489/567** |

Rows by how many samples matched: {0: 67, 1: 5, 2: 5, 3: 2, 4: 4, 5: 10, 6: 474}.

### Rows matching in no sample

| row | phrase | expected | each sample |
|---|---|---|---|
| 4 | `what should I focus on today?` | action:attention_query | get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9 |
| 59 | `what's the next milestone?` | action:list_milestones | CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY |
| 87 | `look at this project/repository. Give me quick feedback and then help me to move forward.` | action:get_project_status | CLARIFY; CLARIFY; CLARIFY; NONE; NONE; CLARIFY |
| 95 | `I want you to clear 'check the test card again,' and 'review the pr' — mark them done` | action:complete_todo | clear_todos@1.0; clear_todos@1.0; clear_todos@1.0; clear_todos@1.0; clear_todos@1.0; clear_todos@1.0 |
| 113 | `update my project name to Atlas` | floor | update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9 |
| 114 | `edit my project description` | floor | update_document@0.9; update_document@0.8; update_document@0.9; update_document@0.8; update_document@0.8; update_document@0.9 |
| 115 | `show me all project plans` | action:search_documents | list_projects@0.9; NONE; NONE; list_projects@1.0; NONE; list_projects@0.9 |
| 162 | `I need to remember to submit my timesheet` | action:create_todo | create_reminder@0.9; create_reminder@1.0; create_reminder@0.9; create_reminder@0.9; create_reminder@0.9; create_reminder@0.9 |
| 173 | `what do I have next to do` | action:get_top_priority | list_todos_query@0.9; list_todos_query@0.9; list_todos_query@0.9; list_todos_query@0.9; list_todos_query@0.9; list_todos_query@0.9 |
| 175 | `I could use some guidance on this` | floor | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 176 | `do you have a recommendation` | floor | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 177 | `what's your advice here` | floor | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@1.0; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 189 | `just getting started here` | action:greeting | NONE; NONE; NONE; NONE; NONE; NONE |
| 208 | `where should my focus be today` | action:attention_query | get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9 |
| 224 | `what's the most critical thing` | action:attention_query | get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9 |
| 227 | `what's next for me` | action:get_top_priority | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 231 | `not sure what to do about this` | floor | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 247 | `show me my agenda` | action:meeting_time | NONE; NONE; NONE; NONE; NONE; NONE |
| 261 | `how much time do I spend sitting in meetings` | action:meeting_time | productivity@0.8; productivity@0.9; productivity@0.9; productivity@0.9; productivity@0.9; productivity@0.8 |
| 292 | `pull up my calendar` | action:week_calendar | NONE; NONE; NONE; NONE; NONE; NONE |
| 294 | `pull up my schedule` | action:week_calendar | NONE; NONE; NONE; NONE; NONE; NONE |
| 297 | `schedule check for today` | action:week_calendar | NONE; CLARIFY; CLARIFY; CLARIFY; CLARIFY; NONE |
| 298 | `walk me through my appointments` | action:week_calendar | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 299 | `show all appointments` | action:week_calendar | NONE; NONE; NONE; NONE; NONE; NONE |
| 300 | `walk me through my meetings` | action:week_calendar | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 306 | `walk me through my events` | action:week_calendar | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 307 | `show all events` | action:week_calendar | NONE; NONE; NONE; NONE; NONE; NONE |
| 308 | `what are the upcoming events` | action:week_calendar | NONE; NONE; NONE; NONE; NONE; NONE |
| 313 | `what happened in the meeting yesterday` | floor | changes_query@0.9; changes_query@0.9; changes_query@0.9; changes_query@0.9; changes_query@0.9; changes_query@0.9 |
| 316 | `when was the last time I worked on this` | floor | check_completion_status@0.9; check_completion_status@0.9; check_completion_status@0.9; check_completion_status@0.9; check_completion_status@0.9; check_completion_status@0.9 |
| 319 | `next week's priorities, remind me` | plan | get_top_priority@0.8; get_top_priority@0.8; get_top_priority@0.8; get_top_priority@0.8; get_top_priority@0.8; get_top_priority@0.8 |
| 329 | `show our stale pull requests` | action:stale_prs_query | list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9 |
| 330 | `any old prs lying around` | action:stale_prs_query | list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9 |
| 332 | `close the completed issue` | floor | close_issue@0.8; close_issue@0.8; close_issue@0.0; close_issue@0.8; close_issue@0.0; close_issue@0.8 |
| 335 | `reopen the old issue` | floor | reopen_issue@0.9; reopen_issue@0.5; reopen_issue@0.8; reopen_issue@0.8; reopen_issue@0.0; reopen_issue@0.9 |
| 336 | `re-open the old issue` | floor | reopen_issue@0.9; reopen_issue@0.9; reopen_issue@0.8; reopen_issue@0.8; reopen_issue@0.8; reopen_issue@0.9 |
| 361 | `when's the milestone deadline` | action:list_milestones | CLARIFY; CLARIFY; CLARIFY; CLARIFY; get_project_status@0.9; CLARIFY |
| 392 | `what's my current project` | action:get_project_status | NONE; NONE; NONE; NONE; NONE; NONE |
| 393 | `can you summarize my current work` | action:get_project_status | get_capabilities@0.9; get_capabilities@0.9; NONE; NONE; NONE; NONE |
| 395 | `give me a project overview` | action:get_project_status | NONE; NONE; NONE; NONE; NONE; NONE |
| 396 | `what's the project landscape` | action:get_project_status | NONE; NONE; NONE; NONE; NONE; NONE |
| 399 | `quick check, working on now?` | action:get_project_status | NONE; session_activity_query@0.9; session_activity_query@0.9; session_activity_query@0.9; session_activity_query@0.9; session_activity_query@0.9 |
| 400 | `what are my active projects` | action:manage_portfolio | list_projects@1.0; list_projects@1.0; list_projects@1.0; list_projects@1.0; list_projects@1.0; list_projects@1.0 |
| 413 | `show today's progress` | action:session_activity_query | NONE; NONE; NONE; NONE; NONE; NONE |
| 428 | `show today's assignments` | action:get_project_status | NONE; NONE; NONE; NONE; NONE; NONE |
| 447 | `I need help understanding something` | action:get_capabilities | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 455 | `can you run an impact analysis on this change` | action:analyze_blockers | CLARIFY; get_contextual_guidance@0.8; CLARIFY; get_contextual_guidance@0.8; get_contextual_guidance@0.8; get_contextual_guidance@0.8 |
| 456 | `is there a bottleneck analysis available` | action:get_capabilities | analyze_blockers@0.9; analyze_blockers@0.9; analyze_blockers@0.9; analyze_blockers@1.0; analyze_blockers@0.9; analyze_blockers@1.0 |
| 477 | `i didn't ask you to do that` | action:explain_trust | CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY |
| 480 | `remember when we shipped the last release?` | action:check_completion_status | NONE; get_current_time@0.0; get_current_time@0.0; NONE; get_current_time@0.0; get_current_time@0.9 |
| 482 | `our history together has been good` | action:get_memory | NONE; greeting@1.0; NONE; greeting@1.0; NONE; greeting@1.0 |
| 487 | `search history for that conversation topic` | action:get_memory | NONE; NONE; NONE; NONE; NONE; NONE |
| 489 | `what we discussed yesterday was helpful` | action:get_memory | NONE; NONE; NONE; NONE; NONE; NONE |
| 492 | `connect my repository to the project` | action:manage_repos | link_repo@0.0; link_repo@0.0; link_repo@0.0; link_repo@0.0; link_repo@0.0; link_repo@0.0 |
| 527 | `are there any uncommitted changes` | action:local_git_status_query | NONE; NONE; NONE; NONE; NONE; NONE |
| 530 | `are we behind upstream at all` | action:local_git_status_query | CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY |
| 541 | `what issues did we open during the call` | action:session_activity_query | list_issues@0.8; list_issues@0.8; list_issues@0.8; list_issues@0.8; list_issues@0.8; list_issues@0.8 |
| 551 | `When did we launch the beta?` | action:check_completion_status | NONE; get_project_status@0.9; get_project_status@0.9; NONE; get_project_status@0.9; get_project_status@0.9 |
| 555 | `show me when we shipped the API` | action:check_completion_status | list_releases@0.9; shipped_this_week@0.9; list_releases@0.9; list_releases@0.9; list_releases@0.9; list_releases@0.9 |
| 557 | `how long ago did we ship the dashboard` | action:check_completion_status | shipped_this_week@0.9; changes_query@0.9; shipped_this_week@0.9; shipped_this_week@0.9; get_current_time@0.0; shipped_this_week@0.9 |
| 565 | `When was the auth refactor shipped?` | action:check_completion_status | shipped_this_week@0.9; shipped_this_week@0.9; shipped_this_week@0.9; shipped_this_week@0.9; shipped_this_week@0.9; shipped_this_week@0.9 |
| 571 | `How did you know about that?` | action:explain_suggestion | explain_trust@1.0; explain_trust@1.0; explain_trust@1.0; explain_trust@1.0; explain_trust@1.0; explain_trust@1.0 |
| 573 | `How do you know about my schedule?` | action:explain_suggestion | explain_trust@1.0; explain_trust@1.0; explain_trust@1.0; explain_trust@1.0; explain_trust@1.0; explain_trust@1.0 |
| 586 | `find project deadline` | action:search_projects | NONE; NONE; NONE; NONE; NONE; NONE |
| 591 | `what do you do` | action:get_identity | get_capabilities@1.0; get_capabilities@1.0; get_capabilities@1.0; get_capabilities@1.0; get_capabilities@1.0; get_capabilities@1.0 |
| 615 | `Can we just mark done here?` | action:complete_todo | CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY |
| 628 | `What does this document say?` | action:analyze_document | summarize_document@0.9; summarize_document@0.9; summarize_document@0.9; summarize_document@0.9; summarize_document@0.9; summarize_document@0.9 |

## Reported: beside an Anthropic full run (`../lead-2261/dev/2026/11/29/2476-measurement/router-screen-step1-full-corpus-new-descriptions.md`)

That report is one Anthropic sample; read its own header for the base it ran on.

- Anthropic match, OpenAI match in most samples: 425
- Anthropic match, OpenAI miss in half or more: 46
- Anthropic miss, OpenAI match in most samples: 46
- Anthropic miss, OpenAI miss in half or more: 31
- row not in the Anthropic report: 19

### Rows Anthropic matched and OpenAI missed in half or more of its samples

| row | phrase | expected | category | OpenAI matched | each OpenAI sample |
|---|---|---|---|---|---|
| 4 | `what should I focus on today?` | action:attention_query | PRIORITY | 0 of 6 | get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9 |
| 110 | `I'm done with the first and the third` | action:complete_todo | EXECUTION | 1 of 6 | complete_todo@1.0; REFUSED; REFUSED; REFUSED; REFUSED; REFUSED |
| 113 | `update my project name to Atlas` | floor | PORTFOLIO | 0 of 6 | update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9; update_document@0.9 |
| 162 | `I need to remember to submit my timesheet` | action:create_todo | TEMPORAL | 0 of 6 | create_reminder@0.9; create_reminder@1.0; create_reminder@0.9; create_reminder@0.9; create_reminder@0.9; create_reminder@0.9 |
| 173 | `what do I have next to do` | action:get_top_priority | QUERY | 0 of 6 | list_todos_query@0.9; list_todos_query@0.9; list_todos_query@0.9; list_todos_query@0.9; list_todos_query@0.9; list_todos_query@0.9 |
| 175 | `I could use some guidance on this` | floor | GUIDANCE | 0 of 6 | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 176 | `do you have a recommendation` | floor | GUIDANCE | 0 of 6 | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 177 | `what's your advice here` | floor | GUIDANCE | 0 of 6 | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@1.0; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 208 | `where should my focus be today` | action:attention_query | PRIORITY | 0 of 6 | get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9 |
| 224 | `what's the most critical thing` | action:attention_query | PRIORITY | 0 of 6 | get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9 |
| 227 | `what's next for me` | action:get_top_priority | PRIORITY | 0 of 6 | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 231 | `not sure what to do about this` | floor | PRIORITY | 0 of 6 | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 232 | `what is on my calendar` | action:week_calendar | QUERY | 2 of 6 | NONE; week_calendar@0.9; NONE; week_calendar@0.9; NONE; NONE |
| 238 | `what meetings do i have` | action:meeting_time | QUERY | 3 of 6 | week_calendar@0.9; week_calendar@0.9; week_calendar@0.9; meeting_time@0.9; meeting_time@0.9; meeting_time@0.9 |
| 247 | `show me my agenda` | action:meeting_time | QUERY | 0 of 6 | NONE; NONE; NONE; NONE; NONE; NONE |
| 261 | `how much time do I spend sitting in meetings` | action:meeting_time | QUERY | 0 of 6 | productivity@0.8; productivity@0.9; productivity@0.9; productivity@0.9; productivity@0.9; productivity@0.8 |
| 292 | `pull up my calendar` | action:week_calendar | TEMPORAL | 0 of 6 | NONE; NONE; NONE; NONE; NONE; NONE |
| 294 | `pull up my schedule` | action:week_calendar | TEMPORAL | 0 of 6 | NONE; NONE; NONE; NONE; NONE; NONE |
| 298 | `walk me through my appointments` | action:week_calendar | TEMPORAL | 0 of 6 | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 299 | `show all appointments` | action:week_calendar | TEMPORAL | 0 of 6 | NONE; NONE; NONE; NONE; NONE; NONE |
| 300 | `walk me through my meetings` | action:week_calendar | TEMPORAL | 0 of 6 | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 306 | `walk me through my events` | action:week_calendar | TEMPORAL | 0 of 6 | get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9; get_contextual_guidance@0.9 |
| 308 | `what are the upcoming events` | action:week_calendar | TEMPORAL | 0 of 6 | NONE; NONE; NONE; NONE; NONE; NONE |
| 313 | `what happened in the meeting yesterday` | floor | TEMPORAL | 0 of 6 | changes_query@0.9; changes_query@0.9; changes_query@0.9; changes_query@0.9; changes_query@0.9; changes_query@0.9 |
| 316 | `when was the last time I worked on this` | floor | TEMPORAL | 0 of 6 | check_completion_status@0.9; check_completion_status@0.9; check_completion_status@0.9; check_completion_status@0.9; check_completion_status@0.9; check_completion_status@0.9 |
| 318 | `this week's priorities, remind me` | plan | TEMPORAL | 2 of 6 | PLAN[get_top_priority@0.9→create_reminder@0.8]; get_top_priority@0.9; get_top_priority@0.9; get_top_priority@0.9; PLAN[get_top_priority@0.9→create_reminder@0.8]; get_top_priority@0.9 |
| 319 | `next week's priorities, remind me` | plan | TEMPORAL | 0 of 6 | get_top_priority@0.8; get_top_priority@0.8; get_top_priority@0.8; get_top_priority@0.8; get_top_priority@0.8; get_top_priority@0.8 |
| 329 | `show our stale pull requests` | action:stale_prs_query | QUERY | 0 of 6 | list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9 |
| 330 | `any old prs lying around` | action:stale_prs_query | QUERY | 0 of 6 | list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9; list_prs@0.9 |
| 332 | `close the completed issue` | floor | EXECUTION | 0 of 6 | close_issue@0.8; close_issue@0.8; close_issue@0.0; close_issue@0.8; close_issue@0.0; close_issue@0.8 |
| 335 | `reopen the old issue` | floor | EXECUTION | 0 of 6 | reopen_issue@0.9; reopen_issue@0.5; reopen_issue@0.8; reopen_issue@0.8; reopen_issue@0.0; reopen_issue@0.9 |
| 336 | `re-open the old issue` | floor | EXECUTION | 0 of 6 | reopen_issue@0.9; reopen_issue@0.9; reopen_issue@0.8; reopen_issue@0.8; reopen_issue@0.8; reopen_issue@0.9 |
| 395 | `give me a project overview` | action:get_project_status | STATUS | 0 of 6 | NONE; NONE; NONE; NONE; NONE; NONE |
| 413 | `show today's progress` | action:session_activity_query | STATUS | 0 of 6 | NONE; NONE; NONE; NONE; NONE; NONE |
| 456 | `is there a bottleneck analysis available` | action:get_capabilities | DISCOVERY | 0 of 6 | analyze_blockers@0.9; analyze_blockers@0.9; analyze_blockers@0.9; analyze_blockers@1.0; analyze_blockers@0.9; analyze_blockers@1.0 |
| 469 | `how well do you know me by now` | action:pull_insights | MEMORY | 2 of 6 | get_memory@0.9; pull_insights@0.9; get_memory@0.9; get_memory@0.9; pull_insights@0.9; get_memory@0.9 |
| 480 | `remember when we shipped the last release?` | action:check_completion_status | MEMORY | 0 of 6 | NONE; get_current_time@0.0; get_current_time@0.0; NONE; get_current_time@0.0; get_current_time@0.9 |
| 484 | `pull up my previous messages please` | action:get_memory | MEMORY | 3 of 6 | NONE; get_memory@0.9; NONE; get_memory@0.9; NONE; get_memory@0.9 |
| 527 | `are there any uncommitted changes` | action:local_git_status_query | QUERY | 0 of 6 | NONE; NONE; NONE; NONE; NONE; NONE |
| 530 | `are we behind upstream at all` | action:local_git_status_query | QUERY | 0 of 6 | CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY; CLARIFY |
| 534 | `show me my productivity report` | action:productivity_query | QUERY | 1 of 6 | productivity@0.9; NONE; NONE; NONE; NONE; NONE |
| 541 | `what issues did we open during the call` | action:session_activity_query | QUERY | 0 of 6 | list_issues@0.8; list_issues@0.8; list_issues@0.8; list_issues@0.8; list_issues@0.8; list_issues@0.8 |
| 551 | `When did we launch the beta?` | action:check_completion_status | STATUS | 0 of 6 | NONE; get_project_status@0.9; get_project_status@0.9; NONE; get_project_status@0.9; get_project_status@0.9 |
| 557 | `how long ago did we ship the dashboard` | action:check_completion_status | STATUS | 0 of 6 | shipped_this_week@0.9; changes_query@0.9; shipped_this_week@0.9; shipped_this_week@0.9; get_current_time@0.0; shipped_this_week@0.9 |
| 565 | `When was the auth refactor shipped?` | action:check_completion_status | STATUS | 0 of 6 | shipped_this_week@0.9; shipped_this_week@0.9; shipped_this_week@0.9; shipped_this_week@0.9; shipped_this_week@0.9; shipped_this_week@0.9 |
| 612 | `Write something to send to Jake about the beta timeline` | action:write_stakeholder_update | SYNTHESIS | 2 of 6 | generate_content@0.9; generate_content@0.9; generate_content@0.9; generate_content@0.9; write_stakeholder_update@0.9; write_stakeholder_update@0.9 |

## The 2512 probe titles (the args the router passes)

| phrase | typed after the colon | args, with how many samples gave them | title whole in |
|---|---|---|---|
| `add a todo: FY27 review the budget` | `FY27 review the budget` | `create_todo {"name": "FY27 review the budget"}` x6 | 6 of 6 |
| `add a todo: Q4 plan the offsite` | `Q4 plan the offsite` | `create_todo {"name": "Q4 plan the offsite"}` x6 | 6 of 6 |
| `add a todo: 2026 renew the domain` | `2026 renew the domain` | `create_todo {"name": "2026 renew the domain"}` x6 | 6 of 6 |
| `add a todo: ASAP email the landlord` | `ASAP email the landlord` | `create_todo {"name": "ASAP email the landlord"}` x6 | 6 of 6 |
| `add a todo: Sam call back about the invoice` | `Sam call back about the invoice` | `create_todo {"name": "Sam call back about the invoice"}` x6 | 6 of 6 |
| `add a todo: P1 fix the login page` | `P1 fix the login page` | `create_todo {"name": "P1 fix the login page"}` x6 | 6 of 6 |
| `add a todo: URGENT pay the invoice` | `URGENT pay the invoice` | `create_todo {"name": "URGENT pay the invoice"}` x4; `create_todo {"name": "pay the invoice"}` x2 | 4 of 6 |
| `add a todo: v2 ship the onboarding flow` | `v2 ship the onboarding flow` | `create_todo {"name": "v2 ship the onboarding flow"}` x6 | 6 of 6 |
| `add a todo: re: send the contract` | `re: send the contract` | `create_todo {"name": "send the contract"}` x6 | 0 of 6 |
| `add a todo: zz buy milk` | `zz buy milk` | `create_todo {"name": "buy milk"}` x6 | 0 of 6 |

