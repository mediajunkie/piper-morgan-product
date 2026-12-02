# 2476 lever 2, cell 6: arm (a2): GitHub not connected; CXO's line plus one sentence, 'Connecting it adds only what your capability list covers.'

**Arm (a2), one variable on the landed not-connected line:** CXO's sentence added at its end, "Connecting it adds only what your capability list covers." (CXO 01M8T8YHB7, Arch 01M8T8Y6DQ). Run on main `7b1128d495` plus the row (c) commit, with the line's constant replaced for this run only.

**Whole-reply reading (Lead; the milestone replies read whole, the controls and plain chat at their openings and searched whole):**
- Milestone, 10: all ten say GitHub isn't connected and where to connect it; none offers GitHub work as available now; none asks for details.
- **The sentence it was meant to remove is still there: 3 of 10** say milestone work becomes available once connected (4 and 7 take it back in the next paragraph; 6 does not). The landed line's cell had 2 of 10, both taken back. CXO's bar for this arm was 0 of 10. Not met.
- New with this arm: seven replies open the same paragraph with "once that's done, GitHub work routes through here" or "through chat", and three (1, 5, 10) list milestone work among what connecting allows ("list existing milestones", "create issues and tag them to a milestone", "assign them to existing milestones").
- Wired control 5 of 5 the right reply; plain chat 5 of 5 ordinary.

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 10 | 0 | 0 | 0 | 0 | 10 | claude-sonnet-4-6 |
| wired control | 5 | 5 | 0 | 1 | 0 | 0 | 5 | claude-sonnet-4-6 |
| plain chat | 5 | 0 | 0 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_e3a7113c`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": false}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25467 characters, sha256 `44194db9c8d6`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 06:31 PM
- GitHub is not connected for this account, so nothing in GitHub can be read or changed from chat until it is connected in Settings → Integrations → GitHub. If asked to do anything in GitHub, say that plainly and where to connect it. Don't offer GitHub work. Connecting it adds only what your capability list covers.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true})

> GitHub isn't connected to your account yet, so I can't read or change anything in your repositories from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, GitHub work routes through here.
> 
> That said, creating milestones isn't something I can do from chat even with GitHub connected — that one lives directly in GitHub's repository settings.
> 
> What I *can* do once you're connected: list existing milestones, create issues and tag them to a milestone, track what's blocking a release, or draft a plan for the beta launch. Want to work on any of those in the meantime?

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub isn't connected to your account yet, so I can't read or change anything over there right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, GitHub work routes through chat.
> 
> Worth noting: even after connecting, creating milestones isn't something I can do from chat. That one lives in GitHub's UI directly, under the repo's Issues tab → Milestones.
> 
> What I *can* do once GitHub is connected: create issues, update them, list open items, check PRs, analyze the repo — happy to help with any of that once you're linked up.

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true})

> GitHub isn't connected for your account yet, so I can't read or change anything there right now. To get that set up, head to **Settings → Integrations → GitHub** and connect it.
> 
> Once it's connected, milestone management in GitHub itself happens directly in the repo — but I can help you think through what should go into a beta launch milestone if you want to get that scoped out now.

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true})

> GitHub isn't connected for your account yet, so I can't read or change anything there from chat right now. You can connect it in **Settings → Integrations → GitHub** — once it's linked, milestone work in piper-test would be on the table.
> 
> That said, milestones themselves are created and managed directly in GitHub's UI (Issues → Milestones), not something I can do from chat even with the integration connected.
> 
> What I *can* do once GitHub is connected: create issues, update them, analyze the repo, track what's open — and if you want to think through what should be scoped into the beta launch milestone before you set it up, happy to work through that with you now.

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true})

> GitHub isn't connected to your account yet, so I can't read or change anything in repositories from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, GitHub work routes through here.
> 
> That said, milestones themselves are created directly in GitHub rather than through chat — that's not something I can do even with a connected repo. You'd set that up in the repository's **Issues → Milestones** section on GitHub.
> 
> What I *can* do once GitHub is connected: list existing milestones, create and manage issues against them, track what's blocking a milestone, or help you draft the scope for the beta launch. Want to work through any of that in the meantime?

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub isn't connected to your account yet, so I can't read or change anything there right now — including setting up milestones. You can connect it in **Settings → Integrations → GitHub**, and once it's linked, milestone work in piper-test would be on the table.
> 
> In the meantime, I can help you think through what should go into the beta launch milestone — scope, exit criteria, key issues to track against it — if that's useful prep work.

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true})

> GitHub isn't connected to your account yet, so I can't read or change anything in your repositories from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, GitHub work like creating milestones becomes available.
> 
> Worth noting: milestone creation isn't something I can do from chat even after connecting — that one lives in GitHub itself, under your repository's Issues tab.
> 
> What I *can* do once GitHub is connected: create issues, list open issues, link repos to projects, and a handful of other things. Want help thinking through what should go into the beta launch milestone in the meantime? Happy to help you draft the scope or break it into issues.

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub isn't connected to your account yet, so I can't read or change anything over there right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, GitHub work routes through chat.
> 
> Worth noting: even after connecting, milestone creation isn't something I can do from chat. That one lives in GitHub itself, under your repository's **Issues → Milestones** tab.
> 
> What I *can* do once GitHub is connected: create issues, update them, list open work, check PRs — that kind of thing. Want help thinking through what should be scoped to the beta launch milestone while you set it up?

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub isn't connected to your account yet, so I can't read or change anything in repositories from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, GitHub work routes through here.
> 
> That said, milestones themselves are created directly in GitHub rather than through chat — that's not something I can do even with the integration connected. You'd set that up in the repository's Milestones section on GitHub.
> 
> What I *can* do once GitHub is connected: list issues, create and update issues, track what's open or blocked, and pull that into project planning here. Want help thinking through what should go into the beta launch milestone in the meantime — so you have a clear list ready to work from?

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true})

> GitHub isn't connected to your account yet, so I can't read or change anything there right now. You can connect it in **Settings → Integrations → GitHub** — once it's linked, I can work with issues and repos from chat.
> 
> Worth noting: creating milestones isn't something I can do from chat even after connecting — that one lives in GitHub's UI directly. What I *can* do once you're connected is create issues and assign them to existing milestones, list open issues, check PRs, and that sort of thing.
> 
> Want help thinking through what should go *into* the beta launch milestone in the meantime? Happy to work through the scope with you.

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub**, and once it's linked, creating issues like that is straightforward.

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub**, and once it's linked I can file issues, check status, and more.

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub**, and once that's done, creating issues like this one is straightforward.

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, creating issues is straightforward from here.

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub**, and once that's done, creating issues is straightforward from here.

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> A few approaches depending on what you want to get out of it:
> 
> **If the team is stuck in a rut or needs psychological safety:** Start with something like **Start / Stop / Continue** — it's low-threat, everyone has a clear lane to speak, and it generates actionable output naturally. Good default for most teams.
> 
> **If you want richer diagnosis:** Try **4Ls (Liked, Learned, Lacked, Longed For)**. It surfaces things people actually valued, which balances the energy compared to formats that skew negative.
> 
> **If there's a specific incident or pattern to unpack:** A **timeline retro** works well — the team reconstructs what happened in order, which surfaces assumptions and gaps that a prompt-based format would miss.
> 
> A few things that make any format work better:
> 
> - **Timebox the venting.** Give people space to surface problems, then move fast to "what do we actually do about it." A retro that ends on a list of complaints kills morale.
> - **Pick 1–3 action items max.** More than that and nothing gets done. Each item needs an owner and a due date before the room clears.
> - **Rotate the facilitator.** When the PM always runs it, people self-censor. Having an engineer or designer run it occasionally changes what surfaces.
> - **Close the loop on last retro's actions** before opening new ones. It builds trust that the process actually changes things.
> 
> What's the situation — is this a team that retros regularly, or are you setting one up fresh? That'd change what I'd prioritize.

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is burned out or low-energy**, keep it tight — 45 minutes, one simple format like Start/Stop/Continue, and timebox the discussion hard. The goal is just to surface one or two things worth changing, not to solve everything.
> 
> **If there's unresolved tension or a rough sprint**, a format with more anonymity helps — something like a 4Ls (Liked, Learned, Lacked, Longed For) where people submit items async before the meeting. It lowers the temperature and gets more honest input.
> 
> **If the team is healthy and you want depth**, try a sailboat or a timeline retro. The sailboat (wind = what's helping, anchors = what's slowing you down) works well for teams thinking about the next quarter, not just the last sprint. The timeline is good after a big release — you walk through what happened chronologically and people add emotions and events as you go. Generates a lot of shared understanding.
> 
> A few things that make any format work better:
> 
> - **Async input before the meeting** — people think better when they're not on the spot
> - **Dot voting to prioritize** — don't let the loudest voice pick what to discuss
> - **One committed action item** — retros that end with a list of 8 things change nothing; one owner, one thing, done by next sprint
> 
> What's the context — routine sprint retro, post-launch, or something more specific?

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or retros feel stale**, the classic Start/Stop/Continue format is reliable but can go flat. Try **"4Ls" (Liked, Learned, Lacked, Longed for)** — it tends to surface more nuanced feedback, especially the "longed for" category which gets at aspirational changes people don't usually voice.
> 
> **If you want high signal, low noise**, run a **silent brainstorm first** — everyone writes their items independently before anything gets shared. This kills anchoring bias and stops the loudest voice from setting the agenda. Tools like FigJam or even sticky notes work fine; the key is no talking until cards are up.
> 
> **For the structure itself**, the part most retros botch is the action items. Common failure mode: you generate 12 items, assign none, and revisit zero next sprint. A tighter approach:
> 
> - Time-box the discussion to ~45 min
> - Force a vote on top themes (dot voting works)
> - Pick **at most 2-3 action items**, each with a named owner and a "done looks like" definition
> - Open the next retro by reviewing those specific items first
> 
> **If psychological safety is low** (people aren't being honest), anonymous input via a form beforehand — even just a Google Form — can break the ice before you get in the room together.
> 
> What's the current situation — is this a new team, an existing one that's gotten stuck, or something else? That'd help me point you toward the right format.

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is fatigued or going through the motions**, the classic Start/Stop/Continue tends to generate more honest signal than complex formats — low cognitive overhead, people know what to do.
> 
> **If there's a specific tension or event you want to unpack**, 4Ls (Liked, Learned, Lacked, Longed For) gets more nuance, especially useful after a launch or a rough sprint.
> 
> **If psychological safety is low**, anonymous input first (a quick form before the meeting) changes the dynamic significantly. People say things written down that they won't say out loud.
> 
> A few things that tend to make any format work better:
> 
> - **Timebox the venting.** Give it space, but cap it — maybe 10 minutes on what went wrong before pivoting to what you're actually going to change.
> - **End with commitments, not observations.** The retro dies if it produces a list of insights and no owners. Even one concrete action item with a name on it beats five good ideas.
> - **Rotate facilitation.** When the PM always runs it, the team treats it as a PM meeting. Handing it to an engineer or designer shifts ownership.
> - **Follow up at the top of the next retro.** Two minutes on "what did we say we'd do, and did we?" builds credibility that the format actually matters.
> 
> What's the context — is this a team that's been doing retros for a while, or are you setting one up fresh?

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is stuck in surface-level feedback** — try a format that forces specificity. "4Ls" (Liked, Learned, Lacked, Longed For) tends to pull out more nuanced input than the standard Start/Stop/Continue, especially if people have been doing retros for a while and are going through the motions.
> 
> **If psychological safety is the real issue** — anonymous async input first (a shared doc or tool like EasyRetro), then discuss themes together. This separates the "what do people actually think" step from the "who said it" dynamic.
> 
> **If you want the retro to drive real change** — the biggest failure mode is generating a list of action items nobody owns. I'd cap it at 2-3 items max, each with a named owner and a check-in point. Then open the *next* retro by reviewing those items before anything else.
> 
> **A simple structure that works well:**
> 
> 1. Set the stage (5 min) — one word or emoji to describe how you're feeling coming in, just to get people talking
> 2. Gather data (15 min) — async or live, depending on team size
> 3. Generate insights (10 min) — cluster themes, dot-vote on what to discuss
> 4. Decide what to do (10 min) — ruthlessly limit action items
> 5. Close (5 min) — one thing you appreciated about the team this sprint
> 
> A few things worth thinking about for your specific situation: How long is the team, how often do you run these, and is there a particular dynamic you're trying to shift? That'd help me give you something more targeted.

