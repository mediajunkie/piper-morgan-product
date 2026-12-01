# Classifier batch — p2-cand-F

Parsed 2026-12-01 20:52Z · 72 requests · 0 ERROR or UNPARSED · served: anthropic:claude-sonnet-4-6 (72/72)

| phrase | outcome (count) | raw action (count) |
|---|---|---|
| look at this project/repository. Give me quick feedback and then help me to move forward. | `analysis/analyze_repository` ×6 | analyze_repository ×6 |
| end standup | `status/complete_todo` ×6 | end_standup ×6 |
| not sure what to do about this | `guidance/unregistered` ×6 | provide_guidance ×6 |
| time spent in meetings is high lately | `analysis/unregistered` ×5, `status/get_project_status` ×1 | analyze_meeting_load ×5, get_project_status ×1 |
| is there a conflict on my calendar | `temporal/meeting_time` ×6 | meeting_time ×6 |
| show all events | `query/unregistered` ×6 | list_events ×6 |
| when was the last time I worked on this | `status/get_project_status` ×6 | get_project_status ×6 |
| how long have I been working on this | `status/get_project_status` ×5, `temporal/unregistered` ×1 | get_project_status ×5, get_work_duration ×1 |
| what issues are assigned to me? | `status/unregistered` ×6 | get_assigned_issues ×6 |
| what's the main obstacle here | `conversation/unregistered` ×6 | clarification_needed ×6 |
| can you run an impact analysis on this change | `analysis/analyze_document` ×3, `analysis/unregistered` ×3 | analyze_document ×3, analyze_impact ×2, impact_analysis ×1 |
| Can we just mark done here? | `conversation/unregistered` ×6 | clarification_needed ×6 |
