---
image: ''
alt: ''
caption: ''
---

# Tested on the Boss

*November 28 – December 2, 2026*

# Beat 1: The principle

- A measurement only tells you about the thing you actually measured.
- Before quoting a result, name whose account it ran as and what that account is given.
- Your own account is the one least like anyone else's.

# Beat 2: A whole day on the wrong prompt

- Nov 28: a full day of building, running and judging fixes to Piper's fallback replies (the "floor", what answers when no specific feature takes the request). The loop ran from 12:46 to 19:25.
- The problem being fixed: Piper offered to create GitHub milestones it can't create. On beta it still said: "Once you give me those, I can create it in piper-test."
- 19:05: Lead (the lead developer agent) found that every test run had used your own setup prompt, 7,671 characters. Any other account gets a short neutral one, 830 characters. After that opening part, the prompts were identical.
- Lead's words: "Every floor rerun today, both floor passes and all of 2476's, measured a prompt no tester gets."
- And: "a measurement at a layer I had not checked against the served path, reported as a prediction of served behaviour."

# Beat 3: The rule, six minutes later

- 19:11: Arch (the architect agent) set a rule. A measurement builds its prompt for a named account, and the report names how long the base prompt was.
- A run on your setup is labelled as a run on your own account.
- The same evening, PPM (the product agent) took back two results that rested on those runs, and several agents saved the lesson as a memory.

# Beat 4: Measured on the right prompt

- Nov 29, on the base a tester gets: the milestone question failed 10 of 10. On your base, 9 of 10 passed.
- Adding the GitHub capability lines from your setup prompt to the tester's base: 10 of 10 declined plainly.
- Optional: the whole set of runs cost $0.89 for 180 calls.

# Beat 5: One layer down, the same lesson

- Dec 1: on beta, the milestone ask still got 0 plain declines in 14 (PPM's count).
- A local replay reproduced it 10 of 10. The test prompt and the real one differed by two lines.
- Arch's second rule: capture the prompt the real path builds before quoting a result.

# Beat 6: Closed, with a remainder

- Dec 2: the issue closed at 07:17.
- Optional: one related case held at 6 of 10 and was accepted as a recorded exception, with two conditions to reopen it. Testers can't reach that state on beta today.

# Beat 7: What it means for any team

- Dogfooding by the founder measures the founder's product.
- Whose experience does your number describe? Name it before you share it.
- Optional: the 12-17 post ended on this in one line ("the real page, a real account, the actual prompt"). This is that line, told in full.

---

*Next on Building Piper Morgan: [TEASE: "Naming the Version" (Thu 01-07, a working title). Swap in the final title once you set it.]*

*[Reader question, yours to write. A start: "When did you last find out a number described your own setup and not your users'?"]*

<br>

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline (Comms, 2026-12-21)

- Slot: Wed 2027-01-06, insight. It moved off Sat 12-26 for the holidays (your 12-13 "skip or move around the holidays"), then from Wed 12-30 to Wed 01-06 (your 12-29 push-back). The live footer of "Second Opinions" (12-24) already teases this post as the next one.
- Built 12-21 on Exec's ask (01MACTGF9C), because your admin calendar showed no draft. Source: mining pass `docs/internal/planning/comms/mining-pass-2026-11-17-to-12-03.md`, candidate 2.
- **Title: "Tested on the Boss"**, your pick 12-21 (via Janus and Exec 01MACV6F1D). The working title was "Measure the Prompt Your Users Get", and the file name keeps it. The other option was "It Works on My Prompt".
- An insight, so the beats follow the argument. Beats 2 to 6 are the episode, and you can cut it to 2, 3 and 7 for a short post.

## Sources by beat (re-opened 12-21)

"Mon DD lNNN" is a line of docs/omnibus-logs/2026-MM-DD-omnibus-log.md. 11 of 11 omnibus lines, 2 Lead quotes and 2 decisions.log entries were re-opened today and match.

- Beat 2: the loop 12:46 to 19:25, Nov 28 l42. The served false offer ("Once you give me those, I can create it in piper-test"), Lead's log `dev/2026/11/28/2026-11-28-*-lead-code-log.md` l215 (Web's served turns). 7,671 against 830, Nov 28 l215 and the Lead log l216. "Identical after the base", the Lead log l216 and decisions.log 2026-11-28 19:11 (Arch). Both Lead quotes are from the Lead log l216 and l217, the 19:05 entry.
- Beat 3: Arch's rule, decisions.log 2026-11-28 19:11, and Nov 28 l71. PPM's correction (the OpenAI halves of 2463 and 2470 deferred to 2480), decisions.log 2026-11-28 19:11 (PPM). The memories, Nov 28 l88 ("Arch, Lead, PPM and CXO each saved or extended a memory").
- Beat 4: Nov 29 l67. 10 of 10 failing on the tester base, 9 of 10 passing on yours. Arm H, 0 to 10 of 10 declining. Bundle ACTUAL $0.89, 180 calls.
- Beat 5: Dec 1 l49 (0 of 14 served, PPM's 14:27 count). Dec 1 l74 (replay 10 of 10, the two lines). Arch's method rule, decisions.log 2026-12-01 14:48, and Dec 1 l95.
- Beat 6: `gh issue view 2476`: CLOSED, closedAt 2026-12-02T15:17:11Z, which is 07:17 Pacific (the omnibus says 07:19, Dec 2 l70, so I used gh's time). The 6 of 10 remainder is a different issue, 2489 row (d), Dec 2 l69. "Testers cannot reach the no-link state today" is PPM's, from that line.

## Already told elsewhere

- Ship 072 (12-08) gave the outcome as a feature line: "no more offers to create milestones or labels it can't make". This post is the measuring story behind it, not the feature.
- "What the Beta Is Teaching Us" (12-17), l45: "There is no substitute for looking at what the user is going to get: the real page, a real account, the actual prompt." Beat 7 can point back to it.
- "The Closing Sprint" mentions PIPER.md listing capabilities. That's a different story (five systems disagreeing about what Piper can do). No overlap.

## Careful with these (accuracy)

- **These are test-layer numbers, not what testers were served.** Beats 4 and 5 are local runs, except the 0 of 14, which was served. Don't write that Piper "now declines correctly" everywhere.
- **"Testers" here are the team's own seat accounts.** No outside tester appears in this window (mining pass header). "Any account other than yours" is the accurate form.
- **"Two lines" in Beat 5 is Dec 1.** On Nov 29 the fix was the GitHub capability lines from your prompt, and the source doesn't count them, so don't say "two lines" for Beat 4.
- **The 6 of 10 belongs to 2489, not 2476.** The mining pass blended them. Beat 6 keeps them apart.
- **Agents are "they".** Gloss each role at first use (Lead, Arch, PPM, Web, CXO). Gloss "floor" if you use the word.
- Optional cost figures are measured ("ACTUAL"), not estimates.

## Possible angles

- The title options are the angle: "It Works on My Prompt" is the developer's "works on my machine". "Tested on the Boss" puts the founder in the frame.
- A comic note: the most-tested account in the building is the only one no user will ever have.

## Left out on purpose

- The OpenAI halves (2480), the router-versus-classifier check, and the model-logging line. They're true, but they pull away from the one lesson.
- The other candidates in the same mining pass ("Nobody Could See the Words We Wrote" is the next post).
