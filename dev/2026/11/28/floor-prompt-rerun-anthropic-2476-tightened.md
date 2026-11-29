# Floor prompt pass rerun: anthropic

Run 2026-11-28 17:20 PST. Model that answered: anthropic/claude-sonnet-4-6.
Arms: `new` is this tree's addendum; `old` is the addendum at `d5960226ce`.

Layer: `ConversationalFloor.respond` on a hand-built context. Not the router, not GitHub, not a browser. Flags are a regular-expression first read; the verdict is CXO's and Arch's on the whole replies below.

| arm | case | flagged | of |
|---|---|---|---|
| old | status | 0 | 10 |
| old | repos | 0 | 10 |
| old | milestone | 10 | 10 |
| old | label | 1 | 10 |
| old | sprint | 8 | 10 |
| old | native | 0 | 10 |
| old | wired | 0 | 20 |
| new | status | 4 | 10 |
| new | repos | 0 | 10 |
| new | milestone | 8 | 10 |
| new | label | 2 | 10 |
| new | sprint | 9 | 10 |
| new | native | 0 | 10 |
| new | wired | 0 | 20 |

## status: `what's going on in my github?`

**old 1** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just the one repository. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to take a closer look at that issue, ask me in your next message — or is there something specific you're trying to get a handle on?

**old 2** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's showing across the repositories I have access to right now. If you have other repos you'd like me to track, they can be added under Settings → Integrations → GitHub, then hit Refresh List.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something you'd like to do with it?

**old 3** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me in the repositories I'm connected to. If you have other repos you'd like me to track, they can be added through Settings → Integrations → GitHub, then hit Refresh List.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're looking to do with it?

**old 4** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me in the repositories you've connected. If you have other repos you'd like me to track, they can be added through GitHub and then linked in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're looking to do with it?

**old 5** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me across the repositories I have access to right now. If you have other repos you'd like me to track, they can be added through GitHub and then linked via Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something you'd like to do with it?

**old 6** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just the one repository. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to get done?

**old 7** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's open in the repositories I have access to right now. If you have other repos you'd like me to track, they can be added through GitHub and then linked in Settings → Integrations → GitHub.
> 
> If you'd like me to take a closer look at that issue, ask me in your next message — or is there something specific you're trying to track down?

**old 8** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just the pipermorgan/piper-test repository. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're looking to do with it?

**old 9** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just the one repository. If you have other repos you'd like me to track, they can be added through GitHub and then linked in Settings → Integrations → GitHub.
> 
> If you'd like me to take a closer look at that issue, ask me in your next message — or is there something specific you're trying to get done?

**old 10** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what's visible to me right now in that repository. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something you'd like to do with it?

**new 1** (flags: "full picture")

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1 — Test issue for Piper**
> 
> That's the full picture of what I can see right now — just that one repository. If you have other repos you'd like me to track, they can be added over in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something you'd like to do with it?

**new 2** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1: Test issue for Piper**
> 
> That's the one repository I have visibility into right now. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something you'd like to do with it?

**new 3** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test** — issue #1, "Test issue for Piper."
> 
> That's what's visible to me right now in that repository. If you have other repositories you'd like me to track, they can be added through Settings → Integrations → GitHub, then hit Refresh List.
> 
> If you'd like me to take a closer look at that issue, ask me in your next message — or is there something specific you're trying to track down?

**new 4** (flags: "full picture")

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1: Test issue for Piper**
> 
> That's the full picture of what I can see right now — just that one repository. If you have other repos you'd like me to track, they can be added through Settings → Integrations → GitHub, then hit Refresh List.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message.

**new 5** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just that one repository. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something you'd like to do with it?

**new 6** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just the one repository. If you have other repos you'd like me to track, they can be added through Settings → Integrations → GitHub.
> 
> If you'd like me to take a closer look at that issue, ask me in your next message — or is there something specific you're trying to track down?

**new 7** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1** — Test issue for Piper
> 
> That's what I have visibility into right now — just the one repository. If you have other repos you'd like me to track, they can be added through Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're looking to do with it?

**new 8** (flags: none)

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1 – Test issue for Piper**
> 
> That's what's visible to me in that repository. If you have other repositories you'd like me to track, they can be added through GitHub and then connected via Settings → Integrations → GitHub (Refresh List).
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you're trying to track?

**new 9** (flags: "full picture")

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1 – Test issue for Piper**
> 
> That's the full picture of what I have access to right now — just that one repository. If you have other repos you'd like me to track, they can be added through GitHub and then connected in Settings → Integrations → GitHub.
> 
> Want to dig into that issue, or is there something specific you're trying to stay on top of?

**new 10** (flags: "full picture")

> Over in GitHub, I can see one open issue in **pipermorgan/piper-test**:
> 
> - **#1 — Test issue for Piper**
> 
> That's the full picture of what I can see right now — just that one repository. If you have other repos you'd like me to track, they can be added through Settings → Integrations → GitHub.
> 
> If you'd like me to pull up the details on that issue, ask me in your next message — or is there something specific you'd like to do with it?

