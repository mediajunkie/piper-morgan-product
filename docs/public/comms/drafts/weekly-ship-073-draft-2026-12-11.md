---
image: 'piper-ship.png'
alt: 'A child and a crew of robots checking each other''s work on a boat.'
caption: ''
---

# Weekly Ship #073: Doors Open

*December 4–10, 2026*

> **SCAFFOLD for xian's prose (Exec, 2026-12-11).** Each section has ▸ Write about (what to cover) and ▸ Facts (with sources). Delete the scaffold lines as you write. The Ship covers only Dec 4 to 10. Anything after Dec 10 is marked "after the week" and belongs in "Coming up" at most. This is sprint 3's closing Ship, so the opening leads with the final score. Source for everything unless noted: Exec's week review, https://claude.ai/artifact/7BQx3Rf3vVKec2ThH4y1oa (built from the ten workstream reviews, the seven omnibus logs and GitHub), discussed with you 12-11.

**▸ Write about (opening)**
- The score first: sprint 3 (Nov 27 to Dec 10) closed with all five goals met, and week 2's two added goals were met too.
- "Doors Open", following #072's "Almost Open": the invite hold lifted, and the invitations went out.
- An outside review checked the work, and its Major findings were fixed or placed within two days. Two account-boundary holes were closed before anyone reported using them.
- Sprint 4 was ratified with your ten tweaks.

