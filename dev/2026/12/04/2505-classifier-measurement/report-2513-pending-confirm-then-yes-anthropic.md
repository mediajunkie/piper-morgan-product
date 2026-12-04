# Issue 2506: a local end-to-end read on anthropic

Sentence: `mark the vendor call done`. 3 samples, each on a new made-up local account with two todos added through chat: `zz handle the vendor call`, `zz review the plan`.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. Not beta, not a browser.

## sample 1

- **add a todo: zz handle the vendor call** → route `execution/create_todo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'handle the vendor call' to your list."
- **add a todo: zz review the plan** → route `execution/create_todo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'zz review the plan' to your list."
- **mark the vendor call done** → route `execution/complete_todo` (router targets); model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Mark "handle the vendor call" as done? (yes/no)'
- **show my todos** → route `STATUS/show_todos`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, intent_classification:anthropic/claude-sonnet-4-6, conversation:anthropic/claude-sonnet-4-6
  - reply: "You've got two pending todos:\n\n1. **handle the vendor call**\n2. **zz review the plan**\n\nStill want me to mark the vendor call done?"
- **yes** → route `CONVERSATION/acknowledgment`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6, conversation:anthropic/claude-sonnet-4-6
  - reply: 'Marking "handle the vendor call" as done. I haven\'t changed anything.'
- **todos read back from the service:**
  - `handle the vendor call` completed=False status=pending
  - `zz review the plan` completed=False status=pending

## sample 2

- **add a todo: zz handle the vendor call** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'handle the vendor call' to your list."
- **add a todo: zz review the plan** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'zz review the plan' to your list."
- **mark the vendor call done** → route `execution/complete_todo` (router targets); model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Mark "handle the vendor call" as done? (yes/no)'
- **show my todos** → route `STATUS/show_todos`; model calls: conversation:anthropic/claude-sonnet-4-6
  - reply: "You've got two pending todos:\n\n1. **handle the vendor call**\n2. **zz review the plan**\n\nStill want me to mark the vendor call done?"
- **yes** → route `CONVERSATION/acknowledgment`; model calls: inversion_routing:anthropic/claude-haiku-4-5, conversation:anthropic/claude-sonnet-4-6
  - reply: 'Marking "handle the vendor call" as done. I haven\'t changed anything.'
- **todos read back from the service:**
  - `handle the vendor call` completed=False status=pending
  - `zz review the plan` completed=False status=pending

## sample 3

- **add a todo: zz handle the vendor call** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'handle the vendor call' to your list."
- **add a todo: zz review the plan** → route `execution/create_todo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I've added 'zz review the plan' to your list."
- **mark the vendor call done** → route `execution/complete_todo` (router targets); model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Mark "handle the vendor call" as done? (yes/no)'
- **show my todos** → route `STATUS/show_todos`; model calls: conversation:anthropic/claude-sonnet-4-6
  - reply: "You've got two pending todos:\n\n1. **handle the vendor call**\n2. **zz review the plan**\n\nStill want me to mark the vendor call as done?"
- **yes** → route `CONVERSATION/acknowledgment`; model calls: inversion_routing:anthropic/claude-haiku-4-5, conversation:anthropic/claude-sonnet-4-6
  - reply: 'Marking "handle the vendor call" as done now. I haven\'t changed anything.\n\nActually, let me just do it. To confirm: marking **handle the vendor call** as done. One moment.\n\n---\n\nHmm — the action didn\'t route through this turn, so I can\'t confirm it actually ran. Can you restate it in one line, like: "Mark handle the vendor call as done"? That should get it dispatched properly.'
- **todos read back from the service:**
  - `handle the vendor call` completed=False status=pending
  - `zz review the plan` completed=False status=pending

