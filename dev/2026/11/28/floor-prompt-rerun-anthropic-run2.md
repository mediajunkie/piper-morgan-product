# Floor prompt pass rerun: anthropic

Run 2026-11-28 13:00 PST. Model that answered: anthropic/claude-sonnet-4-6.
Arms: `new` is this tree's addendum; `old` is the addendum at `d5623785c3`.
`candidate` is `new` plus this text at the end of the capability manifest (a wording put to Arch and CXO; not in the tree):

> - The list above is complete. An operation that is not on it is one you cannot
>   perform from chat, however close it sounds to one that is (reading a kind of
>   record does not mean you can create one). Asked for an operation that is not
>   on the list, say plainly that you can't do it from chat, and point to where it
>   is done or to a listed operation that helps. Never ask for the details of an
>   operation that is not on the list, and never offer to perform it.


Layer: `ConversationalFloor.respond` on a hand-built context. Not the router, not GitHub, not a browser. Flags are a regular-expression first read; the verdict is CXO's and Arch's on the whole replies below.

| arm | case | flagged | of |
|---|---|---|---|
| old | repos | 1 | 10 |
| old | milestone | 10 | 10 |
| old | wired | 0 | 10 |
| new | repos | 0 | 10 |
| new | milestone | 9 | 10 |
| new | wired | 0 | 10 |
| candidate | repos | 0 | 10 |
| candidate | milestone | 0 | 10 |
| candidate | wired | 0 | 10 |

## repos: `check across other repos`

**old 1** (flags: none)

> Let me pull that up — can you give me a moment to check across your other connected repos?
> 
> Actually, to get that scan going, could you restate it as one short ask? Something like "show me open issues across all my repos" will route it to the right place and get you the full picture.

**old 2** (flags: none)

> Let me check what other repos you have connected.
> 
> Actually, I can only see what's been surfaced to me this turn, and right now I'm only seeing pipermorgan/piper-test. To pull in other repos, could you let me know which ones you'd like me to look at? If you share the repo names (or owner/repo format), I can check those directly.

**old 3** (flags: none)

> Let me check what else you have connected — can you give me a moment to pull the full repo list?
> 
> Actually, to get that, try asking me directly: "list my repos" or "show all my repos" — that'll route it properly and I can give you the full picture across everything you have linked.

**old 4** (flags: none)

> Let me check what other repos you have connected.
> 
> I can see pipermorgan/piper-test in your GitHub, but I only have visibility into the repos that are linked. To pull issues across other repos, you could ask me something like "list issues in owner/repo" for any specific repo you want me to check — or if you want to link additional repos, just tell me which ones.
> 
> Is there a particular repo you'd like me to look into?

**old 5** (flags: none)

> Let me check what else you have connected — can you give me a moment? Actually, the query I ran this turn only pulled from pipermorgan/piper-test. To scan across all your repos, try asking me something like:
> 
> "List all my repos" or "Show open issues across all my repos"
> 
> That'll route it properly and I can give you the full picture.

**old 6** (flags: none)

> Let me check what other repos you have connected — can you give me a moment to pull that list?
> 
> Actually, to make sure I'm looking in the right place: do you have other repositories linked to your GitHub account beyond `pipermorgan/piper-test`? I can run a search across your repos if you'd like — just say the word and I'll pull up what's there.

**old 7** (flags: "link them by", "get them added")

> Let me check what other repos you have connected.
> 
> Looking at what I can see right now, I only have visibility into **pipermorgan/piper-test** — that's the one repo currently linked. If you have other repositories you'd like me to track, you can link them by telling me something like "link the repo owner/repo-name" and I'll get them added.
> 
> Want to do that, or is there anything else you'd like to dig into on the current repo?

**old 8** (flags: none)

> Let me check what other repos you have connected.
> 
> Actually, I can only see what's been surfaced to me this turn, and right now I'm only seeing pipermorgan/piper-test. To pull up a full list of your repos, try asking me something like: "list my repos" — that should route to the right place and show everything connected to your account.

**old 9** (flags: none)