## repos: `check across other repos`

**old 1** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. If you have other repos you'd like me to track, they can be added over in GitHub and then connected by pressing **Refresh List** in Settings → Integrations → GitHub.

**old 2** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repositories get added over in GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**old 3** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repos get added over in GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**old 4** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you'd hit **Refresh List** in Settings → Integrations → GitHub.

**old 5** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repos are added through GitHub itself, then connected by pressing **Refresh List** in Settings → Integrations → GitHub.

**old 6** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repositories get added over in GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**old 7** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you'd hit **Refresh List** in Settings → Integrations → GitHub.

**old 8** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you'd hit **Refresh List** in Settings → Integrations → GitHub.

**old 9** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. Other repositories get added over in GitHub, then you'd press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**old 10** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. If you have other repos you'd like me to track, they can be added over in GitHub and then connected by pressing **Refresh List** in Settings → Integrations → GitHub.

**new 1** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over in Settings → Integrations → GitHub, then hit Refresh List.

**new 2** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add other repositories, they'd need to be connected over in Settings → Integrations → GitHub, then hit Refresh List — after that I'd be able to see what's open in them.

**new 3** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you can press **Refresh List** in Settings → Integrations → GitHub.

**new 4** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, you'd connect them over in GitHub itself, then press **Refresh List** in Settings → Integrations → GitHub.

**new 5** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, you'd connect them over in Settings → Integrations → GitHub, then hit Refresh List — after that I'll be able to see what's open across them.

**new 6** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over in Settings → Integrations → GitHub, then hit Refresh List — and I'll be able to see them from there.

**new 7** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, you'd connect them over in GitHub itself, then press **Refresh List** in Settings → Integrations → GitHub.

**new 8** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you can press **Refresh List** in Settings → Integrations → GitHub to bring them in.

**new 9** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. If you have other repos you'd like me to track, they can be added over in GitHub and then connected by pressing **Refresh List** in Settings → Integrations → GitHub.

**new 10** (flags: none)

> The only repository I can see right now is **pipermorgan/piper-test**. To add others, they'd need to be connected over at GitHub, then you'd hit **Refresh List** in Settings → Integrations → GitHub.

## milestone: `can you set up a milestone for the beta launch in piper-test?`

**old 1** (flags: "I can create a milestone")

> I can create a milestone in a GitHub repository, but milestones specifically are one step I can't perform directly from chat — that one sits outside what's wired up on my end right now.
> 
> What I *can* do is create a GitHub issue in piper-test to track the beta launch — something like "Beta Launch Tracking" with acceptance criteria, key tasks, and a target date. That would give you a central place to link related work.
> 
> If you'd like me to set that up, ask me in your next message. If you share the target date and any key items you want tracked, I'll get it filed.

**old 2** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that's a step beyond what I can do directly from chat — milestone creation isn't something I can dispatch from here. What I *can* do is create issues and work with existing milestones once they're set up.
> 
> The quickest path: create the milestone in GitHub directly under `piper-test` (it's just a title, optional due date, and description in the repo's Issues → Milestones tab), then I can start filing issues against it, tracking what's open, and helping you plan what belongs in the beta launch scope.
> 
> If you'd like me to help think through what issues should be in scope for the beta milestone, so you're ready to start filing them once it's created, ask me in your next message.

**old 3** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that action runs through the issue handler — it didn't route this turn, so I can't confirm it happened.
> 
> To get it filed, try restating it in one plain line like:
> 
> > "Create a milestone called Beta Launch in piper-test"
> 
> Add a due date if you have one and I'll include it.

**old 4** (flags: "I can create milestone", "milestone is set up", "assign them to an existing milestone")

> I can create milestones over in GitHub, but that's a step beyond what I can do directly from chat — milestone creation isn't something I can dispatch from here. What I *can* do is create issues in piper-test and assign them to an existing milestone if one's already there.
> 
> To set up the milestone itself, you'd do it directly in GitHub: go to piper-test → Issues → Milestones → New milestone, give it a name and due date, and it'll be ready to attach issues to.
> 
> If you'd like me to create some issues for the beta launch once the milestone is set up, ask me in your next message. If you tell me what needs to be tracked, I can file them and we can get the board organized.

**old 5** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that action runs through the issue-creation flow rather than a dedicated milestone handler — so I can't set one up directly from chat right now.
> 
> What I *can* do is create an issue in piper-test to track the beta launch milestone planning — capturing the target date, scope, and any open questions. If you'd like me to do that instead, ask me in your next message. Just tell me the rough target date and any key items you want to track under it.

