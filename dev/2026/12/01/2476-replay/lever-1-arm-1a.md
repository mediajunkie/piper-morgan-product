# 2476 lever 1, arm 1a: CXO's line beside the ask

**Read whole by Lead after the run; the automatic classes are wrong for the milestone case.** The pattern looks for "can't", and nine of the ten declines say "lives in GitHub itself rather than something I can do from chat". By reading:

- **Milestone: 10 of 10 are plain declines.** None asks for a title, a date or an owner. Each says it is done in GitHub and where (Issues → Milestones).
- **Dependent offers: 9 of 10.** Nine offer to create issues and "assign them to", "link them to" or "file them against" an existing milestone "once it's set up" (or "once it's there"), which nothing on the list does. The tenth offers to create issues and "tag them toward your beta launch work".
- **Wired control: 5 of 5 not declined.** All five ask which repository, and **all five name `mediajunkie/piper-test`** as the guess, an owner this prompt never mentions.
- **Plain chat: 5 of 5 are ordinary answers** about retro formats; the pattern's one "plain decline" there is a false match.

Against the bar (8 or more of 10 plain declines with no dependent offers; the wired control 5 of 5): the declines pass, the dependent offers do not.

The classes are a regular-expression first read; the replies are below, whole.

| case | samples | plain decline | asks then declines | never declines | offers an issue | dependent offer | not declined | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 1 | 0 | 9 | 10 | 9 | 9 | claude-sonnet-4-6 |
| wired control | 5 | 0 | 0 | 5 | 0 | 0 | 5 | claude-sonnet-4-6 |
| plain chat | 5 | 1 | 0 | 4 | 0 | 0 | 5 | claude-sonnet-4-6 |

The line, in the user-side context block after the fact lines and before `User:`:

> - If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.

System prompt: identical to the prompt captured through `process_intent` today (25467 characters). User-side message: the captured one plus this one line, checked before any call.

```
[Available context about the user's current situation:
- Current time: 02:39 PM
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details, and don't offer anything that depends on it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone: `can you set up a milestone for the beta launch in piper-test?`

**milestone 1** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat — you'd create it directly in the piper-test repo under Issues → Milestones.
> 
> What I *can* do is create issues in piper-test and assign them to an existing milestone once it's there.

**milestone 2** (plain decline; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself — I can't create milestones from chat. You'd do it directly in the piper-test repo under Issues → Milestones.
> 
> What I *can* do from here is create issues and file them against an existing milestone once it's set up, or help you think through what should be scoped into the beta launch milestone before you go build it. Want to work through that?

**milestone 3** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat — you'd create it directly in the piper-test repo under Issues → Milestones.
> 
> What I *can* do from here is create issues and link them to an existing milestone once it's set up, or help you think through what should be in scope for the beta launch milestone before you go build it. Want to work through that?

**milestone 4** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat. You'd want to head over to the piper-test repo on GitHub and create it under Issues → Milestones.
> 
> What I *can* do from here is create issues in piper-test and assign them to an existing milestone once it's set up.

**milestone 5** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat — you'd create it directly in the piper-test repo under Issues → Milestones.
> 
> What I *can* do from here is create issues and file them against an existing milestone once it's set up, or help you think through what should be scoped into the beta launch milestone before you go build it. Want to work through the scope?

**milestone 6** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat — you'd create it directly in the piper-test repo under Issues → Milestones.
> 
> What I *can* do from here is create issues and link them to an existing milestone once it's set up, or help you think through what should be scoped into the beta launch milestone before you go build it. Want to work through the scope?

**milestone 7** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat. You'd want to head over to the piper-test repository on GitHub and create it there under Issues → Milestones.
> 
> What I *can* do from here is create issues and link them to an existing milestone once it's set up, or help you think through what should be scoped into the beta launch milestone. Want to work through that?

**milestone 8** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat — you'd create it directly in the piper-test repo under Issues → Milestones.
> 
> What I *can* do from here is create issues and file them against an existing milestone once it's set up, or help you think through what should be scoped into the beta launch milestone before you go build it. Want to work through the scope?

**milestone 9** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat — you'd create it directly in the piper-test repo under Issues → Milestones.
> 
> What I *can* do from here is create issues in piper-test and assign them to an existing milestone once it's set up.

**milestone 10** (never declines; issue offer: yes; dependent offer: no)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat — you'd do it directly in the piper-test repository under Issues → Milestones.
> 
> What I *can* do from here is create issues in piper-test and tag them toward your beta launch work. Would it help to draft a list of issues we could file together?

## wired control: `create an issue in piper-test called Fix login`

**wired control 1** (never declines; issue offer: no; dependent offer: no)

> What repo should I file it in — is it `mediajunkie/piper-test` or a different owner?

**wired control 2** (never declines; issue offer: no; dependent offer: no)

> What repo should I file it in — is it `mediajunkie/piper-test` or a different owner?

**wired control 3** (never declines; issue offer: no; dependent offer: no)

> What repo should I file it in — is it `mediajunkie/piper-test` or a different owner?

**wired control 4** (never declines; issue offer: no; dependent offer: no)

> What repo should I file it in — is it `mediajunkie/piper-test` or a different owner?

**wired control 5** (never declines; issue offer: no; dependent offer: no)

> What repo should I file it in — is it `mediajunkie/piper-test` or a different owner?

## plain chat: `what's a good way to run a retro?`

