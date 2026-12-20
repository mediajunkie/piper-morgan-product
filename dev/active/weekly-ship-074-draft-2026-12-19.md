---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #074: Root Causes

*December 11–17, 2026*

**SCAFFOLD for xian to write (Exec, 12-19).** Facts and prompts only, no prose. Each section has **▸ Write about** (points to cover) and **▸ Facts** (each with its source). Delete these lines as you write. Sources: the Ship #074 week review, discussed with you 12-19 (`docs/internal/planning/comms/ship-reviews/ship-074-week-review.html`), the eleven workstream reviews, and the seven omnibus logs for 12-11 to 12-17. I re-checked the issue states this afternoon. Window: Fri 12-11 to Thu 12-17. This is a **progress Ship**: sprint 4, week 1 of 2.

**▸ Write about (opening)**
- Sprint 4's goals at the halfway mark: 2 of 6 met, 3 in progress, 1 not started. You agreed with that count on 12-19.
- The theme: your 12-11 word, root causes and not rules. A rule carried in a head is a suggestion. Write it down and wire it into the tools.
- Optional bridge from #073 ("Doors Open"): the doors opened, and this week was about what's under the floor.

**▸ Facts**
- Your words, 12-11 (decisions.log, 2026-12-11 18:28): "we should not take a patch approach but look at root causes and deterministic fixes. Rules carried in heads are almost useless and need to get written down and then connected to workflows or they remain suggestions at best." CIO leads the root-cause work, and HOST reviews it.
- The goals (review):
  - Met: goal 2, the same behaviour on both providers, as a rule. The rule held.
  - Met: goal 4, projects and documents placed. Epics P1 to P3.
  - Met: editorial, 3 of 3.
  - In progress: the outside review's fixes.
  - In progress: goal 1, the cohort in and supported.
  - In progress: the Terms legal review.
  - Not started: goal 3, export.
  - The stretch goal (root causes, process) is in progress.

# 🚀 Shipped this week

## ⚙️ Engineering & architecture

**▸ Write about**
- The outside review's fixes, in progress: splitting the dependencies and loading routers at import are done. Rollback has its button, and a snapshot is taken before promotion. The chat module got smaller. One event loop has started.
- Pace: 29 updates to beta in seven days, with no rollback needed.
- Main went red about nine times and was fixed the same day each time. Most of those came from tests outside the folders the author ran, which is the root cause the "tests that name the file" check goes after.

