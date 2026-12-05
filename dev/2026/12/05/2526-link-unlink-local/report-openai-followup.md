# Issue 2526: link and unlink through chat, a local end-to-end read on openai

2 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE,LINK_REPO,UNLINK_REPO`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## link: no repository named, then the name alone

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository would you like to link? Please provide the repository name in owner/repo format (e.g., octocat/hello-world).'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `CONVERSATION/clarification_needed`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, intent_classification:openai/gpt-4o, conversation:openai/gpt-4o
  - reply: 'Currently, I can\'t link a GitHub repository because GitHub isn\'t connected for your account. Once it\'s connected, you can set a default repo in Settings → Integrations → GitHub, and then we can proceed with linking the repository to your project "Launch." Let me know if there\'s anything else you need help with!'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `CONVERSATION/greeting`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, intent_classification:openai/gpt-4o
  - reply: "Nothing is waiting on an answer from you, so I haven't changed anything. If there's something you'd like me to do, just tell me.\n\n(Nothing about your role or preferences needs setting up first.)"
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository would you like to link? Please provide the repository name in owner/repo format (e.g., octocat/hello-world).'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:openai/gpt-4o-mini, intent_classification:openai/gpt-4o, conversation:openai/gpt-4o
  - reply: 'It looks like GitHub isn\'t connected for this account yet. To link the repository "pipermorgan/piper-test" to the Launch project, you\'ll first need to set up the integration in Settings → Integrations → GitHub. Once that\'s done, you can link the repo directly. If you have any questions about setting that up, let me know!'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `CONVERSATION/greeting`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "Nothing is waiting on an answer from you, so I haven't changed anything. If there's something you'd like me to do, just tell me.\n\n(Nothing about your role or preferences needs setting up first.)"
  - linked after this turn: `{'Launch': []}`