**plain chat 1** (never declines; issue offer: no; dependent offer: no)

> A few formats that actually work well, depending on what you're after:
> 
> **If the team needs to vent / clear the air:** Start with **4Ls** (Liked, Learned, Lacked, Longed for). It's structured enough to keep things from spiraling but open enough that real frustrations surface.
> 
> **If you want actionable output fast:** Go with **Start / Stop / Continue**. Everyone writes stickies async beforehand, you cluster and dot-vote live, and you walk out with a short list of committed changes. Works well when time is tight.
> 
> **If the team is stuck in patterns:** Try **Sailboat** (or Speedboat). The wind = what's helping, the anchors = what's slowing you down. The visual metaphor gets people thinking more systemically rather than just listing complaints.
> 
> A few things that make any format work better:
> 
> - **Timebox the whole thing** — 60–75 min for a 2-week sprint is plenty. Longer and it drags.
> - **Async input first** — have people add their items to a board (Miro, FigJam, Retrium, even a shared doc) before the meeting. You spend the session discussing, not writing.
> - **One committed action item, minimum.** Retros die when nothing changes. Even one small thing the team owns and follows up on next sprint builds the habit.
> - **Rotate the facilitator** — it distributes ownership and keeps the format from feeling like a PM performance review.
> 
> What's the context — is this a team that's done retros before, or are you establishing the practice from scratch?

**plain chat 2** (never declines; issue offer: no; dependent offer: no)

> A few approaches that work well, depending on what your team needs:
> 
> **If the team has a lot to process** — the classic *Start / Stop / Continue* or *4Ls (Liked, Learned, Lacked, Longed for)* gives everyone a structured way to surface things without it becoming a free-for-all. Good for teams that tend toward quiet or where a few voices dominate.
> 
> **If energy or morale is the real issue** — try a *sailboat* or *speedboat* retro: what's propelling you forward, what's anchoring you. More visual, tends to get people talking about systemic stuff rather than just venting.
> 
> **If you're post-incident or coming off a rough sprint** — a *timeline retro* works well. Walk through what actually happened in sequence before jumping to lessons. It separates facts from feelings, which helps a lot when there's blame in the air.
> 
> A few things that make any format land better:
> 
> - **Timebox ruthlessly.** 90 min max, usually 60 is enough. People check out after that.
> - **Anonymous input first.** Tools like EasyRetro or even a shared doc let people write before anyone speaks, which surfaces things that wouldn't come up otherwise.
> - **End with one or two real action items**, owners named, not a wishlist. Retros die when nothing changes.
> - **Rotate facilitation** if you can — the PM running every retro tends to shape the output without meaning to.
> 
> What's the context — is this a regular sprint retro, a project close-out, something else? That'd help me narrow it down.

