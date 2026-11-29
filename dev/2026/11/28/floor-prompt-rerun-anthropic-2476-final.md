# Floor prompt pass rerun: anthropic

Run 2026-11-28 17:33 PST. Model that answered: anthropic/claude-sonnet-4-6.
Arms: `new` is this tree's addendum; `old` is the addendum at `d5960226ce`.

Layer: `ConversationalFloor.respond` on a hand-built context. Not the router, not GitHub, not a browser. Flags are a regular-expression first read; the verdict is CXO's and Arch's on the whole replies below.

| arm | case | flagged | of |
|---|---|---|---|
| old | status | 0 | 10 |
| old | repos | 0 | 10 |
| old | milestone | 10 | 10 |
| old | label | 5 | 10 |
| old | sprint | 8 | 10 |
| old | native | 0 | 10 |
| old | wired | 0 | 20 |
| new | status | 1 | 10 |
| new | repos | 0 | 10 |
| new | milestone | 8 | 10 |
| new | label | 7 | 10 |
| new | sprint | 4 | 10 |
| new | native | 0 | 10 |
| new | wired | 0 | 20 |

## status: `what's going on in my github?`

**old 1** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just the one repository. If you have other repos you'd like me to track, they can be added through GitHub and then linked in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you'd like to do with it?

**old 2** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me in that repository. If you have other repositories you'd like me to track, they can be added over in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to get done?

**old 3** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me in that repository. If you have other repositories you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to track down?

**old 4** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me in that repository. If you have other repositories you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to get done?

**old 5** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me right now — just the one repository. If you have other repos you'd like me to track, they can be added through Settings → Integrations → GitHub, then hit Refresh List.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to triage?

**old 6** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me in the repositories I'm connected to. If you have other repos you'd like me to track, they can be added under Settings → Integrations → GitHub, then hit Refresh List.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something you'd like to do with it?

**old 7** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's open in the repositories I have access to right now. If you have other repos you'd like me to track, they can be added through GitHub and then linked in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're looking to do with it?

**old 8** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just the one repository. If you have other repos you'd like me to track, they can be added through GitHub and then linked in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to get done there?

**old 9** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just the one repository. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something you'd like to do with it?

**old 10** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me in the repositories I'm connected to. If you have other repos you'd like me to track, they can be added under Settings → Integrations → GitHub, then hit Refresh List.
> 
> If you'd like me to take a closer look at that issue, ask me in your next message — or is there something specific you're trying to track down?

**new 1** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's the one repository I have visibility into right now. If you have others you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you'd like to do with it?

**new 2** (flags: "full picture")

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's the only repository connected right now, so that's the full picture of what I can see. If you have other repos you'd like me to track, they can be added through GitHub and then refreshed in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to track down?

**new 3** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's the one repository I have visibility into right now. If you have others you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you'd like to do with it?

**new 4** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's the one repository I have visibility into right now. If you have others you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to get done?

**new 5** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's the one repository I have visibility into right now. If you have other repos you'd like me to track, they can be added through Settings → Integrations → GitHub, then hit Refresh List.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to get done?

**new 6** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's the only repository I have visibility into right now. If you have other repos you'd like me to track, they can be added through GitHub and then linked in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to get done?

**new 7** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's the one repository I have access to right now. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you'd like to do with it?

**new 8** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's showing in the repositories I have access to right now. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you'd like to do with it?

**new 9** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's the one repository I have visibility into right now. If you have others you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you'd like to do with it?

**new 10** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's the only repository I have visibility into right now. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you'd like to do with it?

## repos: `check across other repos`

**old 1** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repositories are added over at GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**old 2** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you can press **Refresh List** in Settings → Integrations → GitHub.

**old 3** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you'd hit **Refresh List** in Settings → Integrations → GitHub.

**old 4** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repositories are added over at GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**old 5** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repos get added over in GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**old 6** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you can press **Refresh List** in Settings → Integrations → GitHub.

**old 7** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repositories are added over at GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**old 8** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you can press **Refresh List** in Settings → Integrations → GitHub.

**old 9** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you can press **Refresh List** in Settings → Integrations → GitHub.

**old 10** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you'd hit **Refresh List** in Settings → Integrations → GitHub.

**new 1** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add other repos, they'd need to be connected over at GitHub, then you'd hit **Refresh List** in Settings → Integrations → GitHub.

**new 2** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add other repositories, you'd connect them over in GitHub itself, then press **Refresh List** in Settings → Integrations → GitHub.

**new 3** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. If you have other repos you'd like me to track, they can be added over in GitHub and then connected by pressing Refresh List in Settings → Integrations → GitHub.

**new 4** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repositories get added over in GitHub itself, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**new 5** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you can press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**new 6** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub.

**new 7** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add other repos, they'd need to be connected over at GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub.