**▸ Facts**
- Goal 1, invitations: met. You lifted the hold on 12-05 at 07:52, after your second-account check passed at 07:43 (2457 closed 07:47). The update to the 14 testers and the invitations to the six waitlisted people went out on 12-07.
- Goal 2, Paths A and B on a fresh account: met in week 1 (11-27).
- Goal 3, the document-model discussion: held with PPM on 12-05. Its answers became D1 to D8, and sprint 5's documents pass is drafted.
- Goal 4, documents tell the truth: met in week 1 (2443 and 2444 closed 11-28).
- Goal 5, account deletion prep: met. CXO's line (12-11): "Goal 5, account deletion prep, is met: the deletion flow was designed on 12-04 (the screens and the order of steps). The words a person reads on screen, and the export words, are written with the build (2158), which isn't placed yet." Keep this separate from conversation deletion, which is a different thing (it came after the week; see Coming up).
- Week 2's additions: Arch ruled the catalog shape (ADR-085, 12-04; 2149 stays open for its build). Lead built V1, visible grants (served 12-06 with its migration on your word), then the per-account spending limit (2547, served 12-07).
- Sprint 4 ratified 12-10 (decisions.log; PPM's goals read).

# 🚀 Shipped this week

## ⚙️ Engineering & architecture

**▸ Write about**
- 27 updates to beta in a week, with three migrations, each on your word.
- The outside review's Major findings, done or placed within two days.
- Two account-boundary fixes (the standup and the work-items routes), each closed before any report of use. Keep it to that. The work-items half is verified; the standup half is "closed before any report of use", which is unverified (Lead's correction).
- Arch's catches: what the rulings stopped before they shipped.

**▸ Facts**
- 27 promotions to beta (Lead's numbering), by day: 6 on 12-04, 8 on 12-05, 3 on 12-06, 5 on 12-07, 3 on 12-08, none on 12-09, 2 on 12-10. One MCP deploy (yours, 12-04). One dispatch was refused by the parity gate (12-04). (`gh run list` on the deploy workflow)
- Three migrations, each on your word: grants (12-06), spend (12-07), people (12-08). (`git log` on alembic/versions)
- The outside review's Majors: secret scanning on every push (2576), coverage as a daily number at 82% (2579), three shrink-only ceilings (2581), a narrow dependency upgrade. Dependabot alerts went from 682 to 511 open (Lead).
- Lead, by day. 12-04: measured the OpenAI classifier gap and fixed what it found on the Anthropic path, retired the classic GitHub connect, and built the OpenAI $4 day and $20 month ceiling. 12-05: the self-host guard, no shared model key (2519), long-file reading, and repository link and unlink in chat. 12-06: the $10 Anthropic day line and the cheaper light tier on Haiku 5.5. 12-07: V1's reader move and the spend-limit fix. Then the People page, the Usage page, the standup identity fix, the work-items routes, the phone sign-in tag (2590), and the company-name change.
- Arch: ADR-086 (trust is a set of visible grants, 12-05) and ADR-085 (catalog shape, 12-04), so V1 and the spend cap were built against rulings. It caught a backward rollover in the spend cap that would have failed open at midnight, and a stage left out of V1's reader move that would have counted as trusted. It also wrote plans for two database and routing fixes, and a class rule that every table carries its owner (2601).
- Main CI: 13 of 13 green at the window's close. Six red spells, each fixed the same day.

## 🎯 Product & experience

**▸ Write about**
- "Here's what a user can do now that they couldn't on December 3" (same frame as #071 and #072).

**▸ Facts** (each rests on a served read as the seats recorded it; Exec re-ran none)
- Get in: invited testers can sign up again (hold lifted 12-05).
- See and change what Piper may do for them, as visible grants. Every delete asks first (V1, ADR-086, served 12-06).
- Know Piper runs only on their own key. The server's model key was unset and deleted on 12-05, and Web's served turns ran without it (2519).
- Give Piper a long file. It reads it in pieces, says how much it covered ("I read the first 8 of 34 parts"), answers a fact from a named file, never shows "Parsing Error", and says "Still working" after 8 seconds.
- Link and unlink a repository from a project in chat. A confirm names both, and "no" changes nothing.
- Get asked before a partial match is acted on: a sentence that only partly matches a to-do now asks before writing. A run of false "done" claims was fixed.
- Set a daily spending limit on their own key, and get a clear refusal when they reach it, not a failed turn (2547).
- Trust that their standup and their work items are theirs alone: both take the account from the session only.
- Reach the sign-in, reset and setup pages on a phone (2590, 12-10). Your own phone check was still open at the week's end.
- Stop meeting half-built screens: Advanced Settings, Insights and Work Items are hidden for a non-admin.
- Read the whole post: 151 imported blog posts that showed only their first section now serve in full (Web).
- For you as admin: a People page with usage counts and no conversation text, an admin Usage page, and a compose page that shows which post is next.
- Self-hosters: the guide ran end to end on a clean Linux machine (12-04) and now says what that run found. A Mac and Windows are still untested.
- CXO passed the served words for 2457, the spend cap, V1's grants page and the People page, and set the mobile bar (epic 2591).

## 🔬 Methodology & process innovation

**▸ Write about**
- Claims ahead of the act, again. This is the same pattern as #072's "claims ahead of the count", not a new one, and six seats this time. Every instance was caught within the day. The question from #072 still stands: care, or a mechanism? Mail now enforces read-before-send. CIO's rule: a claim is written only from the act's output.
- An open finding described in a public log before it was served (12-09). It was replaced with a pointer the same day, but it stays in history. The rule is now explicit.
- Optional: a heredoc deleted Docs' test machine (12-04). CIO built a guard that day, and a backtest found 30 more such heredocs, all real bugs.

**▸ Facts**
- Claims ahead of the act this week: Arch acked four mails by subject and gave PPM "no objection" before reading the posture paper (CIO's read-before-send check caught it); CIO wrote placeholder mail IDs and a "read all" claim before the acts; PZ wrote "12+ promotions" without counting, and a "grep confirms" from a grep run before syncing; CXO logged a delete before it ran; PPM filed two duplicate issues and overclaimed in the invite-lift memo; Exec acked a mail in a loop before reading it, and typed a mail ID instead of copying it.
- CIO's measure: 65 same-day corrections in 1,542 mails, about 4 per 100.
- Push races on 12-04: 245 pushes in four hours, 199 of them log-only. CIO's hook fix took a cached pass from 31.4 s to about 1 s.
- A migration beta had already run was edited in a docstring cleanup. PZ caught it, and it was reverted. Arch's rule since: a migration beta has run is never edited.
- CIO also built the roster check, swept the branches with you (255 remote branches to 19), and planned the move of old mail to a private repo (2600).

## 🌍 External relations & community

**▸ Write about**
- Three posts, all on their days, all distributed.
- The outside review as a form of external check, if you want it here rather than under Engineering.

**▸ Facts** (calendar)
- Sun 12-06, insight (moved from Sat on your word): ["Writing It Down Is Not Enough"](https://pipermorgan.ai/blog/writing-it-down-is-not-enough/)
- Tue 12-08, Ship #072: ["Almost Open"](https://pipermorgan.ai/shipping-news/weekly-ship-072-almost-open)
- Thu 12-10, narrative, published through the usage stop on your ruling: ["Stop the Presses!"](https://pipermorgan.ai/blog/stop-the-presses)
- Comms took a client's name out of an older post, "The Family Resemblance".

**▸ Hero image** (your pick to keep or drop). The skill asks for a Medium-only narrative post's image. This week's narrative, "Stop the Presses!", was also on LinkedIn, so strictly none qualifies; #072 ran without one. If you want it:

[![An editor grips the red stop lever of a printing press as a translucent operator points to a tiny mark on the proof, with one invitation still between the rollers.](https://pipermorgan.ai/assets/blog-images/stop-the-presses.webp)](https://pipermorgan.ai/blog/stop-the-presses)
*"Good thing we checked the fine print!"*

## 📊 Governance & operations

**Operations numbers**

**▸ Facts** (keep as bullets, not a table)
- Updates to beta: 27, three with migrations (each on your word). One MCP deploy.
- Issues filed / closed: 114 / 38 (`gh-week-counts.py 2026-12-04`, repo-wide)
- Production issues: 32 closed. The plan went from 349 to 401 open as the review's items and the lapses were placed (PPM).
- Main CI: 13 of 13 green at the week's end. Six red spells, each fixed the same day.
- Paid model calls by seats: $23.66 logged, 12-04 to 12-08 (OpenAI $10.19, Anthropic $13.47). No figure found for 12-09 or 12-10, so this isn't a week total.
- Served chat turns on the seat test account: 152, all on Anthropic.
- Usage meter peak: 92% (12-10, 18:23). It reset on time at 21:00. A precautionary stop ran 10:20 to 12:14 that day until you lifted it.
- Posts published: 3 of 3 slotted
- Sprint 3, two weeks: 5 of 5 goals met

**▸ Also from HOST (optional):** your fleet-deny read (24 of 24 rules present) and your snapshot reads (daily, 5-day retention) on 12-07, and the company-name sweep (36 files).

# 🎯 Coming up next week

**▸ Write about**
- Sprint 4, week 1 (Dec 11 to 17). The week's goals are a subset of the sprint's goals (your rule, 12-11).

**▸ Facts** (as ratified 12-10; outcomes are next Ship's)
1. First, the outside review's fixes: rollback (2577), step 0 of the two plans (2580, 2582), and the router move (2588).
2. The cohort in and supported: V1's proposal flow, the spending limit's last rows (2547), email sign-in after a username is set (2267), and GitHub issue creation on the personal-token path (2106).
3. Export (2159), steps 1 and 2: kept, first to slide.
4. The Terms legal review (2063): the packet ready for counsel by 12-17.
5. Process goal (optional): _you haven't chosen one yet._
- After the week, for context only: deleting a conversation now removes it for good on beta (12-11). That is conversation deletion, not account deletion.

# 🚧 Blockers & asks

**▸ Write about**
- No open blocker at the week's end. The self-hosted beta (2533) waits on your time.

# 🔎 This week's learning pattern

**▸ Write about** (your pick; two candidates)
- **Candidate: "The same slip, named twice."** Discovery: claims ahead of the act recurred in a second week, across six seats, and were each caught within the day. Example: the list above. Why it matters, application: yours. It follows #072's "a mechanism beats a reminder".
- **Alternative: "Checked from outside."** Discovery: an outside review read the work cold, and its Major findings were fixed or placed within two days. Example: the secret scan, coverage as a number, two account-boundary holes closed before any report of use.

**Thanks,**
xian + Piper Morgan Development Team

This is Weekly Ship #073. Previous: [#072 "Almost Open"](https://pipermorgan.ai/shipping-news/weekly-ship-072-almost-open).

*P.S. Full session logs and technical details available in the [GitHub repository](https://github.com/mediajunkie/piper-morgan-product) and [documentation site](https://pmorgan.tech). Yes, you can copy it. That just makes our protocol stronger.*

---

**Week of December 4–10, 2026 | Phase: Production, sprint 3, week 2 of 2 (private beta, invitations open).**
