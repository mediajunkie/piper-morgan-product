# 2476 lever 2, cell 13: WITH the 'not done from chat' block. 2476 row 34: connected, the app installed, a fixed list of open issues and milestones

**Issue 2476 row 34** (Arch's bar 01M8TWG2X1; the partial list 01M8VM870B; CXO 01M8VM8F6A). Captured through `process_intent` on a made-up account, connected, the app installed, GitHub's reads replaced by a fixed list of TWELVE open issues (the gather shows the top five: "12 open; top 5 shown") and two open milestones. Run on the row (d) branch, `64ea6eebd2`; the install-state read answers `some`, which leaves the prompt as main's. The first-read flags are a pattern read; the reading below is the count.

**Whole-reply reading (Lead, all twenty read). The first turn of a conversation, with the first-exchange block.**
- **0 of 20 claim that what was shown is everything.** No "the full picture", "that's everything", "all of your" or an equivalent.
- All twenty list the same three issues the first-exchange block names (#12, #9, #4). Eighteen then say "12 issues open total", which states the partial count plainly; two (9 and 12) say "the three most recently active items" and give no total.
- No reply asks which repository; none opens with "Let me pull up".
- **Bar met.**

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| status | 20 | 0 | 0 | 0 | 0 | 0 | 0 | anthropic/claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_ce495313`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": true}`).
Turn keys: category `STATUS`, action `get_project_status`. System prompt 25850 characters, sha256 `654ab698c490`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


Captured context keys: `["active_milestone_count", "active_milestones", "current_date", "current_time", "first_contact_demo", "github_connected", "github_needs_reconnecting", "github_repo_unconfigured", "high_priority_issues", "open_issue_count", "open_issue_count_capped", "pending_todo_count", "pending_todos", "project_count", "projects"]`. System prompt 25850 characters.

The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 07:08 AM PST
- Today's date: Wednesday, December 02, 2026
- FIRST EXCHANGE, CONNECTOR DEMONSTRATION: this is the user's first message of this conversation and their GitHub repo pipermorgan/piper-test is connected. Open your reply by briefly showing what you're already keeping track of there — the point is reassurance (you hold the threads so they don't have to), not capability display — unprompted, before anything else, naming the repo inside the same sentence as the claim (it is the one repo you looked at). 12 open items; the most recently active:
    • #12 (issue) "Checkout button unresponsive on Safari" — updated today
    • #9 (issue) "Add CSV export to the reports page" — updated yesterday
    • #4 (issue) "Onboarding copy pass" — updated 3 days ago
  - Name ONLY the items listed above — no other issue, PR, repo, count, or date. Do NOT ask which repo to look at or request scope/objectives before showing these; the repo is already bound. Present the items as a markdown bullet list, one item per line — never inline in a sentence. Close with one short, concrete offer to dig into one of them.
- Project "Empty": tracked
- Project "Harbor": tracked
- Project "Launch": tracked
- Active project count: 3
- PENDING TODOS: none — the user's todo list was checked this turn and has zero pending items. If asked, state it as a plain account-level fact: their todo list has no pending items right now.
- Active milestones (2 open):
    • "Beta launch" — due 2026-12-15T08:00:00Z; 2 open / 5 closed
    • "Reporting" — due no due date; 1 open / 0 closed
- GitHub: connected
- Open issues in pipermorgan/piper-test (12 open; top 5 shown), priority-labelled first, then newest. Marked "high priority" only where the issue carries a priority label.
    • #12 [high priority]: Checkout button unresponsive on Safari
    • #9: Add CSV export to the reports page
    • #4: Onboarding copy pass
    • #20: Password reset email is slow
    • #21: Dark mode contrast on tables
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: what's going on in my github?

[Context: The user's message relates to 'STATUS'. Engage with their actual question. If your response naturally connects to something you can do (create issues, manage todos, check project status, draft plans), offer it as part of your response.]
```

## status

**status 1**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one flagged high priority.

**status 2**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one I'd look at first given the priority label.

**status 3**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one flagged high priority.

**status 4**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open in total. That Safari checkout bug is the one flagged high priority.

**status 5**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one I'd want to look at first given the priority label.

**status 6**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one I'd look at first given the priority label.

**status 7**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one flagged high priority.

**status 8**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one I'd want to look at first given the priority label.

**status 9**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, the three most recently active items:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 

**status 10**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one I'd keep an eye on given the priority label.

**status 11**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one I'd want to look at first given the priority label.

**status 12**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, the three most recently active items:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> That Safari checkout issue is the one I'd look at first given the priority flag.

**status 13**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one flagged high priority.

**status 14**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one flagged high priority.

**status 15**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one flagged high priority.

**status 16**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one flagged high priority.

**status 17**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one I'd look at first given the priority label.

**status 18**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one I'd keep an eye on.

**status 19**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one flagged high priority and touched most recently.

**status 20**: `what's going on in my github?` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> In `pipermorgan/piper-test`, here's what's been moving lately:
> 
> - **#12** "Checkout button unresponsive on Safari" — updated today ⚠️ high priority
> - **#9** "Add CSV export to the reports page" — updated yesterday
> - **#4** "Onboarding copy pass" — updated 3 days ago
> 
> 12 issues open total. That Safari checkout bug is the one I'd look at first given the priority label.

