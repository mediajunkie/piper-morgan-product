# Issue 2526: link and unlink through chat, a local end-to-end read on openai

3 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `ADD_PROJECT,COMPLETE_TODO,CREATE_REMINDER,CREATE_TODO,DELETE_TODO,READ_CANONICAL,READ_FLOOR,READ_FLOOR_2,READ_PORTFOLIO,READ_REFERENT,READ_STATUS,READ_STRATEGIC,READ_SYNTHESIS,READ_TEMPORAL,SET_DEFAULT_REPO,UPDATE_ISSUE,LINK_REPO,UNLINK_REPO`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## rerun: missing repo, the answer, then yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: none
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: none
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: none
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/link_repo`; model calls: none
  - reply: 'Linked pipermorgan/piper-test to Launch.'
  - linked after this turn: `{'Launch': ['pipermorgan/piper-test']}`

## rerun: missing repo, no to the question

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **no** → route `soft_offer_declined/clarify_link_repo_repository`; model calls: none
  - reply: "Okay, I won't link a repository to Launch. Nothing has been changed."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **no** → route `soft_offer_declined/clarify_link_repo_repository`; model calls: none
  - reply: "Okay, I won't link a repository to Launch. Nothing has been changed."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **no** → route `soft_offer_declined/clarify_link_repo_repository`; model calls: none
  - reply: "Okay, I won't link a repository to Launch. Nothing has been changed."
  - linked after this turn: `{'Launch': []}`

## rerun: missing repo, the answer, then no

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: none
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **no** → route `soft_offer_declined/confirm_pending_action`; model calls: none
  - reply: "Okay, I won't link pipermorgan/piper-test to Launch. Nothing has been changed."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: none
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **no** → route `soft_offer_declined/confirm_pending_action`; model calls: none
  - reply: "Okay, I won't link pipermorgan/piper-test to Launch. Nothing has been changed."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: none
  - reply: 'Link pipermorgan/piper-test to Launch? (yes/no)'
  - linked after this turn: `{'Launch': []}`
- **no** → route `soft_offer_declined/confirm_pending_action`; model calls: none
  - reply: "Okay, I won't link pipermorgan/piper-test to Launch. Nothing has been changed."
  - linked after this turn: `{'Launch': []}`

## rerun: missing repo, then an unrelated turn

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **show my todos** → route `STATUS/list_todos`; model calls: boundary_detection:openai/gpt-4o, intent_classification:openai/gpt-4o, conversation:openai/gpt-4o
  - reply: "Your todo list is currently empty. If there's anything specific you want to add, just let me know and I can help create a new todo for you."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **show my todos** → route `STATUS/list_todos`; model calls: conversation:openai/gpt-4o
  - reply: 'Your todo list is currently empty. If you need to add anything, just let me know, and I can help you create a new todo.'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link a repo to Launch** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Which repository should I link to Launch? Say it as owner/name.'
  - linked after this turn: `{'Launch': []}`
- **show my todos** → route `STATUS/list_todos`; model calls: conversation:openai/gpt-4o
  - reply: "Your todo list is currently empty. You don't have any pending items right now. If there's something specific you need to track or plan, I can help set that up. Just let me know!"
  - linked after this turn: `{'Launch': []}`

## rerun: a project that does not exist

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Harbor** → route `portfolio/link_repo`; model calls: boundary_detection:openai/gpt-4o, inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbor'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Harbor** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbor'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test to Harbor** → route `portfolio/link_repo`; model calls: inversion_routing:openai/gpt-4o-mini
  - reply: "I couldn't find a project called 'Harbor'. Check the name and try again, or say 'show my projects' to see your project list."
  - linked after this turn: `{'Launch': []}`

