# Classifier batch — main

Parsed 2026-12-06 15:36Z · 42 requests · 0 ERROR or UNPARSED · served: anthropic:gpt-4o (42/42)

| phrase | outcome (count) | raw action (count) |
|---|---|---|
| what does this document say? | `analysis/analyze_document` ×6 | analyze_document ×6 |
| analyze the file I uploaded | `analysis/analyze_document` ×6 | analyze_document ×6 |
| summarize the document | `synthesis/summarize_document` ×6 | summarize_document ×6 |
| how many bags did section 2 collect in harbor-report.txt? | `query/unregistered` ×6 | get_information ×3, get_document_info ×1, get_document_data ×1, retrieve_data ×1 |
| how many bags did section 2 collect in harbor-report.md? | `query/unregistered` ×6 | get_information ×4, get_section_data ×1, retrieve_data ×1 |
| how many bags did section 2 collect in harbor-report.csv? | `query/unregistered` ×6 | get_data_from_csv ×1, get_data_from_file ×1, get_information ×1, get_document_info ×1, retrieve_data ×1, get_document_data ×1 |
| how many bags did section 2 collect in harbor-report.pdf? | `query/unregistered` ×6 | get_information ×3, retrieve_data ×2, get_document_info ×1 |
