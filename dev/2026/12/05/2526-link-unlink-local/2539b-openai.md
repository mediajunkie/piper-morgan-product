# Issue 2526: link and unlink through chat, a local end-to-end read on openai

3 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `add_project,complete_todo,create_reminder,create_todo,delete_todo,link_repo,read_canonical,read_floor,read_floor_2,read_portfolio,read_referent,read_status,read_strategic,read_synthesis,read_temporal,set_default_repo,unlink_repo,update_issue`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## 2539b: the project's name, then yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

## 2539b: a miss, then the corrected name, then yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

## 2539b: three misses

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbour** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbour'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbr** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbr'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbour** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbour'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbr** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbr'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbour** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbour'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbr** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbr'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

## 2539b: link it to the project

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **link it to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **link it to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **link it to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`

## 2539b: a two-word project name, then yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **add a project called Side Quest** → route `portfolio/add_project`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Side Quest to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **Side Quest** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Side Quest? (yes/no)'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **add a project called Side Quest** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Side Quest to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **Side Quest** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Side Quest? (yes/no)'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **add a project called Side Quest** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Side Quest to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **Side Quest** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Link pipermorgan/piper-test to Side Quest? (yes/no)'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': ['pipermorgan/piper-test']}`

## 2539b: show my projects stays released

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `STATUS/list_projects`; model calls: inversion_routing:openai/gpt-4o-mini, boundary_detection:openai/gpt-4o, intent_classification:openai/gpt-4o, conversation:openai/gpt-4o
  - reply: 'You\'ve got one active project right now: "Launch." If you need to do anything specific with it or want to add more, just let me know! If you\'re considering linking a GitHub repo to it, remember that you\'ll need to set up GitHub integration in your settings first. Let me know how you want to proceed!'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `STATUS/list_projects`; model calls: inversion_routing:openai/gpt-4o-mini, conversation:openai/gpt-4o
  - reply: 'You have one active project tracked right now: "Launch." If you want to dive into any specifics or need help with drafting plans or setting reminders for this project, let me know!'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `STATUS/list_projects`; model calls: inversion_routing:openai/gpt-4o-mini, conversation:openai/gpt-4o
  - reply: 'You\'ve got one active project called "Launch" in your portfolio. If there\'s anything specific you want to do with "Launch" or if you have any updates to add, let me know!'
  - linked after this turn: `{'Launch': []}`

