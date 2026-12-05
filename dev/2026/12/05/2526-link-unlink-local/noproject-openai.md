# Issue 2526: link and unlink through chat, a local end-to-end read on openai

3 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE,LINK_REPO,UNLINK_REPO`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## noproject: a repository and no project, then the bare project name

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'To link pipermorgan/piper-test, I also need the project. Say: "link pipermorgan/piper-test to [project name]".'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `CONVERSATION/clarification_needed`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini, intent_classification:openai/gpt-4o, conversation:openai/gpt-4o
  - reply: 'Got it! Since "Launch" is tracked as a project, we\'ll need to link the repository to it. However, your GitHub isn\'t connected yet, so we can\'t proceed with linking the repository from here. You can connect your GitHub in Settings → Integrations → GitHub. Once that\'s set up, I can help link pipermorgan/piper-test to the Launch project.'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'To link pipermorgan/piper-test, I also need the project. Say: "link pipermorgan/piper-test to [project name]".'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:openai/gpt-4o-mini, intent_classification:openai/gpt-4o, conversation:openai/gpt-4o
  - reply: 'Got it. You\'re referring to the project "Launch" that you added earlier. Since your GitHub isn\'t connected yet, we can\'t link the repository directly from here. You can set up a default repo in Settings → Integrations → GitHub to get started with linking repositories. Let me know if there\'s anything else you need help with!'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'To link pipermorgan/piper-test, I also need the project. Say: "link pipermorgan/piper-test to [project name]".'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:openai/gpt-4o-mini, intent_classification:openai/gpt-4o, conversation:openai/gpt-4o
  - reply: 'I see you\'re working with the project "Launch." If you want to proceed with linking the GitHub repo "pipermorgan/piper-test" to it, you can say: "link pipermorgan/piper-test to Launch." Let me know if there\'s anything else you\'d like to do with the project!'
  - linked after this turn: `{'Launch': []}`

## noproject: link repo with no project

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link repo pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'To link pipermorgan/piper-test, I also need the project. Say: "link pipermorgan/piper-test to [project name]".'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link repo pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'To link pipermorgan/piper-test, I also need the project. Say: "link pipermorgan/piper-test to [project name]".'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link repo pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'To link pipermorgan/piper-test, I also need the project. Say: "link pipermorgan/piper-test to [project name]".'
  - linked after this turn: `{'Launch': []}`

