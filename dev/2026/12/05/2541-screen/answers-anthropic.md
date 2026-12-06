# Issue 2541: questions about a file, a local end-to-end read on anthropic

`harbor-report.txt`: invented, 9,958 characters (one piece). `sample_document.pdf`: the book fixture, 405,243 characters, 34 pieces; a question reads the first.
Live set: `add_project,complete_todo,create_reminder,create_todo,delete_todo,link_repo,read_canonical,read_floor,read_floor_2,read_portfolio,read_referent,read_status,read_strategic,read_synthesis,read_temporal,set_default_repo,unlink_repo,update_issue`
Layer: `IntentService.process_intent` against the local database, provider forced. Not beta, not a browser.

## sample 1

### `how many bags did section 2 collect in harbor-report.txt?`
route `query/answer_document_question`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, question_answering:anthropic/claude-sonnet-4-6

```
From harbor-report.txt:

Section 2 collected 28 bags, as stated in the document: "Totals for section 2: 28 bags and 18 kilograms of metal."
```

### `what does harbor-report.txt say about pricing tiers?`
route `query/answer_document_question`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, question_answering:anthropic/claude-sonnet-4-6

```
From harbor-report.txt:

harbor-report.txt doesn't say anything about pricing tiers.
```

### `what does sample_document.pdf say about OKRs?`
route `query/answer_document_question`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, question_answering:anthropic/claude-sonnet-4-6

```
From sample_document.pdf:

sample_document.pdf doesn't say anything about OKRs.

I read only the first part of this file, 1 of 34. It may be in a part I didn't read.
```

### `summarize harbor-report.txt`
route `synthesis/summarize_document`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, summarize:anthropic/claude-sonnet-4-6

```
Here's my summary of harbor-report.txt:

# Harbor Cleanup Report

**Document Type:** Report

## Key Findings

- A total of 504 bags of debris were collected across all eight sections
- A total of 324 kilograms of metal were recovered across all eight sections
- Debris volume increased consistently from section to section, with Section 8 yielding the highest totals at 112 bags and 72 kilograms of metal
- Each section followed a standardized process: tide line recording, debris collection by weight, and dock logging

### Section 1

- Volunteers recorded the tide line, collected debris by weight, and logged each bag at the dock
- Total collected: 14 bags and 9 kilograms of metal
- Notes include weather conditions, crew size, and equipment used

### Section 2

- Volunteers recorded the tide line, collected debris by weight, and logged each bag at the dock
- Total collected: 28 bags and 18 kilograms of metal
- Notes include weather conditions, crew size, and equipment used

### Section 3

- Volunteers recorded the tide line, collected debris by weight, and logged each bag at the dock
- Total collected: 42 bags and 27 kilograms of metal
- Notes include weather conditions, crew size, and equipment used

### Section 4

- Volunteers recorded the tide line, collected debris by weight, and logged each bag at the dock
- Total collected: 56 bags and 36 kilograms of metal
- Notes include weather conditions, crew size, and equipment used

### Section 5

- Volunteers recorded the tide line, collected debris by weight, and logged each bag at the dock
- Total collected: 70 bags and 45 kilograms of metal
- Notes include weather conditions, crew size, and equipment used

### Section 6

- Volunteers recorded the tide line, collected debris by weight, and logged each bag at the dock
- Total collected: 84 bags and 54 kilograms of metal
- Notes include weather conditions, crew size, and equipment used

### Section 7

- Volunteers recorded the tide line, collected debris by weight, and logged each bag at the dock
- Total collected: 98 bags and 63 kilograms of metal
- Notes include weather conditions, crew size, and equipment used

### Section 8

- Volunteers recorded the tide line, collected debris by weight, and logged each bag at the dock
- Total collected: 112 bags and 72 kilograms of metal
- Notes include weather conditions, crew size, and equipment used


```

