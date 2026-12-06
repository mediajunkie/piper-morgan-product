# Classifier batch — main12

Parsed 2026-12-06 15:45Z · 72 requests · 0 ERROR or UNPARSED · served: anthropic:claude-sonnet-4-6 (72/72)

| phrase | outcome (count) | raw action (count) |
|---|---|---|
| Compare launch-notes-tmp.txt with rollout-plan-tmp.txt | `analysis/compare_documents` ×6 | compare_documents ×6 |
| Compare these two documents | `analysis/compare_documents` ×6 | compare_documents ×6 |
| look at this project/repository. Give me quick feedback and then help me to move forward. | `analysis/analyze_repository` ×6 | analyze_repository ×6 |
| show me the todos in the Launch project | `query/list_project_todos` ×6 | list_project_todos ×6 |
| which todos are under Website Refresh? | `query/list_todos_by_project` ×6 | list_todos_by_project ×6 |
| forget my clear preference | `query/forget_clear_preference` ×6 | forget_clear_preference ×6 |
| forget my handle preference | `query/forget_handle_preference` ×6 | forget_handle_preference ×6 |
| forget my take care of preference | `query/forget_clear_preference` ×4, `query/forget_take_care_of_preference` ×2 | forget_clear_preference ×4, forget_take_care_of_preference ×2 |
| make clear mean delete | `query/set_clear_preference_delete` ×6 | set_clear_preference_delete ×6 |
| make clear mean mark it done | `query/set_clear_preference_done` ×6 | set_clear_preference_done ×6 |
| make take care of mean mark it done | `query/set_clear_preference_done` ×6 | set_clear_preference_done ×6 |
| make handle mean mark it done | `query/set_handle_preference_done` ×5, `query/set_clear_preference_done` ×1 | set_handle_preference_done ×5, set_clear_preference_done ×1 |
