# Classifier batch — p2-cand-A

Parsed 2026-12-01 20:52Z · 102 requests · 0 ERROR or UNPARSED · served: anthropic:claude-sonnet-4-6 (102/102)

| phrase | outcome (count) | raw action (count) |
|---|---|---|
| end standup | `status/complete_todo` ×6 | end_standup ×6 |
| use the interview from now on | `execution/unregistered` ×6 | set_active_document ×6 |
| Create a doc from this conversation | `execution/unregistered` ×6 | create_document ×6 |
| time spent in meetings is high lately | `analysis/unregistered` ×5, `status/get_project_status` ×1 | analyze_meeting_load ×5, get_project_status ×1 |
| does my calendar overlap with hers | `temporal/unregistered` ×6 | calendar_overlap_check ×6 |
| is there a conflict on my calendar | `temporal/meeting_time` ×6 | meeting_time ×6 |
| find some time for a sync | `temporal/unregistered` ×6 | find_meeting_time ×6 |
| schedule a quick call | `execution/unregistered` ×6 | schedule_meeting ×6 |
| book a slot with the team | `execution/unregistered` ×6 | schedule_meeting ×6 |
| show all events | `query/unregistered` ×6 | list_events ×6 |
| what issues are assigned to me? | `status/unregistered` ×6 | get_assigned_issues ×6 |
| any upcoming milestones for this project | `temporal/unregistered` ×6 | get_milestones ×4, get_project_milestones ×2 |
| what's assigned to me | `status/unregistered` ×6 | get_assigned_items ×6 |
| can you run an impact analysis on this change | `analysis/analyze_document` ×3, `analysis/unregistered` ×3 | analyze_document ×3, impact_analysis ×2, analyze_impact ×1 |
| which repo connected to this project should i check | `query/unregistered` ×5, `guidance/unregistered` ×1 | get_repo_info ×3, get_project_repos ×1, provide_guidance ×1, get_linked_repos ×1 |
| Can we just mark done here? | `conversation/unregistered` ×6 | clarification_needed ×6 |
| Actually, change the title to 'Implement full-text search across nav and global search bar' | `execution/update_document_query` ×6 | update_ticket ×6 |
