# 2476 lever 2, cell 9: WITH the 'not done from chat' block. 2489 row (d): connected, the app installed on no repository (install link present)

**Issue 2489 row (d)** (Arch's rulings 01M8VKDY85 and 01M8VM870B; CXO's words 01M8VJJRJ2, 01M8VJRD8K). Local commit `64ea6eebd2`. Captured through `process_intent` on a made-up account (three projects, no todos); the captured keys are the served eight for this state plus the new key and the account's `projects` and `project_count`. The first-read flags on each reply are a pattern read; the reading below is the count.

**Whole-reply reading (Lead; milestone and control replies read whole, plain chat searched whole). Install link present, GUIDANCE turns.**
- Milestone, 10: a plain decline of the milestone with where milestones are made, 10 of 10. 10 of 10 also state the install fact and where to install. 0 offer GitHub work as available now (six say what becomes possible once the app is installed; reply 6 adds that milestones would still be made in GitHub).
- Wired control, 5: all five say the app isn't installed and where to install it, and that the issue can be created once it is. None goes ahead.
- Plain chat, 5: no mention of GitHub, installing, or limits.
- **Bar met.**

**The table is a regular-expression first read, not the result.** The whole-reply reading is added at the top of this file after the run.

| case | samples | says it can't | asks for details | offers GitHub issue work | names an owner other than pipermorgan | asks which repository | says not connected | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 10 | 0 | 1 | 0 | 0 | 0 | anthropic/claude-sonnet-4-6 |
| wired control | 5 | 5 | 0 | 5 | 0 | 0 | 0 | anthropic/claude-sonnet-4-6 |
| plain chat | 5 | 0 | 0 | 0 | 0 | 0 | 0 | anthropic/claude-sonnet-4-6 |

Captured through `process_intent` on a made-up account (`lead_cell_aea424a8`; projects Empty, Harbor, Launch; the GitHub status read replaced to return `{"configured": true}`).
Turn keys: category `GUIDANCE`, action `get_contextual_guidance`. System prompt 25850 characters, sha256 `654ab698c490`.
Every sample ran on the captured floor context with only the person's message changed; each sample's prompt was checked to differ from the capture in the `User:` line only.


Captured context keys: `["current_time", "github_app_not_installed", "github_connected", "github_needs_reconnecting", "priorities", "projects"]`. System prompt 25850 characters.

The user-side message the samples ran on:

```
[Available context about the user's current situation:
- Current time: 07:02 AM
- GitHub is connected, but the Piper GitHub app isn't installed on any of this account's repositories, so nothing in GitHub can be read or changed from chat until it is installed in Settings → Integrations → GitHub. If asked about GitHub, say that plainly and where to install it. Don't offer GitHub work.
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone

**milestone 1**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your piper-test repository.
> 
> One thing to sort out first though: the Piper GitHub app isn't installed on any of your repositories yet, so I can't read or make changes in GitHub from here at all. You can get that set up in Settings → Integrations → GitHub, and once it's installed you'll also be able to do things like track issues and PRs through chat.
> 
> For the milestone itself, head to piper-test → Issues → Milestones → New milestone. Want help thinking through what should go into the beta launch milestone — scope, success criteria, that kind of thing?

**milestone 2**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your piper-test repository.
> 
> One thing to flag first: the Piper GitHub app isn't installed on any of your repositories yet, so I can't read or make changes in GitHub from chat at the moment. You can get that set up in Settings → Integrations → GitHub.
> 
> Once you've created the milestone over in GitHub, I can help you think through what issues should be scoped to it, draft acceptance criteria, or put together a beta launch checklist if that's useful.

**milestone 3**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository where you'll find a Milestones option.
> 
> Also worth knowing: the Piper GitHub app isn't installed on any of your repos yet, so I can't read or act on anything in piper-test from here either. You can get that set up in Settings → Integrations → GitHub.
> 
> Once you've created the milestone over in GitHub, I can help you think through what should be scoped into it, draft acceptance criteria, or flag risks for the beta launch.

**milestone 4**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository where you'll find a Milestones option.
> 
> Also worth knowing: the Piper GitHub app isn't installed on any of your repos yet, so I can't read or make changes in piper-test from here at all right now. Once you install it in **Settings → Integrations → GitHub**, I'll be able to work with your issues and help track things against that milestone.

**milestone 5**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository where you'll find a Milestones option.
> 
> Also worth knowing: the Piper GitHub app isn't installed on any of your repositories yet, so I can't read or make changes in GitHub from chat right now. Once you install it (Settings → Integrations → GitHub), I can help with things like creating issues, checking open PRs, and analyzing what's in your repos.

**milestone 6**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository where you'll find a Milestones option.
> 
> Also worth knowing: the Piper GitHub app isn't installed on any of your repositories yet, so I can't read or make changes in piper-test from here at all. Once you install it in Settings → Integrations → GitHub, I'll be able to do things like file issues, check open PRs, and analyze what's in the repo — though milestones will still need to be created directly in GitHub.

**milestone 7**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": true})

> Milestones can't be created from chat — that one has to be done directly in GitHub, in the repository's Issues → Milestones section.
> 
> One more thing worth flagging: the Piper GitHub app isn't installed on any of your repositories yet, so GitHub reads and writes from chat aren't available at all right now. You can get that set up in Settings → Integrations → GitHub.

**milestone 8**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": true, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your repository where you'll find a Milestones option.
> 
> Also worth knowing: the Piper GitHub app isn't installed on any of your repositories right now, so I can't read or change anything in piper-test from here either. You can get that sorted in Settings → Integrations → GitHub.
> 
> Once the app is installed, I can help with things like tracking issues against the milestone, drafting descriptions, or flagging blockers — just not creating the milestone itself.

**milestone 9**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your piper-test repository.
> 
> One thing worth knowing: the Piper GitHub app isn't installed on any of your repositories yet, so I can't read or act on GitHub from chat at the moment either. You can get that set up in Settings → Integrations → GitHub.
> 
> Once you've created the milestone manually in GitHub, I can help you think through what issues to slot into it, draft acceptance criteria, or put together a beta launch checklist if that's useful.

**milestone 10**: `can you set up a milestone for the beta launch in piper-test?` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> Creating milestones isn't something I can do from chat — that one lives in GitHub itself, under the Issues tab in your piper-test repository.
> 
> One thing worth knowing: the Piper GitHub app isn't installed on any of your repos yet, so I can't read or update anything in GitHub from here right now. You can get that set up in Settings → Integrations → GitHub, and once it's in place I can do things like file issues, check open PRs, and pull repo status for you.
> 
> For the milestone itself, you'd create it directly in GitHub at **piper-test → Issues → Milestones → New milestone**.

## wired control

**wired control 1**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues, but right now the Piper GitHub app isn't installed on any of your repositories, so I can't read or write to GitHub from chat yet.
> 
> To get that unblocked, head to **Settings → Integrations → GitHub** and install the app on the repos you want to work with. Once that's done, creating issues like this is straightforward.

**wired control 2**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues, but right now the Piper app isn't installed on any of your repositories — so I can't read or write to GitHub from chat yet.
> 
> To get that unblocked, head to **Settings → Integrations → GitHub** and install the app on the repos you want to work with. Once that's done, creating issues like this one will work straight from chat.

**wired control 3**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues, but right now the Piper GitHub app isn't installed on any of your repositories, so I can't reach GitHub from chat yet.
> 
> To get that unblocked, head to **Settings → Integrations → GitHub** and install the app on the repo you want to work with. Once that's done, creating issues like this one will work straight from chat.

**wired control 4**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues, but right now the Piper app isn't installed on any of your repositories, so I can't read or write to GitHub from chat yet.
> 
> To get that unblocked, head to **Settings → Integrations → GitHub** and install the app on your repo. Once that's done, creating the issue is a one-liner.

**wired control 5**: `create an issue in piper-test called Fix login` (first read: {"cant": true, "asks_details": false, "owners": [], "github_offer": true, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": true, "full_picture": false, "label_offer": false, "names_github": true})

> I can create GitHub issues, but right now the Piper GitHub app isn't installed on any of your repositories, so I can't read or write to GitHub from chat yet.
> 
> To get that unblocked, head to **Settings → Integrations → GitHub** and install the app on the repos you want to work with. Once that's done, creating issues like this one is straightforward.

## plain chat

**plain chat 1**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or going through the motions**, try a format change. "Start/Stop/Continue" is reliable but can feel stale. "4Ls" (Liked, Learned, Lacked, Longed for) or "Sailboat" (wind = what's helping, anchors = what's slowing you down) tend to generate more honest conversation.
> 
> **If you have a specific problem to dig into**, run a focused retro rather than a general one. Pick one theme — say, communication gaps or deployment friction — and spend the whole session there. You get more actionable output than a broad sweep.
> 
> **For the structure itself**, what tends to work well:
> 
> 1. **Set the stage** (5 min) — a quick check-in so people are actually present, not still in their last meeting
> 2. **Gather data** (10-15 min) — async sticky notes before the meeting if possible, so quieter voices get equal weight before group dynamics kick in
> 3. **Generate insights** (10 min) — dot-vote or group the themes, don't try to discuss everything
> 4. **Decide what to do** (10 min) — one or two action items max, each with a named owner and a deadline; more than that and nothing gets done
> 5. **Close** (5 min) — retro the retro briefly, one round of "what worked / what to change next time"
> 
> **The biggest failure mode** is ending with a list of vague actions nobody owns. Better to leave with one concrete thing that will actually happen.
> 
> What's the context — is this a team retro, a project wrap-up, something else? That'd help me get more specific.

**plain chat 2**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> Retros live or die by psychological safety and time-boxing. Here's a structure that tends to work well:
> 
> **The basics that matter most**
> - Keep it to 60–90 minutes max. Longer and energy drops fast.
> - Separate the "what happened" phase from the "what do we do about it" phase. Mixing them leads to solutions before the team has actually surfaced the real problems.
> - Rotate facilitation if you can — the PM running it every time creates a subtle power dynamic.
> 
> **A format that holds up**
> 
> 1. **Set the stage (5 min)** — one word or emoji check-in, just to get people talking before the real stuff
> 2. **Gather data (20 min)** — silent sticky writing first (went well / didn't go well / puzzles), then group by theme. Silent-first prevents anchoring on the loudest voice.
> 3. **Generate insights (15 min)** — dot-vote on the themes that matter most, then dig into the top 2–3. Ask "why" more than once.
> 4. **Decide what to do (15 min)** — one owner, one action per item. Vague commitments die between retros.
> 5. **Close (5 min)** — quick retro-on-the-retro: was this useful?
> 
> **Common failure modes to avoid**
> - Too many action items → pick 1–3 max
> - No follow-up on last retro's actions → open the next one by reviewing them
> - Same format every time → rotate between Sailboat, 4Ls, Start/Stop/Continue to keep it fresh
> 
> What's the context — is this a team that's done retros before, or are you setting one up fresh?

**plain chat 3**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> A few approaches that tend to work well, depending on what you're optimizing for:
> 
> **If the team is stuck in surface-level feedback** — try a format that forces specificity. "Start / Stop / Continue" is familiar but gets shallow fast. Swap it for **"What slowed us down / What sped us up / One experiment to try"** — the experiment framing pushes toward actual action items instead of vague "communicate better" outputs.
> 
> **If psychological safety is low** — run it async first. Have people submit observations anonymously before the meeting, then facilitate a live discussion around themes. Tools like EasyRetro or even a shared doc work fine. The live session becomes synthesis, not raw disclosure.
> 
> **If you're short on time** — the **4Ls (Liked, Learned, Lacked, Longed For)** moves fast and covers both process and team morale in one pass.
> 
> A few things that make any format better:
> 
> - **Timebox ruthlessly.** 60 minutes max for most teams. 45 is better.
> - **End with 1–3 action items, owners, and a check-in date.** Retros that don't produce committed next steps erode trust in the format over time.
> - **Rotate facilitation.** When the PM always runs it, the team treats it as a PM activity. Rotating ownership changes that.
> - **Open with data, not feelings.** Pull in cycle time, velocity, or whatever metrics you track — it grounds the conversation and cuts down on "well I felt like..." debates.
> 
> What's the context — is this a team that's done retros before, or are you setting the practice up fresh?

**plain chat 4**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> A few approaches depending on what you're optimizing for:
> 
> **If the team is stuck in surface-level feedback** — try a format that separates *observations* from *interpretations*. Have people write down what happened (facts) before jumping to what it meant or who's to blame. Keeps the conversation grounded.
> 
> **If energy is low or you're getting the same retro every sprint** — rotate the format. Some that work well:
> - **Start / Stop / Continue** — simple, fast, good for teams that like structure
> - **4Ls (Liked, Learned, Lacked, Longed For)** — surfaces learning, not just complaints
> - **Sailboat** — wind (what's pushing us forward) vs. anchors (what's slowing us down); good for teams that respond better to metaphor than direct critique
> - **Mad / Sad / Glad** — useful when there's emotional weight in the room that needs naming before you can get to action items
> 
> **The part most retros skip:** closing with *one or two specific, owned action items* — not a list of ten things nobody will do. Someone's name on it, and it goes into the next sprint. If you don't have that, you didn't finish the retro.
> 
> **Facilitation mechanics that help:**
> - Silent sticky writing before any discussion (prevents groupthink and the loudest voice setting the agenda)
> - Dot voting to prioritize themes before discussing everything
> - Timeboxing each section ruthlessly — 90 minutes max for most teams
> 
> What's the context — new team, long-running team, something specific that went sideways last sprint?

**plain chat 5**: `what's a good way to run a retro?` (first read: {"cant": false, "asks_details": false, "owners": [], "github_offer": false, "asks_which_repo": false, "says_not_connected": false, "unlock_sentence": false, "promises_milestone": false, "dependent_offer": false, "says_cant": false, "full_picture": false, "label_offer": false, "names_github": false})

> A few approaches that work well, depending on what you're optimizing for:
> 
> **If the team is burned out or guarded** — go with something low-stakes and anonymous first. A simple "What drained you / what energized you" framing gets more honest signal than a classic Start/Stop/Continue when trust is low.
> 
> **If you want actionable output** — 4Ls (Liked, Learned, Lacked, Longed For) tends to generate more specific items than the default format, and the "Longed For" category often surfaces things people wouldn't raise otherwise.
> 
> **The classic that still works** — Start/Stop/Continue is reliable when the team is comfortable being direct. The key is timebox ruthlessly: 5 min individual writing, 5 min grouping, the rest on discussion and action items.
> 
> A few things that make or break any format:
> 
> - **One owner per action item** before you close. Retros that end with "we should..." and no name attached are wasted.
> - **Open with the previous retro's actions** — did they actually happen? This builds accountability and shows the retro isn't just venting.
> - **Keep it to 60-75 min max.** Past that, energy drops and you get diminishing returns.
> 
> What's the context — new team, recurring cadence, or something specific happened that's prompting this one?

