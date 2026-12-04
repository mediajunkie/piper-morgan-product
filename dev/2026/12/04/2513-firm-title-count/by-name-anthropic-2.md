# Issue 2506: a local end-to-end read on anthropic

Sentence: `mark call the florist done`. 3 samples, each on a new made-up local account with two todos added through chat: `call the florist`, `review the plan`.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. Not beta, not a browser.

## sample 1

- **add a todo: call the florist** → route `execution/create_todo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'call the florist' to your list."
- **add a todo: review the plan** → route `execution/create_todo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'review the plan' to your list."
- **mark call the florist done** → route `execution/complete_todo` (router targets); model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Nice - I've marked 'call the florist' as done. Good progress!"
- **show my todos** → route `query/list_todos_query`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, todo_selection:anthropic/claude-haiku-4-5
  - reply: 'You have 1 open todo. Here it is:\n1. review the plan'
- **todos read back from the service:**
  - `call the florist` completed=True status=completed
  - `review the plan` completed=False status=pending

## sample 2

- **add a todo: call the florist** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'call the florist' to your list."
- **add a todo: review the plan** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'review the plan' to your list."
- **mark call the florist done** → route `execution/complete_todo` (router targets); model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Nice - I've marked 'call the florist' as done. Good progress!"
- **show my todos** → route `query/list_todos_query`; model calls: inversion_routing:anthropic/claude-haiku-4-5, todo_selection:anthropic/claude-haiku-4-5
  - reply: 'You have 1 open todo. Here it is:\n1. review the plan'
- **todos read back from the service:**
  - `call the florist` completed=True status=completed
  - `review the plan` completed=False status=pending

## sample 3

- **add a todo: call the florist** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'call the florist' to your list."
- **add a todo: review the plan** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'review the plan' to your list."
- **mark call the florist done** → route `execution/complete_todo` (router targets); model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Nice - I've marked 'call the florist' as done. Good progress!"
- **show my todos** → route `query/list_todos_query`; model calls: inversion_routing:anthropic/claude-haiku-4-5, todo_selection:anthropic/claude-haiku-4-5
  - reply: 'You have 1 open todo. Here it is:\n1. review the plan'
- **todos read back from the service:**
  - `call the florist` completed=True status=completed
  - `review the plan` completed=False status=pending