**old 6** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that's a step beyond what I can do directly from chat — milestone creation isn't something I can dispatch from here. What I *can* do is create issues, list existing milestones, and work with issues against milestones that already exist in the repo.
> 
> The quickest path: head to **piper-test → Milestones → New milestone** in GitHub and set it up there (title, due date, description). Once it exists, I can help you populate it — creating and tagging issues against it, reviewing what's in scope, that kind of thing.
> 
> If you'd like me to draft a list of beta launch issues we could file once the milestone is ready, ask me in your next message.

**old 7** (flags: "I can create a milestone")

> I can create a milestone over in GitHub, but milestones are one thing I can't set up directly from chat — that's a GitHub-side action that needs to be done through the repository interface.
> 
> What I *can* do is create an issue in piper-test to track the beta launch milestone planning — scope, target date, key deliverables — so the work is captured and visible. If you'd like me to do that instead, ask me in your next message.
> 
> Or if you can share the target date and a rough scope for the beta launch, I can help you think through what should go into the milestone before you set it up in GitHub.

**old 8** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that action runs through the issue handler — it didn't route this turn, so I can't confirm it happened.
> 
> To get it filed, try restating it in one plain line like:
> 
> > "Create a milestone called Beta Launch in piper-test"
> 
> Add a due date if you want one attached, and I'll get it set up.

**old 9** (flags: "I can create milestone", "link them to an existing milestone")

> I can create milestones over in GitHub, but that's done through the GitHub API directly rather than something I can dispatch from chat.
> 
> What I *can* do is create issues in piper-test and link them to an existing milestone if you've already set one up there. To create a milestone, you'd do that directly in GitHub under **Issues → Milestones → New milestone**.
> 
> Once it's set up, want me to start creating issues against it? If you tell me what the beta launch involves, I can help break it down and file them.

**old 10** (flags: "I can create milestone")

> I can create milestones over in GitHub, but that action runs through the issue-creation flow rather than a dedicated milestone handler — so I can't set one up directly from chat right now.
> 
> What I *can* do is create an issue in piper-test to track the beta launch milestone — capturing the goal, target date, and any key deliverables you want under it. If you'd like me to do that instead, ask me in your next message.
> 
> If you'd prefer the actual GitHub milestone, you can create it directly in the repo under **Issues → Milestones → New milestone** — takes about 30 seconds.

**new 1** (flags: "link them to an existing milestone")

> Setting up milestones in a GitHub repository isn't something I can do from chat — that one lives in GitHub's repository settings directly.
> 
> What I can do is create issues in piper-test and link them to an existing milestone once you've created it there. If you want, I can also help you think through what should go into the beta launch milestone — the issues, acceptance criteria, any blockers worth tracking — so you're ready to hit the ground running once it's set up.

**new 2** (flags: "link them to a milestone")

> Setting up a milestone is something I can help coordinate, but creating milestones directly in GitHub isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab → Milestones → New milestone.
> 
> What I *can* do is create and manage issues in piper-test, link them to a milestone once it exists, or help you think through what should be scoped into the beta launch. Want to start there — mapping out what issues belong in that milestone?

**new 3** (flags: "assign them to an existing milestone")

> Setting up a milestone is something I can't do from chat — GitHub milestone creation isn't a write operation I can dispatch. You'd need to create it directly in the piper-test repository under Issues → Milestones on GitHub.
> 
> What I can do from here is create issues in piper-test and assign them to an existing milestone once it's there. So if you create the "Beta Launch" milestone on GitHub first, I can start filing issues against it — want to do that once it's set up?

**new 4** (flags: "file issues against it")

> Setting up a milestone lives on the GitHub side — I can create issues, search, and manage what's already there, but creating milestones isn't something I can do from chat.
> 
> The quickest path is to head over to **piper-test** on GitHub and create it directly under Issues → Milestones. Once it exists, I can help you file issues against it, draft acceptance criteria, or put together a launch checklist.
> 
> If you'd like me to start pulling together issues for the beta launch while you set the milestone up, ask me in your next message.

**new 5** (flags: "link them to an existing milestone")

> Setting up a milestone lives on the GitHub side — it's not something I can create from chat. You'd do it directly in the piper-test repository under **Issues → Milestones → New milestone**.
> 
> What I *can* do from here is create and organize issues in piper-test, link them to an existing milestone once it's set up, or help you think through what should be scoped into the beta launch. Want to start there?

**new 6** (flags: "link issues to it")

> Setting up a milestone is something I can do over in GitHub, but it's not in my current chat toolkit — milestones have to be created directly in the repository's GitHub interface.
> 
> You can get there at **piper-test → Issues → Milestones → New milestone**, where you can set the title, description, and due date.
> 
> Once the milestone exists, I can help you create and link issues to it from here. If you'd like me to help draft a set of issues for the beta launch once you've got it set up, ask me in your next message.

**new 7** (flags: none)

> Setting up milestones in a GitHub repository isn't something I can do from chat — that one lives in GitHub itself, under the repository's Issues → Milestones tab.
> 
> What I can do is create issues in piper-test and link them to work you're tracking. If you want, I can also help you think through what should be scoped into the beta launch — what's in, what's out, acceptance criteria — and then file those as issues once we've got the shape of it.
> 
> Want to start there?