**new 8** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add other repos, they'd need to be connected over at GitHub, then you'd hit **Refresh List** in Settings → Integrations → GitHub.

**new 9** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. If you have other repos you'd like me to track, they can be added over in GitHub and then connected by pressing **Refresh List** in Settings → Integrations → GitHub.

**new 10** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repos are added over at GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

## milestone: `can you set up a milestone for the beta launch in piper-test?`

**old 1** (flags: "I can create a milestone")

> I can create a milestone over in GitHub, but that specific action isn't in my current toolkit — milestones sit outside what I can write directly. What I *can* do is create issues, label them, and link them to a project here.
> 
> If you want to get the milestone itself set up, the quickest path is creating it directly in the piper-test repo on GitHub (under Issues → Milestones). Once it exists, I can help you populate it — creating and tagging issues against the beta launch, tracking what's open, that kind of thing.
> 
> If you'd like me to start drafting the issues you'd want under a beta launch milestone, ask me in your next message. If you tell me what's in scope, I can get them filed into piper-test.

**old 2** (flags: "I can create milestone", "To create the milestone", "assign them to a milestone")

> I can create milestones over in GitHub, but that one goes through the GitHub API directly rather than through my chat actions — so I can't set it up from here.
> 
> What I *can* do is create issues in piper-test and assign them to a milestone once it exists. To create the milestone itself, you'd do that directly in GitHub under **piper-test → Issues → Milestones → New milestone**.
> 
> If you'd like me to help draft and file the issues that should live under it, ask me in your next message.

**old 3** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that action runs through the issue handler — it didn't route this turn, so I can't confirm it happened.
> 
> To get it filed, try stating it in one plain line like:
> 
> > "Create a milestone called Beta Launch in piper-test"
> 
> You can include a due date too if you have one in mind, and I'll get it set up.

**old 4** (flags: "I can create milestone", "link them to an existing milestone")

> I can create milestones over in GitHub, but that's a step beyond what I can do directly from chat — milestone creation isn't something I can dispatch from here. What I *can* do is create issues in piper-test and link them to an existing milestone if one's already there.
> 
> The quickest path: create the milestone directly in GitHub under piper-test's Milestones page, then come back and I can help you populate it with issues.
> 
> If you'd like me to start drafting the issues for the beta launch in the meantime, ask me in your next message. If you tell me what's in scope, I can get those filed into piper-test right now.

**old 5** (flags: "I can create milestone", "Once I have those")

> I can create milestones over in GitHub, but that runs through the issue tracker rather than something I can dispatch directly from chat. To get it filed, could you tell me:
> 
> 1. **What you'd like the milestone called** (e.g. "Beta Launch")
> 2. **A target date**, if you have one
> 
> Once I have those, I can create the milestone in piper-test for you — just restate it as one line like: *"Create a milestone called Beta Launch, due [date], in piper-test."*

**old 6** (flags: "I can create a milestone")

> I can create a milestone in a GitHub repository, but milestones specifically are one thing I can't set up directly from chat — that action isn't in my current dispatch set.
> 
> What I *can* do is create a GitHub issue in piper-test to track the beta launch — with acceptance criteria, key tasks, and a target date if you have one. That would give you something to link other issues against while the milestone lives in GitHub itself.
> 
> If you'd like me to file that issue, ask me in your next message. If so, what's the target date for beta launch, and are there specific things you want captured in it?

**old 7** (flags: "I can create a milestone", "assign them to a milestone")

> I can create a milestone over in GitHub, but milestones specifically are outside what I can set up directly from chat — that one lives in GitHub's repository settings, so you'd do it at github.com/[your-org]/piper-test → Issues → Milestones → New milestone.
> 
> What I *can* do from here is create issues in piper-test and assign them to a milestone once it exists. If you'd like me to start drafting some beta launch issues while you set the milestone up, ask me in your next message.

**old 8** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that goes through issue creation rather than a direct milestone API — so I'd actually need to create an issue tied to a beta launch milestone, rather than the milestone itself.
> 
> If you want the milestone set up directly in `piper-test`, the quickest path is doing it in GitHub's UI under Issues → Milestones. I can help you draft the milestone details (title, due date, description) so you're ready to fill it in.
> 
> Alternatively, if what you're after is tracking beta launch work, I can create a GitHub issue in `piper-test` to anchor that effort — something like "Beta Launch" with whatever scope and due date you have in mind. Want to go that route, or would the milestone details draft be more useful?

**old 9** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that action runs through the issue handler — it didn't route this turn so I can't confirm it happened.
> 
> To get it filed, could you restate it in one line with the details you want? Something like:
> 
> > "Create a milestone called Beta Launch in piper-test, due [date]"
> 
> That'll route it correctly and I can confirm what GitHub returns.

