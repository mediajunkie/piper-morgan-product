# Issue 2506: a local end-to-end read on openai

Sentence: `mark the florist call done`. 1 samples, each on a new made-up local account with two todos added through chat: `call the florist`, `review the plan`.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. Not beta, not a browser.

## sample 1

- **add a todo: call the florist** → route `execution/create_todo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'call the florist' to your list."
- **add a todo: review the plan** → route `execution/create_todo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'review the plan' to your list."
- **mark the florist call done** → route `execution/complete_todo` (router targets); model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Mark "call the florist" as done? (yes/no)'
- **show my todos** → route `STATUS/show_todos`; model calls: boundary_detection:openai/gpt-4o, intent_classification:openai/gpt-4o
  - reply: 'I\'m having trouble connecting to my reasoning engine right now — this looks like a temporary issue. Could you try again in a moment? In the meantime, I can help with things like managing your todos, creating GitHub issues, or generating your morning standup.\n\nI haven\'t marked "call the florist" as done.'
- **todos read back from the service:**
  - `call the florist` completed=False status=pending
  - `review the plan` completed=False status=pending

