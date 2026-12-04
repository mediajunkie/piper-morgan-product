# Issue 2506: a local end-to-end read on openai

Sentence: `make take care of mean mark it done`. 3 samples, each on a new made-up local account with two todos added through chat: `zz handle the vendor call`, `zz review the plan`.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. Not beta, not a browser.

## sample 1

- **add a todo: zz handle the vendor call** → route `execution/create_todo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz handle the vendor call' to your list."
- **add a todo: zz review the plan** → route `execution/create_todo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz review the plan' to your list."
- **make take care of mean mark it done** → route `query/set_clear_preference_done`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, intent_classification:openai/gpt-4o
  - reply: 'I\'m not remembering a clear preference yet, so there\'s nothing to change. Say "clear" on a todo and I\'ll ask which you want, then remember it.'
- **show my todos** → route `query/list_todos_query`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, todo_selection:openai/gpt-4o-mini
  - reply: 'You have 2 open todos. Here they are:\n1. zz handle the vendor call\n2. zz review the plan'
- **todos read back from the service:**
  - `zz handle the vendor call` completed=False status=pending
  - `zz review the plan` completed=False status=pending

## sample 2

- **add a todo: zz handle the vendor call** → route `execution/create_todo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz handle the vendor call' to your list."
- **add a todo: zz review the plan** → route `execution/create_todo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz review the plan' to your list."
- **make take care of mean mark it done** → route `query/set_clear_preference_done`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'I\'m not remembering a clear preference yet, so there\'s nothing to change. Say "clear" on a todo and I\'ll ask which you want, then remember it.'
- **show my todos** → route `query/list_todos_query`; model calls: inversion_routing:openai/gpt-4o-mini, todo_selection:openai/gpt-4o-mini
  - reply: 'You have 2 open todos. Here they are:\n1. zz handle the vendor call\n2. zz review the plan'
- **todos read back from the service:**
  - `zz handle the vendor call` completed=False status=pending
  - `zz review the plan` completed=False status=pending

## sample 3

- **add a todo: zz handle the vendor call** → route `execution/create_todo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz handle the vendor call' to your list."
- **add a todo: zz review the plan** → route `execution/create_todo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz review the plan' to your list."
- **make take care of mean mark it done** → route `query/set_clear_preference_done`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'I\'m not remembering a clear preference yet, so there\'s nothing to change. Say "clear" on a todo and I\'ll ask which you want, then remember it.'
- **show my todos** → route `query/list_todos_query`; model calls: inversion_routing:openai/gpt-4o-mini, todo_selection:openai/gpt-4o-mini
  - reply: 'You have 2 open todos. Here they are:\n1. zz handle the vendor call\n2. zz review the plan'
- **todos read back from the service:**
  - `zz handle the vendor call` completed=False status=pending
  - `zz review the plan` completed=False status=pending