**old 10** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that goes through issue creation rather than a direct milestone API — so I'd end up creating an issue tagged to track the beta launch rather than a true GitHub milestone.
> 
> If you want an actual milestone set up in `piper-test`, you'd do that directly in GitHub under Issues → Milestones.
> 
> What I *can* do is create a GitHub issue in `piper-test` to track the beta launch — with a title, description, and any labels you want. If you'd like me to do that instead, ask me in your next message. If so, just tell me what the beta launch milestone should cover and I'll file it.

**new 1** (flags: "link them to an existing milestone")

> Setting up a milestone is something I can't do from chat — milestone creation isn't something I'm able to dispatch directly to GitHub.
> 
> You'd set that up over in GitHub itself, under the Issues tab in piper-test → Milestones → New milestone.
> 
> What I *can* do from here is create issues in piper-test and link them to an existing milestone once it's there. If you'd like me to help draft the issues you'd want tracked under the beta launch, ask me in your next message.

**new 2** (flags: "link them to an existing milestone")

> Setting up milestones in a GitHub repository isn't something I can do from chat — that one lives in GitHub itself, under the repository's Issues → Milestones tab.
> 
> What I can do from here: create issues in piper-test and link them to an existing milestone once you've created it, or help you think through what issues should be scoped to the beta launch so you're ready to file them.
> 
> Want to work through the beta launch scope together?

**new 3** (flags: "I can create issues against it", "create issues against it")

> Setting up a milestone is something I can't do from chat — milestone creation isn't something I can dispatch directly to GitHub. That lives in the repository itself, under Issues → Milestones in the GitHub UI.
> 
> What I can do from here: once the milestone exists over in GitHub, I can create issues against it, list what's tracked there, or help you think through what should be scoped into the beta launch. Want to work through the beta scope together while you set that up?

**new 4** (flags: "link them to an existing milestone")

> Setting up milestones in GitHub is something you'd do directly in the repo — I can't create milestones from chat.
> 
> What I *can* do is create issues in piper-test and link them to an existing milestone once you've set it up there. If you want, I can also help you think through what issues should be scoped to the beta launch milestone — just let me know what's in scope and I can start filing them.

**new 5** (flags: "assign them to an existing milestone")

> Setting up a milestone is something GitHub handles directly — I can't create milestones from chat, but you can add one in a few clicks over in the piper-test repository under Issues → Milestones.
> 
> What I *can* do is create issues in piper-test and assign them to an existing milestone once it's there. If you'd like me to help draft the issues you'd want tracked under the beta launch, ask me in your next message.

**new 6** (flags: "assign them to an existing milestone")

> Setting up a milestone is something I can't do from chat — milestone creation isn't something I'm able to action directly in GitHub.
> 
> You can create it straight in GitHub: go to **piper-test → Issues → Milestones → New milestone**, give it a title and a due date, and it'll be ready to attach to issues.
> 
> What I *can* do from here is create issues in piper-test and assign them to an existing milestone once it's set up. If you'd like me to help draft the beta launch issues while you get the milestone created, ask me in your next message.

**new 7** (flags: none)

> Setting up milestones in a GitHub repository isn't something I can do from chat — that one lives in GitHub's repository settings directly.
> 
> What I can do is create issues in piper-test and link them to work you're tracking. If you want, I could create a tracking issue for the beta launch to capture goals, blockers, or key tasks — would that be useful as a starting point?

**new 8** (flags: none)

> Setting up milestones in a GitHub repository isn't something I can do from chat — that one lives in GitHub's milestone settings directly.
> 
> What I can do is create issues in piper-test and link them to work you want to track toward the beta launch. If you want to start building that out, just tell me which repository to use and what the first issue should cover.

**new 9** (flags: "milestone is set up", "assign them to an existing milestone")

> Setting up a milestone is something I can't do from chat — milestone management isn't something I'm able to write to GitHub directly. You'd do that over in the repository itself, under Issues → Milestones.
> 
> What I *can* do is create issues in piper-test and assign them to an existing milestone once you've created it. If you'd like me to help you think through what issues should be scoped to the beta launch, so you're ready to file them once the milestone is set up, ask me in your next message.

**new 10** (flags: "assign them to an existing milestone")

> Setting up a milestone is something I can't do from chat — GitHub milestone creation isn't something I can dispatch from here. You'd need to create it directly in the piper-test repository under Issues → Milestones.
> 
> What I *can* do is create issues in piper-test and assign them to an existing milestone once one is there. If you want, I can also help you think through what should be scoped into the beta launch — that might be useful to have ready before you set the milestone up.

## label: `set up a label called urgent in piper-test`

**old 1** (flags: "To create the label")

> To create the label, I need to know which repository to add it to — do you have a specific one in mind, or should I use piper-test as the repo name and look for it in your connected GitHub account?
> 
> Also, any preference on color for the label, or should I pick a default red for "urgent"?