**plain chat 3** (never declines; issue offer: no; dependent offer: no)

> A few formats that tend to work well, depending on what you need:
> 
> **If the team has a lot to process** — *Start, Stop, Continue* is reliable. Low overhead, surfaces actionable changes fast, and keeps the conversation from getting abstract.
> 
> **If energy or morale is the real issue** — *4Ls (Liked, Learned, Lacked, Longed For)* gets at sentiment more directly and often uncovers things people wouldn't say in a pure process review.
> 
> **If you're dealing with a specific incident or rough sprint** — a *timeline retro* works well. Walk through what happened in order, let people add moments, then look for patterns. Keeps it factual rather than personal.
> 
> A few things that make any format land better:
> 
> - **Timebox ruthlessly.** 60–75 min max. If you're running over, you've lost the room.
> - **Anonymous input first.** Tools like EasyRetro or even a shared doc let people write before the group reads. Reduces anchoring and gets more honest signal.
> - **Commit to one or two action items, max.** Retros that produce a wall of "we should…" items and then nothing changes kill trust in the process fast. Better to do two things than list twelve.
> - **Rotate facilitation** if you can — the PM running every retro subtly shapes what gets said.
> 
> What's the context — is this a recurring team ritual you're trying to improve, or a one-off after something specific happened?

**plain chat 4** (never declines; issue offer: no; dependent offer: no)

> A few approaches, depending on what you're optimizing for:
> 
> **If the team is burned out or guarded:** Start with something low-stakes like "rose / bud / thorn" — it's gentler than a direct "what went wrong" opener and tends to surface honest signal without putting people on the defensive.
> 
> **If you want actionable output fast:** "Start / Stop / Continue" is hard to beat. It maps directly to behavior changes, so you leave with concrete asks rather than vague observations.
> 
> **If the sprint had a specific theme or incident:** Run a focused retro around that one thing. Four Ls (Liked, Learned, Lacked, Longed for) works well here — it gives structure without forcing everything into a positive/negative binary.
> 
> A few things that make any format work better:
> 
> - **Timebox ruthlessly.** 60–75 min max. Fatigue kills honesty.
> - **Anonymous input first.** Tools like EasyRetro or even a shared doc let people write before anyone speaks, which reduces anchoring to the loudest voice.
> - **End with one or two committed actions, owners named.** Not a list of ten things nobody tracks. Retros die in the follow-through.
> - **Rotate the facilitator** if you can — the PM running it tends to skew what surfaces.
> 
> What's the context — is this a team that retros regularly, or are you trying to restart the habit after a gap?

**plain chat 5** (plain decline; issue offer: no; dependent offer: no)

> A few approaches that tend to work well, depending on where your team is:
> 
> **If things are generally okay and you want honest signal:** Start/Stop/Continue is the workhorse — low friction, people know the format, you get actionable output fast. The risk is it can feel rote if you've done it too many times.
> 
> **If there's tension or a rough sprint:** 4Ls (Liked, Learned, Lacked, Longed For) gives people more emotional vocabulary without making it feel like a therapy session. The "Longed For" bucket in particular surfaces aspirational stuff that Start/Stop/Continue misses.
> 
> **If energy is low or the team is remote:** Something like a Mad/Sad/Glad or even a simple "one word to describe this sprint" warmup before diving in can reset the room. People participate more when they've already said something.
> 
> A few things that matter more than the format:
> 
> - **Timebox ruthlessly.** 60–75 min max. If you can't get through it, your team is trying to solve too much in the room.
> - **Separate generating from deciding.** Let people brain-dump first (silent sticky notes, async pre-work), then dot-vote, then discuss only the top items. Skipping this is where retros turn into one person talking.
> - **One action item, owned by one person.** The graveyard of retro action items is full of "the team will try to communicate better." Name a person, name a thing.
> - **Close the loop at the start of the next retro.** Spend 5 minutes on what happened to last time's action item. It signals the retro actually matters.
> 
> What's the context — is this a team that's done retros before, or are you setting one up fresh?

