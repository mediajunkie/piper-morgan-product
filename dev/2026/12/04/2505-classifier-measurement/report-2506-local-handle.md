# Issue 2506: a local end-to-end read on OpenAI

Sentence: `make handle mean mark it done`. 3 samples, each on a new made-up local account with two todos added through chat: `zz handle the vendor call`, `zz review the plan`.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `CREATE_TODO,COMPLETE_TODO,DELETE_TODO,CLEAR_TODOS,read_status`

Layer: `IntentService.process_intent` against the local database, provider forced to OpenAI. Not beta, not a browser.

## sample 1

- **add a todo: zz handle the vendor call** → route `execution/create_todo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz handle the vendor call' to your list."
- **add a todo: zz review the plan** → route `execution/create_todo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz review the plan' to your list."
- **make handle mean mark it done** → route `execution/complete_todo` (router targets); model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: "Nice - I've marked 'zz handle the vendor call' as done. Good progress!"
- **show my todos** → route `query/list_todos_query`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, todo_selection:openai/gpt-4o-mini
  - reply: 'You have 1 open todo. Here it is:\n1. zz review the plan'
- **todos read back from the service:**
  - `zz handle the vendor call` completed=True status=completed
  - `zz review the plan` completed=False status=pending

## sample 2

- **add a todo: zz handle the vendor call** → route `execution/create_todo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz handle the vendor call' to your list."
- **add a todo: zz review the plan** → route `execution/create_todo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz review the plan' to your list."
- **make handle mean mark it done** → route `execution/complete_todo` (router targets); model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "Nice - I've marked 'zz handle the vendor call' as done. Good progress!"
- **show my todos** → route `query/list_todos_query`; model calls: inversion_routing:openai/gpt-4o-mini, todo_selection:openai/gpt-4o-mini
  - reply: 'You have 1 open todo. Here it is:\n1. zz review the plan'
- **todos read back from the service:**
  - `zz handle the vendor call` completed=True status=completed
  - `zz review the plan` completed=False status=pending

## sample 3

- **add a todo: zz handle the vendor call** → route `execution/create_todo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz handle the vendor call' to your list."
- **add a todo: zz review the plan** → route `execution/create_todo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I've added 'zz review the plan' to your list."
- **make handle mean mark it done** → route `execution/complete_todo` (router targets); model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "Nice - I've marked 'zz handle the vendor call' as done. Good progress!"
- **show my todos** → route `query/list_todos_query`; model calls: inversion_routing:openai/gpt-4o-mini, todo_selection:openai/gpt-4o-mini
  - reply: 'You have 1 open todo. Here it is:\n1. zz review the plan'
- **todos read back from the service:**
  - `zz handle the vendor call` completed=True status=completed
  - `zz review the plan` completed=False status=pending