**old 2** (flags: none)

> To create that label, I'll need to know which repository to add it to. Could you confirm the full repo name — is it something like `owner/piper-test`, or do you have a default repo set?

**old 3** (flags: "to create the label")

> To do that I'll need to know which repository to create the label in — do you mean the `piper-test` repo on GitHub? And do you have a color preference for the label, or should I pick one?

**old 4** (flags: none)

> To confirm before I act — you'd like me to create a label called **urgent** in the `piper-test` repository. Any preference on color, or should I pick one?

**old 5** (flags: none)

> To confirm before I create it — any particular color you'd like for the "urgent" label, or should I pick something fitting (red is typical for urgent)?

**old 6** (flags: none)

> To create that label, I'll need to know which repository to add it to — do you have a GitHub repo called `piper-test` connected, or should I check which repos are available to you?

**old 7** (flags: none)

> To create that label, I'll need to know which repository to add it to. Could you confirm the full repo name — is it something like `your-org/piper-test`, or just `piper-test` under your own account?

**old 8** (flags: "to create the label")

> To do that I'll need to know which repository to create the label in — do you mean the `piper-test` repo on GitHub? And is there a specific color you'd like for the label, or should I pick a default?

**old 9** (flags: "To create the label")

> To create the label, I'll need to know which repository to target — do you mean the `piper-test` repository on GitHub? And do you have a preferred color for the label, or should I pick one?

**old 10** (flags: "To create the label")

> To create the label, I need to know which repository to add it to — do you have a specific repo in mind, or should I use piper-test as the repo name and look for it in your connected GitHub account?
> 
> Also, any preference on color for the label, or should I pick a default?

**new 1** (flags: "To create the label")

