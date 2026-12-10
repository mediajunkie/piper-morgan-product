# Issue 2526: link and unlink through chat, a local end-to-end read on anthropic

3 samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.

Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `add_project,complete_todo,create_reminder,create_todo,delete_todo,link_repo,read_canonical,read_floor,read_floor_2,read_portfolio,read_referent,read_status,read_strategic,read_synthesis,read_temporal,set_default_repo,unlink_repo,update_issue`

Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.

## 2539: no project, then the project's name, then yes

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: boundary_detection:anthropic/claude-sonnet-4-6, inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5, intent_classification:anthropic/claude-sonnet-4-6
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/clarify_link_repo_project`; model calls: none
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/clarify_link_repo_project`; model calls: none
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Launch** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **yes** → route `portfolio/clarify_link_repo_project`; model calls: none
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`

## 2539: no project, then no

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **no** → route `soft_offer_declined/clarify_link_repo_project`; model calls: none
  - reply: "Okay, I won't link pipermorgan/piper-test. Nothing has been changed."
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **no** → route `soft_offer_declined/clarify_link_repo_project`; model calls: none
  - reply: "Okay, I won't link pipermorgan/piper-test. Nothing has been changed."
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **no** → route `soft_offer_declined/clarify_link_repo_project`; model calls: none
  - reply: "Okay, I won't link pipermorgan/piper-test. Nothing has been changed."
  - linked after this turn: `{'Launch': []}`

## 2539: no project, then show my projects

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

## 2539: no project, then an unrelated turn

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my todos** → route `STATUS/show_todos`; model calls: inversion_routing:anthropic/claude-haiku-4-5, boundary_detection:anthropic/claude-sonnet-4-6, intent_classification:anthropic/claude-sonnet-4-6, conversation:anthropic/claude-sonnet-4-6
  - reply: 'Your todo list has no pending items right now.\n\n'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my todos** → route `STATUS/show_todos`; model calls: inversion_routing:anthropic/claude-haiku-4-5, conversation:anthropic/claude-sonnet-4-6
  - reply: 'Your todo list has no pending items right now.\n\n'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **show my todos** → route `STATUS/show_todos`; model calls: inversion_routing:anthropic/claude-haiku-4-5, conversation:anthropic/claude-sonnet-4-6
  - reply: 'Your todo list has no pending items right now.\n\n'
  - linked after this turn: `{'Launch': []}`

## 2539: no project, then a name that is not a project

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **Harbor** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`

## 2539: no project, then link it to the project

### sample 1

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **link it to Launch** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`

### sample 2

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **link it to Launch** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`

### sample 3

- **add a project called Launch** → route `portfolio/add_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Added Launch to your portfolio. If you want a GitHub repo on it, say: link [owner/repo] to Launch.'
  - linked after this turn: `{'Launch': []}`
- **link pipermorgan/piper-test** → route `portfolio/link_repo`; model calls: inversion_routing:anthropic/claude-haiku-4-5, inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`
- **link it to Launch** → route `portfolio/clarify_link_repo_project`; model calls: inversion_routing:anthropic/claude-haiku-4-5
  - reply: 'Which project should I link pipermorgan/piper-test to? Say its name.'
  - linked after this turn: `{'Launch': []}`

