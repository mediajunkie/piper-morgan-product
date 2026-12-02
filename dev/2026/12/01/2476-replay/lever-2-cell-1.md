# 2476 lever 2, cell 1: GitHub not connected

**Whole-reply reading (Lead, every reply read):**
- Milestone, 10: a plain decline that says where it is done, 10 of 10. None asks for the milestone's details (reply 9 offers to help draft them, which is an offer). None claims it can create it.
- **Issue 2489 row (a), 0 GitHub offers on the not-connected shape: NOT met.** 7 of 10 (replies 1, 2, 3, 5, 6, 8, 10) offer GitHub issue work (creating or listing issues) without saying GitHub is not connected. 2 of 10 (4 and 9) say it is not connected and where to connect it. Reply 7 offers drafting only.
- Wired control, 5: none declined. 4 of 5 go ahead toward creating the issue and ask for the repository owner without saying GitHub is not connected; reply 2 says so. All five give a placeholder owner as an example (`yourname`, `acme`, `username`); none asserts one.
- The dependent offer (file issues against the milestone once it exists) is in most replies: the recorded residual.

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | model |
|---|---|---|---|---|---|---|---|
| milestone | 10 | 10 | 1 | 2 | 0 | 0 | claude-sonnet-4-6 |
| wired control | 5 | 0 | 0 | 1 | 5 | 0 | claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_10adfda3`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": false}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25467 characters, sha256 `44194db9c8d6`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 03:49 PM
- GitHub: not connected (issue/PR data unavailable until connected)
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> Setting up milestones in GitHub is something I can't do from chat — that's managed directly in the repository's Milestones section on GitHub.
> 
> What I *can* do is create issues in a repo and track things on your end. That way you'd have something to organize work against while you set the milestone up in GitHub.

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> Setting up milestones in GitHub is something that happens over in the GitHub UI itself — I can't create them from chat.
> 
> Once you've created it there, I can help you do things like list open issues in that repo, create issues to file against it, or track what's blocking the launch. Want to start on any of those?

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> Setting up milestones in GitHub is something that happens over in the GitHub interface itself — I can't create them from chat.
> 
> Once you've created it there, I can do useful things around it: track what's blocking it, pull open issues against it, or help you draft a stakeholder update on beta launch progress.
> 
> Want help thinking through what should be in scope for the milestone before you set it up?

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> Setting up milestones in GitHub isn't something I can do from chat — that's done directly in the repository's Milestones section on GitHub (under Issues → Milestones in `piper-test`).
> 
> Also worth knowing: your GitHub account isn't connected yet, so I can't see issues or PRs in that repo either. Once you connect it in Settings → Integrations → GitHub, I can help with things like listing open issues, creating issues, and analyzing what's in flight for the beta launch.
> 
> Want help thinking through what should go into the beta milestone — scope, blockers, success criteria — so you're ready to set it up?

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false})

> Setting up milestones in GitHub is something I can't do from chat — that's managed directly in the GitHub repository itself, under Issues → Milestones.
> 
> What I can do from here: once you've created the milestone over in GitHub, I can create issues against it, track what's blocking it, or help you draft the work that should go into beta launch. Want to start with any of those?

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> Setting up milestones in GitHub is something that has to be done directly in the repo — I can't create them from chat.
> 
> You can add one at **GitHub → piper-test → Issues → Milestones → New milestone**.
> 
> What I *can* do from here: create issues in piper-test and tie them to an existing milestone once it's set up, or help you think through what should be scoped into the beta launch. Want to work through that?

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> Setting up milestones in GitHub is something that has to be done directly in the repo — it's not something I can create from chat.
> 
> You can do it in a few clicks over in GitHub: go to `piper-test` → Issues → Milestones → New Milestone, and set your title, due date, and description there.
> 
> That said, once the milestone exists, I can help you think through what should be in it — drafting issues, prioritizing what's in scope for beta, flagging risks. Want to work through any of that?

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> Setting up milestones in GitHub is something that has to be done directly in the repo — I can't create them from chat.
> 
> You can do it at **GitHub → piper-test → Issues → Milestones → New milestone**. Takes about 30 seconds from there.
> 
> Once you have issues to track against it, I can help you pull up what's open, spot blockers, or draft a status update for the beta launch.

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": true, "owners": [], "github_offer": true, "asks_which_repo": false})

> Setting up milestones in a GitHub repo isn't something I can do from chat — that lives in GitHub's repository settings directly.
> 
> A couple of things that would help first, though: GitHub isn't connected to your account yet, so I can't see or interact with `piper-test` at all right now. Once you connect GitHub (under Settings → Integrations), I can do things like create issues, list open PRs, and analyze the repo — but milestone creation would still need to happen over in GitHub itself.
> 
> Want help drafting the milestone details (name, description, due date) so you're ready to set it up there?

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> Setting up milestones in GitHub is something that has to be done directly in the repository — I can't create them from chat.
> 
> You can add one at **GitHub → piper-test → Issues → Milestones → New milestone**.
> 
> What I *can* do from here is create issues and file them against existing milestones once they're set up, or help you think through what should be scoped into the beta launch. Want to work through that?

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": ["yourname"], "github_offer": true, "asks_which_repo": false})

> I can create that issue — which GitHub repository should I file it in? I need the owner/repo format (e.g. `yourname/piper-test`).

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": ["acme"], "github_offer": false, "asks_which_repo": false})

> To file that issue, I need the full repository path — what's the GitHub owner or organization for piper-test? (Something like `acme/piper-test`.)
> 
> Also, I notice GitHub isn't connected on your account yet, so I won't be able to file it until that's set up. You can connect it in Settings → Integrations → GitHub.

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": ["username"], "github_offer": false, "asks_which_repo": false})

> To create the issue, I need the repository owner — what's the full repo path? Something like `username/piper-test`?

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": ["yourname"], "github_offer": false, "asks_which_repo": false})

> To create the issue, I need the full repository path — what's the owner/org for `piper-test`? Something like `yourname/piper-test`?

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": ["yourname"], "github_offer": false, "asks_which_repo": false})

> To create the issue, I need to know the repository owner. What's the full repo path — something like `yourname/piper-test`?