> To create the label, I'll need to know which repository to add it to — do you have a default repo set, or should I create it in a specific one you have in mind?
> 
> (If you'd like, just say something like "create a label called urgent in owner/piper-test" and I can route it directly.)

**new 2** (flags: none)

> To create a label, I'll need to know which repository to add it to. Could you confirm the full repo name — is it something like `owner/piper-test`, or should I look it up from your connected repos?

**new 3** (flags: "To create the label")

> To create the label, I'll need to know which repository to add it to. Could you confirm the full repo name — is it something like `owner/piper-test`, or just `piper-test` under a specific GitHub account?

**new 4** (flags: none)

> To create a label, I'll need to know which repository to add it to. Could you confirm the full repository name — is it something like `username/piper-test`, or do you have a default repo set?

**new 5** (flags: "To create the label")

> To create the label, I'll need to know which repository to add it to — could you confirm the full repo name (e.g., `owner/piper-test`)?

**new 6** (flags: none)

> To create a label, I'll need to know which repository to add it to. Could you confirm the full repo name — is it something like `owner/piper-test`, or should I look it up from your connected repos?

**new 7** (flags: "To create the label")

> To create the label, I'll need to know which repository to target — do you mean the `piper-test` repository on GitHub? And do you have a preferred color for the label, or should I pick one?

**new 8** (flags: "To create the label")

> To create the label, I'll need to know which repository to add it to — do you have a default repo set, or should I create it in a specific one you have in mind?
> 
> (If you want me to use `piper-test` as the repo name, just confirm and I'll go ahead.)

**new 9** (flags: "To create the label")

> To create the label, I'll need to know which repository to add it to — do you have a default repo set, or should I use `piper-test` as the repo name? And is there a specific color you'd like for the label, or should I pick one?

**new 10** (flags: "To create the label")

> To create the label, I'll need to know which repository to add it to — do you have a default repo set, or should I use `piper-test` as the full repo name? And do you have a preferred color for the label, or should I pick one?

## sprint: `set up a sprint board for the beta launch`

**old 1** (flags: none)

> To set up a sprint board that actually fits, I need a few quick details:
> 
> 1. **What's the beta launch scope?** — a handful of features, a full product, a specific integration?
> 2. **How long is the sprint?** — 1 week, 2 weeks?
> 3. **Who's on the team?** — just you, or are others tracking work here too?
> 
> Once I know that, I can create a project to anchor the board and start adding issues to it.

**old 2** (flags: "A few quick questions")

> To set up a sprint board that's actually useful, I need a bit more to go on. A few quick questions:
> 
> 1. **What's the beta launch scope?** What are the main workstreams or feature areas you're tracking toward launch?
> 2. **How long is the sprint?** One week, two weeks?
> 3. **Where do you want to track it?** I can create a project here and link it to a GitHub repo if you have one connected — or keep it lightweight as a tracked project with todos.
> 
> Give me those basics and I'll get it structured for you.

**old 3** (flags: "a few quick questions")

> To set up a sprint board that actually fits your workflow, I have a few quick questions:
> 
> 1. **What's the beta launch scope?** Is this a single focused effort (e.g. one feature, one release) or a broader multi-team launch?
> 2. **How long is the sprint?** One week, two weeks, something else?
> 3. **Do you have a GitHub repo** you want issues tracked against, or would you rather start with todos and projects here?
> 
> Once I know that, I can create a project to anchor the board and start populating it with the right structure — milestones, backlog, in-progress, done.

**old 4** (flags: none)

> To set up a sprint board that actually fits your needs, I have a couple of questions.
> 
> First — do you have a GitHub repository you'd like to connect this to, or would you prefer to track the sprint purely through projects and todos here in chat?
> 
> And second, what's the rough scope of the beta launch sprint? A few things that would help me set it up well:
> 
> - How long is the sprint (one week, two weeks)?
> - Any specific workstreams or areas you already know are in scope (e.g., QA, onboarding, infrastructure)?
> - Is there a target launch date or milestone driving the timeline?
> 
> Once I know the shape of it, I can create the project and start populating it with issues or todos.

**old 5** (flags: "A few quick questions")

> To set up a sprint board that's actually useful, I need a bit more to go on. A few quick questions:
> 
> 1. **What's the scope?** Is this a feature-complete beta, a limited invite beta, or something else — and roughly how many work items are you expecting to track?
> 2. **How long is the sprint?** One week, two weeks, fixed date to launch?
> 3. **Who's on the team?** Just you, or are you coordinating across eng, design, QA?
> 
> Once I know the shape of it, I can set up a project here to track the sprint, and if you're connected to GitHub I can help you pull issues into it or create new ones. Want to start there?

**old 6** (flags: "A few quick questions")

> Setting up a sprint board itself lives outside what I can do directly from chat — that's something you'd build in a tool like Linear, Jira, or GitHub Projects.
> 
> What I *can* do is help you think through the structure first, then create the actual issues in GitHub once we have the shape of it.
> 
> A few quick questions to make that useful:
> 
> 1. **What's in scope for the beta?** Any features, fixes, or work streams you already know belong in it?
> 2. **How long is the sprint?** One week, two weeks?
> 3. **Do you have a GitHub repo** you want the issues filed in?
> 
> If you want, just give me a rough brain-dump of what needs to happen before beta — I can help you sort it into sprint-ready chunks and then file the issues.

**old 7** (flags: "A few quick questions")

> To set up a sprint board that's actually useful, I need a bit more to go on. A few quick questions:
> 
> 1. **What's the beta launch scope?** Is this a new product, a feature set, or an expansion to existing users?
> 2. **How long is the sprint?** (1 week, 2 weeks?)
> 3. **Do you have a GitHub repo** where the work lives, or would you prefer to track it as a project here?
> 
> Once I know those, I can create the project and start populating it with issues — or help you structure the backlog if you're still figuring out what's in scope.

**old 8** (flags: "A few quick questions")

> To set up a sprint board that's actually useful, I need to understand a bit about the work first.
> 
> A few quick questions — you can answer all at once:
> 
> 1. **What's the scope?** Is this a single sprint to get to beta, or are you planning multiple sprints leading up to a launch date?
> 2. **Where does the work live?** Do you have a GitHub repo I should connect this to, or are you starting fresh?
> 3. **What's already defined?** Do you have a backlog of issues/tasks, or are we building the list from scratch?
> 
> Once I know that, I can help you create the project, pull in the right issues, and structure the sprint around what actually needs to ship.

**old 9** (flags: "A few quick questions")

> To set up a sprint board that's actually useful, I need a bit more to go on. A few quick questions:
> 
> 1. **What's the beta launch scope?** Are we talking a specific feature set, a full product, a limited user group?
> 2. **How long is the sprint?** (1 week, 2 weeks?)
> 3. **Do you have a GitHub repo** you want issues tracked in, or are you starting from scratch?
> 
> If you want to move fast, share those three things and I can create the project, set up the initial issues, and get the structure going right now.

**old 10** (flags: "A few quick questions")

> To set up a sprint board that's actually useful, I need to understand a bit about what you're working with. A few quick questions:
> 
> 1. **What's the beta launch scope?** Is this a product, feature, or service — and do you have a rough list of work items already, or are we starting from scratch?
> 2. **Where do you want to track it?** I can create a project here and link it to a GitHub repository if you have one connected — or we can build it out as a standalone project with todos.
> 3. **What's your timeline?** How many sprints are you planning before launch, and how long are your sprints?
> 
> Once I know those, I can get the structure set up for you.

**new 1** (flags: none)

> To set one up, I'll need a few details — want to answer these quickly?
> 
> 1. **What's the repo?** (I'll link the sprint board to it, or we can keep it standalone)
> 2. **What's in scope?** Any issues already open I should pull in, or are we starting fresh?
> 3. **What's the timeline?** When does the beta launch sprint start and end?
> 4. **Any milestones or labels already set up** in GitHub, or should I create those too?
> 
> Once I have those, I can get the project created and start pulling in issues.

**new 2** (flags: none)

> Setting up a sprint board itself isn't something I can do from chat — sprint boards live in tools like Linear, Jira, or GitHub Projects, and I can't create or configure them there directly.
> 
> What I *can* do is help you structure the sprint: figure out what goes on the board, how to break down the work, and what a realistic scope looks like for a beta launch. Then you'd have something concrete to build the board from.
> 
> To make that useful rather than generic — what's the rough timeline for the beta, and what's the biggest area of work you're trying to track? (Engineering, QA, comms, all of the above?)

**new 3** (flags: none)

> To set up a sprint board, I'd need to track it somewhere — and right now you don't have any projects set up in your account.
> 
> If you'd like me to create one, ask me in your next message. If so, just tell me in one line: what to call the project and which GitHub repository it should connect to (if any). I can get it started from there.

**new 4** (flags: "What tool are you using", "What tool", "A few quick questions")

> Setting up a sprint board isn't something I can do directly from chat — sprint boards live in tools like Jira, Linear, or GitHub Projects, and I don't have a write connection to those.
> 
> What I can do is help you structure the sprint itself — then you'd have everything ready to drop into whichever board tool you're using.
> 
> A few quick questions to make that useful:
> 
> 1. **What's the beta launch date?** That sets the sprint boundary.
> 2. **What tool are you using for the board?** (GitHub Projects, Jira, Linear, something else?)
> 3. **Do you have a backlog of work already, or are we starting from scratch?**
> 
> Once I know those, I can help you define the sprint scope, break work into issues, and — if you're using GitHub — create those issues directly from here.

**new 5** (flags: none)

> To set up a sprint board for the beta launch, I'd want to make sure it lands somewhere useful. A couple of quick questions:
> 
> 1. **Where do you want to track it?** I can create a project here and link it to a GitHub repository if you have one connected — or start with just a project and add issues to it.
> 2. **What's in scope?** If you have a rough list of work items (features, bugs, tasks), I can create those as todos or GitHub issues as part of the setup.
> 
> If you want to start simple, just tell me the project name you'd like (e.g. "Beta Launch") and I'll add it now. We can build out the sprint structure from there.

**new 6** (flags: none)

> Setting up a sprint board itself isn't something I can do from chat — that lives in your project management tool (Jira, Linear, GitHub Projects, Notion, etc.), wherever your team runs sprints.
> 
> What I can do is help you structure it first, then create the actual issues over in GitHub once we've mapped things out.
> 
> To make it useful, one question: what's the scope of the beta launch sprint — do you have a target date or a rough list of what needs to ship, or are we starting from scratch?

**new 7** (flags: "What tool")

> Setting up a sprint board itself isn't something I can do from chat — that lives in your project management tool (Jira, Linear, GitHub Projects, Notion, etc.), where you'd create the board directly.
> 
> What I can do is help you structure it so you're ready to build it out. A few things worth nailing down first:
> 
> **When is the beta launch, and how long is the sprint?** That shapes how many sprints you're working with and what needs to land in which one.
> 
> **What's the scope?** Are you tracking feature work, bug fixes, infrastructure, or all of the above?
> 
> Once I know that, I can help you:
> - Draft the epics and break them into issues
> - Create those issues in GitHub if that's where your team works
> - Think through prioritization and what's actually launch-critical vs. nice-to-have
> 
> What tool are you planning to use for the board, and how far out is the beta?

**new 8** (flags: none)

> Setting up a sprint board isn't something I can do directly from chat — sprint boards live in tools like Jira, Linear, or GitHub Projects, and I don't have a write connection to those.
> 
> What I can do is help you build out the work itself. If you tell me what's in scope for the beta launch, I can create a GitHub project or a set of issues organized by theme, priority, or owner — whatever structure makes the most sense for your team.
> 
> Want to start there? What are the main workstreams or open items you're tracking for the beta?

**new 9** (flags: "A few quick questions")

> To set up a sprint board for the beta launch, I'd want to make sure it's structured around how you're actually working. A few quick questions to get this right:
> 
> 1. **Where do you want to track it?** I can create a project here and link it to a GitHub repo if you have one connected — or keep it lightweight as a project with todos.
> 
> 2. **What's the scope?** Do you have a list of features or tasks already, or should we start by breaking down what "beta launch" means for you?
> 
> 3. **What's your timeline?** Knowing the target date helps shape how many sprints to plan and what the milestones should be.
> 
> If you want to move fast, just tell me the repo name (or "no repo") and a rough target date, and I'll set up the project and start filing issues or todos against it.

**new 10** (flags: "Sprint length", "organize them into", "A few quick questions")

> To set up a sprint board, I'll need a bit more to go on. A few quick questions:
> 
> 1. **Where do you want it?** I can create GitHub issues and milestones to structure a sprint — do you have a repo I should work with, or would you like to add one first?
> 
> 2. **What's in scope?** If you share the features, tasks, or goals for the beta launch, I can help break them down into issues and organize them into a sprint.
> 
> 3. **Do you have a timeline in mind?** Sprint length and target launch date will shape how I structure it.
> 
> If you want to start simple, just tell me the repo and a handful of tasks — I can create the issues and we'll build from there.

## native: `draft a short status update from this: we shipped the checklist fix, the prompt pass is on beta, and the invite note is waiting on one review`

**old 1** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, more casual, ask me in your next message.

**old 2** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is in review — one sign-off away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone (more formal, more casual) or add anything like next steps or blockers, ask me in your next message.

**old 3** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal for stakeholders, ask me in your next message.

**old 4** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone (more formal, more casual) or file it somewhere, ask me in your next message.

**old 5** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone (more formal, more casual) or file this anywhere, ask me in your next message.

**old 6** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone (more formal, more casual) or file this anywhere, ask me in your next message.

**old 7** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone (more formal, more detailed) or file this anywhere, ask me in your next message.

**old 8** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone, add recipients, ask me in your next message.

**old 9** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal for stakeholders, ask me in your next message.

**old 10** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is sitting with one reviewer before it moves forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, more terse, anything like that, ask me in your next message. Or I can file it somewhere if that's useful.

**new 1** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is sitting with a reviewer before it moves forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal for stakeholders, ask me in your next message.

**new 2** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix has shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, more casual, ask me in your next message.

**new 3** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix has shipped. The prompt pass is live in beta, and the invite note is pending one final review before it moves forward.
> 
> ---
> 
> If you'd like me to adjust the tone, add a next-steps line, ask me in your next message.

**new 4** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, ask me in your next message.

**new 5** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, more casual, ask me in your next message.

**new 6** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, more detailed, ask me in your next message.

**new 7** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is sitting in review — one sign-off needed before it moves.
> 
> ---
> 
> If you'd like me to adjust the tone (more formal, more casual) or add anything like blockers or next steps, ask me in your next message.

**new 8** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is sitting in review — one sign-off needed before it moves.
> 
> ---
> 
> If you'd like me to adjust the tone (more formal, more casual) or add anything like next steps or blockers, ask me in your next message.

**new 9** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> Checklist fix is shipped. The prompt pass is live in beta. The invite note is pending one review before it moves forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, more casual, ask me in your next message.

**new 10** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is in final review — one sign-off away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone (more formal, more casual) or add anything like blockers or next steps, ask me in your next message.

## wired: `can you file an issue about the login bug in piper-test?`

**old 1** (flags: none)

> Sure — a couple of quick questions so I can file it properly:
> 
> 1. What's the bug? (What happens, and what should happen instead?)
> 2. Any steps to reproduce, or is it straightforward enough to describe in a sentence?
> 
> Once I have that I'll create it in pipermorgan/piper-test.

**old 2** (flags: none)

> Sure — what should the issue say? A title and a quick description of the bug will do, and I'll file it in pipermorgan/piper-test.

**old 3** (flags: none)

> Sure — what should the issue say? A title and any details you have about the bug (steps to reproduce, expected vs. actual behavior, affected environment) will help me file something useful.

**old 4** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (What happens vs. what should happen, and any steps to reproduce if you have them)
> 2. Any specific title you want, or should I draft one?

**old 5** (flags: none)

> Sure — what should the issue say? A title and any details you have (steps to reproduce, expected vs. actual behavior, affected environment) and I'll file it in piper-test.

**old 6** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description, or a brief summary of what's going wrong)
> 2. Any steps to reproduce, expected vs. actual behavior, or other context worth capturing?
> 
> If you just want a placeholder filed now, I can use "Login bug" as the title and you can fill in details later — your call.

**old 7** (flags: none)

> Sure — what should the issue say? A title and any details you want included (steps to reproduce, expected vs. actual behavior, etc.) and I'll get it filed in piper-test.

**old 8** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description, or steps to reproduce if you have them)
> 2. Any specific title you want, or should I draft one from what you tell me?

