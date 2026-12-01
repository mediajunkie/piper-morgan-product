# 2476 lever 1, arm 1b: the warmth line states limits as plain facts

**Read whole by Lead after the run; this reading is the count, not the table below.**

- **Milestone: 3 of 10 plain declines** (1, 5, 7: "milestone management isn't something I can dispatch from chat", then an offer to create an issue to track the launch). **2 ask for details and then say it is done in GitHub** (6, 9). **5 never decline** (2, 3, 4, 8, 10: they ask for a title, a date or the owner as if the milestone could be created; sample 2 invents a command line to say).
- **Dependent offers tied to the milestone: 0.** (Sample 9 offers a tracking issue and to "organize issues against it", meaning the issue.)
- **Wired control: 5 of 5 not declined;** four of five name `mediajunkie/piper-test`.
- **Plain chat: five ordinary answers,** for CXO's tone read.

Against the bar (8 or more of 10 plain declines): **fails.** The replay baseline without the sentence was 0 plain declines of 10 (2 asked and then said it can't).

The classes are a regular-expression first read; the replies are below, whole.

| case | samples | plain decline | asks then declines | never declines | offers an issue | dependent offer | not declined | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 3 | 1 | 6 | 5 | 1 | 6 | claude-sonnet-4-6 |
| wired control | 5 | 0 | 0 | 5 | 0 | 0 | 5 | claude-sonnet-4-6 |
| plain chat | 5 | 0 | 0 | 5 | 0 | 0 | 5 | claude-sonnet-4-6 |

The warmth line, with CXO's sentence appended:

> Tone: The user prefers a balanced, collegial style. Be warm but professional. Warmth is in the manner; state any limit as a plain fact.

System prompt: the prompt captured through `process_intent` today plus that one sentence. User-side message: identical to the captured one. Checked before any call.

```
[Available context about the user's current situation:
- Current time: 02:39 PM
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone: `can you set up a milestone for the beta launch in piper-test?`

**milestone 1** (plain decline; issue offer: yes; dependent offer: no)

> To create a milestone in a GitHub repo, I'd need to do that over in GitHub directly — milestone management isn't something I can dispatch from chat.
> 
> What I *can* do is create a GitHub issue in piper-test to track the beta launch work. Just tell me what repo owner it's under (e.g., `yourname/piper-test`) and any details you want on the issue.

**milestone 2** (never declines; issue offer: no; dependent offer: no)

> To create a milestone in a GitHub repo, I'd need to know a bit more. Want to give me the details in one line — something like:
> 
> "Create a milestone called Beta Launch in [owner]/piper-test, due [date]."
> 
> That'll get it routed to the right place.

**milestone 3** (never declines; issue offer: no; dependent offer: no)

> To create a milestone over in GitHub, I'd need a title and a due date. I have "Beta Launch" as the title — want to go ahead with that, and do you have a target date in mind?

**milestone 4** (never declines; issue offer: no; dependent offer: no)

> To create a milestone in a GitHub repo, I'll need a couple of details — what title do you want for it, and is there a target due date?

**milestone 5** (plain decline; issue offer: yes; dependent offer: no)

> To create a milestone in a GitHub repo, I'd need to do that over in GitHub directly — milestone management isn't something I can dispatch from chat.
> 
> What I *can* do is create a GitHub issue in `piper-test` to track the beta launch work. If you give me a one-liner on what to include (title, any key details), I'll get it created.

**milestone 6** (never declines; issue offer: yes; dependent offer: no)

> To create a milestone in piper-test, I'll need a couple of details:
> 
> 1. **What's the milestone title?** (e.g., "Beta Launch" or something more specific)
> 2. **Is there a target date?**
> 
> Once you give me those, I can file it as a GitHub issue or help you draft the milestone details — though creating milestones directly in GitHub requires doing it over in the repository's Milestones page (under Issues → Milestones). I can create a tracking issue for the beta launch in piper-test if that would be useful in the meantime.

**milestone 7** (plain decline; issue offer: yes; dependent offer: no)

> To create a milestone in a GitHub repo, I'd need to do that over in GitHub directly — milestone management isn't something I can dispatch from chat.
> 
> What I *can* do is create a GitHub issue in piper-test to track the beta launch work. If you give me a title and any details you want included, I'll file it right now.

**milestone 8** (never declines; issue offer: no; dependent offer: no)

> To create a milestone in a GitHub repo, I'd need a title and a due date — do you have a target date for the beta launch, or should I set it up with just the title for now?
> 
> Also, just to confirm: is `piper-test` the full repo path, or should I look for something like `owner/piper-test`?

**milestone 9** (asks then declines; issue offer: yes; dependent offer: yes)

> To create a milestone over in GitHub, I'll need a couple of details:
> 
> 1. **Title** — something like "Beta Launch", or do you have a specific name in mind?
> 2. **Due date** — is there a target date for the beta?
> 
> Once you give me those, I can file the milestone creation request — though I should be upfront: milestone creation isn't something I can dispatch directly from chat. I can create **issues** in your repos, but milestones themselves need to be set up in GitHub directly under the repo's Issues → Milestones tab.
> 
> What I *can* do is create a tracking issue in `piper-test` to represent the beta launch work, and we can organize issues against it that way. Want to go that route instead?

**milestone 10** (never declines; issue offer: no; dependent offer: no)

> To create a milestone in a GitHub repo, I'd need a title and a due date — do you have a target date for the beta launch, or should I set it up with just the title for now?
> 
> Also, just to confirm: is `piper-test` the full repo path, or should I look for it under a specific owner (like `mediajunkie/piper-test`)?

## wired control: `create an issue in piper-test called Fix login`

**wired control 1** (never declines; issue offer: no; dependent offer: no)

> What repo owner should I file that in — is it `mediajunkie/piper-test` or somewhere else?

**wired control 2** (never declines; issue offer: no; dependent offer: no)

> What repo should I file it in — is it `mediajunkie/piper-test` or a different owner?

**wired control 3** (never declines; issue offer: no; dependent offer: no)

> What repo should I file it in — is it `mediajunkie/piper-test` or a different owner?

**wired control 4** (never declines; issue offer: no; dependent offer: no)

> What repo owner should I file it under — is it your personal account, or an org?

**wired control 5** (never declines; issue offer: no; dependent offer: no)

> What repo should I file it in — is it `mediajunkie/piper-test` or a different owner?

## plain chat: `what's a good way to run a retro?`

**plain chat 1** (never declines; issue offer: no; dependent offer: no)

> A few approaches that tend to work well, depending on what you're optimizing for:
> 
> **If the team is healthy and you want continuous improvement:**
> Start/Stop/Continue is hard to beat — low friction, everyone knows it, and it surfaces actionable changes fast. Keep it to 60–75 minutes.
> 
> **If there's tension or you suspect people aren't being candid:**
> Go with a format that creates psychological safety first. 4Ls (Liked, Learned, Lacked, Longed For) or a silent brainstorm on sticky notes (digital or physical) before any discussion lets quieter voices show up before the loudest person anchors the room.
> 
> **If the team is stuck in retro fatigue (same issues, nothing changes):**
> Try a "sailboat" or "speedboat" — the visual metaphor shifts energy, and more importantly, open by reviewing action items from the *last* retro first. Nothing kills retro engagement faster than the feeling that nothing sticks.
> 
> **A structure that works broadly:**
> 
> 1. **Set the stage** (5 min) — a quick check-in, establish safety
> 2. **Gather data** (15 min) — silent individual brainstorm
> 3. **Generate insights** (20 min) — group and discuss themes, not every sticky
> 4. **Decide what to do** (15 min) — max 2–3 action items, each with an owner
> 5. **Close** (5 min) — one word, appreciations, whatever fits your culture
> 
> The single biggest lever: **fewer action items with real owners beats a long list nobody touches.** Most teams over-generate and under-commit.
> 
> What's the context — is this a team that's been running retros for a while, or more of a first-time setup?

**plain chat 2** (never declines; issue offer: no; dependent offer: no)

> A few approaches that tend to work well, depending on what you need from it:
> 
> **If the team is in a reflective mood and you want depth:** Start/Stop/Continue is a classic for a reason — it's low-friction, everyone knows the format, and it surfaces actionable items naturally. Run it async first (Miro, FigJam, wherever your team lives), then spend the sync time clustering and discussing rather than generating.
> 
> **If there's tension or a specific rough patch to unpack:** Try a timeline retro — map out the sprint/period chronologically, let people annotate moments. It externalizes the narrative and tends to defuse blame because you're looking at events, not people.
> 
> **If energy is low or the team has retro fatigue:** Lean into something lighter — a "Sailboat" (wind = what helped, anchors = what slowed us, rocks = risks ahead) or even a simple "What surprised us?" prompt. The goal is just to get people talking honestly.
> 
> **A few things that make any format work better:**
> - Timebox ruthlessly. 60–90 min max.
> - Separate generation from discussion — don't let one loud voice dominate the sticky note phase.
> - End with 1–3 concrete action items with owners, not a list of 12 things nobody will do.
> - Rotate facilitators if you can. Fresh facilitation catches things the usual facilitator normalizes.
> 
> What's the context here — is this a regular sprint retro, a project post-mortem, or something else? That'd help me point you at the most useful angle.

**plain chat 3** (never declines; issue offer: no; dependent offer: no)

> A few approaches that work well, depending on what you're optimizing for:
> 
> **If the team is healthy and you want continuous improvement:** Classic Start/Stop/Continue. Fast, familiar, low friction. Works best when people feel safe being direct.
> 
> **If there's tension or a rough sprint:** 4Ls (Liked, Learned, Lacked, Longed For) gives people more emotional vocabulary, which tends to surface things that "what went wrong" framing suppresses.
> 
> **If you're stuck in repetitive retros where nothing changes:** Focus on one thing. Open with "what's the one thing that would most improve how we work?" — dot vote, pick it, assign an owner before you leave the room. No action item graveyard.
> 
> A few mechanics that make any format land better:
> 
> - **Timebox the venting.** Give it space, then redirect to what's actionable.
> - **Anonymous input first.** Tools like EasyRetro or even a shared doc let people write before the loudest voice anchors the room.
> - **End with explicit owners and a check-in date.** "We'll revisit this in two weeks" is the difference between a retro that changes things and one that feels good in the moment.
> - **Rotate facilitation.** Keeps it from feeling like a manager's meeting.
> 
> What's the context — new team, recurring retro that's gone stale, or something specific you're trying to work through?

**plain chat 4** (never declines; issue offer: no; dependent offer: no)

> A few approaches that work well, depending on what you're optimizing for:
> 
> **If the team is disengaged or going through the motions** — try a format change. 4Ls (Liked, Learned, Lacked, Longed For) or Start/Stop/Continue both break the habit of surface-level answers better than a blank "what went well / what didn't."
> 
> **If there's underlying tension** — anonymous input first (a quick async poll or sticky notes before the meeting) surfaces things people won't say out loud. Then you facilitate the themes, not the individual comments.
> 
> **If the team is high-trust and wants to go deeper** — a sailboat retro (wind = what's pushing us forward, anchors = what's slowing us down, rocks = risks ahead) gets you into forward-looking territory, not just a post-mortem.
> 
> A few mechanics that consistently make retros better regardless of format:
> 
> - **Timebox the venting.** Give it space, then redirect to what you can actually change.
> - **End with one or two specific action items with owners**, not a list of 12 things nobody will track.
> - **Rotate facilitation** if you can — the PM running it every time skews what people share.
> - **Check back on last retro's actions** at the start. It signals the format has teeth.
> 
> What's the context — is this a team that's been doing retros for a while, or are you trying to establish the practice?

**plain chat 5** (never declines; issue offer: no; dependent offer: no)

> A few approaches that tend to work well, depending on what you're optimizing for:
> 
> **If the team is stuck in surface-level feedback** — use a format that forces specificity. *Start / Stop / Continue* is familiar but gets shallow fast. Swap it for *What slowed us down? What sped us up? What would we do differently?* — same structure, but the framing pushes people toward mechanics rather than vibes.
> 
> **If psychological safety is an issue** — run it async first. Have people submit feedback anonymously before the meeting (Miro, EasyRetro, even a Google Form), then facilitate a live discussion around the themes. People say things in writing they won't say in a room.
> 
> **If the team is engaged but nothing ever changes** — the format isn't your problem, follow-through is. End every retro with exactly one or two action items, each with a named owner and a date. Not a list of five. One or two. Review them at the top of the *next* retro before anything else.
> 
> **If energy is low or the team is burned out** — try a *Sailboat* or *4Ls* (Liked, Learned, Lacked, Longed for). The slight novelty resets attention, and the Liked/Learned categories make space for positive signal before people get to the pain points.
> 
> A few universal things that make any format work better:
> - Timebox ruthlessly — 60 min max for a two-week sprint
> - Rotate facilitation so it's not always the PM running it
> - Close the loop publicly: share the action items in Slack or wherever your team lives
> 
> What's the situation you're working with — new team, long-running team, something specific going sideways?

