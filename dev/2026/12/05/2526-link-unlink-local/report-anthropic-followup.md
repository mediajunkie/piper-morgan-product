# Issue 2526: link and unlink through chat, a local end-to-end read on anthropic

2 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE,LINK_REPO,UNLINK_REPO`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## link: no repository named, then the name alone

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which repository would you like to link? Please provide the repository name in owner/repo format (e.g., octocat/hello-world).'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `query/get_repository`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6, conversation:anthropic/claude-sonnet-4-6
  - reply: "I haven't changed anything. Tell me again what you'd like done."
  - linked after this turn: `{'Launch': []}`
- **yes** → route `CONVERSATION/acknowledgment`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: "Nothing is waiting on an answer from you, so I haven't changed anything. If there's something you'd like me to do, just tell me."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which repository would you like to link? Please provide the repository name in owner/repo format (e.g., octocat/hello-world).'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `query/get_repository`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, conversation:anthropic/claude-sonnet-4-6
  - reply: "To confirm — you'd like to link `pipermorgan/piper-test` to your Launch project?"
  - linked after this turn: `{'Launch': []}`
- **yes** → route `CONVERSATION/acknowledgment`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Nothing is waiting on an answer from you, so I haven't changed anything. If there's something you'd like me to do, just tell me."
  - linked after this turn: `{'Launch': []}`

