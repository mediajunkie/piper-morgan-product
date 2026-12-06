# Issue 2541: questions about a file, a local end-to-end read on openai

`harbor-report.docx`: invented, 9,958 characters (one piece). `sample_document.pdf`: the book fixture, 405,243 characters, 34 pieces; a question reads the first.
Live set: `add_project,complete_todo,create_reminder,create_todo,delete_todo,link_repo,read_canonical,read_floor,read_floor_2,read_portfolio,read_referent,read_status,read_strategic,read_synthesis,read_temporal,set_default_repo,unlink_repo,update_issue`
Layer: `IntentService.process_intent` against the local database, provider forced. Not beta, not a browser.

## sample 1

raw `inversion_routing` output:

```
{"operation":"analyze_document","args":{"document_name":"harbor-report.docx"},"confidence":0.9,"rationale":"User asks for specific data from a document."}
```

### `how many bags did section 2 collect in harbor-report.docx?`
route `query/analyze_document`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, document_mode:openai/gpt-4o-mini, question_answering:openai/gpt-4o

```
From harbor-report.docx:

Totals for section 2: 28 bags and 18 kilograms of metal.
```

## sample 2

raw `inversion_routing` output:

```
{"operation":"analyze_document","args":{"document_name":"harbor-report.docx"},"confidence":0.9,"rationale":"User is asking for specific data from a document."}
```

### `how many bags did section 2 collect in harbor-report.docx?`
route `query/analyze_document`; model calls: inversion_routing:openai/gpt-4o-mini, document_mode:openai/gpt-4o-mini, question_answering:openai/gpt-4o

```
From harbor-report.docx:

Totals for section 2: 28 bags and 18 kilograms of metal.
```

## sample 3

raw `inversion_routing` output:

```
{"operation":"analyze_document","args":{"document_name":"harbor-report.docx"},"confidence":0.9,"rationale":"User asks for specific data from a document."}
```

### `how many bags did section 2 collect in harbor-report.docx?`
route `query/analyze_document`; model calls: inversion_routing:openai/gpt-4o-mini, document_mode:openai/gpt-4o-mini, question_answering:openai/gpt-4o

```
From harbor-report.docx:

Totals for section 2: 28 bags and 18 kilograms of metal.
```