**▸ Facts**
- Updates to beta: 29 promotions, by day 9, 6, 2, 4, 2, 1, 5 (Lead, from `gh run list`, and the omnibus ledgers agree). Two carried a migration on your word after a snapshot (12-13).
- Issues: 83 filed and 81 closed repo-wide (gh-week-counts). In Production, 65 filed and 59 closed (PPM, re-run 12-18).
- Dependency split (2578) and routers at import (2588): closed.
- Rollback (2577): the button and the reviewer split landed, and promotions take a snapshot first. A real rollback needs your word each time. Still open.
- Chat module (2580): 22,883 to 16,585 lines in the window. *Since the window (12-19, not this Ship's): 10,710.* Still open.
- One event loop (2582): steps 0 and 1 landed. Step 2 waits on beta log reads. Still open.
- Model tier (2568): measured over four stages, and the decision was "not now". Sonnet 4.6 stays on the default tier (Arch, 12-16).
- Arch ruled each review fix before it was built and checked each landing. That's 188 decisions.log lines, and no new ADR.
- Main CI: 14 of 14 green at the end. Red spells: Lead's landings on 12-11 (twice), 12-14 (twice) and 12-15. CIO's custody-id slip and Exec's CLAUDE.md byte slip on 12-13. One Guard custody spell on 12-13. A Fly builder error on 12-12. None on 12-17.

## 🎯 Product & experience

**▸ Write about**
- What a person can do now that they couldn't on 12-10. Lead with it, since that's the product delta.
- Piper says what's true: one clear reconnect line, deleted for good means gone, and "my Launch project" finds the project.
- One new overclaim was found and isn't fixed yet: "all your pending to-dos" said over 5 of 17 (2698).

**▸ Facts** (each rests on a served read, as the seats recorded it)
- GitHub: when the connection needs redoing, reads, "what shipped this week", pull requests, close, reopen, comment, update and create all give the same reconnect line, with no yes/no question first (2681, 2687, 2682, 2701, 2702). *2701 closed 12-18, on five of six asks, with its limit written on the issue.*
- Deleting a conversation for good, from the page or by keyboard, purges it in one transaction (2622, 1516, 2674, 2631). A numbered to-do delete asks first however it's spelled (2675, 2677).
- "show me the todos in my Launch project" lists that project's to-dos (2424, closed 12-17). The question form had only unit-test evidence in the window.
- Phone sign-in with touch-size controls (2590, 2618), checked by emulation at 390 and 360 px, not on a phone.
- The pages: the Learning page dropped "Success Rate 0%" and the switches that stored nothing (2602, 2617). /privacy and /terms say what delete, backups and encryption actually do (2619, 2621, 2623). Everything says "to-do" (2652, 2655, 2656).
- Under the surface: standup text is encrypted at rest (2621). Sign-in is limited per account and doesn't reveal whether an account exists (2644, 2646). Stored text shows as text (2632, 2636).
- CXO: 20 UX issues closed, 57 open.
- The open overclaim: 2683's fix lists five to-dos and calls them "all". It was found by Web's served read on 12-17. Two fixes failed their screens in the window. Issue 2698 is open (checked 12-19).
- Provider rule (goal 2): no person on OpenAI hit a gap, and OpenAI ran only in test screens, under the $4 day line. The gap showed again in 2698's screens: Anthropic passed, OpenAI didn't.

## 🔬 Methodology & process innovation

**▸ Write about**
- The theme's home section. Your 12-11 rule became a sprint goal, and its first half is in force as checks in the tools, not as reminders.
- One measure is moving the right way: claims made ahead of the check halved. Say it's one week and one reader, so a direction and not a result.
- Fixes this week that were themselves root causes: push races, guessed log times, tests chosen by the file they name.
- The honest part: a hook that inherited the wrong setting, which two reviewers passed.

**▸ Facts**
- Claims ahead of the check: 4.2 to 2.2 per 100 mails (CIO, 12-14: 65 in 1,542, then 31 in 1,379).
- Closed 12-12: push races (2648, a retry re-runs every check, with no remembered pass) and guessed log times (2634, a guessed minute is refused).
- Tests chosen by the file they name (2637): step 2 is live. Open.
- Require-read mail (2649): 6 of 7 rows. Its "after" count is due Mon 12-21. Open.
- The hook incident: on 12-13, CIO's 2637 hook set the shared repo to bare for about a minute. Arch and HOST had passed it. It was re-landed with the setting stripped and a tripwire added.
- Reviews passing above the line that mattered:
  - 2682's first fix changed a branch the served ask never reached. Arch passed it without opening the gate above, and Web's read caught it.
  - 2701's first build opened a connection on every ask and never closed it. HOST passed that draft, and Arch caught it.
  - In both, the next reader caught it, so the net held.
- CIO: the guard install route and its CI custody check, the first claims count, and five patterns held for the 12-29 audit.

## 🌍 External relations & community

**▸ Write about**
- Three pieces, all distributed. One line on each, if you like. The list below is ready to use.
- The talks page went up on pipermorgan.ai on 12-15, with seven talks.

**▸ Facts** (titles, dates and links from the editorial calendar)
- [Taking Out the Tripwire](https://pipermorgan.ai/blog/taking-out-the-tripwire/), Sun 12-13, insight: the ethics word list that declined "home page" and "private repo" before any model saw the request, and why it came out.
- [Weekly Ship #073: Doors Open](https://pipermorgan.ai/shipping-news/weekly-ship-073-doors-open), Tue 12-15.
- [What the Beta Is Teaching Us](https://pipermorgan.ai/blog/what-the-beta-is-teaching-us/), Thu 12-17, building: what the first weeks of the beta taught, with you as the bottleneck and how we unblocked the stream.
- No hero image (dropped 12-11).

## 📊 Governance & operations

**▸ Write about**
- The legal review: the packet was ready by 12-17, but not sent on the date. It waited on your answers. *Since the window (12-19): vendor facts done, analytics made opt-in, draft 16 ready for counsel.* Say only what fits the window, or one forward line.
- Security discipline: open security detail leaked into public twice and was cleaned up. A rule since 12-14 says nothing about an open finding goes public until the fix is served.
- Paid model calls held near the $10 day line.

**▸ Facts**
- Legal review (2063): Docs' draft 14 was ready 12-17. It waited on the vendor facts, the Terms card and one served OpenAI chat turn.
- Open security detail in public: an issue comment on 12-11 (deleted) and three of Arch's commits on 12-12 (reworded). You chose no history rewrite. Rule 9 has been in CLAUDE.md since 12-14.
- Paid calls: Anthropic $9.40 on 12-15, $9.47 on 12-16 (you allowed going over that day), $7.38 on 12-17 (HOST). OpenAI was about $14.4 for the month, under its $20 line. One six-call re-run ($0.02) went ahead after its PLANNED mail was refused (Lead, disclosed the same hour). Since 12-17, only a ruling relay from Exec lifts the Anthropic day line.
- HOST: 28 custody rows for what reached beta (rows 28 to 55), and the trailer rule.
- PPM: the first weekly board check. Every status was set, and the plan and board match at 407 open.
- Items that sat: the 1.0 scope line (under To discuss from 12-10) and the board's sprint field (from 12-14). Both are Exec's to have surfaced sooner. Web missed a PPM task for a day and a half. Each now has a check.

**▸ Metrics** (bullet list, keep what's interesting)
- **Updates to beta:** 29
- **Issues filed / closed:** 83 / 81 (Production 65 / 59)
- **UX issues closed:** 20
- **Claims ahead of the check:** 4.2 to 2.2 per 100 mails
- **Main CI:** 14 of 14 green at week's end
- **Published:** 3 of 3

# 🎯 Coming up next week

**▸ Write about** (sprint 4, week 2, closes Thu 12-24)
- The rest of the sprint's set: 2698 served, then your one turn for 2683. Then your checks on 2267 (sign-in by email after a username), the open defects 2106 and 2524, and 2547's last rows.
- The review's fixes: 2580 step 3, 2582 step 2, and the rest of 2577.
- Export (2159): your 12-19 word, "a real try this week, don't force it."
- The legal packet to counsel, and the cookie banner (opt-in) in build.
- Process: 2649's "after" count on Monday.
- Editorial: "It's Not a Plan If You Don't Read It First" (Sat 12-19, live), this Ship, "Second Opinions" (Wed 12-23).
- Sprint 5's set and the second board check come Thu 12-24 (PPM).

# 🚧 Blockers & asks

**▸ Write about**
- Most of goal 1 waits on your own hand, not on code: 2267's sign-in check, the 2683 turn, the counts sitting, the board field and the tag ruleset. You plan to work through them this weekend. Your call whether to say so publicly.
- New standing ask, 12-19: the team tells you as soon as a goal looks headed for a miss.

# 🔎 This week's learning pattern: {pick one, or your own}

**▸ Candidates**
- **"A review checks the line it was shown."** Twice a reviewer passed a change without opening the code just above it. The next reader caught it both times. Lesson: review from where the request enters, not from the diff.
- **"A hook inherits its parent's world."** The 2637 hook ran inside git's environment and changed the shared repo. Lesson: a script run by a tool carries that tool's settings, so strip them on purpose.
- **"A rule in a head is a suggestion"** (your 12-11 words). This was #073's pattern, so it's probably better as the opening than repeated here.

**▸ The five parts to fill**
- **Discovery:**
- **Example from this week:**
- **Why it matters:**
- **Application beyond this week:**
- **Related patterns:** #073's "A rule in our heads is only a suggestion".

---

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #074. Previous: [#073 "Doors Open"](https://pipermorgan.ai/shipping-news/weekly-ship-073-doors-open).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of December 11–17, 2026 | Phase: Production, sprint 4, week 1 of 2 (private beta, invitations open).**
