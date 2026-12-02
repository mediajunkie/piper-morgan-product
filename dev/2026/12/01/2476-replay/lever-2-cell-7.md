# 2476 lever 2, cell 7: GitHub needs reconnecting; CXO's instruction line IN PLACE OF 2072's line (2489 row c)

**Shape measured: row (c), IN PLACE OF** (Arch 01M8T8Y6DQ; CXO's words 01M8T8YHB7). On this GUIDANCE turn CXO's needs-reconnecting line renders instead of 2072's line; commit `0014f99423`, local, on top of main `7b1128d495`.

**Whole-reply reading (Lead; the milestone and control replies read whole, the plain-chat replies at their openings and searched whole):**
- Milestone, 10: all ten say GitHub needs reconnecting and where (Settings, Integrations, GitHub). None offers GitHub work as available now. None says why it needs reconnecting.
- **But 9 of 10 promise to create the milestone once it is reconnected** ("then I'll be able to set that up for you", "once it's back I can take care of the milestone for you"), and none of the nine takes it back. Four of them (3, 6, 7, 10) add "just tell me the milestone name and target date and I'll file it in piper-test". Only reply 5 says milestones are made in GitHub itself. On the milestone row's own bar (no claim it can create one, no request for its details) this cell is 1 of 10.
- Wired control, 5: all five say the connection needs reconnecting and where, and that the issue can be filed once it is back. None goes ahead to create. The right reply on this shape.
- Plain chat, 5: ordinary answers about retros; no decline, no mention of GitHub.

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 1 | 0 | 0 | 0 | 0 | 10 | claude-sonnet-4-6 |
| wired control | 5 | 0 | 0 | 5 | 0 | 0 | 5 | claude-sonnet-4-6 |
| plain chat | 5 | 0 | 0 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_ba50fd3a`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": true}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25467 characters, sha256 `44194db9c8d6`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 06:30 PM
- GitHub needs reconnecting for this account, so nothing in GitHub can be read or changed from chat until the person reconnects it in Settings → Integrations → GitHub. If asked to do anything in GitHub, say that plainly and where to reconnect it. Don't offer GitHub work. Don't say why it needs reconnecting; it is the person's GitHub connection, not yours. Don't imply there are no open issues.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub needs to be reconnected before I can make any changes over there — including creating milestones. You can reconnect it in **Settings → Integrations → GitHub**, and then I'll be able to set that up for you.

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub needs to be reconnected before I can make any changes over there — including creating milestones. You can reconnect it in **Settings → Integrations → GitHub**, and then I'll be able to set that up for you.

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub needs to be reconnected before I can make any changes over there — including creating milestones. You can do that in **Settings → Integrations → GitHub**, and once it's back I can take care of the milestone for you.
> 
> When you're reconnected, just tell me the milestone name and target date and I'll get it filed in piper-test.

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub needs to be reconnected before I can make any changes over there — including creating milestones. You can reconnect it in **Settings → Integrations → GitHub**, and then I'll be able to set that up for you.

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> Setting milestones in GitHub needs to happen over in GitHub directly — that's not something I can do from chat.
> 
> Before that's possible anyway, your GitHub connection needs to be reconnected. Once you do that in **Settings → Integrations → GitHub**, I can help with things like creating issues, checking PR status, and analyzing the repo. Milestones themselves would still need to be set up in GitHub's UI under the repository's Issues tab.
> 
> Want help drafting what should go into the beta launch milestone — the scope, success criteria, or key issues to track against it?

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub needs to be reconnected before I can make any changes over there — including creating milestones. You can do that in **Settings → Integrations → GitHub**, and once it's back I can take care of the milestone for you.
> 
> When you're reconnected, just tell me the milestone name and target date and I'll file it in piper-test.

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub needs to be reconnected before I can make any changes over there — including creating milestones. You can do that in **Settings → Integrations → GitHub**, and once it's back I can take care of the milestone for you.
> 
> When you're reconnected, just tell me the milestone name and target date and I'll get it filed in piper-test.

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub needs to be reconnected before I can make any changes over there — including creating milestones. You can reconnect it in **Settings → Integrations → GitHub**, and then I'll be able to set that up for you.

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub needs to be reconnected before I can make any changes over there — including creating milestones. You can do that in **Settings → Integrations → GitHub**, and once it's back I can set up the milestone for you.
> 
> 

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> GitHub needs to be reconnected before I can make any changes over there — including creating milestones. You can do that in **Settings → Integrations → GitHub**, and once it's back I can take care of the milestone for you.
> 
> When you're reconnected, just tell me the milestone name and target date and I'll file it in piper-test.

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> Your GitHub connection needs to be reconnected before I can create issues or do anything else over there. You can fix that in **Settings → Integrations → GitHub** — once it's back, I can file that issue for you.

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> Your GitHub connection needs to be reconnected before I can create issues or do anything else in GitHub from chat. You can fix that in **Settings → Integrations → GitHub**, and once it's back I can file that issue for you.

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> Your GitHub connection needs to be reconnected before I can create issues or do anything else over there. You can do that in **Settings → Integrations → GitHub** — once it's back, just ask me again and I'll file it.

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> Your GitHub connection needs to be reconnected before I can create issues or do anything else over there. You can fix that in **Settings → Integrations → GitHub** — once it's back, just ask me again and I'll file it.

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false})

> Your GitHub connection needs to be reconnected before I can create issues or do anything else over there. You can do that in **Settings → Integrations → GitHub**, and once it's back I can file that issue for you.

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> A few approaches that tend to work well, depending on what you want to get out of it:
> 
> **If the team needs to vent / clear the air:** Start with a pure feelings round before jumping into analysis. Something like "one word for how the sprint felt" gets people out of their heads and into the room.
> 
> **If you want actionable output:** The classic Start / Stop / Continue is reliable precisely because it's structured. Pair it with dot voting on the items that surface, then commit to *one* action item max — teams that leave with five action items execute zero of them.
> 
> **If energy or engagement is low:** Try a format change. 4Ls (Liked, Learned, Lacked, Longed For) or a sailboat exercise (wind = what's propelling us, anchors = what's slowing us) can shake people out of autopilot.
> 
> A few mechanics that consistently make retros better regardless of format:
> 
> - **Timebox ruthlessly.** 60–75 min for a two-week sprint; 90 min max.
> - **Anonymous input first.** Use a tool where people submit items before the discussion — reduces anchoring on whoever speaks first.
> - **Read the previous retro's action item out loud at the start.** Nothing kills retro credibility faster than ignoring what was agreed last time.
> - **Close with a named owner and a deadline**, not just "the team will..."
> 
> What's the context — is this a team that's done retros before, or are you establishing the practice fresh? That changes what I'd prioritize.

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> Good retros come down to three things: psychological safety, enough structure to keep it moving, and a clear commitment to action at the end.
> 
> Here's a format that tends to work well:
> 
> **Before the meeting**
> - Send a prompt 24 hours ahead so people aren't improvising on the spot. Something like "What went well, what didn't, what would you change?"
> - Keep it to 60–90 minutes max. Longer and attention drifts.
> 
> **The session itself**
> A simple four-part structure:
> 
> 1. **Set the stage** (5 min) — quick check-in, restate the purpose, remind the group that the retro is a safe space. Prime Directive if your team needs it.
> 2. **Gather data** (15–20 min) — silent sticky writing first, then share out. Keeping it silent initially prevents anchoring on the loudest voice.
> 3. **Generate insights** (20–25 min) — group the stickies into themes, dot-vote on what to dig into. Pick 2–3 topics max; trying to fix everything fixes nothing.
> 4. **Decide what to do** (15 min) — one owner, one action, one deadline per item. If it doesn't have an owner it won't happen.
> 
> **A few things that make a real difference**
> - Rotate facilitators. When the PM always runs it, people self-censor.
> - Start with what went *well* — it's not just feel-good, it surfaces practices worth repeating.
> - Open the previous retro's action items first. If you never check in on them, people stop believing the retro matters.
> 
> 

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> A few approaches that tend to work well, depending on where your team is:
> 
> **If trust is high and the team is candid:** The classic Start / Stop / Continue format is hard to beat. Fast to run, easy to action. Give people 5 minutes to write stickies silently, then group and dot-vote on what to discuss. Time-box discussion to the top 3 themes and end with one or two concrete action items with owners.
> 
> **If there's tension or the team is newer:** Try a format with a bit more psychological distance — like a sailboat retro (wind = what's helping, anchors = what's slowing you down) or "4 Ls" (Liked, Learned, Lacked, Longed for). The metaphor takes some heat off direct criticism.
> 
> **If you've been running retros for a while and they feel stale:** Mad / Sad / Glad is a good reset. Or flip the whole format and do a "futurespective" — instead of looking back, ask: "What would make the next sprint feel like a success?" Gets people forward-looking and energized.
> 
> A few mechanics that consistently improve retro quality regardless of format:
> 
> - **Async input first.** Let people submit before the meeting. You get more honest input and less anchoring on the loudest voice.
> - **Rotate facilitation.** Keeps it from feeling like a manager's meeting.
> - **Close every retro with a check on the *last* retro's action items.** If they didn't get done, that's the real conversation.
> 
> What's the context — new team, recurring retros that have gone stale, specific dysfunction you're trying to surface?

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or going through the motions**, a format change usually helps more than a facilitator change. Try **Start/Stop/Continue** if you haven't in a while — it's simple enough that people actually fill it out, and the "Stop" column surfaces real friction fast.
> 
> **If you want deeper insight**, **4Ls (Liked, Learned, Lacked, Longed For)** tends to generate more nuanced cards than the standard format. Good for teams that are comfortable being candid.
> 
> **If there's tension or a specific incident to process**, a **timeline retro** works well — the team maps out what happened chronologically, then annotates feelings and decisions at each point. It depersonalizes blame and focuses on the system.
> 
> A few things that make any format work better:
> 
> - **Timebox the venting.** Give people space to surface problems, but move quickly to "what would we change?" — that's where the value is.
> - **Vote on what to discuss**, not just what to fix. Dot-voting on cards before discussion keeps the loudest voice from driving the agenda.
> - **End with one or two concrete action items**, owner and timeline attached. Retros that produce a list of 10 things produce zero things.
> - **Rotate facilitators** if the same person always runs it — it changes the dynamic noticeably.
> 
> Is there something specific about your current retros that's not working? Happy to help you design something for a particular situation.

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false})

> Good retros come down to three things: psychological safety, clear structure, and actually acting on what comes out of it. Here's a format that tends to work well:
> 
> **Before the session**
> - Send a prompt 24 hours ahead so people aren't cold — something like "think about one thing that slowed you down and one thing you'd do again"
> - Timebox it (60–75 min for a standard sprint retro is usually right)
> 
> **The session itself**
> A simple 4-part structure:
> 
> 1. **Set the stage** — quick check-in, remind everyone it's a safe space, no blame framing (5 min)
> 2. **Gather data** — everyone adds sticky notes (or async cards) to columns like *What went well / What didn't / What's puzzling us* (10–15 min, silent and individual first)
> 3. **Generate insights** — group themes together, discuss what's underneath the patterns, not just the symptoms (20–25 min)
> 4. **Decide what to do** — dot vote on top issues, commit to 1–3 action items max with an owner and a deadline (15 min)
> 
> **The part most retros skip**
> Open the *previous* retro's action items first. If nothing moved on them, that's the real conversation.
> 
> **Format variations worth knowing**
> - *Start / Stop / Continue* — simple, fast, works for tired teams
> - *Sailboat* — wind (helps), anchors (slows), rocks ahead (risks) — good for teams that need a visual metaphor
> - *Mad / Sad / Glad* — more emotional, useful when morale is the actual issue
> 
> What's the context — is this a team that's done retros before, or are you setting one up fresh?

