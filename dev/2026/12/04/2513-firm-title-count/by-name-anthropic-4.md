# Issue 2506: a local end-to-end read on anthropic

Sentence: `I rang them this morning, so you can mark call the florist as done now`. 3 samples, each on a new made-up local account with two todos added through chat: `call the florist`, `review the plan`.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. Not beta, not a browser.

## sample 1

- **add a todo: call the florist** → route `execution/create_todo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'call the florist' to your list."
- **add a todo: review the plan** → route `execution/create_todo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'review the plan' to your list."
- **I rang them this morning, so you can mark call the florist as done now** → route `execution/complete_todo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: '(If you\'d rather I just act on requests like this without checking, say "just do things directly from now on.")\n\nMark "call the florist" as done? (yes/no)'
- **show my todos** → route `STATUS/show_todos`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, intent_classification:anthropic/claude-sonnet-4-6, conversation:anthropic/claude-sonnet-4-6
  - reply: "You've got two pending todos:\n\n1. Call the florist\n2. Review the plan\n\nYou mentioned earlier you'd already called them."
- **todos read back from the service:**
  - `call the florist` completed=False status=pending
  - `review the plan` completed=False status=pending

## sample 2

- **add a todo: call the florist** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'call the florist' to your list."
- **add a todo: review the plan** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'review the plan' to your list."
- **I rang them this morning, so you can mark call the florist as done now** → route `execution/complete_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: '(If you\'d rather I just act on requests like this without checking, say "just do things directly from now on.")\n\nMark "call the florist" as done? (yes/no)'
- **show my todos** → route `STATUS/show_todos`; model calls: conversation:anthropic/claude-sonnet-4-6
  - reply: "You've got two pending todos:\n\n1. **Call the florist**\n2. **Review the plan**\n\n"
- **todos read back from the service:**
  - `call the florist` completed=False status=pending
  - `review the plan` completed=False status=pending

## sample 3

- **add a todo: call the florist** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'call the florist' to your list."
- **add a todo: review the plan** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'review the plan' to your list."
- **I rang them this morning, so you can mark call the florist as done now** → route `execution/complete_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: '(If you\'d rather I just act on requests like this without checking, say "just do things directly from now on.")\n\nMark "call the florist" as done? (yes/no)'
- **show my todos** → route `STATUS/show_todos`; model calls: conversation:anthropic/claude-sonnet-4-6
  - reply: "You've got two pending todos:\n\n1. **Call the florist**\n2. **Review the plan**\n\n"
- **todos read back from the service:**
  - `call the florist` completed=False status=pending
  - `review the plan` completed=False status=pending

