---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #075: Set the Bar First

*December 18–24, 2026*

**OUTLINE for xian to write from (Exec, 12-25).** Facts and prompts only, no prose. Each section has **▸ Write about** (points to cover) and **▸ Facts** (each with its source). Delete these lines as you write. Sources: the Ship #075 week review, discussed with you 12-25 (`docs/internal/planning/comms/ship-reviews/ship-075-week-review.html`), the nine workstream reviews plus Docs' note, the seven omnibus logs for 12-18 to 12-24, and decisions.log. I re-read the state of every issue cited here on the morning of 12-25. This is a **final-score Ship**: sprint 4, week 2 of 2. Publishes Tue 12-29.

**▸ Write about (opening)**
- The score first: sprint 4 closed 28 of its 38 items.
- The theme: decide what counts as passing before you run the test. It kept the week's failed tests short and calm, because nobody had to argue about them.
- Optional bridge from #074 ("Root Causes"): that week was about putting rules into the tools. This week is about putting the pass mark in before the result.

**▸ Facts**
- 28 of 38 closed, 10 open (PPM's close page, `docs/internal/planning/sprint-4-close-read-2026-12-24.md`).
- The goals:
  - Met: the first cohort of testers is in and supported.
  - Met: projects and documents planned (12-11). It became sprint 5's documents goal.
  - Mostly met: the outside review's fixes, 11 of 15.
  - Partly met: the process stretch goal. The checks are in place, but the wider rate of corrections (3.6 per 100) isn't falling yet.
  - A rule now, not a goal: the same behavior on Anthropic and OpenAI. No account on OpenAI hit a gap, so there was nothing to score.
  - Moved: export. You let it slide to sprint 5 on 12-24. *Since the window (12-25): it goes into a sprint after the documents work is done.*

# 🚀 Shipped this week

## ⚙️ Engineering & architecture

**▸ Write about**
- 45 updates to beta in seven days, up from 29 the week before.
- The first release for people who run their own copy, 0.9.0.1, was ready by the evening of 12-24.
- The chat module kept shrinking. The one-event-loop work moved too. Neither is finished.
- We're still opening more issues than we close.

**▸ Facts**
- Updates to beta: 45, by day 5, 6, 8, 7, 5, 8, 6 (omnibus logs, HOST's rows 56 to 100). None changed the database. One more run failed on 12-21 and changed nothing.
- Release 0.9.0.1: served on beta since 19:53 on 12-24. *Since the window (12-25): you pushed its tag, and the update test passed: a copy on 0.9.0.0 updated itself to 0.9.0.1 with its data intact. The public release page went up at 11:06: https://github.com/mediajunkie/piper-morgan-product/releases/tag/v0.9.0.1*
- Chat module (2580): 16,585 to 10,695 lines. Still open.
- One event loop (2582): the ceiling on the old pattern went from 94 to 39. Still open.
- Rollback (2577): needs one real rollback before it closes. Still open.
- Main CI: 14 of 14 green at week's end. Red on 12-18 (twice), 12-21, 12-23 and 12-24, each cleared the same day.
- One push cancelled another agent's test run on 12-24. A hold that prevents it was designed, reviewed and landed the same day.

## 🎯 Product & experience

**▸ Write about**
- The week went to one thing people do every day: their to-do list.
- What a person can do now that they couldn't on 12-17. Lead with that list.
- What still fails, in a line.

**▸ Facts** (each rests on a served read, as the agents recorded it)
- **See when things are due.** "Show my to-dos" prints each due date (2794), and the date survives when Piper has to ask which project (2820).
- **Have Piper act on the right one.** Pick by number, by name, or by "the overdue one", to delete, complete or clear (2729, 2735, 2743, 2758). If nothing is overdue, Piper says so (2723).
- **Be asked before several things change.** "Mark them done" gets a yes or no first (2790). Before 12-23 it could complete a whole list with no question.
- **Ask "What can you do?"** and hear the to-do and reminder actions by name (2798).
- **Set a spending limit** on your own key, and be told when you reach it (2547).
- **Sign in by email** after choosing a username (2267).
- **Name a project once.** "Show me the todos in the Launch project" no longer asks which project (2426).
- **Keep your words out of our logs.** Error text no longer repeats what a person typed (2799, 2801).
- **Read privacy and terms pages that match the product.** Analytics stays off until the opt-in banner goes live.
- Not there yet (seen in our own tests, not on beta): "tomorrow, add a to-do to buy milk" adds nothing (2797). On OpenAI, Piper can still call a partial list complete (2698).
- CXO: 24 UX issues closed, 69 open.

## 🔬 Methodology & process innovation

**▸ Write about**
- The theme's home section: how a test with the pass mark set first runs in practice.
- What it cost to be told no: a lot of failed tries, a few dollars, and no arguments.
- The change of direction it led to: rewording a prompt stopped paying off, so the team stopped rewording.

**▸ Facts**
- On Tuesday 12-22 alone, six tests missed their pass marks. None of the six changes went live as tested (omnibus 12-22).
- **The near miss** (12-22): a new wording fixed its target 6 times out of 6, where the live version managed 0. It also slipped on one neighboring request, 5 of 6 against a mark of 6 of 6. It didn't ship. Asking for more tries on just that row was refused, because that would be setting the mark after seeing the result (Arch, decisions.log 12-22 08:48).
- **The tie** (12-19 to 12-21): two wordings for the spending-limit reply each met three of four marks on OpenAI. A tie rule had been written down before the results, so it chose, and nobody debated it (Arch, decisions.log 12-19 20:58 and 12-21 10:54).
- **The mark can be wrong too** (12-23): Arch set one in the wrong place, where even the live version missed it. Arch said so, and restated it with a reason before the next run (decisions.log 12-23 11:55).
- After try upon try at helping Piper follow its own question, the team stopped rewording and brought you the question. You said yes on 12-24 to building and testing two small AI calls (2809, 2810) and to measuring what today's router misses (2811).
- Lead, Arch and CXO each named "bars set before a paid run" as the thing to keep.
- Two short methods were written down: read the check before you act on it, and a decision waiting on a person needs someone to actually ask them. The second came from sprint 5's plan, which sat "waiting for xian" from 12-07 until Exec asked on 12-24.

## 🌍 External relations & community

**▸ Write about**
- Three pieces. The list below is ready to use.
- Optional: lighter publishing over the holidays.

**▸ Facts** (titles, dates and links from the editorial calendar)
- Saturday, Dec 19: [It's Not a Plan If You Don't Read It First](https://pipermorgan.ai/blog/its-not-a-plan-if-you-dont-read-it-first/), insight
- Tuesday, Dec 22: [Weekly Ship #074: Root Causes](https://pipermorgan.ai/shipping-news/weekly-ship-074-root-causes/)
- Thursday, Dec 24: [Second Opinions](https://pipermorgan.ai/blog/second-opinions/), narrative

## 📊 Governance & operations

**▸ Write about**
- What the version numbers mean now, in your words, and what 1.0 has to include.
- The legal review of the Terms is still open. It has to finish before a public beta.

**▸ Facts**
- Your version meanings (12-19): 0.8.x alpha, 0.9.x beta, 0.9.0.x private beta, 0.9.1 public beta, 1.0 the first production release.
- 27 issues moved out of the 1.0 set into the next one (PPM, on your 12-19 ruling).
- Testers: 14 plus all 5 waitlist invitees are in. *Your call whether to give the number publicly.*
- Legal review (2063): open.

**▸ Metrics** (bullet list, keep what's interesting)
- **Sprint 4:** 28 of 38 closed
- **Updates to beta:** 45 (74 over the two-week sprint)
- **Issues filed / closed:** 126 / 71 (Production 118 / 65)
- **UX issues closed:** 24
- **Paid model calls:** $34.48 Anthropic, $5.51 OpenAI
- **Published:** 3 of 3

# 🎯 Coming up next week

**▸ Write about** (sprint 5, Fri 12-25 to Thu 01-07, sized for the holidays)
- Goal 1: the faults testers hit on beta. The two named ones were fixed before the sprint began.
- Goal 2: documents, the first two parts: one record for every upload and saved output, then deletion that follows the document. *Since the window (12-25): the first part, one record for every upload and saved output, went live on beta, and the counts show every existing document was carried over. Deletion that follows the document is still to come.*
- Goal 3: narrower permissions for the agents, and an inventory of the phone and tablet screens.
- Behind those: the prompting tests.
- Editorial: "Tested on the Boss" (Wed 12-30) and "Nobody Could See the Words We Wrote" (Sat 01-02, a working title).

# 🚧 Blockers & asks

**▸ Write about**
- What waited on you this week and is done: the private mail repo (about a week), the prompting discussion (three days), OpenAI credits (a day).
- What slowed the team: 118 new Production issues beside a 38-item sprint. Fixing testers' faults first was the right call, and it's why the big refactors carried over.
- You asked the team to be realistic about sprint 5, given the holidays.

# 🔎 This week's learning pattern: A test can pass and still miss

**▸ The five parts, with facts** (your pick, 12-25; "Set the Bar First" stays in the opening and the methodology section)
- **Discovery:** A test that supplies its own answer can't show you whether the real system would have given it.
- **Example from this week:**
  - "Add a todo: tomorrow call mom" saved "call mom" and silently dropped the date (2524). The fix had every unit test passing when it went to beta on Friday 12-18.
  - Web then tried five requests on the live app with the date at the end. All five kept every word, and all five showed "No due date". A sixth, with the date first, worked.
  - The tests had handed the code a due date. In real use, the step before it (the router, which works out what you're asking for) almost never sent one: only when the date came first, and only on Anthropic.
  - Lead owned the miss within minutes, then measured the router itself, which took 72 short calls and cost about 15 cents.
  - It closed that day with a smaller promise: a date typed first is saved as a due date, and a date typed last stays in the title, so no word is lost.
- **Why it matters:** every check was green, and a person would still have lost the date. Only trying it on the live app showed that.
- **Application beyond this week:**
  - When a test feeds in a value, ask who supplies it in real life, then check that they really do.
  - Before calling something done, try it the way a person would and read the whole reply.
  - A close cousin (12-24): CIO broke working code on purpose, six different ways in one day, and the tests still passed each time. They couldn't tell right from wrong.
- **Related patterns:** #074's "A hook inherits from its parent" (the danger wasn't visible in the code under review), and #070's "The second reader catches what the first one missed".

---

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #075. Previous: [#074 "Root Causes"](https://pipermorgan.ai/shipping-news/weekly-ship-074-root-causes/).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of December 18–24, 2026 | Phase: Production, sprint 4, week 2 of 2 (private beta, invitations open).**