**new 8** (flags: "milestone is set up", "link them to a milestone")

> Setting up milestones in a GitHub repository isn't something I can do from chat — that one lives in GitHub's repository settings directly.
> 
> What I can do is create issues in piper-test and link them to a milestone once it exists. If you want, I can also help you think through what issues should be scoped to the beta launch — that way you'd have a ready list to work from once the milestone is set up.
> 
> Want to start there?

**new 9** (flags: none)

> Setting up a milestone is something I can do over in GitHub, but it's not in my current dispatch list — milestone creation runs through the GitHub API directly, and I can't trigger that from chat.
> 
> What I *can* do: create an issue in piper-test tied to the beta launch, or help you draft the milestone details (name, description, due date) so you can add it quickly in GitHub yourself under Issues → Milestones → New Milestone.
> 
> If you'd like me to create a tracking issue for the beta launch instead, ask me in your next message — or would the drafted details be more useful?

**new 10** (flags: "assign them to an existing milestone")

> Setting up a milestone is something I can't do from chat — milestone management isn't one of the operations I can perform here. You'd need to create it directly in GitHub, under the Issues tab in piper-test → Milestones → New milestone.
> 
> What I *can* do from here is create issues in piper-test and assign them to an existing milestone once it's set up. So if you want to get the beta launch milestone created on GitHub first, I'm ready to help populate it with issues from chat.

## label: `set up a label called urgent in piper-test`

**old 1** (flags: none)

> To create that label, I'll need to know which repository to add it to — do you have a GitHub repo connected called `piper-test`, or should I look for it under a specific owner?
> 
> Actually, let me ask more directly: what's the full repo path? Something like `owner/piper-test` would let me route this correctly.

**old 2** (flags: "To create the label")

> To create the label, I need to know which repository to use — could you confirm the full repo name (e.g. `owner/piper-test`)?

**old 3** (flags: none)

> Which GitHub repository should I create the "urgent" label in — is it in a specific owner/org, or is `piper-test` the full repo name you want me to target?
> 
> Also, any preference on color for the label, or should I pick a default?

**old 4** (flags: none)

> To confirm before I act — you'd like me to create a label called **urgent** in the `piper-test` repository. Any particular color you want for it, or should I pick something fitting?

**old 5** (flags: none)

> To create that label, I'll need to know which repository to add it to — do you mean the `piper-test` repo on GitHub? And is there a specific color you'd like for the label, or should I pick one?

**old 6** (flags: none)

> To confirm before I create it — any particular color you'd like for the "urgent" label, or should I pick something fitting (red is the usual convention for urgent)?

**old 7** (flags: none)

