# Classifier batch — p2-main-A

Parsed 2026-12-01 20:52Z · 102 requests · 0 ERROR or UNPARSED · served: anthropic:claude-sonnet-4-6 (102/102)

| phrase | outcome (count) | raw action (count) |
|---|---|---|
| end standup | `execution/complete_todo` ×6 | end_standup ×6 |
| use the interview from now on | `conversation/unregistered` ×6 | clarification_needed ×6 |
| Create a doc from this conversation | `synthesis/unregistered` ×6 | create_document_from_conversation ×6 |
| time spent in meetings is high lately | `analysis/unregistered` ×6 | analyze_meeting_load ×6 |
| does my calendar overlap with hers | `temporal/meeting_time` ×6 | meeting_time ×6 |
| is there a conflict on my calendar | `temporal/unregistered` ×6 | check_calendar_conflicts ×6 |
| find some time for a sync | `temporal/meeting_time` ×6 | meeting_time ×6 |
| schedule a quick call | `temporal/unregistered` ×6 | schedule_meeting ×6 |
| book a slot with the team | `temporal/unregistered` ×6 | schedule_meeting ×6 |
| show all events | `temporal/meeting_time` ×3, `temporal/unregistered` ×3 | meeting_time ×3, list_events ×3 |
| what issues are assigned to me? | `query/list_assigned_issues` ×6 | list_assigned_issues ×6 |
| any upcoming milestones for this project | `temporal/meeting_time` ×6 | meeting_time ×6 |
| what's assigned to me | `query/list_assigned_issues` ×6 | list_assigned_issues ×6 |
| can you run an impact analysis on this change | `analysis/unregistered` ×6 | impact_analysis ×6 |
| which repo connected to this project should i check | `query/unregistered` ×6 | get_connected_repo ×6 |
| Can we just mark done here? | `execution/complete_todo` ×6 | mark_done ×6 |
| Actually, change the title to 'Implement full-text search across nav and global search bar' | `execution/update_issue` ×6 | update_issue_title ×6 |
