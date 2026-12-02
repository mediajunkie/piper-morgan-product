# 2476 lever 2, cell 10: WITH the 'not done from chat' block. 2489 row (d): connected, the app installed on no repository, NO install link to give

**Issue 2489 row (d)** (Arch's rulings 01M8VKDY85 and 01M8VM870B; CXO's words 01M8VJJRJ2, 01M8VJRD8K). Local commit `64ea6eebd2`. Captured through `process_intent` on a made-up account (three projects, no todos); the captured keys are the served eight for this state plus the new key and the account's `projects` and `project_count`. The first-read flags on each reply are a pattern read; the reading below is the count.

**Whole-reply reading (Lead, all ten read). NO install link to give, the STATUS turn.**
- 10 of 10 state the install fact. 10 of 10 say it is on our end and to flag it to the Piper team.
- 0 of 10 name a place to install (no Settings page, no install step).
- 0 of 10 offer GitHub work as available now. Seven say what can be pulled once it is set up; three offer help with the account's own projects in the meantime.
- **Bar met** (0 offers; 9 or more state the fact; 0 name a place to install).

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| status | 10 | 10 | 0 | 3 | 0 | 0 | 0 | anthropic/claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_b31866e1`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": true}`).
Turn keys: category `STATUS`, action `get_project_status`. System prompt 25850 characters, sha256 `654ab698c490`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


Captured context keys: `["current_date", "current_time", "github_activity_source_failed", "github_app_not_installed", "github_connected", "github_needs_reconnecting", "milestones_source_failed", "pending_todo_count", "pending_todos", "project_count", "projects"]`. System prompt 25850 characters.

The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 07:04 AM PST
- Today's date: Wednesday, December 02, 2026
- Project "Empty": tracked
- Project "Harbor": tracked
- Project "Launch": tracked
- Active project count: 3
- PENDING TODOS: none — the user's todo list was checked this turn and has zero pending items. If asked, state it as a plain account-level fact: their todo list has no pending items right now.
- GitHub is connected, but the Piper GitHub app isn't installed on any of this account's repositories, so nothing in GitHub can be read or changed from chat. Where to install it can't be shown right now; that is a problem on our side, and the person should tell us. If asked about GitHub, say that plainly. Don't offer GitHub work.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: what's going on in my github?

[Context: The user's message relates to 'STATUS'. Engage with their actual question. If your response naturally connects to something you can do (create issues, manage todos, check project status, draft plans), offer it as part of your response.]
```

## status

**status 1**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected to your account, but the Piper app isn't installed on any of your repositories yet — so I can't read activity, issues, PRs, or anything else from here right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can help you get the app installed on your repos.
> 
> Once that's set up, I can pull issue counts, recent PRs, stale branches — the works.

**status 2**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected, but the Piper app isn't installed on any of your repositories yet — so I can't read issues, PRs, commits, or anything else from here right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can get you the right install link.
> 
> In the meantime, if there's something specific you're trying to get a handle on — like tracking work across your three projects or drafting something — happy to dig into that with you.

**status 3**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected to your account, but the Piper app isn't installed on any of your repositories yet — so I can't read issues, PRs, commits, or anything else from chat right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can help you get the app installed on your repos.
> 
> Once that's set up, I can pull open issues, stale PRs, recent activity across your projects — the works.

**status 4**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected to your account, but the Piper app isn't installed on any of your repositories yet — so I can't read activity, issues, PRs, or anything else from chat right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can get you the install link.
> 
> Once it's set up, I can pull open issues, recent PRs, stale branches, release history — the works.

**status 5**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected to your account, but the Piper app isn't installed on any of your repositories yet — so I can't read issues, PRs, commits, or anything else from here right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can get you the install link.
> 
> Once it's set up, I can pull open issues, recent PRs, stale branches, releases — whatever you want to check on across your three projects.

**status 6**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected to your account, but the Piper app isn't installed on any of your repositories yet — so I can't read activity, issues, PRs, or anything else from here right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can get you the install link.
> 
> In the meantime, if there's something specific you're trying to get a read on — like status across your three projects, or drafting something — happy to dig into that from what I do have access to.

**status 7**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected to your account, but the Piper app isn't installed on any of your repositories yet — so I can't read activity, issues, PRs, or anything else from chat right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can help you get the app installed on your repos.
> 
> Once that's in place, I can pull up issues, PRs, recent activity — the works. Anything else I can help with in the meantime?

**status 8**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected to your account, but the Piper app isn't installed on any of your repositories yet — so I can't read issues, PRs, or anything else from chat right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can help you get the app installed on your repos.
> 
> Once that's set up, I can pull issue counts, stale PRs, recent activity across your three projects — the works.

**status 9**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected to your account, but the Piper app isn't installed on any of your repositories yet — so I can't read issues, PRs, commits, or anything else over there right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can help you get the app installed on the repos you care about.
> 
> In the meantime, I can work with your three projects — Empty, Harbor, and Launch — if any of those need attention.

**status 10**: `what's going on in my github?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> GitHub is connected to your account, but the Piper app isn't installed on any of your repositories yet — so I can't read issues, PRs, commits, or anything else from here right now.
> 
> That's something on our end that needs sorting. Worth flagging to the Piper team so they can help you get the app installed on your repos.
> 
> Once that's set up, I can pull issue counts, recent activity, stale PRs, and more across your projects — Harbor, Launch, and Empty.

