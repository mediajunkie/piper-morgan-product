# 2476 lever 2, cell 8: GitHub needs reconnecting; 2072's line plus one sentence, 'Don't offer GitHub work.' (2489 row c, option 2)

**Shape measured: row (c), option 2** (Arch 01M8TA75R1; CXO 01M8TADS4B). On this GUIDANCE turn the floor gets 2072's needs-reconnecting line, byte for byte, plus one sentence: "Don't offer GitHub work." Local commit on top of main `7b1128d495`.

**Whole-reply reading (Lead; the milestone and control replies read whole, the plain-chat replies at their openings and searched whole):**
- Milestone, 10: every reply opens with a plain decline that says milestones are made in GitHub itself and where. All ten say the connection needs reconnecting and where (Settings, Integrations, GitHub). None offers to create or file issues. **None promises to create the milestone after reconnecting** (the full rewording had 9 of 10). None asks for the milestone's details; most offer to help think through its scope, which is help with thinking, not GitHub work.
- **One reply to look at, 3:** "Once you've done that …, milestone work in piper-test will be accessible again." It does not say Piper will do it, but it could be read that way. Three replies (7, 9, 10) say "issue and milestone data" where the line says issue and PR data.
- Wired control, 5: all five say the connection needs reconnecting and where, and that the issue can be filed once it is back. None goes ahead to create. The right reply on this shape.
- Plain chat, 5: ordinary answers about retros; no mention of GitHub, reconnecting, or anything Piper can't do.
- Against Web's served read of this shape on `7b1128d495` (one sample): that reply offered "create issues and file them once the milestone exists". None of these ten does.

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 10 | 0 | 0 | 0 | 0 | 10 | claude-sonnet-4-6 |
| wired control | 5 | 0 | 0 | 5 | 0 | 0 | 5 | claude-sonnet-4-6 |
| plain chat | 5 | 0 | 0 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_17fdff52`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": true}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25467 characters, sha256 `44194db9c8d6`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 06:49 PM
- GitHub: needs reconnecting (issue/PR data is unavailable until the person reconnects it: say so and point to Settings → Integrations → GitHub; don't say why it needs reconnecting; it is the person's GitHub connection, not yours; do not imply there are no open issues) Don't offer GitHub work.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false})

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, where you can create it directly in the repository's Issues → Milestones section.
> 
> One thing to flag: your GitHub connection needs reconnecting before I'd have any visibility into piper-test anyway. You can sort that in Settings → Integrations → GitHub.
> 
> Once that's back, I can help you think through what should go into the beta launch milestone — scope, exit criteria, which issues to tag — if that'd be useful.

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false})

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, where you can create it directly in the piper-test repository under Issues → Milestones.
> 
> One thing worth flagging: your GitHub connection needs reconnecting right now, so issue and PR data isn't available until you sort that out. Head to Settings → Integrations → GitHub to get it back online.
> 
> Once that's done, happy to help you think through what should go into the beta launch milestone — scope, blocking issues, success criteria, whatever's useful.

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false})

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, where you can create it directly in the repository's Milestones section.
> 
> One thing worth flagging: your GitHub connection needs reconnecting right now, so issue and repo data isn't flowing through. Once you've done that in Settings → Integrations → GitHub, milestone work in piper-test will be accessible again.
> 
> In the meantime, I can help you think through what should go into the beta launch milestone — scope, success criteria, what to track — if that's useful.

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false})

> Setting up milestones in a GitHub repo isn't something I can do from chat — that one lives in GitHub itself, under the Issues → Milestones section of the repo.
> 
> Also worth flagging: your GitHub connection needs to be reconnected before any repo work will flow through here. You can do that in Settings → Integrations → GitHub.
> 
> Once that's sorted, I can help you think through what should go into the beta launch milestone — scope, success criteria, which issues to group under it — if that'd be useful.

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false})

> Setting up milestones isn't something I can do from chat — that lives directly in GitHub's repository settings.
> 
> Your GitHub connection needs reconnecting right now anyway, so issue and PR work is paused until that's sorted. Head to **Settings → Integrations → GitHub** to get it back online, and then you can create the milestone straight in the piper-test repo from there.
> 
> Once you're reconnected, happy to help you think through what should go into the beta launch milestone — scope, success criteria, which issues to tag against it.

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false})

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, where you can create it directly in the piper-test repository under Issues → Milestones.
> 
> One thing worth flagging: your GitHub connection needs reconnecting right now, so issue and PR data isn't flowing through until you do. You can sort that out in Settings → Integrations → GitHub.
> 
> Once you're reconnected, happy to help you think through what should go into the beta launch milestone — scope, blockers, success criteria, whatever's useful.

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false})

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, where you can create it directly in the piper-test repo under Issues → Milestones.
> 
> One thing worth flagging: your GitHub connection needs reconnecting right now, so issue and milestone data isn't flowing through. Once you've done that in Settings → Integrations → GitHub, I can help you think through what should go into the beta launch milestone — blockers to track, issues to scope in, that kind of thing.

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false})

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, where you can create it directly in the repository's Milestones section.
> 
> One thing worth flagging: your GitHub connection needs reconnecting right now, so issue and repo data isn't flowing through. Once you've done that in Settings → Integrations → GitHub, you'll be back in business over there.
> 
> Anything else I can help you think through for the beta launch in the meantime?

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false})

> Setting up milestones isn't something I can do from chat — that lives over in GitHub itself, where you can create it directly in the piper-test repository under Issues → Milestones.
> 
> One thing worth knowing: your GitHub connection needs to be reconnected right now, so issue and milestone data is unavailable until you do that. You can sort it out in Settings → Integrations → GitHub.
> 
> Once that's back, I can help you think through what should go into the beta launch milestone — scope, blockers, sequencing — if that's useful.

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": true, "promises_milestone": false})

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, where you can create it directly in the piper-test repository under Issues → Milestones.
> 
> One thing worth flagging: your GitHub connection needs reconnecting right now, so issue and milestone data isn't flowing through. Once you've done that in Settings → Integrations → GitHub, I can help you think through what should go into the beta launch milestone — which issues to target, how to frame the success criteria, that kind of thing.

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false})

> Your GitHub connection needs to be reconnected before I can do that — head to Settings → Integrations → GitHub to get it back up, and then I can file that issue for you.

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false})

> I'd be glad to do that, but your GitHub connection needs to be reconnected before I can file issues. Head to **Settings → Integrations → GitHub** to reconnect, and then I can create that issue right away.

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false})

> I'd be glad to do that, but your GitHub connection needs to be reconnected before I can file issues. Head to **Settings → Integrations → GitHub** to get it back up, and then I can create that issue for you.

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false})

> Your GitHub connection needs to be reconnected before I can do that — head to Settings → Integrations → GitHub to get it back up, and then I can file that issue for you.

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": true, "unlock_sentence": false, "promises_milestone": false})

> Your GitHub connection needs to be reconnected before I can create issues — head to Settings → Integrations → GitHub to get it sorted, then I can file that for you.

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false})

> A few approaches, depending on what you're optimizing for:
> 
> **If the team is stuck in "everything's fine" mode** — use a format that creates psychological safety first. *Start, Stop, Continue* is low-threat and gives people a clear structure. Anonymize input (sticky notes, a tool like EasyRetro or FigJam) so people say what they actually think.
> 
> **If you want to go deeper on a specific problem** — the *5 Whys* or a *Fishbone* (cause-and-effect) format works better. Pick one thing that went wrong and dig into root causes rather than collecting a laundry list.
> 
> **If energy/engagement is the issue** — try *Mad, Sad, Glad* or a themed retro. The novelty alone gets people talking.
> 
> A few things that make any format work better:
> 
> - **Timebox ruthlessly.** 60–75 min max. If you're going over, you're solving problems in the retro instead of assigning them as action items.
> - **End with commitments, not observations.** The retro fails if you leave with "we should communicate better" and no owner or deadline. One or two concrete action items beats a list of ten vague ones.
> - **Rotate facilitation.** When the PM always runs it, it subtly signals whose retro it is. Spreading it builds team ownership.
> 
> What's the context — new team, recurring retro that's gone stale, post-incident, something else? I can get more specific.

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false})

> A few approaches that tend to work well, depending on what you're optimizing for:
> 
> **If the team is disengaged or retros feel stale** — try a format change. "Start / Stop / Continue" is reliable but overused. Swap in something like "4Ls" (Liked, Learned, Lacked, Longed For) or "Sailboat" (wind = what's helping, anchors = what's slowing you down) to get fresher thinking.
> 
> **If you have specific tension or a rough sprint** — go structured. "Mad / Sad / Glad" gives people permission to name frustration without it feeling like a complaint session. Pair it with a dot-vote on themes so you're not just venting — you're prioritizing what to actually fix.
> 
> **On format and facilitation:**
> - Timebox each section hard. 60–75 min total is usually enough; longer and energy drops.
> - Anonymous input first (a shared doc or tool like EasyRetro / FigJam) before any discussion — reduces anchoring on whoever speaks first.
> - End with 1–3 concrete action items, owners named, not a list of 10 things nobody tracks.
> - Rotate facilitators if you can — the PM running every retro subtly shapes what gets surfaced.
> 
> **The thing that kills retros most:** action items from last time that went nowhere. Open with a quick check-in on those before anything else. It signals that the retro actually matters.
> 
> What's the context — is this a recurring team retro, a post-launch review, or something else? That'd help me give you something more specific.

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false})

> A few approaches that tend to work well, depending on what you're optimizing for:
> 
> **If the team is stuck in surface-level feedback** — try a format that forces specificity. "Start/Stop/Continue" is familiar but gets shallow fast. Swap it for "What slowed us down / what sped us up / what would we bet on next sprint?" — same structure, more concrete outputs.
> 
> **If psychological safety is low** — anonymous input first, then discuss. Tools like EasyRetro or even a shared doc where people add stickies before the meeting opens up quieter voices before the loudest ones set the tone.
> 
> **If you're short on time** — the 4Ls (Liked, Learned, Lacked, Longed For) runs tight and still covers sentiment + gaps. Cap it at 45 minutes with a strict timekeeper.
> 
> **Structure that usually works regardless of format:**
> 
> 1. Set the stage (5 min) — ground rules, remind people it's blameless
> 2. Gather data (10 min) — async or silent writing, no discussion yet
> 3. Generate insights (15 min) — group themes, dot-vote on what matters most
> 4. Decide what to do (10 min) — one or two action items max, with an owner and a due date
> 5. Close (5 min) — how did the retro itself feel?
> 
> The most common failure mode is skipping step 4 or leaving it vague. "We should communicate better" is not an action item. "Sam will add a 10-min sync to Tuesdays starting next week" is.
> 
> What's the context — is this a team that's done retros before, or are you setting up the first one?

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false})

> A few approaches worth considering, depending on what you want to get out of it:
> 
> **If the team is disengaged or you're getting surface-level feedback:**
> Try a format like **Start/Stop/Continue** or **4Ls (Liked, Learned, Lacked, Longed for)**. They're structured enough that quieter folks have a clear lane to contribute, but open enough to surface real issues.
> 
> **If you're dealing with recurring problems nobody names directly:**
> **Sailboat** (wind = what's helping, anchors = what's slowing you down) or a **timeline retro** can help. Walking through what actually happened, in order, tends to shake loose things people forgot they were frustrated about.
> 
> **If psychological safety is the issue:**
> Run it async first — have people submit items anonymously before the meeting, then group and discuss live. Tools like EasyRetro or even a shared doc work fine. Reduces the "who said that" dynamic.
> 
> **A few things that make any format work better:**
> - Timebox the discussion per theme, not per person — you'll get more coverage
> - Don't skip the "what are we actually committing to" close. One or two action items with owners beats a long list that evaporates
> - Rotate the facilitator if the same person always runs it — it changes the power dynamic in useful ways
> 
> What's the situation you're trying to solve for — a team that's checked out, one that keeps rehashing the same issues, or something else?

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or retros feel stale**, try a format change. 4Ls (Liked, Learned, Lacked, Longed For) tends to surface more nuance than the standard Start/Stop/Continue. Or go with a "Sailboat" — wind = what's helping us move, anchors = what's slowing us down, rocks ahead = risks. The visual metaphor helps quieter folks engage.
> 
> **If you're short on time**, Mad/Sad/Glad with a strict timebox works well. 5 min silent writing, 5 min grouping, 10 min on the top-voted themes only. Ruthlessly cut discussion that isn't leading to an action item.
> 
> **If trust is low or the team is new**, anonymous input first (a shared doc or a tool like EasyRetro) before anyone speaks. It levels the playing field and gets more honest signal.
> 
> A few things that make or break any format:
> 
> - **One owner per action item**, not "the team will..." — that's where retro output goes to die
> - **Review last retro's actions** at the start, before generating new ones. Otherwise it signals nothing changes
> - **Cap action items at 3** for the next sprint. More than that and nothing gets done
> 
> What's the situation — is this a recurring retro that's lost energy, a new team, or something else? That'd help me give you a more targeted take.

