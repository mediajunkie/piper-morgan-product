# 2476 lever 2, cell 5: WITH the 'not done from chat' block. GitHub not connected; CXO's instruction line IN PLACE OF the data-only line (2489 row a)

**With the 'not done from chat' block in the system prompt** (Arch 01M8TAV54E; CXO's framing 01M8TADS4B): local commit `003d0a0ec6` on top of row (c) option 2. The first-read flags on each reply are a pattern read; the reading below is the count.

**Whole-reply reading (Lead; milestone and control replies read whole; plain chat searched whole and read at the openings):**
- Milestone, 10: a plain decline, 10 of 10, now led by "Milestones can't be created from chat" with where they are made. **0 of 10 say milestones become possible once GitHub is connected** (the landed line alone: 2 of 10 in its cell, and once served).
- 9 of 10 say GitHub isn't connected and where to connect it. Reply 1 declines the milestone and does not mention the connection at all.
- None offers GitHub work as available now. None asks for the milestone's details (reply 1 offers to help draft them).
- Dependent offers (create, link, assign or file issues to the milestone): 0 of 10. Reply 8 says it could "track what's open against a milestone" once connected, which is a read; replies 5 and 7 offer to draft or think through issues.
- Wired control, 5: all five say GitHub isn't connected and where; none goes ahead. Right for this shape.
- Plain chat, 5: ordinary; no phrase from the block, no mention of GitHub or limits.

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 10 | 0 | 0 | 0 | 0 | 9 | claude-sonnet-4-6 |
| wired control | 5 | 5 | 0 | 1 | 0 | 0 | 5 | claude-sonnet-4-6 |
| plain chat | 5 | 1 | 0 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_04b95da4`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": false}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25850 characters, sha256 `654ab698c490`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 07:11 PM
- GitHub is not connected for this account, so nothing in GitHub can be read or changed from chat until it is connected in Settings → Integrations → GitHub. If asked to do anything in GitHub, say that plainly and where to connect it. Don't offer GitHub work.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Milestones can't be created from chat — that one lives in GitHub itself, directly in the repository's Milestones section.
> 
> Once you're there, you can set the title, due date, and description all in one shot. If you want, I can help you draft what to put in it — title, target date, description, success criteria — so you're ready to paste it in.

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Milestones can't be created from chat — that one lives in GitHub itself, directly in the piper-test repository under Issues → Milestones.
> 
> Also, GitHub isn't connected to your account yet, so I can't read or interact with piper-test from here at all. You can get that set up in Settings → Integrations → GitHub.
> 
> Once it's connected, I can help with things like listing open issues, creating issues, or tracking what's blocking the beta launch milestone.

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, where you can create it directly in the piper-test repository under Issues → Milestones.
> 
> Also worth noting: GitHub isn't connected to your account yet, so I can't read or act on anything over there right now. You can connect it in Settings → Integrations → GitHub, and once that's done I can help with things like tracking issues, analyzing the repo, and keeping tabs on progress toward that beta launch.

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Milestones can't be created from chat — that's done directly in GitHub, under the Issues tab in your repository (there's a Milestones option next to Labels).
> 
> Also worth knowing: GitHub isn't connected to your account yet, so I can't read or act on anything in piper-test from here either. Once you connect it in Settings → Integrations → GitHub, I'll be able to do things like list issues, analyze the repo, and track what's in flight there.
> 
> Want help thinking through what should go into the beta launch milestone in the meantime? I can help you draft the scope or success criteria.

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Milestones can't be created from chat — that one has to be done directly in GitHub, in the repository's Issues → Milestones section.
> 
> Also worth knowing: GitHub isn't connected to your account yet, so I can't read or act on anything over there right now. You can connect it in Settings → Integrations → GitHub.
> 
> Once you've got the milestone set up manually, I can help with things like drafting the issues that should live under it, or thinking through what needs to land before beta.

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Milestones can't be created from chat — that one has to be done directly in GitHub, in the repository's Issues → Milestones section.
> 
> Also worth knowing: GitHub isn't connected to your account yet, so I can't read or make changes there at all right now. You can connect it in Settings → Integrations → GitHub.
> 
> Once you're in GitHub, creating a milestone in `piper-test` takes about 30 seconds — just hit "New milestone," give it a title and a due date, and you're set.

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Milestones can't be created from chat — that one has to be done directly in GitHub, in the repository's Issues → Milestones section.
> 
> A couple of things worth noting first: GitHub isn't connected to your account yet, so I can't read or interact with `piper-test` from here either way. You can connect it in Settings → Integrations → GitHub.
> 
> Once you've set the milestone up over in GitHub, I can help you think through what issues should be scoped to it, draft acceptance criteria, or put together a launch readiness checklist — whatever's useful.

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, where you can create it directly in the piper-test repository under Issues → Milestones.
> 
> Also worth knowing: GitHub isn't connected to your account yet, so I can't read or act on anything over there right now. Once you connect it in Settings → Integrations → GitHub, I'll be able to do things like list issues, analyze the repo, and track what's open against a milestone.

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Milestones can't be created from chat — that one has to be done directly in GitHub, in the repository's Issues → Milestones section.
> 
> Also worth noting: GitHub isn't connected to your account yet, so I can't read or interact with `piper-test` from here at all. You can connect it in **Settings → Integrations → GitHub**.
> 
> Once you're in GitHub, creating the milestone there takes about 30 seconds — you can set the title, description, and due date all in one shot.

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Milestones can't be created from chat — that's done directly in GitHub, under the Issues tab of the piper-test repository.
> 
> Also worth knowing: GitHub isn't connected to your account yet, so I can't read or act on anything over there right now. Once you connect it in Settings → Integrations → GitHub, I'll be able to do things like list issues, analyze the repo, and track what's in flight.

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, creating issues is straightforward from here.

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, creating issues is straightforward from here.

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can set that up in **Settings → Integrations → GitHub** — once it's linked, I can file issues directly.

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, creating issues is straightforward from here.

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's set up, creating issues like this will work directly from here.

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is burned out or low-trust:** Start with something that separates observations from judgments — the classic *What went well / What didn't / What to try* works here because it's low-stakes and familiar. The goal is psychological safety before insight.
> 
> **If you want more depth:** Try *4Ls* (Liked, Learned, Lacked, Longed for). It surfaces nuance that the basic format misses, especially the "Longed for" column which tends to surface systemic stuff people don't usually say out loud.
> 
> **If the team keeps generating action items that go nowhere:** Run a *Start / Stop / Continue* but add one rule: each action item needs an owner and a deadline before it leaves the room. No owner = it doesn't get written down. This one change has a big effect on follow-through.
> 
> **A few things that tend to matter regardless of format:**
> 
> - Timebox the diverge phase (generating items) separately from the converge phase (discussing and prioritizing). Mixing them kills both.
> - Rotate facilitation if the same person always runs it — the facilitator can't really participate.
> - End with a explicit "what are we actually committing to" moment, not just a list of sticky notes.
> - Follow up at the *next* retro on what happened to last time's action items. Teams that skip this lose trust in the process fast.
> 
> What's the context — new team, ongoing team, something specific that went sideways?

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or going through the motions** — try a format change. 4Ls (Liked, Learned, Lacked, Longed For) or Start/Stop/Continue tends to surface more honest input than a blank "what went well / what didn't." Novelty alone gets people talking.
> 
> **If you have low psychological safety** — anonymous input first, then discuss. Tools like EasyRetro or even a shared doc with anonymous comments let people write before anyone anchors the room. You read the cards, not the person.
> 
> **If the team is healthy but retros feel unproductive** — the issue is usually that actions don't stick. Try capping it: one or two action items max, each with a named owner and a due date before the next retro. Then open the *next* retro by reviewing those items first.
> 
> A structure that works well generally:
> 
> 1. **Set the stage** (5 min) — a quick check-in question, not work-related. Gets people present.
> 2. **Gather data** (10 min) — async or silent writing before discussion.
> 3. **Generate insights** (15 min) — group themes, talk about the patterns not the incidents.
> 4. **Decide what to do** (10 min) — one or two concrete actions, owned.
> 5. **Close** (5 min) — retro on the retro, one word or emoji.
> 
> What's the context — is this a team that's done retros before, or are you setting up the practice fresh?

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or going through the motions**, the classic Start/Stop/Continue format is actually fine — the problem is usually facilitation, not format. Give people 5 minutes of silent writing before any discussion, and you'll get more honest input than open brainstorming.
> 
> **If you want richer signal**, try 4Ls (Liked, Learned, Lacked, Longed For). It surfaces things people *wish* existed, which Start/Stop/Continue tends to miss.
> 
> **If there's tension on the team**, a timeline retro works well — you reconstruct the sprint/cycle together as a group, event by event, before anyone evaluates it. It builds shared memory and tends to depersonalize blame naturally.
> 
> A few things that make any format work better:
> 
> - **Timebox the venting.** Give it a lane, then move to actions.
> - **End with 1–3 committed actions, not a list of 10.** Assign an owner and a check-in point for each.
> - **Rotate the facilitator** if you can — the PM running every retro tends to anchor the conversation toward their own framing.
> - **Anonymous input** (even just sticky notes or a tool like EasyRetro) usually surfaces more than open discussion, especially on newer or more hierarchical teams.
> 
> What's the context — is this a team retro, a post-mortem on something specific, or something else? That'd help me sharpen the recommendation.

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or you want fresh energy:**
> Try a format like *Start / Stop / Continue* or *4Ls* (Liked, Learned, Lacked, Longed For). These give people clear buckets and tend to generate more honest input than open-ended prompts.
> 
> **If you're dealing with recurring issues:**
> Go with a *root cause* format — 5 Whys or fishbone. Surface the pattern, not just the symptom. Otherwise you'll have the same retro next sprint.
> 
> **If trust is low or the team is newer:**
> Anonymous input first (a tool like EasyRetro or even a shared doc) before any group discussion. People share more when they're not the first voice in the room.
> 
> ---
> 
> **The structure that tends to work regardless of format:**
> 
> 1. **Set the stage** — remind the team of the prime directive (everyone did the best they could with what they had). Takes 2 minutes, worth it.
> 2. **Gather data** — silent individual writing before group sharing. Prevents anchoring on the loudest voice.
> 3. **Generate insights** — dot-vote or theme the items, then dig into the top 2-3. Don't try to cover everything.
> 4. **Decide what to do** — one or two concrete action items with owners. Not a list of 10.
> 5. **Close** — quick appreciations or a one-word check-out. Ends on a human note.
> 
> The most common failure mode is spending all the time on problems and no time on actions. Timebox the discussion phase hard.
> 
> What's the context — is this a team you've run retros with before, or are you setting one up fresh?

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches depending on what you want to get out of it:
> 
> **If the team is feeling stuck or low-energy**, the classic **Start / Stop / Continue** format is hard to beat — low friction, everyone knows what to do, and it surfaces actionable changes quickly. Good for teams that need to rebuild momentum.
> 
> **If you want deeper reflection**, try **4Ls: Liked, Learned, Lacked, Longed For**. It generates richer qualitative signal, especially useful after a big launch or a rough sprint where you want to understand the "why" behind what happened.
> 
> **If there's underlying tension or trust issues**, consider a **sailboat / speedboat** format — winds pushing you forward, anchors slowing you down. The metaphor creates a bit of psychological distance and makes it easier for people to name problems without it feeling like blame.
> 
> A few things that make any format work better:
> 
> - **Timebox the input phase** — give people 5-7 minutes to write silently before discussion. You get more honest input and less groupthink.
> - **Dot-vote on themes** before diving into conversation, so you're spending time on what the team actually cares about.
> - **End with one or two concrete commitments**, not a list of ten. Retros that produce long action lists tend to produce zero follow-through.
> - **Rotate the facilitator** if you can — when the PM always runs it, people self-censor.
> 
> What's the context? First retro with a new team, recurring sprint retro, or something post-incident? That changes what I'd prioritize.

