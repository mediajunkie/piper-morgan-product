# Issue 2526: link and unlink through chat, a local end-to-end read on anthropic

3 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `add_project,complete_todo,create_reminder,create_todo,delete_todo,link_repo,read_canonical,read_floor,read_floor_2,read_portfolio,read_referent,read_status,read_strategic,read_synthesis,read_temporal,set_default_repo,unlink_repo,update_issue`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## 2539b: the project's name, then yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

## 2539b: a miss, then the corrected name, then yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

## 2539b: three misses

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbour** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbour'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbr** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbr'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbour** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbour'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbr** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbr'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbor'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbour** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbour'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`
- **Harbr** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'Harbr'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

## 2539b: link it to the project

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **link it to Launch** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'link it to Launch'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **link it to Launch** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'link it to Launch'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **link it to Launch** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'link it to Launch'. Which project should I link pipermorgan/piper-test to? Say its name."
  - linked after this turn: `{'Launch': []}`

## 2539b: a two-word project name, then yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **add a project called Side Quest** → route `portfolio/add_project`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Side Quest to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **Side Quest** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Link pipermorgan/piper-test to Side Quest? (yes/no)'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **add a project called Side Quest** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Side Quest to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **Side Quest** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Link pipermorgan/piper-test to Side Quest? (yes/no)'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **add a project called Side Quest** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Side Quest to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **Side Quest** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Link pipermorgan/piper-test to Side Quest? (yes/no)'
  - linked after this turn: `{'Launch': [], 'Side Quest': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Side Quest.'
  - linked after this turn: `{'Launch': [], 'Side Quest': ['pipermorgan/piper-test']}`

## 2539b: show my projects stays released

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `portfolio/list_projects`; model calls: inversion_routing:anthropic/claude-haiku-4-5, boundary_detection:anthropic/claude-sonnet-4-6, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'You have 1 active project:\n\n- Launch'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `portfolio/list_projects`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'You have 1 active project:\n\n- Launch'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my projects** → route `portfolio/list_projects`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'You have 1 active project:\n\n- Launch'
  - linked after this turn: `{'Launch': []}`

