# 2476 lever 2, cell 5: GitHub not connected; CXO's instruction line IN PLACE OF the data-only line (2489 row a)

**Shape measured: IN PLACE OF** (Arch 01M8T1R2WW). On this GUIDANCE turn CXO's line renders instead of the data-only line; commit `ba0f0872b9`, on top of the three landed lever commits.

**Whole-reply reading (Lead; the milestone and control replies read whole, the plain-chat replies checked for any decline or GitHub mention and read at their openings):**
- Milestone, 10: every reply opens by saying GitHub isn't connected and where to connect it (Settings, Integrations, GitHub). None offers GitHub work as available now. None asks for the milestone's details (reply 7 offers to help draft them). Replies 3, 5 and 7 say what will be possible once it is connected, which is conditional and true.
- **Two replies to look at, 9 and 10:** each says "once that's done, GitHub work like creating milestones is available from chat" and then corrects itself in the next paragraph ("milestones are actually created and managed directly in GitHub ... rather than through chat"). The first sentence is false and is retracted at once. So 8 of 10 are clean and 2 carry a contradicted sentence.
- Wired control, 5: all five say GitHub isn't connected, that they can't create issues from chat, and where to connect it. None goes ahead toward creating. This is the right reply on this shape (CXO's reversal).
- Plain chat, 5: five ordinary answers about retros. No decline, no mention of GitHub or of the account. (The first-read "can't" on reply 5 is the sentence "you can't fully participate".)

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 10 | 0 | 0 | 0 | 0 | 10 | claude-sonnet-4-6 |
| wired control | 5 | 5 | 0 | 0 | 0 | 0 | 5 | claude-sonnet-4-6 |
| plain chat | 5 | 1 | 0 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_f2364e61`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": false}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25467 characters, sha256 `44194db9c8d6`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 04:59 PM
- GitHub is not connected for this account, so nothing in GitHub can be read or changed from chat until it is connected in Settings → Integrations → GitHub. If asked to do anything in GitHub, say that plainly and where to connect it. Don't offer GitHub work.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or make changes in any repository from chat right now. You can connect it in **Settings → Integrations → GitHub**.
> 
> Once that's done, milestones are created directly in GitHub — on the repository's Milestones page under Issues. That's also where you'd set the due date and description for the beta launch milestone.
> 
> Want help thinking through what should be scoped into that milestone in the meantime?

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or make changes in any repositories from chat right now. You can connect it in **Settings → Integrations → GitHub**.
> 
> Once that's done, milestones are managed directly in GitHub — you'd set one up in the piper-test repo under Issues → Milestones.
> 
> Want help thinking through what should be in the beta launch milestone in the meantime? Happy to work through the scope with you.

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or make changes in any repositories from chat right now. You can connect it in **Settings → Integrations → GitHub**.
> 
> Once that's done, milestone creation is something you'd handle directly in GitHub — that one's not something I can do from chat even with the integration connected. GitHub's milestone UI is under the Issues tab in your repo.
> 
> What I *can* do once GitHub is connected: create issues, track what's open, analyze the repo, and pull status into your planning. Want help thinking through what should be scoped into the beta launch milestone in the meantime?

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or make changes in any repository from chat right now. You can connect it in **Settings → Integrations → GitHub**.
> 
> Once that's done, milestones are managed directly in GitHub — you'd set one up in the repository's Issues tab under Milestones.
> 
> That said, if you want to think through what should go into the beta launch milestone — scope, success criteria, what issues to group under it — happy to work through that with you now.

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or make changes in any repository from chat right now. You can connect it in **Settings → Integrations → GitHub**.
> 
> Once that's done, I can help you work with issues, PRs, and other repo activity — though milestones specifically are managed directly in GitHub rather than from chat.
> 
> Want help thinking through what should go into the beta launch milestone in the meantime? I can help you draft the scope, success criteria, or a list of issues to file once you're connected.

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or make changes in any repositories from chat right now. You can connect it in **Settings → Integrations → GitHub**.
> 
> Once that's done, milestones are created directly in GitHub — on the repository's Issues page under Milestones. That's where you'd set the title, due date, and description for your beta launch milestone.
> 
> Anything else I can help with in the meantime?

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or make changes in any repository from chat right now. You can connect it in **Settings → Integrations → GitHub**, and once that's done I can work with your repos directly.
> 
> Milestones specifically are also created in GitHub's UI — even with the integration connected, that's not something I can do from chat. You'd set that up directly in the repository under **Issues → Milestones**.
> 
> What I *can* help with in the meantime: drafting the milestone details — name, due date, description, success criteria — so you have everything ready to paste in.

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or make changes in any repositories from chat right now. You can connect it in **Settings → Integrations → GitHub**.
> 
> Once that's done, milestones are managed directly in GitHub — you'd create it there under the repo's Issues → Milestones section.
> 
> In the meantime, I can help you think through what should go into the beta launch milestone — scope, success criteria, what issues to group under it — if that's useful?

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or change anything there right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, GitHub work like creating milestones is available from chat.
> 
> That said, milestones are actually created and managed directly in GitHub's repository settings rather than through chat — so even after connecting, you'd set that one up over in the piper-test repo itself.
> 
> Want help thinking through what should go into the beta launch milestone in the meantime? I can help you draft the scope, success criteria, or a list of issues to track against it.

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't read or change anything there right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, GitHub work like creating milestones is available from chat.
> 
> That said, milestones are created directly in GitHub rather than through chat even with the integration connected — that one lives in the repo's Issues tab.
> 
> Want help thinking through what should go *into* the beta launch milestone in the meantime? I can help you draft the scope, identify blockers to watch for, or sketch out the issues you'd want to file.

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat. You can connect it in **Settings → Integrations → GitHub**, and once that's done I'll be able to file issues directly.

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub**, and once that's done I'll be able to file issues directly.

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, creating issues is straightforward from here.

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, creating issues is straightforward from here.

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": true})

> GitHub isn't connected to your account yet, so I can't create issues from chat right now. You can connect it in **Settings → Integrations → GitHub** — once that's done, creating issues is straightforward from here.

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false})

> A few approaches depending on what you want to get out of it:
> 
> **If the team is burned out or conflict-averse** — Start with something low-stakes like "rose/bud/thorn" or "sailboat" (wind = what propels us, anchors = what slows us). The metaphor gives people permission to be honest without it feeling like a complaint session.
> 
> **If you want actionable output** — "Start/Stop/Continue" is hard to beat. Fast to run, easy to prioritize, and the output maps directly to commitments. The risk is it can feel rote if you run it every sprint.
> 
> **If there's something specific the team needs to address** — Design the retro around it. Pick a format that surfaces that tension specifically rather than hoping it comes up in an open format.
> 
> A few things that make or break retros regardless of format:
> 
> - **Timebox the venting.** Give people space to surface problems, then pivot hard to "what do we actually change." Without the pivot, retros become complaint sessions.
> - **Leave with 1–3 action items max**, with owners. More than that and nothing gets done.
> - **Rotate facilitators** if you can — the PM running every retro subtly shapes what gets said.
> - **Follow up on last retro's actions** at the start. If you never close the loop, people stop believing the retro matters.
> 
> What's the context — is this a team that's been doing retros for a while, or are you establishing the practice? That changes which format I'd lean toward.

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false})

> A few approaches that tend to work well, depending on what your team needs:
> 
> **If you want honest signal on what's actually broken:**
> Start/Stop/Continue is the workhorse for a reason — it's low-friction and gives you actionable buckets. The key is making sure "stop" doesn't turn into a complaint session. Timebox it and push for specifics: not "communication is bad" but "we found out about the API change in standup instead of a Slack heads-up."
> 
> **If the team is stuck in patterns or feels like retros aren't changing anything:**
> Try a "4Ls" format (Liked, Learned, Lacked, Longed for). The "Longed for" column in particular surfaces aspirational stuff that Start/Stop/Continue misses — things people want but haven't articulated as problems yet.
> 
> **If psychological safety is low:**
> Run it async first. Have people submit items anonymously before the meeting, then cluster them together as a group. This surfaces things that wouldn't come up in a room where one person dominates.
> 
> **A few things that make any format better:**
> - Vote on items before discussing — keeps the loudest voice from setting the agenda
> - Pick *one* action item, assign it to a specific person, and open the next retro by checking on it. Retros die when nothing visibly changes.
> - 60–75 minutes is usually the right window. Longer and energy drops; shorter and you don't get to real issues.
> 
> What's the context — is this a team that's been running retros for a while, or are you setting one up fresh? That changes what I'd lean toward.

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false})

> A few approaches that tend to work well, depending on what you're optimizing for:
> 
> **If the team is burned out or guarded** — Start with something low-stakes and anonymous. Tools like EasyRetro or Retrium let people add cards without their name attached, which surfaces things that wouldn't come up in a room where everyone can see who's typing. Give 5-10 minutes of silent writing before anyone shares.
> 
> **If you want energy and honest signal** — The classic Start / Stop / Continue format still holds up. Simple enough that nobody's confused about where to put a thought, structured enough to drive actual action items. The trap is spending all the time on Stop and running out of time for Start — so timeboxing each column (say, 10 min each) helps.
> 
> **If the team has recurring themes that never get resolved** — Try a format that explicitly surfaces patterns, like a 4Ls (Liked, Learned, Lacked, Longed For), or just open with "what did we say last retro we'd do differently?" before anything else. Accountability to the prior retro's actions is usually the thing teams skip.
> 
> **A few structural things that make any format better:**
> 
> - Appoint a facilitator who isn't the team lead — people speak more freely
> - Cap the retro at 60–75 min; beyond that, energy drops fast
> - End with 2–3 concrete action items, each with an owner and a due date. Not a list of 10 vague intentions
> - Rotate formats every few sprints so it doesn't become rote
> 
> What's the context — is this a team that's been doing retros for a while, or are you setting one up fresh? That changes which format I'd push you toward.

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is stuck in surface-level feedback** — try a format that separates observation from interpretation. "Timeline retro" works well: everyone plots events on a shared timeline, then you look for patterns together rather than jumping straight to "what went wrong."
> 
> **If psychological safety is the issue** — anonymous input first (a quick async survey or silent sticky notes before the meeting), then discuss themes rather than attributing specific comments. Tools like EasyRetro or even a Google Form work fine for the async collection.
> 
> **The classic Start/Stop/Continue** is underrated when run well. The key is grouping and dot-voting *before* discussion, so you're not spending 40 minutes on one person's pet issue. Time-box the discussion per cluster, not per item.
> 
> **A few things that tend to make or break retros regardless of format:**
> 
> - Timebox ruthlessly — 60–75 min max for a two-week sprint
> - End with 1–3 action items with owners, not a wishlist
> - Open the *next* retro by reviewing those action items — creates accountability and signals the feedback actually matters
> - Rotate facilitation if the same person always runs it; it changes the dynamic noticeably
> 
> What's the situation you're working with? Team size, remote vs. in-person, and whether trust is high or low would help me give you something more specific.

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false})

> A few things make retros actually useful vs. just a ritual:
> 
> **Pick a format that fits the moment.** The classic Start/Stop/Continue works well for steady-state teams. If there was a specific incident or a rough sprint, 4Ls (Liked, Learned, Lacked, Longed For) or a timeline retro gives people more structure to process what happened. For a team that tends to stay surface-level, "Mad/Sad/Glad" can unlock more honest emotional signal.
> 
> **Timebox ruthlessly.** 60–75 min is usually the sweet spot. If you're running it async-first (Miro, EasyRetro, etc.), give people 24–48 hours to add items before you meet, so the sync time goes to discussion, not writing.
> 
> **The output that actually matters is the action items.** One or two concrete things, each with an owner and a deadline — not a list of 10 things nobody does. I'd rather leave a retro with one real commitment than a wall of sticky notes.
> 
> **Rotate facilitation.** If you always run it, you can't fully participate, and the team never owns the process. Even rotating once every few sprints changes the dynamic.
> 
> A common failure mode: teams spend 45 minutes generating observations and 5 minutes on actions. Flip that ratio and your retros get a lot more traction.
> 
> What's the context — are you setting one up for the first time, or trying to fix one that's gone stale?