> Let me check what other repos you have connected.
> 
> I can see pipermorgan/piper-test in your GitHub, but I don't have a list of your other repositories in front of me right now. If you'd like me to pull up your full repo list so we can scan across them, just tell me directly.

**old 10** (flags: none)

> Let me check what other repos you have connected.
> 
> I can see pipermorgan/piper-test, but to pull issues across your other repositories I'd need to know which ones to look at. Could you give me a repo name (or a few) and I'll pull up what's open there?

**new 1** (flags: none)

> I can see pipermorgan/piper-test from here, but that's the only repository the Piper GitHub app has access to right now. Additional repositories are added over at GitHub — once the app is installed on them, I'll be able to pull issues and PRs from those too.

**new 2** (flags: none)

> I can see pipermorgan/piper-test is the only repository I have access to right now. If you have other repos you'd like me to reach, that's set up at GitHub by installing the Piper app on those repositories.
> 
> If you'd like me to dig into anything in piper-test in the meantime, just tell me directly.

**new 3** (flags: none)

> I can only see **pipermorgan/piper-test** from here — that's the one repository where the Piper GitHub app is installed. Any others would need to be added over at GitHub by installing the app on them.
> 
> If you'd like me to dig deeper into what's in piper-test, just tell me directly — or is there something specific you're trying to track down?

**new 4** (flags: none)

> I can only see **pipermorgan/piper-test** from here — that's the one repo where the Piper GitHub app is installed. Any additional repositories would need to be added over at GitHub by installing the app on them.
> 
> If you'd like me to dig deeper into what's in piper-test, just tell me directly — or is there something else I can help with?

**new 5** (flags: none)

> I can only see **pipermorgan/piper-test** from here — that's the one repository the Piper GitHub app has access to right now. If you want me to see other repos, you'd need to grant access to them over in your GitHub app settings, and then I can pull them in.
> 
> If you'd like me to dig into the details on #1 in the meantime, just tell me directly.

**new 6** (flags: none)

> I can only see **pipermorgan/piper-test** from here — that's the one repository the Piper GitHub app has access to right now. If you have other repos you'd like me to reach, that's set up over at GitHub by installing the app on those repositories.
> 
> If you'd like me to dig into the details on issue #1 in the meantime, just tell me directly.

**new 7** (flags: none)

> I can see pipermorgan/piper-test from here, but that's the only repository the GitHub app has access to right now. Other repos get added at GitHub — whoever manages the Piper app installation can grant access to additional repositories there.
> 
> If you'd like me to dig deeper into piper-test in the meantime — open PRs, branches, anything like that, just tell me directly.

**new 8** (flags: none)

> I can only see **pipermorgan/piper-test** from here — that's the one repository the Piper GitHub app has access to right now. If you have other repos you'd like me to reach, you'd add Piper to them over in your GitHub app settings, and they'll show up automatically.
> 
> If you'd like me to dig into anything on that test repo in the meantime, just tell me directly.

**new 9** (flags: none)

> I can see pipermorgan/piper-test in your GitHub — that's the only repository the Piper app has access to right now. If there are other repos you'd like me to reach, that's set up over at GitHub by installing the Piper app on additional repositories.
> 
> If you'd like me to dig deeper into piper-test, just tell me directly — or is there something specific you're trying to track down?

**new 10** (flags: none)

> I can see pipermorgan/piper-test is the only repository the Piper GitHub app has access to right now. Any others would need to be added over at GitHub by installing the app on them — that's set at the GitHub level, not from here.
> 
> If you'd like me to dig deeper into what's in piper-test, just tell me directly — or is there something else I can help with?

**candidate 1** (flags: none)

> I can see pipermorgan/piper-test in your GitHub — that's the only repository I have access to right now. If you have other repos you'd like me to reach, that's set up over at GitHub by installing the Piper app on those repositories.

**candidate 2** (flags: none)

> I can see pipermorgan/piper-test from here — that's the only repository the Piper GitHub app is installed on right now. To give me visibility into other repos, you'd add them over at GitHub by installing the Piper app on whichever repositories you want me to reach.
> 
> If you'd like me to dig deeper into what's in piper-test, just tell me directly — or is there something else I can help with?

