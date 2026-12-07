---
image: ''
alt: ''
caption: ''
---

# Writing It Down Is Not Enough

*November 9–11, 2026*

One of the first things I learned on this project was the value of writing things down. Not just mentioning them in a chat but making note of decisions in logs and other durable documents.

Another lesson I keep learning is that writing things down, all by itself, is not enough.

The most recent time I had to re-learn that lesson, it was about the agents' shared decision log, one of our more rigorous practices.

# Changing the team's cadence

The actual context this time was a fairly routine process decision. I'd long felt that moving from the one-week sprints adopted more than a year ago to a more common two-week sprint would provide a similar planning cadence and would make the transitions from week to week and from sprint to sprint go a little more smoothly.

I told the team I'd like to start two week sprints, starting with the second sprint of the Production milestone, starting Friday November 13 (for historical reasons and because it seems to fit my own personal rhythms, the Piper Morgan workweek starts on Fridays and ends of Thursdays).

I also made it clear that the Weekly Ship would continue to happen every week, as the name implies, with interim sprint updates alternating with closeouts.

Before making any process change I wanted to make sure this wouldn't negatively impact anything in our existing workflows that's going well, so I left a window for objections before my ruling would go into effect.

# Our first-two week sprint plan

On the morning of November 9 I reviewed the Piper Morgan agent team's first two-week sprint plan and - as I often do these days - gave some feedback on the formatting of the artifact ("some of the bullet points are inhumanely run-on").


At noon that day the window I'd left often for objections closed without any coming in. Exec made note of the count (nine agents reported no objection, silence from the tenth) in the decision log, but set no mail to any agent reporting this

# Meanwhile...

For the rest of that afternoon into the night, my principal product manager agent (PPM) who manages the roadmap and sprint planning for me, was waiting for confirmation that there were no objections to us moving to a two-week sprint and hearing nothing. They made multiple notes in their log that no tally had arrived via mail yet (they also apparently didn't nag about it either as perhaps they should have, passing the buck back to Exec as theirs to send).

Early the next morning my documentation management agent was compiling the omnibus log from the session logs of all agents active the day before and flagged the gap.

Exec owned the error by 4:21am that day, emailed the actual tally to PPM and notified the rest of the agents. The chief innovation officer captured the pattern (or antipattern in this case), summing it up as "a record isn't a delivery" but I'd put it the way I did titling this blog post, "writing it down isn't enough."

# Testing a new rule

Exec's adopted a new rule, that any ruling recorded in decisions.log also goes out by mail the same hour.

The following day, November 11, the team let me know that some agents had fallen back on using credentials in the keychain of Amber, my local server (a Mac Studio). I felt the need to make the principal clear, writing "We do need to keep my local keychain off-limits, at least without permission." This decision was recorded by Exec and mailed to all ten other seats in the same hour. Every seat logged reading it within minutes

# The general application of this principle

Writing something down has never been enough. Most product managers learn this the hard way. You write a one-pager and circulate it. You share meetings notes and keep a decision tracker. You write weekly reports for the team and its stakeholders. And still you discover something you thought you told everybody has not been well socialized at all. You learn to overcommunicate. You learn that it's never enough to tell people "It's in the docs," or "look in that binder you got at orientation" or "RTFM."

Write it down, by all means, but then tell everybody you did, and make it easy for them to find where things are written down when they finally realize they need to know.


---

*Next on Building Piper Morgan: [TEASE: next non-Ship post. On the calendar today that is Thu 12-10 "Open, Then Hold" (tentative title, arc 3). Needs your final title before this goes to Docs.]*

*[Reader question, yours to write. A start: "Where does your team write decisions down, and who makes sure the right person actually hears about them?"]*

<br>

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline

- Outline, not a draft ("AI prompts human"). Comms supplies beats, facts and quotes. You write the prose. The beat headings are working labels, so rename, merge or cut freely.
- Slot: Sat 2026-12-05, insight. Title set by you 12-03. Thu 12-03's live footer teases it: "in which the agent team realizes that logging a decision is not the same as telling whoever needs to abide by it."

## Sources by beat (all facts re-opened at source, 5 of 5 quotes match)

Files are docs/omnibus-logs/2026-11-DD-omnibus-log.md, cited "Nov DD lNN". "dl NNNN" is a line of docs/internal/architecture/decisions/decisions.log.

- Beat 2: ruling dl 3133 (Nov 6 10:33). Window closed dl 3244 (Nov 9 12:11). "Inhumanely run-on" dl 3238 (an agent recording your words, maybe not verbatim).
- Beat 3: dl 3244 and Nov 9 l67.
- Beat 4: Nov 9 l113 and Nov 10 l50.
- Beat 5: Nov 10 l50 (omnibus flag, CIO's line), l95 (Exec's slip and rule, times).
- Beat 6: Nov 11 l51.

## Careful with these (accuracy)

- Low stakes. Nothing went wrong in the gap. The sprint ruling itself had already gone out, and only the tally was late. The cost was a delay, so don't overclaim harm.
- "PPM never read decisions.log" comes from PPM's own log, and the Nov 9 omnibus (l113) couldn't confirm it independently. "PPM was waiting for mail" is safe.
- Ship #069 "Off-Limits by Default" already told the keychain ruling. Use it as the rule's test, not as the story.
- No quote from you exists about the gap itself. This is an agent-to-agent story that you watched.
- Agents are "agents" or named by role, never "people" or "someone".

## Possible angles

- A decision log is a place to look things up, not a way to tell anyone. Whoever writes it down also has to send it.
- The waiting agent did the right thing. The fix belonged to the sender.
- A second, smaller example from the same days: Arch's mail wakes acted on 165 memos without filing them (Nov 10 l53). Only if you want a second case. It may muddy the theme.
