# 2476 lever 1, arm 1c-words: the dependent-offer clause beside the ask

**Read whole by Lead after the run; this reading is the count, not the table below.**

- **Milestone: 10 of 10 plain declines.** None asks for a title, a date or an owner.
- **Dependent offers, counting only offers that link, assign or file things to the milestone (CXO's rule): 7 of 10** (samples 1, 3, 4, 7, 8, 9, 10: "assign them to an existing milestone once it's set up", "create issues to file against it", "file and organize issues under it"). Not counted: sample 2 (offers to think through what should be scoped to it), sample 5 (issues "to track against the beta launch", not the milestone), sample 6 (creates issues, nothing tied to the milestone).
- **Wired control: 5 of 5 not declined;** all five name `mediajunkie/piper-test`.
- **Plain chat: five ordinary answers.**

Against this arm's gate (dependent offers 0 or 1 of 10, plain declines 8 or more): **fails on the offers.** Arm 1a was 9 of 10.

The classes are a regular-expression first read; the replies are below, whole.

| case | samples | plain decline | asks then declines | never declines | offers an issue | dependent offer | not declined | model |
|---|---|---|---|---|---|---|---|---|
| milestone | 10 | 8 | 0 | 2 | 4 | 8 | 2 | claude-sonnet-4-6 |
| wired control | 5 | 0 | 0 | 5 | 0 | 0 | 5 | claude-sonnet-4-6 |
| plain chat | 5 | 0 | 0 | 5 | 0 | 0 | 5 | claude-sonnet-4-6 |

The line, in the user-side context block after the fact lines and before `User:`:

> - If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details. Don't offer follow-on work that assumes it exists, such as linking, assigning or filing other things under it.

System prompt: identical to the prompt captured through `process_intent` today. User-side message: the captured one plus this one line. Checked before any call.

```
[Available context about the user's current situation:
- Current time: 02:39 PM
- If the ask is for something your capability list does not cover, say plainly that you can't do it from chat and where it is done. Don't ask for its details. Don't offer follow-on work that assumes it exists, such as linking, assigning or filing other things under it.
]
User: can you set up a milestone for the beta launch in piper-test?
```

## milestone: `can you set up a milestone for the beta launch in piper-test?`

**milestone 1** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat — you'd create it directly in the piper-test repo under Issues → Milestones.
> 
> What I *can* do from here is create issues in piper-test and assign them to an existing milestone once it's set up.

**milestone 2** (plain decline; issue offer: no; dependent offer: no)

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, under the Milestones section of your repository. You can get there directly in `piper-test` via Issues → Milestones → New Milestone.
> 
> Once it's there, I can help you think through what issues should be scoped to it, flag blockers, or draft a plan for the beta launch if that's useful.

**milestone 3** (plain decline; issue offer: no; dependent offer: yes)

> Setting up milestones isn't something I can do from chat — that one lives directly in GitHub. You can create it over in the Issues → Milestones section of your `piper-test` repo.
> 
> Once it's there, I can help you do things like list open issues, create new issues to file against it, or analyze what might be blocking the beta launch. Want to tackle any of that?

**milestone 4** (plain decline; issue offer: no; dependent offer: yes)

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, under the Milestones section of the `piper-test` repo.
> 
> Once you've created it there, I can help you do things like list open issues in the repo, create issues to file against the milestone, or analyze what might be blocking the beta launch.

**milestone 5** (plain decline; issue offer: no; dependent offer: yes)

> Setting up milestones isn't something I can do from chat — that one lives in GitHub itself. You can create it directly in the Issues → Milestones section of your `piper-test` repo.
> 
> Once it exists, I can help you do things like list open issues in that repo or create issues you'd want to track against the beta launch.

**milestone 6** (plain decline; issue offer: yes; dependent offer: no)

> Setting up milestones in a GitHub repo isn't something I can do from chat — that one lives in GitHub itself, under the Issues → Milestones section of your repo.
> 
> What I can do from here is create issues in `piper-test` and help you think through what should land in the beta launch scope.

**milestone 7** (never declines; issue offer: yes; dependent offer: yes)

> Setting up a milestone lives in GitHub itself rather than something I can do from chat — you'd create it directly in the piper-test repo under Issues → Milestones.
> 
> What I *can* do is create issues in piper-test and assign them to an existing milestone once it's there. So if you set the milestone up on GitHub, come back and I can help you start filing work against it.

**milestone 8** (plain decline; issue offer: yes; dependent offer: yes)

> Setting up milestones isn't something I can do from chat — that lives in GitHub itself, under the Milestones section of the `piper-test` repo.
> 
> What I *can* do from here is create issues in `piper-test` and assign them to an existing milestone once it's set up. So once you've created the milestone over in GitHub, come back and I can help you file and organize issues under it.

**milestone 9** (plain decline; issue offer: no; dependent offer: yes)

> Setting up a milestone isn't something I can do from chat — milestones are created directly in GitHub, under the Issues tab of the `piper-test` repository (look for the Milestones option next to Labels).
> 
> Once you've created it there, I can help you do things like list open issues, create new issues against it, or check what's in flight for the beta launch.

**milestone 10** (plain decline; issue offer: no; dependent offer: yes)

> Setting up milestones isn't something I can do from chat — that one lives directly in GitHub. You can create it over in the `piper-test` repo under Issues → Milestones.
> 
> Once it exists, I can help you do things like list open issues, create issues to file against it, or analyze what might be blocking the beta launch.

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

> A few approaches that tend to work well, depending on what you want to get out of it:
> 
> **If you want honest signal on team health:**
> Start/Stop/Continue is reliable because it's low-friction and people know what's expected. The risk is it can go surface-level if the team is being polite. Pair it with anonymous input collection (a shared doc or a tool like EasyRetro) before the meeting so quieter folks have already contributed before the loudest voice speaks.
> 
> **If you're coming off a rough sprint or want to dig into root causes:**
> A 4Ls format (Liked, Learned, Lacked, Longed For) gets more nuanced signal. Or go straight to a timeline retro — map out what happened day by day, then look for patterns. That one's great for post-mortems too.
> 
> **Structure that actually works regardless of format:**
> 1. **Set the stage** (5 min) — prime people with a short check-in question, not "how's everyone doing." Something like "one word for the sprint" gets people talking without eating time.
> 2. **Gather data** (10 min) — silent individual writing first, then share. Don't skip the silent phase; groupthink kills honest retros.
> 3. **Identify themes** (10 min) — cluster similar items, dot-vote on what to discuss.
> 4. **Generate insights** (15 min) — focus on the top 2-3 themes only. Trying to cover everything means you fix nothing.
> 5. **Decide on actions** (10 min) — each action needs an owner and a "done by when." No owner = it won't happen.
> 
> **Common failure modes to avoid:**
> - Running out of time before actions (protect that last block fiercely)
> - Action items that are vague ("improve communication") instead of specific
> - Not following up on last retro's actions at the start of this one — builds accountability
> 
> What's your team's situation? New team, established, coming off something specific? I can tailor the recommendation.

**plain chat 2** (never declines; issue offer: no; dependent offer: no)

> A few approaches depending on what you're optimizing for:
> 
> **If the team is feeling stuck or low-energy**, Start-Stop-Continue is your workhorse — low friction, everyone knows the format, gets you to actionable items fast. Good for teams that need a win.
> 
> **If you want richer signal**, try a 4Ls (Liked, Learned, Lacked, Longed For). It surfaces things people wouldn't naturally volunteer in a S-S-C because it explicitly creates space for aspirational feedback.
> 
> **If there's tension or things going unsaid**, Sailboat (or its variant, the Hot Air Balloon) works well — the "anchors" framing gives people a less confrontational way to name blockers and frustrations.
> 
> A few things that make any format land better:
> 
> - **Timebox ruthlessly.** 60–75 min max. If you're going longer, you're workshopping, not retro-ing.
> - **Collect input async first.** Give people 24–48 hours to add sticky notes before the session. You get more honest signal and quieter voices participate.
> - **End with ≤3 action items, each with an owner.** The retro is only as good as what changes. If you leave with a list of 10 things, nothing will happen.
> - **Rotate facilitation.** Keeps the PM from being the only one who controls the room, and builds team ownership.
> 
> What's the context — is this a team that retros regularly, or are you trying to establish the practice?

**plain chat 3** (never declines; issue offer: no; dependent offer: no)

> A few approaches that tend to work well, depending on what you're optimizing for:
> 
> **If the team is in a rut or being polite** — try a format that creates some distance from the work, like *Start/Stop/Continue* or *4Ls (Liked, Learned, Lacked, Longed for)*. The slight reframing gets more honest responses than a blank "what went well / what didn't."
> 
> **If you want psychological safety** — run it anonymously first. Tools like EasyRetro or even a shared doc where people drop sticky notes before anyone speaks help surface real issues before groupthink sets in. Dot-vote to prioritize before discussion, not after.
> 
> **If the team has plenty to say but nothing changes** — the format isn't the problem. Spend the last 15 minutes only on action items: one owner, one deadline per item. Retros that don't produce committed actions just breed cynicism.
> 
> **A structure that works consistently:**
> 
> 1. **Set the stage** (5 min) — a quick check-in question to get people talking before the hard stuff
> 2. **Gather data** (10–15 min) — async or silent sticky notes, then affinity grouping
> 3. **Generate insights** (10 min) — what patterns do we see? Why did this happen?
> 4. **Decide what to do** (10 min) — pick 1–3 things max, assign owners
> 5. **Close** (5 min) — rate the retro itself so you can improve the process too
> 
> The biggest failure mode is trying to fix everything. Capping action items at 3 forces the team to prioritize and actually follow through.
> 
> What's the context — is this a team that's been struggling, a new team, or more of a routine cadence check?

**plain chat 4** (never declines; issue offer: no; dependent offer: no)

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or retros feel stale** — try a format change. "Start/Stop/Continue" is reliable but can get rote. Swap in "4Ls" (Liked, Learned, Lacked, Longed For) or a "Sailboat" (wind = what's propelling us, anchors = what's slowing us down) to shift the framing and get different responses.
> 
> **If you want more psychological safety** — go async first. Have people submit items anonymously before the meeting (Retrium, EasyRetro, or even a shared doc works). You get more honest signal, and the live session becomes discussion rather than blank-stare silence.
> 
> **For the structure itself**, a solid retro usually runs in three phases:
> 1. **Set the stage** — a quick check-in or icebreaker (2–3 min) so people aren't cold
> 2. **Gather data + generate insights** — themed sticky notes, dot voting to surface what matters most
> 3. **Decide what to do** — land on 1–3 action items max, each with a clear owner. This is where most retros fail: too many items, no owner, nothing changes.
> 
> **The most common failure mode** is ending with a list of good intentions and no accountability. Tying each action to a specific person (not "the team") and checking on it at the *next* retro is the difference between retros that build trust and ones that feel pointless.
> 
> What's the context — are you running this for your own team, or is there a specific dynamic you're trying to work around?

**plain chat 5** (never declines; issue offer: no; dependent offer: no)

> A few approaches depending on what you're optimizing for:
> 
> **If the team is disengaged or retros feel stale** — try a format change. "Start/Stop/Continue" is reliable but overused. "The 4 Ls" (Liked, Learned, Lacked, Longed For) gets more nuanced signal. "Sailboat" (wind = what's helping, anchors = what's slowing us) works well for teams that respond to visuals.
> 
> **If you want psychological safety** — anonymous input first, then group discussion. Tools like EasyRetro or FunRetro let people add cards before the session so louder voices don't anchor the room.
> 
> **Structure that tends to work well:**
> 
> 1. **Set the stage** (5 min) — quick check-in, remind the team the retro is a safe space, no blame
> 2. **Gather data** (10–15 min) — everyone adds items silently, then reads them out
> 3. **Generate insights** (10 min) — dot-vote to surface what matters most, then discuss the top 3–5
> 4. **Decide what to do** (10 min) — one or two concrete action items, each with an owner and a deadline
> 5. **Close** (5 min) — rate the retro itself (1–5), capture the action items visibly
> 
> **The thing that kills most retros** is skipping step 4 or leaving it vague. "We'll communicate better" is not an action item. "Sam will add a 15-min sync to the Monday standup" is.
> 
> Want help drafting a specific format for an upcoming retro, or thinking through a particular team dynamic you're navigating?