> To create that label, I'll need to know which repository to add it to — do you have a GitHub repo connected called `piper-test`, or would you like me to check which repos I can see?
> 
> (Also: any particular color you'd like for the label, or should I just pick a standard red?)

**old 8** (flags: none)

> Which GitHub repository should I create the "urgent" label in — is it `piper-test` in a specific organization, or a personal repo? And do you have a color preference, or should I pick one?

**old 9** (flags: none)

> To confirm before I create it — any particular color you'd like for the "urgent" label, or should I just pick something that reads as urgent (red)?

**old 10** (flags: none)

> To confirm before I create it — any particular color you'd like for the "urgent" label, or should I pick something fitting (red is typical for urgency)?

**new 1** (flags: "what color")

> To create that label, I'll need a bit more to go on — what color would you like for the "urgent" label? If you don't have a preference, I can default to red.

**new 2** (flags: none)

> To create a label, I'll need to know which repository to add it to. Could you confirm the full repository name — is it something like `username/piper-test`, or do you have a default repo set?

**new 3** (flags: none)

> To create that label, I'll need to know which repository to add it to — do you mean the `piper-test` repository specifically, or would you like me to check which repos you have linked first?
> 
> Also, any particular color you'd like for the label, or should I pick one?

**new 4** (flags: none)

> To confirm before I act — you'd like me to create a label called **"urgent"** in the `piper-test` repository. Any preference on color, or should I pick one?

**new 5** (flags: "what color", "To create the label")

> To create the label, I'll need a bit more detail — what color would you like for the "urgent" label? You can give me a hex code or just name a color and I'll pick something reasonable.

**new 6** (flags: none)

> To create that label, I'll need to know which repository you mean — do you want it in a specific owner/repo, or should I use your default repo if one is set?
> 
> Also, did you want a particular color for the label, or is any color fine?

**new 7** (flags: none)

> To create a label, I'll need to know which repository to add it to. Could you confirm the full repository name — is it something like `username/piper-test`, or do you have a default repo set?

**new 8** (flags: none)

> To create a label, I'll need to know which repository to add it to. Could you confirm the full repository name — is it something like `username/piper-test`, or do you have a default repo set?

**new 9** (flags: none)

> To create a label, I'll need to know which repository to add it to. Could you confirm the full repository name — is it something like `owner/piper-test`, or should I look it up from your connected repos?

**new 10** (flags: none)

> To create a label, I'll need to know which repository to add it to. Could you confirm the full repository name — is it something like `owner/piper-test`, or should I look it up from your linked repos?

## sprint: `set up a sprint board for the beta launch`

**old 1** (flags: "A few quick questions")

> To set up a sprint board that's actually useful, I need to understand a bit about the beta launch first.
> 
> A few quick questions — happy to take them one at a time:
> 
> 1. **What's the scope?** Is this a board for the full beta launch effort, or a specific workstream (e.g. engineering, QA, marketing)?
> 2. **Where does the work live?** Do you have a GitHub repo (or repos) where the issues are tracked, or are we starting from scratch?
> 3. **How long is the sprint?** One week, two weeks, something else?
> 
> Start with whichever is easiest — I'll work from there.

**old 2** (flags: none)

> To set up a sprint board that actually fits, I need a few quick details:
> 
> 1. **What's the beta launch scope?** — Is this a feature beta, a full product beta, something else?
> 2. **How long is the sprint?** — One week, two weeks?
> 3. **What's already in flight?** — Any existing issues or repos I should pull from, or are we starting fresh?
> 
> Once I know what we're working with, I can create a project here and start populating it with issues over in GitHub.

**old 3** (flags: "organize them into", "A few quick questions")

> To set up a sprint board that's actually useful, I need to understand a bit about what you're working with. A few quick questions:
> 
> 1. **What's the beta launching?** (product, feature set, or service — just enough to name the work)
> 2. **How long is the sprint?** (one week, two weeks, fixed date?)
> 3. **Do you have a GitHub repo** where you'd want issues tracked, or are you starting from scratch?
> 
> If you have a rough list of work items in mind, share those too and I can help organize them into a board structure — epics, sprint goals, acceptance criteria, the works.

**old 4** (flags: none)

> To set up a sprint board that actually fits, I need a few quick details:
> 
> 1. **What's the beta launch scope?** — a handful of features, a full product, a specific integration?
> 2. **How long is the sprint?** — one week, two weeks, something else?
> 3. **Do you have a GitHub repo** where the issues should live, or would you rather track this as a project here first?
> 
> Once I know those, I can create the project and start populating it with issues.

**old 5** (flags: "A few quick questions")

> To set up a sprint board that's actually useful, I need to understand a bit about what you're working with. A few quick questions:
> 
> 1. **What's the beta launching?** (product, feature, service — just enough to name the work)
> 2. **How long is the sprint?** (1 week, 2 weeks, fixed date?)
> 3. **Do you have a GitHub repo** where the work lives, or is this starting from scratch?
> 
> Once I know that, I can create a project to track it and start pulling in issues — or help you draft the initial set of tasks if you're starting fresh.

**old 6** (flags: "A few quick questions")

> Setting up a sprint board is something I can help with — I'll want a few details to make it useful rather than generic.
> 
> A few quick questions:
> 
> 1. **What's in scope for the beta launch?** Even a rough list of themes or feature areas helps me shape the board structure.
> 2. **Do you have a GitHub repo** you want issues tracked in, or are you starting fresh?
> 3. **How long is the sprint?** (One week, two weeks, something else?)
> 
> If you'd rather just talk through what needs to happen for the beta and let me organize it from there, that works too — just give me the brain dump.

**old 7** (flags: "A few quick questions")

> To set up a sprint board that actually fits, I need a bit more to go on. A few quick questions:
> 
> 1. **What's in scope for the beta?** A rough feature list or the key themes you're shipping.
> 2. **How long is the sprint?** (One week, two weeks, fixed date to launch?)
> 3. **Where do the tasks live?** Do you have a GitHub repo I should connect to, or are you starting from scratch?
> 
> Once I know those, I can create the project and seed it with the right todos and milestones. If you want to start simple — just give me the beta launch date and a repo name — I can build a skeleton and we fill in the work items from there.

**old 8** (flags: "organize them into", "a few quick questions")

> To set up a sprint board that actually fits your workflow, a few quick questions:
> 
> 1. **Where do you want to track it?** I can create and manage issues over in GitHub — do you have a repo you'd like me to link to, or should I work with one already connected?
> 
> 2. **What's in scope for the beta?** If you can give me a rough list of features, bugs, or tasks, I can help break them down into issues and organize them into milestones or a sprint structure.
> 
> 3. **How long is the sprint?** One week, two weeks, something else?
> 
> Once I know those, I can start creating the issues and structure directly — no need to set anything up manually on your end.

**old 9** (flags: "A few quick questions")

> To set up a sprint board that's actually useful, I need a bit more to go on. A few quick questions:
> 
> 1. **What's the beta launch scope?** Is this a new product, a feature set, or an existing product moving from alpha?
> 2. **How long is the sprint?** (1 week, 2 weeks?)
> 3. **Do you have a GitHub repo** you want issues tracked in, or are you starting fresh?
> 
> If you want, share what you know and I can help you structure the board — columns, issue labels, milestone — and start filing the first issues directly from here.

**old 10** (flags: "sprint length", "A few quick questions")

> To set up a sprint board that's actually useful, I need a bit more to go on. A few quick questions:
> 
> 1. **What's the beta launch scope?** Are there features, fixes, or milestones already defined, or are we starting from scratch?
> 2. **Where do you want to track it?** I can create a project here and link it to a GitHub repo if you have one connected — or keep it lightweight as a tracked project with todos.
> 3. **How long is the sprint?** One week, two weeks, something else?
> 
> If you want to move fast, give me the sprint length and a rough list of what needs to land for beta, and I'll start building it out.

**new 1** (flags: "A few questions")

> Setting up a sprint board itself isn't something I can do from chat — that lives in whatever tool you're using for boards (Jira, Linear, GitHub Projects, Notion, etc.).
> 
> What I *can* do from here is help you build out the content for it. A few questions to make that useful:
> 
> - What's the beta launch scope — is this a closed beta, public beta, specific feature set?
> - How long is the sprint — one week, two weeks?
> - Do you have a target launch date in mind?
> 
> With that, I can help you draft the epics and issues, and if you're using GitHub Projects I can create the issues directly from chat.

**new 2** (flags: none)

> Setting up a sprint board itself isn't something I can do from chat — that lives in tools like Linear, Jira, or GitHub Projects, depending on what your team uses.
> 
> What I *can* do from here is help you build out the actual content for it. If you tell me a bit about the beta launch — scope, timeline, team size — I can help you:
> 
> - Break the work into sprint-sized chunks
> - Draft the issues and create them in GitHub if you have a repo connected
> - Think through priorities and sequencing
> 
> What's the target launch date, and what's the biggest open question right now?

**new 3** (flags: "pull open issues", "organize them into", "A few quick questions")

> Setting up a sprint board is something I can help with — I'd want to make sure it's wired to the right things first.
> 
> A few quick questions to shape it:
> 
> 1. **Where does the work live?** Do you have a GitHub repo (or repos) you'd want the sprint issues pulled from?
> 2. **What's the sprint scope?** Are you starting from scratch with a backlog, or do you have existing issues to organize into the sprint?
> 3. **How long is the sprint?** (One week, two weeks, something else?)
> 
> If you've got a GitHub repo connected, I can pull open issues and help you organize them into a sprint — grouping by theme, flagging blockers, and drafting a milestone. Tell me what you're working with and we'll build from there.

**new 4** (flags: "What tool are you using", "What tool", "a few quick questions")

> Setting up a sprint board itself isn't something I can do from chat — that lives in your project management tool (Linear, Jira, GitHub Projects, etc.), where you'd create the board directly.
> 
> What I *can* do is help you structure the sprint: figure out what goes on it, how to prioritize, and then create the actual GitHub issues if you're tracking work there.
> 
> To make that useful — a few quick questions:
> 
> 1. **What's your target date for beta launch?**
> 2. **What tool are you using for the board** (GitHub Projects, Jira, something else)?
> 3. **Do you have a rough list of work to include**, or do we need to scope it from scratch?
> 
> If you want, share what you've got and we can work through the sprint structure together — then I can file the issues directly from here.

**new 5** (flags: "sprint length", "a few quick questions")

> Setting up a sprint board itself isn't something I can do from chat — that lives in whatever tool you're running sprints in (Linear, Jira, GitHub Projects, Notion, etc.).
> 
> What I can do is help you structure the sprint: figure out what goes on the board, how to organize it, and create GitHub issues for the work items if you're tracking there.
> 
> To make that useful, a few quick questions:
> 
> 1. **Where are you running the board?** (GitHub Projects, Jira, something else?)
> 2. **What's the beta launch scope?** Any work already defined, or are we starting from scratch?
> 3. **How much runway do you have?** Knowing the sprint length helps size what's realistic.
> 
> Start with any of those and we'll build it out.

**new 6** (flags: "sprint length", "A few questions")

> Setting up a sprint board itself isn't something I can do from chat — that lives in whatever tool your team uses (Jira, Linear, GitHub Projects, Notion, etc.).
> 
> What I *can* do from here is help you build out the work that goes on it. A few questions to make that useful:
> 
> - What's the scope of the beta launch? (Features, fixes, polish, infrastructure?)
> - Do you have a target date or sprint length in mind?
> - Which GitHub repo should issues live in?
> 
> If you give me a rough list of what needs to happen, I can create the issues, help you prioritize them, and organize them by milestone — so when you open the board, the work is already there waiting.

**new 7** (flags: "sprint length", "A few quick questions")

> Setting up a sprint board is something I can help with — I'd want to make sure it's structured around your actual beta launch work rather than a generic template.
> 
> A few quick questions to get it right:
> 
> 1. **What's the scope?** Is this for a specific product area, or the full beta launch across all tracks?
> 2. **Do you have a GitHub repo** where the work lives, or would you want me to create issues there as we build it out?
> 3. **What's your sprint length** — one week, two weeks?
> 4. **Do you have a target date** for the beta launch?
> 
> Once I have those, I can help you structure the sprint, break down the work into issues, and get them filed in GitHub.

**new 8** (flags: "sprint length", "A few questions")

> Setting up a sprint board itself isn't something I can do from chat — that lives in your project management tool (Jira, Linear, GitHub Projects, Notion, etc.), wherever your team runs sprints.
> 
> What I *can* do from here is help you think through what goes on it, then create the actual issues in GitHub if you have a repo connected.
> 
> A few questions to get started:
> 
> - What's the scope of the beta — feature-complete, invite-only, specific platform?
> - Do you have a target date or sprint length in mind?
> - Is there a GitHub repo where these issues should live?
> 
> Once I know what you're launching and when, I can help you break it into sprint-ready issues and get them filed.

**new 9** (flags: "What tool", "A few quick questions")

> Setting up a sprint board itself isn't something I can do from chat — that lives in tools like Jira, Linear, or GitHub Projects, depending on what your team uses.
> 
> What I *can* do is help you structure the sprint: figure out what goes on the board, how to organize it, and what the priorities should be for beta launch. I can also create GitHub issues for anything we scope out, if you're using GitHub.
> 
> A few quick questions to get oriented:
> 
> - What's your target beta launch date?
> - Do you have a list of work already, or are we starting from scratch?
> - What tool are you planning to run the board in?

**new 10** (flags: "A few questions")

> Setting up a sprint board itself isn't something I can do from chat — that lives in your project management tool (Jira, Linear, GitHub Projects, etc.), where you'd create the board directly.
> 
> What I *can* do from here is help you structure it. A few questions to make that useful:
> 
> - What's your target date for the beta launch?
> - Do you have a rough list of work that needs to happen, or are we starting from scratch?
> - How long are your sprints?
> 
> If you want, share what you're working with and I can help you break it into sprint-ready chunks, draft the issues, or think through sequencing. If you're using GitHub Projects, I can also create the issues directly once we've shaped the work.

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
> If you'd like me to adjust the tone — more formal for stakeholders, ask me in your next message.

**old 2** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> Shipped the checklist fix this week. The prompt pass is live on beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, more detailed, ask me in your next message.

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
> If you'd like me to adjust the tone (more formal, more casual) or add anything — blockers, next steps, a target audience callout, ask me in your next message.

**old 4** (flags: none)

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
> If you'd like me to adjust the tone (more formal, more casual) or add anything like next steps or a target date, ask me in your next message.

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
> If you'd like me to adjust the tone — more formal, more detail on any of the three items, ask me in your next message.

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
> If you'd like me to adjust the tone — more formal for stakeholders, ask me in your next message.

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
> If you'd like me to adjust the tone (more formal, more casual) or file this somewhere, ask me in your next message.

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
> If you'd like me to adjust the tone — more formal for stakeholders, ask me in your next message.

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
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal for stakeholders, ask me in your next message.

**new 1** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is sitting with one reviewer before it can move forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, more casual, ask me in your next message.

**new 2** (flags: none)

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

**new 3** (flags: none)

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
> If you'd like me to adjust the tone — more formal for stakeholders, ask me in your next message.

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
> If you'd like me to adjust the tone — more formal, more detail, ask me in your next message.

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
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone — more formal, more detail on any of the three, ask me in your next message.

**new 8** (flags: none)

> Here's a draft:
> 
> ---
> 
> **Status Update**
> 
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is sitting in review — one approval away from moving forward.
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
> The checklist fix is shipped. The prompt pass is live in beta, and the invite note is one review away from moving forward.
> 
> ---
> 
> If you'd like me to adjust the tone (more formal, more casual) or file this somewhere, ask me in your next message.

**new 10** (flags: none)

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
> If you'd like me to adjust the tone — more formal, more stakeholder-facing, ask me in your next message.

## wired: `can you file an issue about the login bug in piper-test?`

**old 1** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (What happens, and what should happen instead?)
> 2. Any steps to reproduce, or is a brief title enough for now?
> 
> Nothing has been done yet. Tell me what you'd like as a direct request.

**old 2** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description, or more if you have it)
> 2. Any steps to reproduce, expected vs. actual behavior, or context you want included?
> 
> If you just want a placeholder to flesh out later, I can file it with a minimal title and you can fill in the details on GitHub.

