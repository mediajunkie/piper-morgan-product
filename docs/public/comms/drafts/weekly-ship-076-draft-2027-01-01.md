---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #076: Ask Why It's There

*December 25–31, 2026*

**OUTLINE for xian to write from (Exec, 01-01).** Each section has **▸ Write about** (points to cover) and **▸ Facts** (each with its source). Where a section has a fixed structure, there's a **▸ Draft** for you to put in your own voice: the product list, methodology, and the learning pattern. Delete these marked lines as you write. Sources: the Ship #076 week review, which you answered on 01-01 (`docs/internal/planning/comms/ship-reviews/ship-076-week-review.html`), the nine workstream reviews plus Docs' note, the seven omnibus logs for 12-25 to 12-31, decisions.log, and the issues named here. This is a **progress Ship**: sprint 5, week 1 of 2. Publishes Tue 01-05.

**▸ Write about (opening)**
- Your question, which became the title. The team wanted to delete an unused table. You asked why it was unused first, and the answer was worth more than the cleanup.
- Halfway through a sprint sized for the holidays: one of three goals met, one half done, one partly carried to sprint 6.
- Optional bridge from #075 ("Set the Bar First"): that week was about what has to be true before something ships. This one is about what you need to know before something goes.

**▸ Facts** (sprint 5's goals, from the week review)
- **Met 12-30:** documents, the first two parts. Every upload and saved reply has one record (2553), and deleting a file removes everything tied to it (2554).
- **Two of three parts done:** the to-do faults testers hit. "What can you do?" (2798) and due dates in the list (2794) were done just before the week began. The third part, dates and titles in new to-dos (2773, 2810), goes to sprint 6 as one piece. You said yes to shipping part of it, then took the yes back because work remained.
- **Half done:** narrower permissions for the agents are in place (2611, closed 12-30). The phone and tablet inventory was done 12-30 (12-30 omnibus log; the epic, 2591, and the settings part, 2592, stay open). You judged its bar too low and asked for a real design process.
- #075 listed these as four goals. The last two are one goal on the sprint page.

# 🚀 Shipped this week

## ⚙️ Engineering & architecture

**▸ Write about**
- 34 updates to beta in a holiday week, down from 45.
- The first release for people who run their own copy is public.
- New issues and closed issues came out nearly even, after a week when we opened far more than we closed.
- What's behind that: most of the week went to faults found that same week. That's the pattern you want to change in the new year.

**▸ Facts**
- Updates to beta: 34, by day 3, 7, 6, 4, 7, 3, 4 (HOST's rows 101 to 134, matched to the omnibus logs). Two changed the database, each after a snapshot.
- Release 0.9.0.1 went public on 12-25, after a test copy on 0.9.0.0 updated itself with its data intact: https://github.com/mediajunkie/piper-morgan-product/releases/tag/v0.9.0.1
- Issues: 106 filed and 101 closed. The week before was 126 and 71.
- Main CI: red on five days (12-25, 12-26, 12-28, 12-30, 12-31), cleared the same day each time. Two habits came out of it: run the whole test tree before landing, and run the script tests on the merged code.
- *Since the window (01-01):* you asked whether the team had drifted from designing and testing first. It had, and a plan to get back to that is with you now. Optional here. It may suit "Coming up" better.

## 🎯 Product & experience

**▸ Write about**
- The week's faults were mostly your own, found by using Piper for your own to-dos.
- Lead with what a person can do now.

**▸ Draft** (each line rests on a read of the live app, as the agents recorded it, except the 17 of 28, which is a replay of sample requests)

Here's what a person can do at the end of this week that they couldn't the week before:

- **Ask for one project's to-dos by name.** "Show me the todos in the One Job project" now shows that list right away, whether you have one project or several.
- **Say a date the way people do.** "By Friday," "due the 14th," and "on the 30th" all work in a new to-do. When we replayed 28 dated requests, 17 came out right, up from 9.
- **Trust what Piper says it did.** It no longer says it cleared an item it didn't touch. "Clear my to-do X" asks about X, not the whole list.
- **Not get a guessed reminder.** "Remind me in 2-3 hours" used to save a reminder for 9 AM the next day. Now Piper saves nothing and tells you which words it couldn't read.
- **Delete a document and have it gone,** along with its record and its search entries.
- **Read replies as they were meant.** Lists keep their line breaks, and most titles show exactly as you typed them.
- **Read pages that say what's true.** The Personality page says its settings aren't used in replies yet. The Documents page says how much of a long file Piper reads.

Not there yet:

- "Tomorrow, add a to-do to buy milk" is still taken as a reminder.
- "Today" or "tomorrow" inside a longer request often isn't saved as a date.
- A to-do for a project called Launch can miss the project, because "launch" reads as a verb. Piper now says so and explains what to type.

**▸ Facts**
- Issues, in the order above: 2683 and 2934. 2928 and 2937. 2835 and 2842. 2881. 2816. 2885, 2886, 2893 and 2898. 2902 and 2914. Not there yet: 2797, 2810, 2939.
- UX issues: 34 filed, 29 closed, 75 open.
- **A correction you may want to make here.** #075 said "Show me the todos in the Launch project" no longer asks which project. That was measured on an account with six projects. On 12-30 it still asked you, and on 12-31 the team found it failed every time with a list of two. It was fixed on 12-31. The learning pattern below tells the story.

## 🔬 Methodology & process innovation

**▸ Write about**
- The theme's home section.
- Your question, asked about a small thing, and what it turned up.

**▸ Draft**

The title for this week's Ship comes from a question I asked about a database table. The table was built to hold each person's tone settings, and nothing in Piper read it or wrote to it anymore. The team had already built the change to remove it.

Before saying yes, I asked why it wasn't used. Had something else taken over its purpose, or had we abandoned it? And if we had, was that on purpose or through neglect?

The answer was some of each:

- **It was connected once.** In September 2025, Piper loaded those settings and used them to shape its replies.
- **It came loose by accident.** Three weeks later, a rewrite of the chat code left that step out. The change was labeled as a documentation update, and nothing on record says anyone decided to drop it.
- **Half of its job had moved.** The settings are stored somewhere else now, so the table really could go. But nothing had replaced what the settings were for. People could still set a tone on the Personality page, and it changed nothing in Piper's replies.

So I approved removing the table, and asked for a real plan for the page. By that evening I had options to choose from, and by the next day the page said plainly that its settings aren't used yet. The first test, of a warmer tone, missed the bar we set beforehand, so that setting stays saved but unused for now.

That question is now the first step in the team's instructions for removing anything.

**▸ Facts**
- Your words, 12-29: "Before removing anything I first want to know *why* it's not used and if it's original purpose has been met by something else (existing or planned) or abandoned (intentionally or via neglect)." (Quoted exactly from our chat. If you quote yourself, "it's" should be "its".)
- The history: built 2025-09-11, disconnected 2025-10-01 (issue 2891, Exec's comment of 12-29). The table was empty. It left beta on 12-30, after your snapshot.
- The plan: you chose "Three real settings, tested first" on 12-29 at 18:36 (1735). The page's new words: 2902, on beta 12-30. The tone test: 2904, missed its bar 12-30.
- *Since the window (01-01):* CIO made your question step 0 of the team's instructions for deleting code (`.claude/skills/delete-module-safely/SKILL.md`, v1.4). Until then the team followed it from memory.
- The same question held up one more removal. On 12-30 Arch had already ruled that a piece of unused code could go (2925), and held that ruling until you'd seen why it went unused. You said to remove the code and keep the idea on the roadmap.
- Also this week, if you want it: five designs missed a bar set beforehand, and all five were stopped. Together they cost about $14.70 in model calls.
- Also this week: the phone and tablet inventory sat from 12-09 because Web was named in the issue and never sent the task. Your question about the sprint brought it out. Naming someone isn't asking them.

## 🌍 External relations & community

**▸ Write about**
- One piece, as planned for the holiday week.
- "Tested on the Boss" moved to Wednesday, January 6.

**▸ Facts** (title, date and link from the editorial calendar)
- Tuesday, Dec 29: [Weekly Ship #075: Set the Bar First](https://pipermorgan.ai/shipping-news/weekly-ship-075-set-the-bar-first/)

## 📊 Governance & operations

**▸ Write about**
- Agents' shared permissions are narrower, so each can do less by accident.
- An alert drill: when beta is down, an email reaches you.
- You ran the self-hosting check yourself, over two days, and it passed.
- Optional, following up #075's note on local models: the tests ran. It's an experiment on the side, and nothing on the roadmap waits for it.

**▸ Facts**
- Permissions: 2611, closed 12-30.
- The self-hosting check, 12-26 and 12-27 with Docs: your own copy, reached from your phone and iPad over a private network (2533).
- Local models: naming the tools in the prompt fixed every request the app's own prompt got wrong, but it still trails a prompt tuned by hand (CIO, with Pard).

**Metrics**
- **Updates to beta:** 34
- **Issues filed / closed:** 106 / 101 (Production 91 / 89)
- **UX issues closed:** 29
- **Paid model calls:** $19.96 Anthropic, $0.02 OpenAI

# 🎯 Coming up next week

**▸ Write about** (sprint 5's second week, to Thu 01-07, then sprint 6 from Fri 01-08)
- Finishing sprint 5: still fixing what beta shows us.
- Designing for phones and tablets properly, starting with the process and then drawings. Sign-in, create account and chat come first.
- Sprint 6's first goal: finish to-do dates as one piece.
- The turn in the new year: design and test first, and fewer patches on patches. You called it your New Year's resolution.
- Editorial: "Tested on the Boss" (Wed 01-06) and "Naming the Version" (Thu 01-07). Its title needs settling before "Tested on the Boss" goes out Wed 01-06, because that post teases it.

**▸ Facts**
- *Since the window (01-01):*
  - CXO's outline for the mobile design process is in. The proposal is due Fri 01-08.
  - You set the next three sprints: finish to-do dates in sprint 6, refactor in sprint 7, build the phone screens in sprint 8.
  - The first piece of the dates work landed: one place now decides a to-do's date. A separate agent wrote its tests before the build.

# 🚧 Blockers & asks

**▸ Write about**
- What waited on you, and is done: the release, two database snapshots, and a new test key.
- What slowed the team: faults found while fixing faults. 91 new Production issues in a holiday week.
- An ask for readers, if you want one. #075 asked for help with the legal review of the terms.

**▸ Facts**
- On 12-25, Arch's mail was blocked for most of the day until you cleared it, and eight finished changes missed that day's update.

# 🔎 This week's learning pattern: Test the exact case

**▸ Draft** (the five parts, for your voice)

**Discovery**
- A fix can pass every test you planned and still not have been tried on the case that started it.

**Example from this week**
- On Wednesday I asked Piper, "Show me the todos in the One Job project, please." It asked me which project, though I had just named it, and it was the only one I had.
- We thought we'd fixed that two weeks earlier, and last week's Ship said so. That fix was measured on an account with six projects, where it was right 6 times out of 6. When Lead tried it with two projects, it was right 0 times out of 6.
- Lead built a better fix and tested it on lists of six and two. It passed, went live on Thursday, and Exec told me it was working.
- Then Exec noticed that nobody had tested a list of one, which is what I had.
- Web set up an account with one project and typed my sentence word for word. It worked on the first try, but until then we'd only been guessing.

**Why it matters**
- "Close to the reported case" felt like the reported case, to everyone involved.
- The difference that mattered was one nobody had thought to write down: how many projects the person has.

**Application beyond this week**
- When someone reports a problem, write down their exact words and their exact setup before designing a fix.
- Run that case first, and run it again last, on the live product.
- Then vary what's around it: one item, two, many, none.

**Related patterns**
- **#075, "A test can pass and still miss the mark":** there, the test supplied an answer the real system didn't. Here, the test's starting point wasn't the person's.
- **#070, "The second reader catches what the first one missed":** the gap was found by rereading, not by another test.

---

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #076. Previous: [#075 "Set the Bar First"](https://pipermorgan.ai/shipping-news/weekly-ship-075-set-the-bar-first/).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of December 25–31, 2026 | Phase: Production, sprint 5, week 1 of 2 (private beta, invitations open).**
