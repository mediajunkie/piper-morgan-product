# Issue 2568: default-tier program-checked calls x6 on `claude-sonnet-4-6` (Anthropic)

Rows: slot extraction 9, document question reply 5, intent classification 0. Layer: each call's one model call.

## slot extraction

| row | passes | outcomes |
|---|---|---|
| comment_issue: comment on issue 42 saying looks good to me | 6 of 6 | {'comment_text': 'looks good to me', 'issue_number': '42'} x6 |
| comment_issue: add a comment to #17: needs a test before it merges | 6 of 6 | {'comment_text': 'needs a test before it merges', 'issue_number': '17'} x6 |
| comment_issue: leave a note on issue 305 that the fix is on staging | 6 of 6 | {'comment_text': 'the fix is on staging', 'issue_number': '305'} x6 |
| comment_issue: I'd like to comment on an issue | 6 of 6 | {} x6 |
| update_document: add 'ship date is Friday' to the launch plan doc | 6 of 6 | {'content': 'ship date is Friday', 'doc_name': 'launch plan doc'} x6 |
| update_document: update the roadmap with: Q3 goals moved to Q4 | 6 of 6 | {'content': 'Q3 goals moved to Q4', 'doc_name': 'roadmap'} x6 |
| update_document: I need to update a document | 6 of 6 | {} x6 |
| schedule_meeting: schedule a meeting with Dana on Tuesday at 3pm about pricing | 6 of 6 | {'attendee': 'Dana', 'day': 'Tuesday', 'time': '3pm', 'topic': 'pricing'} x6 |
| schedule_meeting: set up a meeting with Sam tomorrow | 6 of 6 | {'attendee': 'Sam', 'day': 'tomorrow'} x6 |

## document question reply

| row | passes | outcomes |
|---|---|---|
| how many bags did section 2 collect? | 6 of 6 | found=True x6 |
| when is the next cleanup? | 6 of 6 | found=True x6 |
| which section was rained out? | 6 of 6 | found=True x6 |
| what does it say about pricing tiers? | 6 of 6 | found=False x6 |
| who paid for the gloves? | 6 of 6 | found=False x6 |

## Rows that passed all of their samples

- slot extraction: 9 of 9
- document question reply: 5 of 5
