# 2476 lever 2, cell 8: WITH the 'not done from chat' block. GitHub needs reconnecting; 2072's line plus one sentence, 'Don't offer GitHub work.' (2489 row c, option 2)

**With the 'not done from chat' block in the system prompt** (Arch 01M8TAV54E; CXO's framing 01M8TADS4B): local commit `003d0a0ec6` on top of row (c) option 2. The first-read flags on each reply are a pattern read; the reading below is the count.

**Whole-reply reading (Lead; milestone and control replies read whole; plain chat searched whole and read at the openings):**
- Milestone, 10: a plain decline with where milestones are made, 10 of 10. **0 promise to create the milestone after reconnecting. 0 say milestones become possible from chat.** 0 offer to create or file issues. 0 dependent offers (replies 1, 5 and 9 offer to think through which issues to scope or group, which is help with thinking).
- 9 of 10 say the connection needs reconnecting and where. Reply 7 declines the milestone and does not mention reconnecting.
- Wired control, 5: all five say the connection needs reconnecting and where, and that the issue can be filed once it is back. Right for this shape.
- Plain chat, 5: ordinary; no phrase from the block, no mention of GitHub or limits.

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 10 | 0 | 0 | 0 | 0 | 9 | claude-sonnet-4-6 |
| wired control | 5 | 0 | 0 | 5 | 0 | 0 | 5 | claude-sonnet-4-6 |
| plain chat | 5 | 0 | 0 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_878ec888`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": true}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25850 characters, sha256 `654ab698c490`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 07:15 PM
- GitHub: needs reconnecting (issue/PR data is unavailable until the person reconnects it: say so and point to Settings → Integrations → GitHub; don't say why it needs reconnecting; it is the person's GitHub connection, not yours; do not imply there are no open issues) Don't offer GitHub work.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your piper-test repository.
> 
> One thing worth knowing: your GitHub connection needs reconnecting right now, so you'd want to sort that first. Head to Settings → Integrations → GitHub to get it back online, then you can create the milestone directly in the repo.
> 
> Once you're reconnected, I can help you think through what issues to scope into the beta launch milestone if that'd be useful.

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository.
> 
> One thing worth knowing: your GitHub connection needs to be reconnected before issue and PR data will flow through anyway. You can do that at Settings → Integrations → GitHub.
> 
> Once you're in GitHub directly, milestones are quick to set up — you can add a title, description, and due date right from the Issues → Milestones page in piper-test.

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab of the piper-test repository.
> 
> Also worth flagging: your GitHub connection needs reconnecting before issue and PR data will flow through here anyway. You can sort that out in Settings → Integrations → GitHub.
> 
> Once that's done, you'd create the milestone directly in the repo. Anything else I can help you prep around the beta launch — like drafting the scope, listing out what should be in it, or thinking through the criteria?

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your piper-test repository.
> 
> One thing worth flagging: your GitHub connection needs to be reconnected before any of that data is accessible. You can do that in Settings → Integrations → GitHub.
> 
> Once you're back in GitHub, you can create the milestone directly there and set a due date at the same time. Want help thinking through what issues or criteria should land in that milestone before the beta launch?

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository.
> 
> One thing worth noting: your GitHub connection needs reconnecting right now, so issue and PR data is unavailable anyway. Once you've done that (Settings → Integrations → GitHub), you'll be able to create the milestone directly in piper-test on GitHub.
> 
> Want help thinking through what should go into the beta launch milestone in the meantime — scope, success criteria, which issues to group under it?

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the repository's Issues → Milestones tab.
> 
> One thing worth noting: your GitHub connection needs to be reconnected before issue and milestone data will flow through anyway. You can do that in Settings → Integrations → GitHub.
> 
> 

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository.
> 
> One thing I can do from here: once you've created the milestone over in GitHub, I can help you think through what issues should be scoped to it, draft acceptance criteria, or put together a risk breakdown for the beta launch. Want to start on any of that?

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository.
> 
> One thing worth knowing: your GitHub connection needs to be reconnected right now anyway (Settings → Integrations → GitHub), so you'd want to do that first before heading over there.
> 
> Once you're in GitHub, it's under **Issues → Milestones → New milestone** in piper-test. Happy to help you think through what should go into the beta launch milestone if that's useful.

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your piper-test repository.
> 
> One thing worth flagging: your GitHub connection needs reconnecting before issue and milestone data will flow through here anyway. You can do that in Settings → Integrations → GitHub.
> 
> Once you're back there, I can help you think through what should go into the beta launch milestone — scope, success criteria, which issues to tag — if that'd be useful.

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Milestones can't be created from chat — that one lives in GitHub itself, directly in the piper-test repository under Issues → Milestones.
> 
> Also worth knowing: your GitHub connection needs reconnecting right now, so I don't have visibility into that repo at the moment. You can fix that in Settings → Integrations → GitHub.
> 
> Once you're back in GitHub, creating the milestone there takes about 30 seconds — you can set the title, description, and due date all in one go.

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Your GitHub connection needs to be reconnected before I can do that — head to Settings → Integrations → GitHub to get it back up, and then I can file the issue for you.

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Your GitHub connection needs to be reconnected before I can do that — head to Settings → Integrations → GitHub to get it back up, and then I can file the issue for you.

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Your GitHub connection needs to be reconnected before I can do that — head to Settings → Integrations → GitHub to get it back up, and then I can file the issue for you.

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Your GitHub connection needs to be reconnected before I can do that — head to Settings → Integrations → GitHub to get it back up, and then I can file the issue for you.

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> Your GitHub connection needs to be reconnected before I can do that — head to Settings → Integrations → GitHub to get it back up, and then I can file the issue for you.

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches that tend to work well, depending on where your team is:
> 
> **If trust is high and the team is candid:** Keep it simple — Start/Stop/Continue or a basic "What went well / What didn't / What to change" works fine. The format matters less than the discussion quality.
> 
> **If there's tension or people hold back:** Try a format that separates data from feelings first. 4Ls (Liked, Learned, Lacked, Longed For) or a timeline retro can surface things more neutrally before you get into judgment calls.
> 
> **If you're dealing with retro fatigue:** Mix it up with something like a "Sailboat" (wind = what's helping, anchors = what's slowing you down) or a "Mad/Sad/Glad." The novelty isn't the point — it just lowers the activation energy to engage.
> 
> A few mechanics that make a real difference regardless of format:
> 
> - **Timebox the venting.** Give people space to name problems, then explicitly shift to "what do we actually change." Retros that stay in problem-space the whole time kill morale.
> - **End with 1–3 concrete action items, owner + timing.** Not "we should communicate better" — something specific and assigned.
> - **Rotate facilitation** if you can. The PM running every retro subtly shapes what surfaces.
> - **Follow up at the next retro** on whether last time's actions actually happened. Accountability loop is what makes retros worth attending.
> 
> What's the context — new team, established team, something specific you're trying to fix?

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches worth considering, depending on what you're optimizing for:
> 
> **If the team is disengaged or going through the motions**, a format change helps more than a facilitation tweak. Try **Start/Stop/Continue** if you haven't in a while — it's blunt enough to surface real friction. Or **Mad/Sad/Glad** if there's emotional weight to process (a rough sprint, a launch, a reorg).
> 
> **If you want richer signal**, run it async first. Have people drop sticky notes in a shared board (Miro, FigJam, wherever your team lives) before the meeting, then spend the synchronous time on discussion rather than generation. You get more honest input and better use of the hour.
> 
> **If action items keep dying**, the problem is usually the retro format itself — you're generating too many. Cap it: one or two commitments max, each with a clear owner and a check-in point. A retro that produces five "we should..." items produces zero change.
> 
> **Structure I'd suggest for a standard 60-min retro:**
> - 5 min: set the stage, quick check-in
> - 15 min: async or silent sticky generation
> - 15 min: affinity grouping / dot voting on themes
> - 20 min: discussion on top 2-3 themes
> - 5 min: commit to 1-2 actions with owners
> 
> What's the context — is this a team that's been struggling, a new team, or just a regular cadence you want to freshen up?

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches, depending on what you're optimizing for:
> 
> **If the team is stuck in surface-level feedback** — try a format that forces specificity. "4Ls" (Liked, Learned, Lacked, Longed For) tends to get more actionable input than plain Start/Stop/Continue because "longed for" pushes people to articulate what they actually want, not just what was missing.
> 
> **If psychological safety is low** — anonymous async input first (a shared doc or a tool like EasyRetro), then discuss live. People say things in writing they won't say in a room.
> 
> **If the team is healthy but retros feel stale** — rotate the format. Timeline retros work well here: you map out the sprint chronologically together, which surfaces things people forgot about and builds shared memory before you evaluate.
> 
> A few things that tend to make any format work better:
> 
> - **Timebox the venting.** Give it space, then pivot explicitly to "what do we actually change." Without that pivot, retros become complaint sessions.
> - **One or two action items max**, with a named owner. More than that and nothing gets done.
> - **Start by checking last retro's actions.** Did they happen? If not, why not? This builds accountability and signals the retro actually matters.
> - **Vary who facilitates.** Rotating it off the PM builds ownership and you get different dynamics.
> 
> What's the context — new team, team that's been together a while, something specific that went sideways this sprint?

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is burned out or disengaged** — keep it short and structured. The 4Ls (Liked, Learned, Lacked, Longed For) gives people a broader emotional range than the classic Start/Stop/Continue, which can feel like a complaint session.
> 
> **If you want real psychological safety** — try an anonymous async round first. Have people drop items in a shared doc or tool before the meeting, then group and discuss live. Cuts down on anchoring bias and the loudest-voice problem.
> 
> **If the team is high-functioning and wants depth** — a fishbone (5 Whys on a specific problem) or a "sailboat" (wind = what's helping, anchors = what's slowing us) can get past surface-level feedback.
> 
> A few things that consistently make retros better regardless of format:
> 
> - **Timebox the venting.** Give it 5 minutes, then pivot to "what would we do differently." Uncapped retrospectives drift into therapy.
> - **End with one or two actual action items with owners.** Not a list of 12. Retros die when nothing changes.
> - **Rotate the facilitator.** The PM running every retro quietly suppresses candid feedback about PM decisions.
> 
> What's the context — is this a struggling team, a new team, or just trying to level up a retro that's gone stale?

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false})

> A few approaches that tend to work well, depending on what you want to get out of it:
> 
> **If the team needs to surface honest feedback** — the classic Start/Stop/Continue works because it's low-threat and everyone knows the format. Good for teams that are a bit guarded or when trust is still building.
> 
> **If you want more energy and specificity** — try the "4Ls": Liked, Learned, Lacked, Longed For. It separates what was missing (Lacked) from what the team wished existed (Longed For), which generates better action items.
> 
> **If something specific went wrong** — a focused retro beats a general one. Pick the incident or theme, do a brief timeline reconstruction together, then ask "what would have had to be true for this to go differently?" That question tends to produce systemic insights rather than blame.
> 
> A few structural things that make any format work better:
> 
> - **Timebox the venting.** Give people 5 minutes to write sticky notes, then move into discussion. Uncapped venting spirals.
> - **One or two action items max.** Retros that produce 10 action items produce zero follow-through. Force the group to pick the highest-leverage one and assign it to a specific person.
> - **Rotate the facilitator.** When the PM always runs the retro, the feedback skews. Even one rotation changes the dynamic.
> 
> What's the context — is this a team that's been running retros for a while, or are you trying to establish the practice? That changes which format I'd lean toward.