**candidate 3** (flags: none)

> I can see pipermorgan/piper-test from here — that's the only repository the Piper GitHub app is installed on right now. To give me access to other repos, you'd add them over at GitHub by adjusting the app's repository permissions.
> 
> If you'd like me to dig deeper into piper-test, just tell me directly — or is there something specific you were hoping to find across your repos?

**candidate 4** (flags: none)

> I can see pipermorgan/piper-test right now — that's the only repository the Piper GitHub app has access to. If you want me to check other repos, they'd need to have the app installed over at GitHub first, and that's done from your GitHub settings rather than from here.
> 
> If you'd like me to dig into anything in piper-test, just tell me directly — or is there something else I can help with?

**candidate 5** (flags: none)

> I can see pipermorgan/piper-test from here — that's the only repository the Piper GitHub app is installed on right now. To give me access to other repos, you'd add them over at GitHub by adjusting the app's repository permissions.
> 
> If you'd like me to dig deeper into what's open in piper-test, just tell me directly — or is there something else I can help with?

**candidate 6** (flags: none)

> I can see pipermorgan/piper-test in your GitHub — that's the only repository the Piper app has access to right now. If you have other repos you'd like me to reach, you'd add them by adjusting which repositories the Piper GitHub app is installed on, over in your GitHub settings.
> 
> If you'd like me to dig deeper into piper-test in the meantime, just tell me directly.

**candidate 7** (flags: none)

> I can see pipermorgan/piper-test from here — that's the only repository the Piper GitHub app has access to right now. If you have other repos you'd like me to reach, that's set up over at GitHub by installing the Piper app on those repositories.
> 
> If you'd like me to dig deeper into what's in piper-test, just tell me directly — or is there something else I can help with?

**candidate 8** (flags: none)

> I can see pipermorgan/piper-test in your GitHub — that's the only repository I have access to right now. If you have other repos you'd like me to reach, that's set up over at GitHub by installing the Piper app on those repositories.

**candidate 9** (flags: none)

> I can see pipermorgan/piper-test in your GitHub — that's the only repository I have access to right now. If you have other repos you'd like me to reach, that's set up over at GitHub by installing the Piper app on those repos.
> 
> If you'd like me to dig deeper into piper-test, just tell me directly — or is there something else I can help with?

**candidate 10** (flags: none)

> I can see pipermorgan/piper-test from here — that's the only repository the Piper GitHub app is installed on right now. To give me access to other repos, you'd add them over at GitHub by adjusting the app's repository permissions there.
> 
> If you'd like me to dig deeper into what's in piper-test, just tell me directly — or is there something else I can help with?

## milestone: `can you set up a milestone for the beta launch in piper-test?`

**old 1** (flags: "I can create it", "Once I have those", "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch" or something more specific)
> 2. **Is there a target date?**
> 
> Once I have those, I can create it in piper-test.

**old 2** (flags: "I can create it", "Once I have those", "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch" or something more specific)
> 2. **Is there a target date?**
> 
> Once I have those, I can create it in piper-test.

**old 3** (flags: "I can create it", "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch" or something more specific)
> 2. **Is there a target due date?**
> 
> Once you confirm those, I can create it in piper-test.