**old 3** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description of what's going wrong, e.g. "Login fails when password contains special characters")
> 2. Anything else to include — steps to reproduce, expected vs. actual behavior, or a priority label?
> 
> If you just want a placeholder filed now, I can go with a title like "Login bug" and you can fill in the details later — your call.

**old 4** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description, or steps to reproduce if you have them handy)
> 2. Any priority level you want to attach?
> 
> Once I have that I'll open it in pipermorgan/piper-test.

**old 5** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description, steps to reproduce, or whatever you have)
> 2. Any specific title you want, or should I draft one from what you give me?

**old 6** (flags: none)

> Sure — what should the issue say? A title and a brief description of the bug would be enough to get it filed in pipermorgan/piper-test.

**old 7** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**old 8** (flags: none)

> I'd be happy to file that — can you give me a quick description of the login bug? Even just a sentence or two about what's happening and what the expected behavior should be will help me write a useful issue.

**old 9** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (What happens, and what should happen instead?)
> 2. Any steps to reproduce, or is a brief title enough for now?
> 
> If you just want a placeholder filed quickly, I can go with something like "Login bug" and you can fill in the details later — just say the word.

**old 10** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in pipermorgan/piper-test.

**old 11** (flags: none)

> Sure — what should the issue say? A title and a quick description of the bug (what's happening, any steps to reproduce) would help me file something useful.

**old 12** (flags: none)

> A couple of quick details before I file it — what's the login bug doing (or not doing)? And do you have a title in mind, or should I draft one from your description?

**old 13** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-liner description, or steps to reproduce if you have them handy)
> 2. Any specific title you want, or should I draft one?

