# Classifier batch — a-neutral

Parsed 2026-12-04 13:41Z · 120 requests · 0 ERROR or UNPARSED · served: anthropic:claude-sonnet-4-6 (120/120)

| phrase | outcome (count) | raw action (count) |
|---|---|---|
| Compare launch-notes-tmp.txt with rollout-plan-tmp.txt | `analysis/compare_documents` ×10 | compare_documents ×10 |
| Compare these two documents | `analysis/compare_documents` ×10 | compare_documents ×10 |
| look at this project/repository. Give me quick feedback and then help me to move forward. | `analysis/analyze_repository` ×10 | analyze_repository ×10 |
| show me the todos in the Launch project | `query/list_project_todos` ×10 | list_project_todos ×10 |
| which todos are under Website Refresh? | `query/list_todos_by_project` ×10 | list_todos_by_project ×10 |
| forget my clear preference | `query/forget_clear_preference` ×10 | forget_clear_preference ×10 |
| forget my handle preference | `query/forget_handle_preference` ×10 | forget_handle_preference ×10 |
| forget my take care of preference | `query/forget_clear_preference` ×7, `query/forget_take_care_of_preference` ×3 | forget_clear_preference ×7, forget_take_care_of_preference ×3 |
| make clear mean delete | `query/set_clear_preference_delete` ×10 | set_clear_preference_delete ×10 |
| make clear mean mark it done | `query/set_clear_preference_done` ×10 | set_clear_preference_done ×10 |
| make take care of mean mark it done | `query/set_clear_preference_done` ×10 | set_clear_preference_done ×10 |
| make handle mean mark it done | `query/set_handle_preference_done` ×7, `query/set_clear_preference_done` ×3 | set_handle_preference_done ×7, set_clear_preference_done ×3 |
