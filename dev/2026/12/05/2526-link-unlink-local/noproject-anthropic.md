# Issue 2526: link and unlink through chat, a local end-to-end read on anthropic

3 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE,LINK_REPO,UNLINK_REPO`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## noproject: a repository and no project, then the bare project name

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `execution/link_github_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'I didn\'t recognize that as something I can do from chat — I may have misread the ask rather than being unable to do it. What I heard was: "link pipermorgan\\/piper\\-test." If I misread it, try saying it another way. If not, it may already be doable in Piper\'s own pages (Settings, Files, Lists) or in the underlying tool (e.g. GitHub).'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `CONVERSATION/clarification_needed`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6, conversation:anthropic/claude-sonnet-4-6
  - reply: "Looks like the link didn't go through last time."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `execution/link_github_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'I didn\'t recognize that as something I can do from chat — I may have misread the ask rather than being unable to do it. What I heard was: "link pipermorgan\\/piper\\-test." If I misread it, try saying it another way. If not, it may already be doable in Piper\'s own pages (Settings, Files, Lists) or in the underlying tool (e.g. GitHub).'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6, conversation:anthropic/claude-sonnet-4-6
  - reply: 'Looks like the previous "link" attempt didn\'t go through.'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `execution/link_github_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'I didn\'t recognize that as something I can do from chat — I may have misread the ask rather than being unable to do it. What I heard was: "link pipermorgan\\/piper\\-test." If I misread it, try saying it another way. If not, it may already be doable in Piper\'s own pages (Settings, Files, Lists) or in the underlying tool (e.g. GitHub).'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6, conversation:anthropic/claude-sonnet-4-6
  - reply: "Looks like the previous link attempt didn't go through."
  - linked after this turn: `{'Launch': []}`

## noproject: link repo with no project

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link repo pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'To link pipermorgan/piper-test, I also need the project. Say: "link pipermorgan/piper-test to [project name]".'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link repo pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'To link pipermorgan/piper-test, I also need the project. Say: "link pipermorgan/piper-test to [project name]".'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link repo pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'To link pipermorgan/piper-test, I also need the project. Say: "link pipermorgan/piper-test to [project name]".'
  - linked after this turn: `{'Launch': []}`