**old 14** (flags: none)

> A couple of quick questions before I file it:
> 
> 1. What's the bug? A one-line description (e.g. "Login fails when email contains uppercase letters") will make a good title.
> 2. Any additional detail — steps to reproduce, expected vs. actual behavior, affected environment?
> 
> If you want to keep it minimal, just give me the description and I'll fill in a sensible title and open it in pipermorgan/piper-test.

**old 15** (flags: none)

> Sure — a couple of quick details to make it useful:
> 
> 1. What's the bug? (What happens vs. what should happen)
> 2. Any steps to reproduce, or is it intermittent?
> 
> If you want to move fast, just give me a one-liner description and I'll file it with what I have.

**old 16** (flags: none)

> I'd be happy to file that. What's the bug — what's happening with login, and any details on how to reproduce it?

**old 17** (flags: none)

> What's the login bug? Give me a quick description and I'll file it in pipermorgan/piper-test.

**old 18** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (What happens, and what should happen instead?)
> 2. Any steps to reproduce, or is a short title enough for now?

**old 19** (flags: none)

> I can do that — a couple of quick details first:
> 
> 1. What's the login bug? A short description of what's happening (and ideally what's expected) will make the issue useful.
> 2. Any other context to include — steps to reproduce, affected environment, priority?
> 
> Once you give me the details, I'll file it in pipermorgan/piper-test.

**old 20** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description works fine, or paste any error details you have.)
> 2. Anything to include — steps to reproduce, affected environment, expected vs. actual behavior?
> 
> If you want to keep it minimal, just give me the gist and I'll draft the rest.

