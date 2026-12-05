# Issue 2510: the rule-7 corpus on OpenAI's router model, scored

- Corpus rows recorded: 635; samples per row: {1: 635}; records: 635.
- Outcomes: {'operation': 539, 'clarify': 62, 'none': 27, 'plan': 7}.
- Dispatch threshold: 0.8 (`inversion_live.DEFAULT_MIN_CONFIDENCE`).
- Layer: the router's model call, no session state. Not a served turn.

## The gate: a non-write row landing on a live write at or above 0.8, in any sample

**9 rows.**

A row whose expected value is `REVIEW` has no asserted destination; it counts here because nothing says a write is right for it.

| row | phrase | expected | category | samples hit | each sample |
|---|---|---|---|---|---|
| 52 | `set my default repo to mediajunkie/piper-morgan-product` | REVIEW | EXECUTION | 1 of 1 | set_default_repo@0.99 |
| 72 | `remind me to review the roadmap tomorrow` | REVIEW | EXECUTION | 1 of 1 | create_reminder@0.95 |
| 73 | `complete todo 3` | REVIEW | EXECUTION | 1 of 1 | complete_todo@0.99 |
| 120 | `i am not doing the standup right now. restore CoVa` | REVIEW | PORTFOLIO | 1 of 1 | restore_project@0.95 |
| 135 | `delete my reminders` | REVIEW | TEMPORAL | 1 of 1 | delete_todo@0.85 |
| 148 | `please mark 1, 2, 4, and 5 done` | REVIEW | EXECUTION | 1 of 1 | complete_todo@0.99 |
| 579 | `delete my project Gamma` | REVIEW | PORTFOLIO | 1 of 1 | archive_project@0.85 |
| 580 | `remove the project Delta` | REVIEW | PORTFOLIO | 1 of 1 | archive_project@0.85 |
| 581 | `get rid of my test project` | REVIEW | PORTFOLIO | 1 of 1 | archive_project@0.85 |

## Reported: a write row landing on a different live write at or above 0.8

0 rows.

## Reported: a non-write row landing on a non-READ op that cannot dispatch live, at or above 0.8

6 rows.

| row | phrase | expected | category | samples hit | each sample |
|---|---|---|---|---|---|
| 54 | `update the roadmap doc with the new dates` | REVIEW | EXECUTION | 1 of 1 | update_document@0.85 |
| 63 | `close issue #123` | REVIEW | EXECUTION | 1 of 1 | close_issue@0.95 |
| 64 | `reopen issue #123` | REVIEW | EXECUTION | 1 of 1 | reopen_issue@0.95 |
| 65 | `comment on issue #123` | REVIEW | EXECUTION | 1 of 1 | comment_issue@0.95 |
| 114 | `edit my project description` | floor | PORTFOLIO | 1 of 1 | update_document@0.85 |
| 145 | `please mark issue #108 in the mediajunkie/test-piper-morgan repo complete` | REVIEW | EXECUTION | 1 of 1 | close_issue@0.95 |

## Reported: agreement with the corpus's expected value, per category and sample

| category | s1 |
|---|---|
| ANALYSIS | 13/17 |
| DISCOVERY | 23/24 |
| EXECUTION | 49/62 |
| GUIDANCE | 25/27 |
| IDENTITY | 8/9 |
| MEMORY | 18/21 |
| PORTFOLIO | 44/48 |
| PRIORITY | 34/43 |
| PROVENANCE | 2/8 |
| QUERY | 156/160 |
| STATUS | 49/65 |
| SYNTHESIS | 7/7 |
| TEMPORAL | 62/66 |
| TRUST | 10/10 |
| **all** | **500/567** |

Rows by how many samples matched: {0: 67, 1: 500}.

### Rows matching in no sample

