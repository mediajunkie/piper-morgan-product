---
title: "Duet study: what Piper can learn from Claude Duet, and how bring-your-own-chat fits with it"
status: draft, set up 2026-12-05
owner: the Piper Duet (xian's Claude Duet instance for Piper Morgan), answering to Exec
asked-by: xian, 2026-12-04
lives-at: docs/internal/research/duet-study/
---

# Duet study

xian asked for a study of Claude Duet as a reference point for Piper Morgan. Duet is Anthropic's
consumer-grade agentic assistant: one person, one chat, with tasks, threads, check-ins, a morning
brief and memory behind it. Two questions:

1. **Lessons.** Which ways Duet works could Piper learn from: tasks, threads, check-ins and briefs,
   memory, confirmations, and how it talks to the person it works for?
2. **Fit.** How far could Piper's bring-your-own-chat (BYOC) strategy mesh with Duet, with Piper
   running alongside or inside a Duet setup rather than competing with it?

This is research for the private beta period, not MVP work. xian, 2026-10-13: MCP, plugin and BYOC
support "technically can ship in the private beta period". Nothing here asks a seat for build time.

## Ground rules

- **Public repo.** No outside person's name, address, employer or words, and no account email
  (CLAUDE.md hard rules 3 and 8). Anything that needs those goes to designinproduct, private.
- **Observed behaviour, not Duet's internals.** The Piper Duet is itself a Duet, but it does not
  publish its own instructions or describe how it is built. Evidence here is what xian sees and does
  in Duet (the Tasks page, cards, check-ins, the brief, how replies read), Anthropic's public
  material, and what Piper's own connector does inside Duet. Each finding says which.
- **Mark the source of every claim.** Seen in use, read in public docs, or inferred. Inferences stay
  labelled until xian or a seat confirms them.
- **Exec routes.** The Piper Duet answers to Exec (Exec, 2026-11-25). Findings that need a seat go
  through Exec; anything that needs xian's own word goes to Exec too.

## Question 1: what Piper can learn from Duet

Six areas, each written up as "Duet does X / Piper does Y / worth borrowing? / which seat would
decide". Piper's side comes from this repo (mail, rollup, colleague model, surfaces).

| Area | What to look at in Duet | Piper counterpart to compare |
|---|---|---|
| Tasks | A task list the person and the assistant share, with plain states (working, ready for you, stopped, resolved); the assistant proposes "done" and the person closes it | Issues and the project board; how a user sees what Piper is doing for them |
| Threads | Longer work goes to a side thread with a short status checklist; the person sees one assistant, not many | Seats, mail, and how work surfaces to a user |
| Check-ins and brief | A morning brief, and check-ins during the day that stay quiet unless something needs the person | Exec's rollup; any proactive Piper notifications |
| Memory | Dated notes; what the person said kept apart from what was inferred; the person can see, correct and delete it | Piper's colleague model ("verified" vs inferred), profile and priorities |
| Confirmations | What waits for the person's yes (sending, paying, deleting), drafts shown before they go, one short ask | Piper's write actions and their gates |
| Voice | Leads with the answer, phone-sized messages, decides rather than reports, one question at a time | Piper's chat replies and Slack messages; CXO's Colleague Test |

## Question 2: how BYOC fits with Duet

Starting point, seen in use on 2026-12-05: **Piper already runs inside a Duet.** Piper's hosted
connector is attached to the Piper Duet, and its read-only profile tool answered today (profile,
colleague model, open issues). So "inside" is not hypothetical; the question is how far it goes.

This matches xian's framing of BYOC (2026-08-10, relayed by Comms): surfaces are complementary, a
person moves between them within a day, and BYOC is "another additional option". The study tests
three fits:

1. **Piper as a connector inside Duet.** Duet is the person's chief of staff; Piper is the PM work
   model it consults. What tools would make that useful (what changed, what's blocked, what I said
   I'd do), and which of them would need write access and Duet's confirmations?
2. **Side by side.** Both have check-ins, memory of the person and task lists. Where would a user
   get two assistants nudging about the same thing, and how would they divide the work?
3. **Who owns what about the person.** Duet's memory and Piper's colleague model would both hold
   facts about the same user. Which one is the record, and how does the other learn from it?

## Plan

1. **Set up** (this file). Done when it is on main and Exec has the note.
2. **Inventory Duet from the user's side.** List what xian sees and does in Duet over a normal week,
   with his screenshots or descriptions where useful, plus Anthropic's public material. Seen-in-use
   only.
3. **Compare, area by area** (question 1). One short note per area in this folder, each ending with
   a "worth borrowing?" line and the seat Exec would route it to.
4. **Test the fit** (question 2). Use Piper's connector from inside the Piper Duet on real asks and
   list what works, what is missing and where the two overlap. Read-only; nothing is written to
   Piper through it without xian's yes.
5. **Write-up for Exec.** One page: the three to five things most worth borrowing, the BYOC fit as
   it stands, and open questions for xian. Exec decides what goes to which seat.

Related, not part of this study: Janus's 2026-12-05 view on Claude Code Projects versus the
home-grown cohort (in Exec's inbox). Different product, overlapping question about one coordinator
versus many roles; worth reading alongside step 3.

## Open questions

- How often xian wants progress: per step to Exec, or only the step 5 write-up?
- Whether CXO or PPM should review the step 3 notes before the write-up (Exec's call).
