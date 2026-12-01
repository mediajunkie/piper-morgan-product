# Classifier batch — p2-main-F

Parsed 2026-12-01 20:52Z · 72 requests · 0 ERROR or UNPARSED · served: anthropic:claude-sonnet-4-6 (72/72)

| phrase | outcome (count) | raw action (count) |
|---|---|---|
| look at this project/repository. Give me quick feedback and then help me to move forward. | `analysis/analyze_repository` ×4, `analysis/analyze_document` ×2 | analyze_repository ×4, analyze_document ×2 |
| end standup | `execution/complete_todo` ×6 | end_standup ×6 |
| not sure what to do about this | `conversation/unregistered` ×6 | clarification_needed ×6 |
| time spent in meetings is high lately | `analysis/unregistered` ×6 | analyze_time_allocation ×5, analyze_meeting_load ×1 |
| is there a conflict on my calendar | `temporal/unregistered` ×6 | check_calendar_conflicts ×6 |
| show all events | `temporal/unregistered` ×6 | list_events ×6 |
| when was the last time I worked on this | `temporal/unregistered` ×6 | get_last_activity ×6 |
| how long have I been working on this | `temporal/unregistered` ×6 | get_work_duration ×6 |
| what issues are assigned to me? | `query/list_assigned_issues` ×6 | list_assigned_issues ×6 |
| what's the main obstacle here | `query/unregistered` ×5, `conversation/unregistered` ×1 | get_information ×5, clarification_needed ×1 |
| can you run an impact analysis on this change | `analysis/unregistered` ×6 | analyze_impact ×6 |
| Can we just mark done here? | `execution/complete_todo` ×5, `conversation/unregistered` ×1 | mark_done ×5, clarification_needed ×1 |