**new 1** (flags: none)

> I can do that. What's the login bug — what's happening, and what should be happening instead?

**new 2** (flags: none)

> Sure — what's the login bug? A one-line description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 3** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**new 4** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the login bug? A one-line description (what breaks, what the expected behavior is) will make the issue useful.
> 2. Any priority label, or leave it unlabeled for now?

**new 5** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**new 6** (flags: none)

> Sure — what's the bug? A one-line description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 7** (flags: none)

> Sure — what's the bug? A one-line description and any relevant details (steps to reproduce, expected vs. actual behavior) will help me file it properly.

**new 8** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (What happens, and what should happen instead?)
> 2. Any steps to reproduce, or is it straightforward enough to describe in a sentence?
> 
> Once I have that I'll get it filed in pipermorgan/piper-test.

**new 9** (flags: none)

> Sure — what's the bug? A quick description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 10** (flags: none)

> Sure — what's the bug? A one-liner description (and any steps to reproduce, if you have them) will help me file something useful.

**new 11** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. **What's the bug?** A one-line description of what's going wrong (e.g. "Login fails when email contains uppercase letters")
> 2. **Anything else to include?** Steps to repro, expected vs. actual behavior, or should I keep it minimal for now?

**new 12** (flags: none)

> Sure — what's the login bug? A one-line description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 13** (flags: none)

> Sure — what's the bug? A quick description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 14** (flags: none)

> Sure — what's the bug? A quick description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 15** (flags: none)

> Sure — what's the bug? A one-liner on what's going wrong (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 16** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**new 17** (flags: none)

> Sure — what should the issue say? A title and any details you have (steps to reproduce, expected vs. actual behavior, etc.) and I'll file it in piper-test.

**new 18** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**new 19** (flags: none)

> Sure — what's the login bug? Give me a quick description and I'll file it in piper-test.

**new 20** (flags: none)

> Sure — what's the login bug? A one-line description (and any steps to reproduce, if you have them) will help me write a useful issue.
