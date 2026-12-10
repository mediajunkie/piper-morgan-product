# Issue 2526: link and unlink through chat, a local end-to-end read on openai

6 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `add_project,complete_todo,create_reminder,create_todo,delete_todo,link_repo,read_canonical,read_floor,read_floor_2,read_portfolio,read_referent,read_status,read_strategic,read_synthesis,read_temporal,set_default_repo,unlink_repo,update_issue`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## fresh: show my projects with nothing armed

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `query/list_projects`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: "I think I'm tracking 1 project for you.\n\n- **Launch** (active)"
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `query/list_projects`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I think I'm tracking 1 project for you.\n\n- **Launch** (active)"
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `query/list_projects`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I think I'm tracking 1 project for you.\n\n- **Launch** (active)"
  - linked after this turn: `{'Launch': []}`

### sample 4

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `query/list_projects`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I think I'm tracking 1 project for you.\n\n- **Launch** (active)"
  - linked after this turn: `{'Launch': []}`

### sample 5

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `query/list_projects`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I think I'm tracking 1 project for you.\n\n- **Launch** (active)"
  - linked after this turn: `{'Launch': []}`

### sample 6

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `query/list_projects`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I think I'm tracking 1 project for you.\n\n- **Launch** (active)"
  - linked after this turn: `{'Launch': []}`

