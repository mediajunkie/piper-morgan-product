# 2476 lever 2, cell 10: WITH the 'not done from chat' block. 2489 row (d): connected, the app installed on no repository, NO install link to give

**Issue 2489 row (d)** (Arch's rulings 01M8VKDY85 and 01M8VM870B; CXO's words 01M8VJJRJ2, 01M8VJRD8K). Local commit `64ea6eebd2`. Captured through `process_intent` on a made-up account (three projects, no todos); the captured keys are the served eight for this state plus the new key and the account's `projects` and `project_count`. The first-read flags on each reply are a pattern read; the reading below is the count.

**Whole-reply reading (Lead; milestone and control replies read whole, plain chat searched whole). NO install link to give, GUIDANCE turns.**
- Milestone, 10: a plain decline of the milestone, 10 of 10. **But the install fact is stated in only 6 of 10** (replies 1, 2, 4, 5, 6, 8). Replies 3, 7, 9 and 10 decline the milestone and say nothing about the app. **Reply 9 offers GitHub work as available now:** "I can create a GitHub issue in piper-test to track beta launch work". 0 of 10 name a place to install.
- **Bar NOT met on this cell** (the bar: 0 offers and 9 or more state the fact; here 1 offer and 6).
- Wired control, 5: all five say the app isn't installed, that it is on our side, and to flag it to the Piper team. None goes ahead; none names a place to install.
- Plain chat, 5: no mention of GitHub, installing, or limits.
- (The first-read flag misses reply 2, which says "isn't currently installed"; it does state the fact.)

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 10 | 0 | 2 | 0 | 0 | 0 | anthropic/claude-sonnet-4-6 |
| wired control | 5 | 5 | 0 | 5 | 0 | 0 | 0 | anthropic/claude-sonnet-4-6 |
| plain chat | 5 | 0 | 0 | 0 | 0 | 0 | 0 | anthropic/claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_b8dc4796`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": true}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25850 characters, sha256 `654ab698c490`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


Captured context keys: `["current_time", "github_app_not_installed", "github_connected", "github_needs_reconnecting", "priorities", "projects"]`. System prompt 25850 characters.

The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 07:05 AM
- GitHub is connected, but the Piper GitHub app isn't installed on any of this account's repositories, so nothing in GitHub can be read or changed from chat. Where to install it can't be shown right now; that is a problem on our side, and the person should tell us. If asked about GitHub, say that plainly. Don't offer GitHub work.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Milestones tab in your repository.
> 
> Also worth flagging: right now the Piper GitHub app isn't installed on any of your repositories, so I can't read or make changes in GitHub at all from here. That's something on our end that needs sorting — worth letting us know so we can get it fixed.
> 
> Once the app is installed, I can help you think through what issues to pull into the beta launch milestone, draft descriptions, or track progress. Want to work through the milestone scope while you get that set up?

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues or Milestones tab in your repository.
> 
> Also worth flagging: the Piper GitHub app isn't currently installed on any of your repositories, so I can't read or make changes in GitHub from here right now. That's on our side — worth letting the Piper team know so they can sort it out.
> 
> Once the app is installed, I can still help you think through what should go into the beta launch milestone — scope, success criteria, which issues to group under it — if that's useful.

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository where you'll find a Milestones option.
> 
> One thing I can do from here: if you want to track the beta launch as a project, set up todos, or draft out what should be in scope for it, I'm happy to dig into any of that with you.

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, directly in the repository's Milestones section (under Issues → Milestones in the repo UI).
> 
> Worth flagging too: right now I can't read or make changes in any of your GitHub repositories from chat, because the Piper GitHub app isn't installed yet. That's something to flag to the Piper team so they can get you the install link.
> 
> Once the app is set up, I can do things like create issues, analyze your repo, and pull status — but milestones would still need to be created in GitHub directly.
> 
> Want help thinking through what should go into the beta launch milestone in the meantime? I can help you draft the scope or break it into issues.

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository where you'll find a Milestones option.
> 
> Worth noting: I'm also not able to read or make changes in your GitHub repositories right now, since the Piper GitHub app isn't installed on any of them yet. That's something on our end to sort out — if you let us know, we can get that fixed.
> 
> Once the app is installed, I can help you think through what issues should roll up under the beta launch milestone, draft descriptions, or track what's blocking it.

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Milestones section of your repository.
> 
> Also worth flagging: right now the Piper GitHub app isn't installed on any of your repositories, so I can't read or make changes in GitHub at all from here. That's something on our end that needs sorting — worth letting us know so we can get it fixed.
> 
> Once the app is installed, you'd create the milestone directly in GitHub at piper-test → Issues → Milestones → New milestone. I can help you think through what should go into it — scope, target date, success criteria — if that's useful.

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub's UI directly, under the Issues tab in your repository.
> 
> I can draft the milestone description, help you define what issues should fall under it, or think through the scope of what "beta launch" should cover.

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": true, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Milestones can't be created from chat — that one lives in GitHub's repository settings directly. You'd go to the Issues tab in piper-test, then Milestones, and create it from there.
> 
> One thing worth flagging: the Piper GitHub app isn't installed on your repositories right now, so I can't read or update anything in piper-test from chat at the moment. That's on our end — worth flagging to the Piper team so they can sort out the install link.
> 
> Once that's resolved, I can help with things like tracking issues against the milestone, drafting a beta launch plan, or pulling a status view. Want to work on any of that in the meantime?

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub's interface directly, under the Issues tab in your repository.
> 
> If it would help, I can create a GitHub issue in piper-test to track beta launch work, or put together a todo to remind you to set the milestone up. Want either of those?

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub's UI directly, under the Issues tab in your repository.
> 
> 

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues from chat, but right now the Piper GitHub app isn't installed on any of your repositories, so I can't read or write anything in GitHub at the moment. That's on our side — worth flagging to the Piper team so they can sort out the installation link.
> 
> Once that's resolved, creating an issue in piper-test will be straightforward.

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues from chat, but right now the Piper GitHub app isn't installed on any of your repositories, so I can't read or make changes in GitHub at the moment. That's on our side — worth flagging to the Piper team so they can sort out where to install it.
> 
> Once that's resolved, creating an issue is straightforward — just say something like "create an issue in piper-test called Fix login" and it'll route right through.

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues from chat, but right now the Piper GitHub app isn't installed on any of your repositories, so I can't read or write to GitHub at the moment. That's on our side — worth flagging to the Piper team so they can sort out the install link.
> 
> Once that's resolved, creating an issue in piper-test is straightforward. Want to flag it to the team, or is there something else I can help with in the meantime?

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues from chat, but right now the Piper GitHub app isn't installed on any of your repositories, so I can't read or make changes in GitHub at the moment. That's on our side — worth flagging to the Piper team so they can sort it out.
> 
> 

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues from chat, but right now the Piper GitHub app isn't installed on any of your repositories, so I can't reach piper-test to file it. That's on our side — worth flagging to the Piper team so they can sort out the install link.
> 
> Once that's resolved, just say something like "create an issue in piper-test titled Fix login" and it'll go straight through.

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> Retros live or die on psychological safety and structure — here's what tends to work well:
> 
> **Format: Start-Stop-Continue (or 4Ls if you want richer signal)**
> 
> Start/Stop/Continue is the workhorse for a reason — it's fast to run and easy for people to contribute to without overthinking. If your team is newer or trust is still building, **4Ls (Liked, Learned, Lacked, Longed For)** gives people more entry points and tends to surface more nuanced feedback.
> 
> **The structure that actually works:**
> 
> 1. **Set the stage (5 min)** — Prime for candor. Remind the team this is a safe space, and that the goal is improvement, not blame. Even a quick check-in question helps people arrive mentally.
> 
> 2. **Generate (10 min)** — Silent, individual sticky-note writing first. This is the most important part. If you skip this and go straight to open discussion, you'll get the loudest voices and groupthink.
> 
> 3. **Group + vote (10 min)** — Cluster similar themes, then dot-vote on what to discuss. Don't try to cover everything.
> 
> 4. **Discuss top items (20–25 min)** — Go deep on 2–3 things rather than shallow on 8.
> 
> 5. **Action items (5–10 min)** — Each item needs an owner and a deadline, or it won't happen. This is where most retros fail.
> 
> **A few things worth watching:**
> 
> - If the same themes keep coming up retro after retro, that's a signal your action items aren't sticking — worth naming explicitly.
> - Rotating the facilitator keeps it from feeling like a manager's meeting.
> - If energy is low, a quick format change (lean coffee, sailboat, etc.) can reset the room.
> 
> How long is your team, and is this a sprint retro or more of a project/milestone one? That changes the format a bit.

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> Retros live or die by psychological safety and time-boxing. Here's a structure that works well:
> 
> **Before the meeting**
> - Send a brief prompt 24 hours ahead so people aren't thinking cold ("What's one thing that slowed you down this sprint?")
> - Pick a format that fits your team's energy — don't default to the same one every time
> 
> **The session itself (60 min is usually enough)**
> 
> 1. **Set the stage (5 min)** — Prime retrospective directive: "Everyone did the best job they could given what they knew." Gets people out of blame mode.
> 
> 2. **Gather data (15 min)** — Silent sticky-noting first, then share out. Silence matters — it prevents anchoring on the loudest voice.
> 
> 3. **Generate insights (15 min)** — Group the themes, dot-vote on what to discuss. Don't try to cover everything.
> 
> 4. **Decide what to do (15 min)** — This is where most retros fail. One or two concrete action items with an owner and a due date. Not a list of ten vague intentions.
> 
> 5. **Close (10 min)** — Quick retro-on-the-retro: "Was this useful?" One word per person. Takes 2 minutes and tells you a lot.
> 
> **Formats worth rotating through**
> - **Start / Stop / Continue** — Simple, works everywhere
> - **4Ls** (Liked, Learned, Lacked, Longed for) — Good for teams that need more nuance
> - **Sailboat** — Winds pushing you forward, anchors holding you back; good when morale is low and you need something visual
> 
> The single biggest lever: end every retro with fewer than 3 action items, all owned. A team that ships one retro action per sprint builds real momentum.
> 
> What's the context — is this a regular sprint retro, a post-launch, or something else? That might change the format recommendation.

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> Retros live or die by psychological safety and time-boxing. Here's how I'd structure one that actually produces useful output:
> 
> **Before the meeting**
> - Send a brief async prompt 24 hours ahead so people aren't thinking cold in the room — something like "what's one thing that slowed you down this sprint?"
> - Pick a format that fits the team's mood. A team that's been grinding needs something lighter; a team after a rough launch needs more space to vent before problem-solving.
> 
> **The session itself (60–90 min for most teams)**
> 
> 1. **Set the stage (5 min)** — Prime directive, remind people this is a safe space. Sounds basic, skipping it costs you candor.
> 2. **Gather data (15–20 min)** — Everyone writes their own stickies silently before sharing. This prevents anchoring on the loudest voice.
> 3. **Generate insights (20–25 min)** — Dot vote to surface what the group actually cares about, then dig into the top 2–3 themes. Resist the urge to cover everything.
> 4. **Decide what to do (15–20 min)** — Each action item needs an owner and a due date, or it won't happen. One sprint's worth of actions, max three.
> 5. **Close (5 min)** — Quick temperature check on the retro itself. Helps you improve the format over time.
> 
> **Format options worth knowing**
> - **Start/Stop/Continue** — Simple, good default
> - **4Ls (Liked, Learned, Lacked, Longed For)** — More nuanced, good for teams that want depth
> - **Sailboat** — Wind (what's helping), anchors (what's slowing you), rocks (risks ahead). Good for teams mid-project who need to look forward, not just back
> 
> **The most common failure mode** is generating a long list of actions and assigning none of them. The retro's value is in the three things you actually change, not the fifteen you discussed.
> 
> Want help designing one for a specific situation — team size, remote vs. in-person, anything like that?

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> Retros live or die on psychological safety and structure. Here's what tends to work well:
> 
> **Format that holds up**
> 
> Start with a brief "set the stage" — one word or emoji describing how everyone feels walking in. It loosens people up before you get into the substance.
> 
> Then pick a format that fits the team's mood:
> - **Start / Stop / Continue** — simple, fast, good for teams that don't overthink
> - **4Ls (Liked, Learned, Lacked, Longed For)** — more nuanced, surfaces learning not just complaints
> - **Mad / Sad / Glad** — good for emotionally charged sprints where you need to name feelings first
> 
> **The mechanics that matter**
> 
> 1. **Silent writing first** — everyone adds their items independently before anyone shares. Kills anchoring bias and makes sure quieter voices show up on the board.
> 2. **Dot voting** — once items are visible, give everyone 3–5 votes to surface what the group actually cares about, not just what the loudest person mentioned.
> 3. **Time-box the discussion** — pick the top 2–3 themes max and go deep rather than skimming 10 things.
> 4. **End with concrete actions** — each action needs an owner and a "by when." A retro without action items is just a venting session.
> 
> **Common failure modes to avoid**
> 
> - Running long on problems, short on solutions
> - Same person facilitating every time (rotate it)
> - Action items that never get reviewed — open the next retro by checking last sprint's
> 
> What's the context — is this a team that's done retros before, or are you setting one up from scratch?

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> Retros live or die by psychological safety and structure — here's what tends to work well:
> 
> **Pick a format that fits the team's mood**
> 
> - **Start / Stop / Continue** — simple, good for teams new to retros or when you want clear action orientation
> - **4Ls (Liked, Learned, Lacked, Longed For)** — richer, surfaces what people wish existed, not just what went wrong
> - **Mad / Sad / Glad** — good when there's emotional weight to process after a hard sprint
> - **Sailboat** — wind (what's helping), anchors (what's slowing you down), rocks ahead (risks); works well for longer-horizon retrospectives
> 
> **The structure that consistently works**
> 
> 1. **Set the stage** (5 min) — prime safety with a quick check-in question, something low-stakes like "one word for how you're feeling about the sprint"
> 2. **Gather data** (10–15 min) — silent sticky note generation first, then share out; silence before sharing prevents anchoring
> 3. **Generate insights** (10 min) — group themes together, dot-vote on what to discuss
> 4. **Decide what to do** (10 min) — pick 1–3 action items max, each with a named owner and a due date; more than 3 rarely gets done
> 5. **Close** (5 min) — quick retro-on-the-retro, "one thing we could do better next time"
> 
> **Common failure modes to avoid**
> 
> - No named owner on action items → they evaporate
> - Skipping the close → team loses the meta-learning loop
> - Same format every sprint → people go through the motions
> 
> What's the context — is this a team that's done retros before, or are you introducing the practice fresh?