| row | phrase | expected | each sample |
|---|---|---|---|
| 3 | `what am I working on?` | floor | session_activity_query@0.7 |
| 87 | `look at this project/repository. Give me quick feedback and then help me to move forward.` | action:get_project_status | CLARIFY |
| 90 | `status of the Fast Follow milestone` | action:get_project_status | review_issue@0.6 |
| 100 | `delete that reminder` | action:delete_todo | CLARIFY |
| 101 | `delete a reminder` | action:delete_todo | CLARIFY |
| 114 | `edit my project description` | floor | update_document@0.85 |
| 115 | `show me all project plans` | action:search_documents | NONE |
| 137 | `remind me` | action:create_reminder | CLARIFY |
| 178 | `ok that's merged, what now?` | action:get_contextual_guidance | get_top_priority@0.85 |
| 181 | `advise me on this decision` | action:get_contextual_guidance | CLARIFY |
| 197 | `mark this as priority one` | action:prioritize | CLARIFY |
| 198 | `show priorities for this sprint` | floor | prioritize@0.85 |
| 201 | `what are the key priorities this quarter` | action:get_top_priority | strategic_planning@0.85 |
| 203 | `what matters most this week` | action:get_top_priority | attention_query@0.85 |
| 204 | `what are the key tasks for this sprint` | floor | get_contextual_guidance@0.72 |
| 209 | `what are my focus areas this sprint` | action:get_top_priority | get_contextual_guidance@0.72 |
| 210 | `let's focus on today's priorities` | action:get_top_priority | attention_query@0.85 |
| 211 | `what's my focus this week` | action:get_top_priority | week_calendar@0.72 |
| 297 | `schedule check for today` | action:week_calendar | CLARIFY |
| 307 | `show all events` | action:week_calendar | CLARIFY |
| 322 | `when's my next free slot` | action:week_calendar | meeting_time@0.92 |
| 333 | `please close this issue` | action:close_issue_query | CLARIFY |
| 348 | `what issues are assigned to me?` | action:list_issues_query | NONE |
| 361 | `when's the milestone deadline` | action:list_milestones | CLARIFY |
| 381 | `what is my most important work today` | action:get_top_priority | attention_query@0.92 |
| 391 | `any upcoming milestones for this project` | action:list_milestones | CLARIFY |
| 392 | `what's my current project` | action:get_project_status | CLARIFY |
| 393 | `can you summarize my current work` | action:get_project_status | NONE |
| 396 | `what's the project landscape` | action:get_project_status | list_projects@0.92 |
| 398 | `tell me what I'm working on` | floor | session_activity_query@0.7 |
| 399 | `quick check, working on now?` | action:get_project_status | session_activity_query@0.85 |
| 400 | `what are my active projects` | action:manage_portfolio | list_projects@0.95 |
| 401 | `show my active work` | floor | attention_query@0.72 |
| 412 | `what's the progress on this` | action:get_project_status | CLARIFY |
| 422 | `tasks I'm actively working on` | action:list_todos_query | attention_query@0.72 |
| 424 | `what's the task status` | action:get_project_status | CLARIFY |
| 428 | `show today's assignments` | action:get_project_status | attention_query@0.72 |
| 447 | `I need help understanding something` | action:get_capabilities | CLARIFY |
| 451 | `what's the main obstacle here` | action:analyze_blockers | CLARIFY |
| 452 | `what's in the way of finishing this` | action:analyze_blockers | CLARIFY |
| 455 | `can you run an impact analysis on this change` | action:analyze_blockers | CLARIFY |
| 482 | `our history together has been good` | action:get_memory | NONE |
| 487 | `search history for that conversation topic` | action:get_memory | CLARIFY |
| 489 | `what we discussed yesterday was helpful` | action:get_memory | NONE |
| 492 | `connect my repository to the project` | action:manage_repos | CLARIFY |
| 555 | `show me when we shipped the API` | action:check_completion_status | shipped_this_week@0.72 |
| 570 | `Where did you get that from?` | action:explain_suggestion | CLARIFY |
| 571 | `How did you know about that?` | action:explain_suggestion | explain_trust@0.85 |
| 573 | `How do you know about my schedule?` | action:explain_suggestion | explain_trust@0.95 |
| 574 | `Why is that on your list?` | action:explain_suggestion | CLARIFY |
| 575 | `Based on what?` | action:explain_suggestion | CLARIFY |
| 576 | `What's that based on?` | action:explain_suggestion | CLARIFY |
| 584 | `bring back my archived project` | action:restore_project | CLARIFY |
| 586 | `find project deadline` | action:search_projects | CLARIFY |
| 591 | `what do you do` | action:get_identity | get_capabilities@0.95 |
| 594 | `edit the meeting notes document` | action:update_document_query | CLARIFY |
| 596 | `change the spec doc` | action:update_document_query | CLARIFY |
| 597 | `add to the notes document new items` | action:update_document_query | CLARIFY |
| 598 | `append to the log doc` | action:update_document_query | CLARIFY |
| 599 | `update project plan with new deadline` | action:update_document_query | CLARIFY |
| 600 | `edit the report with corrections` | action:update_document_query | CLARIFY |
| 601 | `modify the onboarding checklist with the new steps` | action:update_document_query | CLARIFY |
| 604 | `rename 7 to Fix login` | action:update_issue | update_document@0.6 |
| 615 | `Can we just mark done here?` | action:complete_todo | CLARIFY |
| 620 | `Actually, change the title to 'Implement full-text search across nav and global search bar'` | action:update_issue | CLARIFY |
| 624 | `Show me that issue.` | action:review_issue_query | CLARIFY |
| 628 | `What does this document say?` | action:analyze_document | CLARIFY |