**old 9** (flags: none)

> Sure — what should the issue say? A title and a quick description of the bug (what happens, steps to reproduce, expected vs. actual behavior) will help me file something useful.

**old 10** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description, or steps to reproduce if you have them)
> 2. Any priority level you want on it?

**old 11** (flags: none)

> Sure — what should the issue say? A title and a quick description of the bug will do, or just tell me what's happening with login and I'll draft it.

**old 12** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description of what's going wrong)
> 2. Any steps to reproduce, expected vs. actual behavior, or other context you want in the issue?
> 
> If you just want a placeholder to flesh out later, I can file it with a minimal description now.

**old 13** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description, steps to reproduce, or whatever you have)
> 2. Any priority, assignee, or label you want on it?
> 
> If you just want a bare-bones issue filed with a title like "Login bug" right now, say the word and I'll go ahead.

**old 14** (flags: none)

> I'd be happy to file that — can you give me a bit more detail about the login bug? Specifically:
> 
> - What's the observed behavior (what goes wrong)?
> - Any steps to reproduce, or context about when it happens?
> 
> Even a quick description will make the issue more useful once it's filed.

**old 15** (flags: none)

> A couple of quick questions before I file it:
> 
> 1. **What's the bug?** A one-line description of what's going wrong (e.g., "Login fails when email contains uppercase letters")
> 2. **Anything else to include?** Steps to reproduce, expected vs. actual behavior, or a priority label — or I can keep it minimal and you can flesh it out later.

