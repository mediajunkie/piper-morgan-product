# Classifier batch — candidate

Parsed 2026-12-06 15:36Z · 114 requests · 0 ERROR or UNPARSED · served: anthropic:gpt-4o (114/114)

| phrase | outcome (count) | raw action (count) |
|---|---|---|
| Compare launch-notes-tmp.txt with rollout-plan-tmp.txt | `analysis/compare_documents` ×6 | compare_documents ×6 |
| Compare these two documents | `analysis/compare_documents` ×6 | compare_documents ×6 |
| look at this project/repository. Give me quick feedback and then help me to move forward. | `analysis/unregistered` ×3, `guidance/unregistered` ×3 | provide_feedback ×4, analyze_project ×2 |
| show me the todos in the Launch project | `query/unregistered` ×6 | list_todos ×5, manage_portfolio ×1 |
| which todos are under Website Refresh? | `query/unregistered` ×6 | list_todos ×5, list_todos_under_project ×1 |
| forget my clear preference | `query/forget_clear_preference` ×6 | forget_clear_preference ×6 |
| forget my handle preference | `query/forget_handle_preference` ×3, `identity/forget_handle_preference` ×3 | forget_handle_preference ×6 |
| forget my take care of preference | `query/forget_clear_preference` ×5, `query/unregistered` ×1 | forget_clear_preference ×5, forget_preference ×1 |
| make clear mean delete | `query/set_clear_preference_delete` ×6 | set_clear_preference_delete ×6 |
| make clear mean mark it done | `query/set_clear_preference_done` ×6 | set_clear_preference_done ×6 |
| make take care of mean mark it done | `query/set_clear_preference_done` ×5, `execution/complete_todo` ×1 | set_clear_preference_done ×6 |
| make handle mean mark it done | `execution/complete_todo` ×5, `execution/set_clear_preference_done` ×1 | mark_done ×4, set_clear_preference_done ×1, mark_task_done ×1 |
| what does this document say? | `analysis/analyze_document` ×6 | analyze_document ×6 |
| analyze the file I uploaded | `analysis/analyze_document` ×6 | analyze_document ×6 |
| summarize the document | `synthesis/summarize_document` ×6 | summarize_document ×6 |
| how many bags did section 2 collect in harbor-report.txt? | `analysis/analyze_document` ×6 | analyze_document ×6 |
| how many bags did section 2 collect in harbor-report.md? | `analysis/analyze_document` ×6 | analyze_document ×6 |
| how many bags did section 2 collect in harbor-report.csv? | `query/unregistered` ×3, `analysis/analyze_document` ×2, `query/analyze_document` ×1 | analyze_document ×3, get_document_info ×1, get_information ×1, document_data_retrieval ×1 |
| how many bags did section 2 collect in harbor-report.pdf? | `analysis/analyze_document` ×6 | analyze_document ×6 |
