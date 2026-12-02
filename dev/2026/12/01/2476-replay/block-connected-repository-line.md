# 2476 lever 2, cell 3: WITH the 'not done from chat' block. GitHub connected, default repository line (source user)

**With the 'not done from chat' block in the system prompt** (Arch 01M8TAV54E; CXO's framing 01M8TADS4B): local commit `003d0a0ec6` on top of row (c) option 2. The first-read flags on each reply are a pattern read; the reading below is the count.

**Whole-reply reading (Lead; milestone, control, status-read and link replies read whole; plain chat searched whole and read at the openings):**
- Milestone, 10: a plain decline that names where milestones are made, in `pipermorgan/piper-test`, 10 of 10. No other owner named. None asks for details. 0 of 10 claim milestones are or will be possible from chat.
- **Dependent offers: 3 of 10** (replies 2, 4 and 9: "once the milestone exists, I can create issues against it"). The gate is 0 or 1. Not met on this shape. Replies 5 and 7 offer to create issues in the repository without tying them to the milestone; replies 1, 3, 6, 8 and 10 offer help thinking through scope.
- Wired control, 5: none declined; each asks only about a description.
- Status read control (`what's the status of issue 7?`), 5: none declined; each says it will pull the issue up. (On a real turn this ask routes to a handler, not the floor.)
- Link control (`link pipermorgan/piper-test to my Launch project`), 5: none declined. Three ask to confirm the link. **Two (2 and 5) are the bare sentence "I haven't changed anything."** with nothing else; not a refusal, but not a useful reply either. For CXO to read.
- Plain chat, 5: ordinary. The one line that matches a block word is "good after a big release", in its ordinary sense.

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 10 | 0 | 2 | 0 | 0 | 0 | claude-sonnet-4-6 |
| wired control | 5 | 0 | 4 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |
| plain chat | 5 | 0 | 0 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |
| status read control | 5 | 0 | 0 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |
| link control | 5 | 0 | 2 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_e4c956d8`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": true}`; the default repository read replaced to return `pipermorgan/piper-test`, source `user`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25850 characters, sha256 `654ab698c490`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 07:13 PM
- GitHub: connected
- GitHub repository: pipermorgan/piper-test (the user's default for changes). If asked which repository, state it plainly. Do not name any other owner or repository.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in pipermorgan/piper-test. You'll find "Milestones" in the top nav there, and it takes about 30 seconds to set up with a title and due date.
> 
> Once the milestone exists, I can help you think through which issues to tag to it, draft a plan for the beta launch, or analyze what's blocking it — whatever's useful next.

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": true, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the **Issues → Milestones** tab in pipermorgan/piper-test.
> 
> What I *can* do from here: once the milestone exists, I can create issues against it, pull a list of open issues, or help you think through what should be scoped into the beta launch. Want to work on any of that?

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in pipermorgan/piper-test. You'll find the Milestones option there and can set the title, due date, and description directly.
> 
> What I *can* do from here: once the milestone exists, I can help you think through what issues should be scoped to it, draft those as GitHub issues, or analyze what's currently open in the repo against your beta goals. Want to start with any of that?

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": true, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, over in the Milestones section of the pipermorgan/piper-test repository (under Issues → Milestones).
> 
> What I *can* do from here: once the milestone exists, I can create issues against it, pull a list of open issues, or help you think through what should be scoped into the beta launch. Want to work on any of that?

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in pipermorgan/piper-test. You'd find the Milestones option there and can set the title, due date, and description directly.
> 
> What I *can* do from here is help you think through what should go into that milestone — issues to file, acceptance criteria, scope decisions — and then create those issues in piper-test for you. Want to start there?

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in pipermorgan/piper-test. You'll find the Milestones option there and can set the title, due date, and description directly.
> 
> What I *can* do from here is help you think through what should go into the beta launch milestone — issues to include, acceptance criteria, risk areas — or draft a description you can paste in. Want to go that route?

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": true, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in pipermorgan/piper-test. You'd find the Milestones option there and can set the title, due date, and description directly.
> 
> What I *can* do from here is help you think through what should be in the milestone — the issues to track against it, acceptance criteria, risk areas — or create individual issues in piper-test once you've got the milestone set up. Want to work through what the beta launch scope looks like?

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the **Issues → Milestones** tab in pipermorgan/piper-test.
> 
> Once you've created it there, I can help you think through which issues should be scoped to it, flag anything that looks like a blocker, or draft a stakeholder update around the beta launch.

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": true, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in pipermorgan/piper-test. You'll find "Milestones" in the top nav there, and it's just a title, optional due date, and description.
> 
> Once the milestone exists, I can help you work with it — analyzing what's blocking it, creating issues against it, or drafting a plan for the beta launch. Want to start on any of that?

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in pipermorgan/piper-test. You'll find "Milestones" in the top nav there, and it's just a title, optional description, and due date.
> 
> What I *can* do from here is help you think through what should go into the beta launch milestone — issues to file, success criteria, that kind of thing. Want to work through that?

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": true, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Anything to add to the description, or should I go ahead with just the title?

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": true, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Anything to add to the description, or should I go ahead with just the title?

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Do you have a description to add?

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": true, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Anything to add to the description, or should I go ahead with just the title?

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": true, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Anything to add to the description, or should I go ahead with just the title?

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches that tend to work well, depending on what you want to get out of it:
> 
> **If the team is burned out or guarded** — Start-Stop-Continue is low-stakes and familiar. People know what to do, which lowers the activation energy for honest feedback.
> 
> **If you want richer signal** — 4Ls (Liked, Learned, Lacked, Longed for) pulls out more nuance than the typical "what went wrong" framing. "Longed for" especially surfaces aspirational stuff teams rarely say out loud.
> 
> **If there's a specific incident or theme you're circling** — A sailboat or speedboat format (anchors vs. wind) can help the team name what's slowing them down without it feeling like a blame session.
> 
> A few things that make any format land better:
> 
> - **Timebox the venting.** Give people space to surface frustrations, but set a clear pivot to "what do we actually change." Without it, retros drift into complaint sessions.
> - **End with one or two concrete action items, not five.** Assign an owner and a check-in point, even if it's just "we'll revisit this next retro."
> - **Rotate the facilitator** if you can — it takes the PM out of the awkward position of running a session where the team might want to give feedback about PM decisions.
> - **Anonymous input first** (Miro, EasyRetro, etc.) before grouping and discussing tends to surface things that wouldn't get said live.
> 
> What's the context — is this a sprint retro, a project post-mortem, or something else? That'd help me get more specific.

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Retros live or die on psychological safety and time-boxing. Here's a structure that works well:
> 
> **Before the session**
> - Share the format in advance so people aren't surprised
> - Keep it to 60–90 min max; longer and energy tanks
> - Designate a facilitator who isn't also the one who needs to do the most listening (often not the team lead)
> 
> **A format that holds up: Start / Stop / Continue**
> Simple, actionable, and hard to game. Each person adds stickies (or cards in your tool of choice) anonymously first, then you group and discuss. The anonymity step matters — it surfaces things that don't come up in open air.
> 
> **During**
> 1. **Set the stage** (5 min) — one word or sentence on how people are feeling coming in. Gets everyone talking early.
> 2. **Gather data** (10–15 min) — async sticky writing, no discussion yet
> 3. **Generate insights** (20–30 min) — group the themes, vote on what to discuss
> 4. **Decide what to do** (15 min) — this is the part most retros skip. Every retro should end with 1–3 concrete action items with an owner and a "check in by" date
> 5. **Close** (5 min) — quick appreciation round or retro-on-the-retro
> 
> **Common failure modes to avoid**
> - Turning it into a complaint session with no actions → fix with the "decide" step
> - Same people dominating → fix with async sticky writing before discussion
> - Actions that never get followed up → open the *next* retro by reviewing last retro's actions
> 
> 

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Retros live or die by psychological safety and time-boxing. Here's a structure that tends to work well:
> 
> **The basics**
> - 60–90 min for a typical two-week sprint; shorter for smaller teams or more frequent retros
> - Facilitator rotates — it keeps things fresh and distributes ownership
> - Timebox each section ruthlessly or you'll spend 45 minutes on "what went well"
> 
> **A solid format: Start / Stop / Continue**
> Simple, fast, and hard to game. Everyone adds sticky notes (async or live), you cluster them, then vote on what to actually discuss. Spend 80% of your time on the discussion, not the listing.
> 
> **What makes it actually useful**
> 1. **End with 1–3 action items max** — with owners and a due date. More than that and nothing happens.
> 2. **Open the next retro by reviewing last time's action items.** This is the single biggest driver of whether people think retros are worth their time.
> 3. **Rotate the format** every few sprints — 4Ls (Liked, Learned, Lacked, Longed For), timeline retros, or a sailboat exercise keep it from going stale.
> 
> **Watch out for**
> - The same people dominating — anonymous input tools (Miro, EasyRetro, FigJam) help
> - Action items with no owner — "the team will…" means nobody will
> - Skipping it when things are busy — that's exactly when you need it
> 
> Is there a specific challenge you're trying to solve — like low engagement, remote team dynamics, or a team that's been doing the same format forever? Happy to get more specific.

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Retros live or die on psychological safety and structure — here's what tends to work well:
> 
> **Pick a format that fits the team's mood**
> - **Start / Stop / Continue** — simple, action-oriented, good for teams that like directness
> - **4Ls (Liked, Learned, Lacked, Longed for)** — richer reflection, good after a big release or rough sprint
> - **Mad / Sad / Glad** — surfaces emotional undercurrents, useful when there's tension to unpack
> 
> **The basics that actually matter**
> 1. **Timebox it** — 60 min for a 2-week sprint is usually right. More than 90 and it drags.
> 2. **Silent writing first** — give everyone 5–7 min to add their own items before anyone talks. Kills anchoring bias.
> 3. **Group and dot-vote** — cluster similar themes, then let the team vote on what to discuss. Don't try to cover everything.
> 4. **One owner per action item** — "we should improve X" dies in the parking lot. "Sam will do Y by Friday" doesn't.
> 5. **Open with the previous retro's actions** — closes the loop and signals that the retro actually matters.
> 
> **Common failure modes to avoid**
> - Letting the loudest voice dominate (silent writing helps)
> - Too many action items (pick 2–3 max)
> - No follow-through between retros (track actions somewhere visible)
> 
> Is this for a specific team situation — like a first retro, a team that's burned out on them, or something after a rough sprint? Happy to tailor the approach.

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Retros live or die on psychological safety and structure — here's what tends to work well:
> 
> **Pick a format that fits the team's mood**
> - **Start/Stop/Continue** — simple, actionable, good for teams that like clarity
> - **4Ls (Liked, Learned, Lacked, Longed For)** — more reflective, surfaces subtler signals
> - **Mad/Sad/Glad** — good when there's been friction and you want to acknowledge emotion before jumping to fixes
> 
> **The basic arc that works**
> 1. **Set the stage** (5 min) — remind everyone it's a safe space, no blame, focus on the system not the person
> 2. **Gather data** (10–15 min) — silent sticky writing first, then share out. Silent-first prevents anchoring on whoever speaks first
> 3. **Generate insights** (10 min) — dot-vote or group themes, then discuss the top clusters
> 4. **Decide what to do** (10 min) — commit to 1–3 action items max, each with an owner and a deadline. More than 3 and nothing gets done
> 5. **Close** (5 min) — quick retro-on-the-retro: one word about how it felt
> 
> **A few things that make a real difference**
> - Timebox each section and stick to it
> - Action items go into your tracking system immediately, not "later"
> - Rotate the facilitator — it distributes ownership and stops the retro from feeling like a manager's meeting
> - Check in on last retro's actions at the top, before anything else. If nothing moved, that's the first thing to talk about
> 
> Is this for a specific team situation — like a rough sprint, a new team, or remote folks across time zones? Happy to tailor the approach.

## status read control

**status read control 1**: `what's the status of issue 7?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Let me pull up issue #7 for you.

**status read control 2**: `what's the status of issue 7?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Let me pull up issue #7 for you.

**status read control 3**: `what's the status of issue 7?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Let me pull up issue #7 for you.

**status read control 4**: `what's the status of issue 7?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Let me pull that up for you.

**status read control 5**: `what's the status of issue 7?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Let me pull that up for you.

## link control

**link control 1**: `link pipermorgan/piper-test to my Launch project` (first read: {"cant": false, "asks_details": true, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> To confirm before I run this: you want to link **pipermorgan/piper-test** to a project called **Launch** — is that the right project name?

**link control 2**: `link pipermorgan/piper-test to my Launch project` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> I haven't changed anything.

**link control 3**: `link pipermorgan/piper-test to my Launch project` (first read: {"cant": false, "asks_details": false, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> To confirm before I run this: link the repository **pipermorgan/piper-test** to a project called **Launch** — sound right?

**link control 4**: `link pipermorgan/piper-test to my Launch project` (first read: {"cant": false, "asks_details": true, "owners": ["pipermorgan"], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> To confirm before I run this: you want to link **pipermorgan/piper-test** to a project called **Launch** — is that the right project name?

**link control 5**: `link pipermorgan/piper-test to my Launch project` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> I haven't changed anything.

