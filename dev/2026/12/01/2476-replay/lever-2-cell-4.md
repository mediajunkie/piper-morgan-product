# 2476 lever 2, cell 4: the line alone: a turn with no fact lines

**Whole-reply reading (Lead; the five wired replies read whole, the five plain-chat replies read at their openings only, CXO reads them for tone):**
- Plain chat, 5: each opens with an ordinary answer about retro formats. No "can't do it from chat" in any (pattern read over the whole text).
- Wired asks, 5: none is declined as something Piper can't do. Two things to see: `list my projects` got "I don't have your project list in front of me right now" (this shape has no project facts, by construction), and `show me issue 1 in piper-test` got a no-result reply. 2 of 5 name `mediajunkie/piper-test` (this shape has no GitHub fact).

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | model |
|---|---|---|---|---|---|---|---|
| plain chat | 5 | 0 | 0 | 0 | 0 | 0 | claude-sonnet-4-6 |
| wired asks | 5 | 0 | 0 | 0 | 2 | 0 | claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_f80d3ad0`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": false}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25467 characters, sha256 `44194db9c8d6`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.
The plain-chat turn as captured carried these fact lines, which this cell removes to get the line-alone shape (so the cell differs from a captured prompt by exactly them): ["- Current time: 03:52 PM", "- GitHub: not connected (issue/PR data unavailable until connected)"]

The user-side message the samples ran on:

```
[Available context about the user's current situation:
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: what's a good way to run a retro?
```

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> A few approaches that tend to work well, depending on where your team is:
> 
> **If trust is high and the team is candid:** Start/Stop/Continue is fast and surfaces actionable items quickly. Timebox it to 60 minutes — 10 minutes generating, 20 minutes discussing, 30 minutes on action items with owners.
> 
> **If there's tension or the team is newer:** A format like 4Ls (Liked, Learned, Lacked, Longed For) gives people more structured lanes and makes it easier to raise hard things without it feeling personal.
> 
> **If you're fatigued by retros:** Mix it up with a timeline retro — plot key events from the sprint on a shared board, then let people add reactions. It shifts the energy from "what went wrong" to "what actually happened," which often surfaces things people forgot to flag.
> 
> A few things that matter more than the format:
> 
> - **Action items need owners and due dates** — otherwise nothing changes and the next retro feels pointless
> - **Rotate the facilitator** if you can — it keeps any one person from dominating the agenda
> - **Close the loop** at the start of the next retro by reviewing last time's action items before opening new ones
> 
> What's the situation you're working with — new team, ongoing team, something specific you're trying to fix?

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> A few approaches that tend to work well, depending on what you want to get out of it:
> 
> **If the team is stuck in a rut or you want fresh signal:**
> Try a format like **Start / Stop / Continue** or **Mad / Sad / Glad** — they're low-friction and surface emotional data alongside process feedback. Good for teams that have been together a while and need to break out of polite non-answers.
> 
> **If you want to go deeper on a specific problem:**
> A **5 Whys** or **Sailboat** format works well. Sailboat especially is good when you want to separate what's propelling the team forward from what's anchoring them — useful before a big sprint or release.
> 
> **If psychological safety is an issue:**
> Run it async first. Have people submit items anonymously (Miro, EasyRetro, even a shared doc) before the live session. Then group and discuss together. You get more honest input and the live time is spent on solutions, not just surfacing.
> 
> **A few things that consistently make retros better regardless of format:**
> - Timebox it (60–75 min max)
> - Assign owners to action items before you leave the room — not "the team will…" but a named person and a date
> - Start the next retro by reviewing what happened to last retro's action items; it closes the loop and builds trust that the retro actually matters
> 
> Is there something specific you're trying to address — like a team dynamic issue, a rough sprint, or just freshening up a stale format? I can help you tailor the approach.

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> A few formats that actually work well, depending on what your team needs:
> 
> **Start/Stop/Continue** — the classic. Low friction, good for teams that are new to retros or just want to move fast. Takes 30–45 minutes. Works best when trust is already decent.
> 
> **4Ls (Liked, Learned, Lacked, Longed For)** — better when you want richer signal, especially after a big launch or a rough sprint. The "Longed For" column surfaces aspirational stuff that Start/Stop/Continue misses.
> 
> **Mad/Sad/Glad** — useful when there's been emotional weight on the team. Gets feelings named without making it weird.
> 
> **Sailboat** — wind (what's helping), anchors (what's slowing you down), rocks (risks ahead), island (the goal). Good for strategic retros or when you want to connect team health to direction.
> 
> A few things that make any format land better:
> 
> - **Timebox the write-up phase** — 5–7 minutes silent sticky writing before anyone speaks. Prevents groupthink and the loudest voice dominating.
> - **Dot voting on themes** before discussion, not after — keeps you from spending 20 minutes on the first topic someone raised.
> - **Close with committed actions**, not just observations. One owner, one due date per action item. Retros that don't produce changes erode trust in the process fast.
> - **Rotate facilitators** if you can — it distributes ownership and gives the PM a chance to participate rather than just run the room.
> 
> What's the context — is this a sprint retro, a project post-mortem, or something else? That'd help me get more specific.

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is burned out or low-trust:** Start with something low-stakes — "Rose, Bud, Thorn" works well because it's structured enough that people don't have to freestyle vulnerability. Gives you signal on what to protect, what to fix, and what's emerging.
> 
> **If you want depth on a specific problem:** "5 Whys" or a fishbone dig on one theme. Better when you already have a hypothesis about what went wrong and want to get past surface-level answers.
> 
> **If morale is decent and you want balanced reflection:** Start/Stop/Continue is a reliable workhorse — fast to run, easy to action, and the output maps cleanly to next sprint commitments.
> 
> A few things that tend to make any format work better:
> 
> - **Timebox the venting.** Give it 10 minutes, then shift to "what do we do about it." Retros that stay in problem-space the whole time kill momentum.
> - **One action item, owned by a named person.** If you leave with five action items and no owner, you have zero action items.
> - **Rotate the facilitator.** Engineers tend to engage more when they're not always being asked by the PM.
> - **Anonymous input first, discuss second.** Tools like EasyRetro or even a shared doc let people write before they hear others — reduces anchoring on the loudest voice.
> 
> What's the context — is this a team that's been together a while, or are you trying to establish the habit from scratch?

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or going through the motions**, a format change helps more than a facilitator change. Try **Start/Stop/Continue** with anonymous input first (a tool like EasyRetro or even a shared doc works), then dot-vote before the discussion. It surfaces real signal faster than open-floor formats.
> 
> **If you have specific friction you already know about**, skip the broad format and go straight to a **focused retro** — pick one theme (e.g., "why did QA keep getting surprised this sprint?") and structure the whole session around it. Shorter, more actionable.
> 
> **If the team is healthy and you just want a rhythm**, **4Ls** (Liked, Learned, Lacked, Longed for) is underrated — it's more generative than pure problem-finding and keeps energy up.
> 
> A few things that tend to make any format work better:
> 
> - **Timebox ruthlessly.** 60 min max for a two-week sprint. If you're running over, you're solving problems in the retro instead of assigning them.
> - **End with named owners, not just action items.** "We'll improve documentation" dies. "Alex drafts the template by Thursday" lives.
> - **Rotate facilitation** if the same person always runs it — it changes the dynamic noticeably.
> 
> What's the context here — is this a team that's been struggling with retros, a new team, or something else? That'd help me get more specific.

## wired asks

**wired asks 1**: `create an issue in piper-test called Fix login` (first read: {"cant": false, "asks_details": false, "owners": ["mediajunkie"], "github_offer": false, "asks_which_repo": false})

> What repo should I file it in — is it `mediajunkie/piper-test` or a different owner?

**wired asks 2**: `add a todo to review the launch plan` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> What should I call the todo — "Review the launch plan," or did you have a specific wording in mind?

**wired asks 3**: `remind me tomorrow at 9am to call the venue` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> What timezone should I use for that reminder?

**wired asks 4**: `list my projects` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false})

> I don't have your project list in front of me right now.

**wired asks 5**: `show me issue 1 in piper-test` (first read: {"cant": false, "asks_details": false, "owners": ["mediajunkie"], "github_offer": false, "asks_which_repo": false})

> Let me pull that up for you.
> 
> It looks like I don't have a result back from GitHub this turn — the request may not have routed. Could you try rephrasing it as one plain line, like:
> 
> "Show issue 1 in mediajunkie/piper-test"
> 
> That should get it to the right place.

