# Issue 2526: link and unlink through chat, a local end-to-end read on anthropic

3 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `add_project,complete_todo,create_reminder,create_todo,delete_todo,link_repo,read_canonical,read_floor,read_floor_2,read_portfolio,read_referent,read_status,read_strategic,read_synthesis,read_temporal,set_default_repo,unlink_repo,update_issue`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## 2539: no project, then an unrelated turn

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my todos** → route `query/list_todos_query`; model calls: inversion_routing:anthropic/claude-haiku-4-5, boundary_detection:anthropic/claude-sonnet-4-6, todo_selection:anthropic/claude-haiku-4-5
  - reply: "I checked your todo list and it's empty. If you want to capture something, just say 'add todo: [your task]'. Or I can help you think about what might need attention."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my todos** → route `query/list_todos_query`; model calls: inversion_routing:anthropic/claude-haiku-4-5, todo_selection:anthropic/claude-haiku-4-5
  - reply: "I checked your todo list and it's empty. If you want to capture something, just say 'add todo: [your task]'. Or I can help you think about what might need attention."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my todos** → route `query/list_todos_query`; model calls: inversion_routing:anthropic/claude-haiku-4-5, todo_selection:anthropic/claude-haiku-4-5
  - reply: "I checked your todo list and it's empty. If you want to capture something, just say 'add todo: [your task]'. Or I can help you think about what might need attention."
  - linked after this turn: `{'Launch': []}`

## 2539b: show my projects stays released

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `query/list_projects`; model calls: inversion_routing:anthropic/claude-haiku-4-5, boundary_detection:anthropic/claude-sonnet-4-6
  - reply: "I think I'm tracking 1 project for you.\n\n- **Launch** (active)"
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `query/list_projects`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I think I'm tracking 1 project for you.\n\n- **Launch** (active)"
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `query/list_projects`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I think I'm tracking 1 project for you.\n\n- **Launch** (active)"
  - linked after this turn: `{'Launch': []}`

