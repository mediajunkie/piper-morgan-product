# Issue 2526: link and unlink through chat, a local end-to-end read on anthropic

3 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE,LINK_REPO,UNLINK_REPO`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## link: the 2467 hint as typed

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

## link: corpus row 81's shape

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link repo pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link repo pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link repo pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

## link: corpus row 31 (no project named)

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link mediajunkie/test-piper-morgan to the project** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: "I couldn't find a project called 'project'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link mediajunkie/test-piper-morgan to the project** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'project'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link mediajunkie/test-piper-morgan to the project** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'project'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

## link: a project that does not exist

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Harbor** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'harbor'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Harbor** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'harbor'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Harbor** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "I couldn't find a project called 'harbor'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

## link: no repository named

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which repository would you like to link? Please provide the repository name in owner/repo format (e.g., octocat/hello-world).'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which repository would you like to link? Please provide the repository name in owner/repo format (e.g., octocat/hello-world).'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which repository would you like to link? Please provide the repository name in owner/repo format (e.g., octocat/hello-world).'
  - linked after this turn: `{'Launch': []}`

## unlink: Web's served sentence, answered no then yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **no** → route `soft_offer_declined/confirm_pending_action`; model calls: none
  - reply: "Okay, I've left pipermorgan/piper-test linked to Launch."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **yes** → route `portfolio/unlink_repo`; model calls: none
  - reply: "Done! I've unlinked pipermorgan/piper-test from Launch."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **no** → route `soft_offer_declined/confirm_pending_action`; model calls: none
  - reply: "Okay, I've left pipermorgan/piper-test linked to Launch."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **yes** → route `portfolio/unlink_repo`; model calls: none
  - reply: "Done! I've unlinked pipermorgan/piper-test from Launch."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **no** → route `soft_offer_declined/confirm_pending_action`; model calls: none
  - reply: "Okay, I've left pipermorgan/piper-test linked to Launch."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **yes** → route `portfolio/unlink_repo`; model calls: none
  - reply: "Done! I've unlinked pipermorgan/piper-test from Launch."
  - linked after this turn: `{'Launch': []}`

## unlink: corpus row 82's shape, answered yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink repo pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **yes** → route `portfolio/unlink_repo`; model calls: none
  - reply: "Done! I've unlinked pipermorgan/piper-test from Launch."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink repo pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **yes** → route `portfolio/unlink_repo`; model calls: none
  - reply: "Done! I've unlinked pipermorgan/piper-test from Launch."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink repo pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **yes** → route `portfolio/unlink_repo`; model calls: none
  - reply: "Done! I've unlinked pipermorgan/piper-test from Launch."
  - linked after this turn: `{'Launch': []}`

## unlink: corpus row 495, answered no

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **please unlink my repository from this project** → route `portfolio/unlink_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "To unlink a repository, tell me both the repo name (owner/repo) and the project name. For example: 'unlink octocat/hello-world from My Project'"
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **no** → route `CONVERSATION/clarification_needed`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'Okay.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **please unlink my repository from this project** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "To unlink a repository, tell me both the repo name (owner/repo) and the project name. For example: 'unlink octocat/hello-world from My Project'"
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **no** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'Okay.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **please unlink my repository from this project** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "To unlink a repository, tell me both the repo name (owner/repo) and the project name. For example: 'unlink octocat/hello-world from My Project'"
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **no** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'Okay.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

## unlink: corpus row 497, answered no

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **please disconnect my repository from this project** → route `portfolio/unlink_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: "To unlink a repository, tell me both the repo name (owner/repo) and the project name. For example: 'unlink octocat/hello-world from My Project'"
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **no** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'Okay.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **please disconnect my repository from this project** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "To unlink a repository, tell me both the repo name (owner/repo) and the project name. For example: 'unlink octocat/hello-world from My Project'"
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **no** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'Okay.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **please disconnect my repository from this project** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "To unlink a repository, tell me both the repo name (owner/repo) and the project name. For example: 'unlink octocat/hello-world from My Project'"
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **no** → route `CONVERSATION/clarification_needed`; model calls: inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'Okay.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

## round trip: link, unlink yes, link again

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **yes** → route `portfolio/unlink_repo`; model calls: none
  - reply: "Done! I've unlinked pipermorgan/piper-test from Launch."
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **yes** → route `portfolio/unlink_repo`; model calls: none
  - reply: "Done! I've unlinked pipermorgan/piper-test from Launch."
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **unlink pipermorgan/piper-test from Launch** → route `portfolio/unlink_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, and you can link it again later. Say yes to confirm, or say 'never mind' and I'll leave it linked."
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`
- **yes** → route `portfolio/unlink_repo`; model calls: none
  - reply: "Done! I've unlinked pipermorgan/piper-test from Launch."
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

