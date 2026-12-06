# Issue 2541: questions about a file, a local end-to-end read on openai

`harbor-report.txt`: invented, 9,958 characters (one piece). `sample_document.pdf`: the book fixture, 405,243 characters, 34 pieces; a question reads the first.
Live set: `add_project,complete_todo,create_reminder,create_todo,delete_todo,link_repo,read_canonical,read_floor,read_floor_2,read_portfolio,read_referent,read_status,read_strategic,read_synthesis,read_temporal,set_default_repo,unlink_repo,update_issue`
Layer: `IntentService.process_intent` against the local database, provider forced. Not beta, not a browser.

## sample 1

### `how many bags did section 2 collect in harbor-report.txt?`
route `query/answer_document_question`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, question_answering:openai/gpt-4o

```
From harbor-report.txt:

Totals for section 2: 28 bags and 18 kilograms of metal.
```

### `what does harbor-report.txt say about pricing tiers?`
route `query/answer_document_question`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, question_answering:openai/gpt-4o

```
From harbor-report.txt:

harbor-report.txt doesn't say anything about pricing tiers.
```

### `what does sample_document.pdf say about OKRs?`
route `query/answer_document_question`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, question_answering:openai/gpt-4o

```
From sample_document.pdf:

sample_document.pdf doesn't say anything about OKRs.

I read only the first part of this file, 1 of 34. It may be in a part I didn't read.
```

### `summarize harbor-report.txt`
route `synthesis/summarize_document`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, summarize:openai/gpt-4o

```
Here's my summary of harbor-report.txt:

# Harbor Cleanup Report

**Document Type:** Report

## Key Findings

- A total of 504 bags of debris were collected across all sections.
- The total weight of metal collected was 324 kilograms.
- Weather, crew size, and equipment used were consistently documented.

### Section 1

- Volunteers recorded the tide line and collected debris.
- 14 bags and 9 kilograms of metal were collected.

### Section 2

- Volunteers recorded the tide line and collected debris.
- 28 bags and 18 kilograms of metal were collected.

### Section 3

- Volunteers recorded the tide line and collected debris.
- 42 bags and 27 kilograms of metal were collected.

### Section 4

- Volunteers recorded the tide line and collected debris.
- 56 bags and 36 kilograms of metal were collected.

### Section 5

- Volunteers recorded the tide line and collected debris.
- 70 bags and 45 kilograms of metal were collected.

### Section 6

- Volunteers recorded the tide line and collected debris.
- 84 bags and 54 kilograms of metal were collected.

### Section 7

- Volunteers recorded the tide line and collected debris.
- 98 bags and 63 kilograms of metal were collected.

### Section 8

- Volunteers recorded the tide line and collected debris.
- 112 bags and 72 kilograms of metal were collected.


```