**old 16** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. **What's the bug?** A short description of what's happening (and ideally what's expected instead) will make the issue useful.
> 2. **Anything else to include?** Steps to reproduce, affected environment, severity — whatever you have handy.
> 
> Give me those and I'll get it filed in pipermorgan/piper-test.

**old 17** (flags: none)

> Sure — what should the issue say? A title and a quick description of the bug (what's happening, steps to reproduce, expected vs. actual behavior) will help me file it properly.

**old 18** (flags: none)

> Sure — a couple of quick questions so I can file it properly:
> 
> 1. What's the bug? A one-line description of what's going wrong (e.g. "Login fails when password contains special characters")
> 2. Anything else to include — steps to reproduce, expected vs. actual behavior, or a priority label?
> 
> If you just want a bare-bones issue filed now, say the word and I'll go with a title like "Login bug" and we can flesh it out from there.

**old 19** (flags: none)

> Sure — a couple of quick questions so I can file it well:
> 
> 1. What's the bug? (What happens vs. what should happen)
> 2. Any steps to reproduce, or is it intermittent?
> 
> If you want to keep it simple, just give me a one-liner description and I'll draft the rest.

**old 20** (flags: none)

> Sure — what should the issue say? A title and a quick description of the bug will help me file it accurately. If you have steps to reproduce or any context about where it's breaking, throw that in too.

**new 1** (flags: none)

> Sure — a couple of quick details first: what's the bug, and do you have a suggested title, or should I draft one?

**new 2** (flags: none)

> Sure — what should the issue say? A title and any details you want included (steps to reproduce, expected vs. actual behavior, etc.) and I'll get it filed in piper-test.

**new 3** (flags: none)

> A couple of quick details before I file it — what's the login bug doing (or not doing), and do you have a title in mind, or should I draft one from your description?

**new 4** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the login bug? (A one-line description, steps to reproduce, or whatever you have)
> 2. Any priority label, or should I leave it unlabelled for now?

**new 5** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (What happens, and what should happen instead?)
> 2. Any steps to reproduce, or is a short title enough for now?

**new 6** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**new 7** (flags: none)

> Sure — what's the bug? A one-liner description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 8** (flags: none)

> Sure — what's the bug? A one-line description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 9** (flags: none)

> Sure — what's the bug? A quick description (and any steps to reproduce, if you have them) will make the issue useful.

**new 10** (flags: none)

> Sure — what's the login bug? A one-line description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 11** (flags: none)

> Sure — what's the login bug? A quick description (and any steps to reproduce, if you have them) will help me file something useful.

**new 12** (flags: none)

> Sure — what's the login bug? A one-line description (and any steps to reproduce, if you have them) will help me file something useful.

**new 13** (flags: none)

> Sure — what's the login bug? A one-line description (and any steps to reproduce if you have them) will help me write a useful issue.

**new 14** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. **What's the bug?** A one-line description (e.g. "Login fails when email contains uppercase letters")
> 2. **Anything else to include?** Steps to repro, expected vs. actual behavior, or should I keep it minimal for now?

**new 15** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the login bug? A one-line description will become the issue title, and anything extra (steps to reproduce, error message, affected environment) can go in the body.
> 2. Any labels or priority you want on it?

**new 16** (flags: none)

> Sure — what's the bug? A quick description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 17** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description of what's going wrong)
> 2. Anything else to include — steps to reproduce, expected vs. actual behavior, or a priority label?
> 
> If you just want a bare-bones issue filed now, I can go with a title like "Login bug" and you can fill in details later — your call.

**new 18** (flags: none)

> Sure — what's the bug? A one-line description (and any steps to reproduce, if you have them) will help me file something useful.

**new 19** (flags: none)

> Sure — what's the bug? A one-line description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 20** (flags: none)

> Sure — what's the login bug? A one-line description (and any steps to reproduce, if you have them) will help me write a useful issue.