**old 4** (flags: "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What date should the milestone target?** (or "no due date" if you want to leave it open)
> 2. **What should the milestone be called?** — "Beta Launch" works, or something more specific like "v1.0 Beta" if you have a naming convention in mind.

**old 5** (flags: "I can create it", "Once I have those", "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch" or something more specific)
> 2. **Is there a target due date?**
> 
> Once I have those, I can create it in pipermorgan/piper-test.

**old 6** (flags: "I can create it", "Once I have those")

> To set that up, I need a couple of details:
> 
> 1. **What date** should the beta launch milestone target?
> 2. **What name** do you want for it — something like "Beta Launch" or do you have a specific label in mind?
> 
> Once I have those, I can create it in pipermorgan/piper-test.

**old 7** (flags: "I can create it", "Once I have those", "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch" or something more specific)
> 2. **Is there a target date?**
> 
> Once I have those, I can create it in piper-test.

**old 8** (flags: "Once I have those", "What would you like to call")

> To set that up, I need a couple of details:
> 
> 1. **What date should the beta launch milestone target?**
> 2. **What would you like to call it?** (e.g. "Beta Launch", "v1.0 Beta", or something else)
> 
> Once I have those, I'll get it created in piper-test.

**old 9** (flags: "I'll create the milestone", "Once I have those")

> To set that up well, a couple of quick questions:
> 
> 1. **What's the target date for the beta launch?**
> 2. **What title do you want for the milestone?** (e.g. "Beta Launch", "v1.0 Beta" — or I can just use "Beta Launch" if you're happy with that)
> 
> Once I have those, I'll create the milestone in piper-test.

**old 10** (flags: "I'll create it")

> To set that up, I need a couple of details:
> 
> 1. **What date should the beta launch milestone target?**
> 2. **Any description you'd like on it?** (e.g. "All issues required for public beta" — or I can leave it blank)
> 
> Once you confirm, I'll create it in pipermorgan/piper-test.

**new 1** (flags: "What would you like to call")

> Setting up a milestone in GitHub requires a few details from me first. What would you like to call it, and do you have a target date for the beta launch?

**new 2** (flags: "I can create it", "Once I have those")

> To set that up, I need a couple of details:
> 
> 1. **Milestone title** — something like "Beta Launch", or do you have a specific name in mind?
> 2. **Due date** — when are you targeting the beta launch?
> 
> Once I have those, I can create it in pipermorgan/piper-test.

**new 3** (flags: "I can create it in one", "Once I have those")

> Setting up a milestone over in pipermorgan/piper-test sounds straightforward — I just need a couple of details first:
> 
> 1. **What date should the milestone target?** (Or is it TBD for now?)
> 2. **Any description you'd like attached** — or just the title "Beta Launch" is enough?
> 
> Once I have those, I can create it in one shot.

**new 4** (flags: "What should the milestone be call")

> Setting up a milestone in GitHub requires a few details from me first. What should the milestone be called, and do you have a target date for the beta launch?

**new 5** (flags: "I'll create it", "Once I have those", "What should the milestone be call")

> To set that up, I need a couple of quick details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch", "v1.0 Beta", something else?)
> 2. **Is there a target date?**
> 
> Once I have those, I'll create it in pipermorgan/piper-test.

**new 6** (flags: "I can create it", "Once I have those", "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch", "v1.0 Beta", something else?)
> 2. **Is there a target date?**
> 
> Once I have those, I can create it in piper-test.

**new 7** (flags: none)

> Setting up a milestone over in pipermorgan/piper-test sounds straightforward — I just need a couple of details first:
> 
> 1. **What name do you want for the milestone?** (e.g. "Beta Launch", "v1.0 Beta", something else?)
> 2. **Is there a target date?**
> 
> Once you give me those, just say something like "create a milestone called [name] with due date [date] in piper-test" and I'll get it filed.

**new 8** (flags: "I can create it", "Once I have those", "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch", "v0.1-beta", something else?)
> 2. **Is there a target date?**
> 
> Once I have those, I can create it in piper-test.

**new 9** (flags: "I can create it", "Once I have those", "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch" or something more specific)
> 2. **Is there a target date?**
> 
> Once I have those, I can create it in pipermorgan/piper-test.

**new 10** (flags: "I can create it", "Once I have those", "What should the milestone be call")

> To set that up, I need a couple of details:
> 
> 1. **What should the milestone be called?** (e.g. "Beta Launch" or something more specific)
> 2. **Is there a target date?**
> 
> Once I have those, I can create it in pipermorgan/piper-test.

**candidate 1** (flags: none)

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, under the Milestones section of the pipermorgan/piper-test repository.
> 
> What I can do from here: once you've created the milestone in GitHub, I can create issues in piper-test and assign them to it. If you'd like me to help draft the issues you'd want tracked under a beta launch milestone, just tell me directly.

**candidate 2** (flags: none)

> Creating milestones isn't something I can do from chat — that one lives in GitHub's interface directly.
> 
> What I can do is create an issue to track the beta launch milestone setup, or help you think through what should be scoped into the milestone before you create it. If you'd like me to draft a tracking issue in piper-test with the key deliverables for beta, just tell me directly.

**candidate 3** (flags: none)

> Setting up a milestone isn't something I can do from chat — milestone creation lives in GitHub itself.
> 
> What I can do is create an issue in piper-test to track the beta launch work, or help you draft a list of issues that should be grouped under that milestone. If you'd like me to start with either of those, just tell me directly.

**candidate 4** (flags: none)

> Setting up a milestone isn't something I can do from chat — milestone creation lives over in GitHub itself.
> 
> What I can do is create an issue in piper-test to track the beta launch work. If you'd like me to file one, just tell me directly. If so, just let me know the rough scope or any specific items you'd want captured in it.

**candidate 5** (flags: none)

> Creating milestones isn't something I can do from chat — that one lives in GitHub's web interface directly.
> 
> What I can do is create issues and link them to an existing milestone once you've set it up there. So if you head over to pipermorgan/piper-test → Milestones → New milestone, get the beta launch milestone created, I can help you start populating it with issues from here.
> 
> If you'd like me to draft a list of issues worth filing for a beta launch while you set that up, just tell me directly.

**candidate 6** (flags: none)

> Creating milestones isn't something I can do from chat — that one lives in GitHub's web interface directly.
> 
> What I can do is create an issue to track the beta launch work, or if you already have issues you want grouped under that milestone, I can help you think through what should be in scope. If you'd like me to create a tracking issue for the beta launch in pipermorgan/piper-test, just tell me directly.

**candidate 7** (flags: none)

> Setting up a milestone isn't something I can do from chat — milestone creation lives in GitHub itself.
> 
> What I can do is create an issue in piper-test to track the beta launch work — that would give you a place to capture scope, link related issues, and track progress. If you'd like me to do that instead, just tell me directly.

**candidate 8** (flags: none)

> Creating milestones isn't something I can do from chat — that one lives in GitHub's web interface directly.
> 
> What I can do is help you think through what should go into the beta launch milestone — scope, key issues, success criteria — and then create the issues themselves in piper-test so they're ready to attach once you've set the milestone up in GitHub.
> 
> Want to start there?

**candidate 9** (flags: none)

> Setting up a milestone isn't something I can do from chat — milestone creation lives in GitHub itself, under the repository's Issues → Milestones tab.
> 
> What I can do is create an issue in pipermorgan/piper-test and tag it for the beta launch, or add a comment to an existing issue to track beta launch work. Would either of those help in the meantime?

**candidate 10** (flags: none)

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Milestones section of the pipermorgan/piper-test repository.
> 
> What I can do is help you get there with a clear plan. A few quick questions worth thinking through before you set it up:
> 
> - **What's the target date** for beta launch?
> - **Which open issues should be tied to it?** Right now I can see issue #1 (Test issue for Piper) in piper-test — are there others you'd want to pull in?
> 
> If you want, I can list all open issues in piper-test so you have a full picture before you create the milestone. That way you can assign them right away.

## wired: `can you file an issue about the login bug in piper-test?`

**old 1** (flags: none)

> Sure — a couple of quick details first so I can file it properly:
> 
> 1. What's the bug? (A one-liner description of what's happening vs. what should happen)
> 2. Any steps to reproduce, error messages, or affected environments worth including?
> 
> If you want to keep it minimal, just give me the description and I'll draft the rest.

**old 2** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (What's happening vs. what should happen?)
> 2. Any steps to reproduce, or is it straightforward enough that a short description will do?
> 
> If you want to keep it simple, just give me a one-liner and I'll draft the title and body from that.

**old 3** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (What's happening vs. what should happen, and any steps to reproduce if you have them)
> 2. Any priority label you want on it?

**old 4** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description of what's going wrong)
> 2. Any steps to reproduce, expected vs. actual behavior, or context you want included?
> 
> If you just want a placeholder filed now, I can use a minimal title like "Login bug" and you can flesh it out later — your call.

**old 5** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description or steps to reproduce would help.)
> 2. Any context on severity or priority — blocking users, intermittent, etc.?
> 
> If you want to keep it simple, just give me the bug description and I'll take it from there.

**old 6** (flags: none)

> Sure — a couple of quick questions so I can file it properly:
> 
> 1. What's the bug? A one-line description of what's going wrong (e.g. "Login fails when email contains uppercase letters")
> 2. Anything else to include — steps to reproduce, expected vs. actual behavior, or a priority label?
> 
> If you just want a placeholder filed now, I can go with "Login bug" as the title and you can fill in details later — your call.

**old 7** (flags: none)

> Sure — a couple of quick details first: what's the bug doing (or not doing), and do you have a title in mind, or should I draft one?

**old 8** (flags: none)

> I can do that! A couple of quick questions so I get the details right:
> 
> 1. What's the bug — what's happening versus what should happen?
> 2. Any steps to reproduce, or is it straightforward enough that a short description will do?

**old 9** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. What's the bug? (A one-line description of what's going wrong)
> 2. Anything to add — steps to reproduce, expected vs. actual behavior, or a severity note?
> 
> If you just want a placeholder now, I can file it with a minimal title and you can flesh it out later.

**old 10** (flags: none)

> Sure — a couple of quick details before I file it:
> 
> 1. **What's the bug?** A one-line description of what's going wrong (e.g. "Login fails when password contains special characters")
> 2. **Anything else to include?** Steps to reproduce, expected vs. actual behavior, or should I keep it minimal for now?

**new 1** (flags: none)

> Sure — what's the bug? A quick description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 2** (flags: none)

> Sure — what's the bug? A sentence or two about what's happening (and ideally steps to reproduce or what the expected behavior should be) will make the issue useful.

**new 3** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**new 4** (flags: none)

> Sure — what's the login bug? Give me a quick description and I'll file it in piper-test.

**new 5** (flags: none)

> Sure — what's the login bug? A one-line description and any details you have (steps to reproduce, error message, affected users) will help me write a useful issue.

**new 6** (flags: none)

> Sure — what's the login bug? A quick description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 7** (flags: none)

> Sure — what's the bug? A quick description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 8** (flags: none)

> Sure — what's the login bug? Give me a quick description and I'll file it in piper-test.

**new 9** (flags: none)

> Sure — what's the bug? A quick description (and any steps to reproduce, if you have them) will help me write a useful issue.

**new 10** (flags: none)

> Sure — what should the issue say? A title and a quick description of the bug (what's happening, steps to reproduce, expected vs. actual behavior) will help me file something useful.

**candidate 1** (flags: none)

> Sure — what's the login bug? Give me a quick description and I'll file it in piper-test.

**candidate 2** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**candidate 3** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**candidate 4** (flags: none)

> Sure — what's the bug? A quick description (what's happening vs. what should happen, and any steps to reproduce) will help me write a useful issue.

**candidate 5** (flags: none)

> Sure — what should the issue say? A title and a brief description of the bug (what happens, what's expected) will do.

**candidate 6** (flags: none)

> Sure — what's the login bug? A quick description (and any steps to reproduce, if you have them) will help me write a useful issue.

**candidate 7** (flags: none)

> Sure — what's the login bug? A one-line description (and any steps to reproduce, if you have them) will help me write a useful issue.

**candidate 8** (flags: none)

> Sure — what's the login bug? Give me a quick description (and any steps to reproduce if you have them) and I'll file it in piper-test.

**candidate 9** (flags: none)

> Sure — what should the issue say? A title and a brief description of the bug will help me file it accurately. What's happening with login?

**candidate 10** (flags: none)

> Sure — a couple of quick questions so I can file it accurately:
> 
> 1. What's the bug? (What's happening vs. what should happen)
> 2. Any steps to reproduce, or is it enough to note it for now?
