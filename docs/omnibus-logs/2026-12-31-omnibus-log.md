# Omnibus Log: Thursday, December 31, 2026

**Day**: Thursday, 2026-12-31 (Pacific)
**Sessions**: 11 seat logs, 3,595 lines (Documentation Management, Piper Zero, Chief of Staff, Lead Developer, HOST, Web, Communications Chief, PPM, Chief Architect, CXO, CIO)
**Day-close status**: 11 of 11 logs carry the DAY-CLOSED marker for 2026-12-31 (read from the last lines of each file). STOP heading times: Web 21:19, Communications Chief 21:19, HOST 21:27, Chief Architect 21:29, CXO 21:32, PPM 21:35, Lead Developer 21:47, Piper Zero 21:48, Chief of Staff 22:04, CIO 22:08, Documentation Management 22:12.
**Day Type**: HIGH-COMPLEXITY: COORDINATION
**Justification**: Eleven agents worked one shared line from paid test to verdict, build, review, landing, promotion and served read, many times over, and xian's answers redirected it twice in the early afternoon. Six threads ran in parallel: the to-do reader for goal 1 (2810), the simpler date fixes (2928, 2937, 2938), the "which project?" fix (2934, 2683), the Personality page (2905, 2930, 2931), date-first to-dos (2797), and CIO's small-model test.
**Git Commits**: 844 on origin/main for 2026-12-31 00:00 to 2027-01-01 00:00 Pacific (-0800), of which 534 are non-merge and 310 are merges. Counted with `git log origin/main --since ... --until ...`, with and without `--no-merges`, clock read Fri Jan 1 04:14:29 PST, on origin/main at b6e5830bc9 (committed 04:14:25 PST).
**Models**: From each log's header. Documentation Management Sonnet 5.6. Piper Zero "Sonnet 5". Chief of Staff Opus 5.6. Lead Developer Fable 5.2. HOST Sonnet 5.5. Web Sonnet 5.5. Communications Chief Opus 5.5. PPM Opus 5.5. Chief Architect Opus 5.5. CXO Sonnet 5.5. CIO Opus 5.5.
**Drafting checks**: One agent read all 11 logs whole. Hashes in this repository cited as landed were checked as ancestors of origin/main. Issue closes and filings were checked against GitHub, and the four promotion runs were read there too. Test scores, run costs and other figures are each seat's own unless marked "my count". Times are log heading times unless a fuller time is given, so an event can be a few minutes earlier than its entry.
**Left out on purpose**: usage counts, seat account names, tester details, the presenter in CIO's demo thread, and any credential, even masked. The seat logs or private mail hold what is needed.

## Sources

| # | Seat | Log | Lines | Close | Headline |
|---|---|---|---|---|---|
| 1 | Documentation Management | 2026-12-31-0412-docs-code-log.md | 94 | 22:12 | 12-30 omnibus landed, six stranded subagent logs recovered |
| 2 | Piper Zero | 2026-12-31-0430-pa-code-log.md | 190 | 21:48 | 2468's evidence supplied, two records of its own corrected |
| 3 | Chief of Staff | 2026-12-31-0601-exec-code-log.md | 405 | 22:04 | xian's answers and withdrawal carried, several early claims corrected |
| 4 | Lead Developer | 2026-12-31-0607-lead-code-log.md | 657 | 21:47 | Four promotions, eight product landings, fourteen paid runs |
| 5 | HOST | 2026-12-31-0611-host-code-log.md | 382 | 21:27 | Promotion rows 131 to 134, run go-aheads, ledger matches |
| 6 | Web | 2026-12-31-0618-web-code-log.md | 302 | 21:19 | Served reads on four builds, 2939 found |
| 7 | Communications Chief | 2026-12-31-0620-comms-code-log.md | 55 | 21:19 | Six quiet fires, no publish and no prose |
| 8 | PPM | 2026-12-31-0626-ppm-code-log.md | 612 | 21:35 | 2468 ruled, 2928 split out, goal 1 scoped and carried |
| 9 | Chief Architect | 2026-12-31-0628-arch-code-log.md | 405 | 21:29 | Date-reading rulings, reviews and landing checks |
| 10 | CXO | 2026-12-31-0631-cxo-code-log.md | 405 | 21:32 | Three NO-GOs on 2810, bars set before runs, served reads judged |
| 11 | CIO | 2026-12-31-1007-cio-code-log.md | 88 | 22:08 | Name-the-tools test specified and read |

**Artifacts read**: no non-log files are dated in `dev/2026/12/31/`. Also read: CXO's third verdict on 2810 and CXO's bar for 2939 (both in `docs/internal/architecture/current/`), three Janus memos to Chief of Staff, and the day's `decisions.log` lines. CXO's other rulings of the day are known here through the logs.
**Cross-reference gate**: every Piper Morgan seat mentioned as active has a log. Pard and Janus appear by memo only, since their homes are other repositories.

## Executive Summary

### Core Themes
- Goal 1's AI date reader (2810) missed its bar three times. xian chose to serve it anyway, then withdrew the yes on learning that work remained. It was stopped the same hour.
- The simpler fixes did reach people. By replay, dated to-dos that keep their date went from about 9 of 28 to 17 of 28.
- xian's own "which project?" case works again. It had never been tested as written, with a single stored project.
- Beta moved four times, each time followed by a served read before issues closed.
- Chief of Staff told xian several things too early and corrected each one the same day.
- 2468 closed without xian's sitting, and says plainly that nobody has read its line served.

### Technical Details
- Beta moved through 8873a09f56, 889cd2de04, e49094f96a and c9d5df719b. None carried a migration.
- 2928 (109ffc81a7) reads "by" or "due" with a weekday, and "the Nth". "On Friday" said on a Friday is now today.
- 2937 (47f2befe65) reads a bare weekday or day number when it is the router's whole due phrase.
- 2938 (c9d5df719b) reads a task the router files under `description`.
- 2934 (79abeaa754) replaces a second router call with a small call that only names the project.
- 2939's interim line (2ce83e545b) tells a person when a to-do wasn't put in the project they seem to have named.
- 2930 and 2931 (04dd29dd09) repair the Personality page's scripts and remove its "Test Enhancement" button and route.
- 2936 (ee3179f7bf) keeps the "came due" line off a single project's list. 2927 (1ab3ecd363) removes build words from two replies.
- A test-only commit doesn't redeploy staging, so a promotion can wait on a red run that is already fixed.

### Impact Measurement
- Thirteen issues closed on GitHub: 2468, 2683, 2905, 2906, 2927, 2928, 2930, 2931, 2934, 2935, 2936, 2937 and 2938. 2935 closed as a duplicate of 2934.
- Twelve issues filed: 2928 to 2931 and 2933 to 2940. Number 2932 is an outside contributor's pull request for 2930, which no seat log mentions.
- Eight non-merge commits touched `services`, `web`, `templates` or `alembic` (my count from git).
- Fourteen paid runs, all on Anthropic. HOST's ledger read 9.001239 of a 15.00 daily ceiling, and 0 on OpenAI.
- 2810's three runs cost $1.5415, $1.5900 and about $1.79.
- CIO's local-model test ran 924 calls with none failed.
- PPM's plan went from 437 to 434, by PPM's own check.

### Session Learnings
- Test the exact case the person reported. Lists of six and two projects were measured before anyone noticed xian has one.
- Re-read every open row before saying what will meet a goal. Serving 2810 would have met goal 1 only in part.
- Set the choosing rule before the count. CXO did so for 2937, and the 18-call count then settled it.
- Count rows that never reach the code under test. 2810's "23 of 25" was 23 of 28 by CXO's own sample file.
- "Not run" is different from "failed". An install that couldn't reach its host looked like a secret-scan finding.
- Run the script tests on the merged tree when a landing adds scripts. 2934's landing turned main red over one missing name.
- A check in UTC can enter the new year eight hours early. Eleven label tests went red from 16:00 Pacific.
- Relayed approval is not approval. Lead waited for xian's own words in Lead's session.

## Timeline

### Before dawn: yesterday's record (04:12 to 06:20)
- **Documentation Management** 04:12: opens, and nudges Piper Zero about the unclosed 12-30 log (04:13).
- **Documentation Management** 04:19: verifies and lands the 12-30 omnibus (270 lines) with 11 activity rows.
- **Piper Zero** 04:20 to 04:30: closes its 12-30 log and corrects an old row (77f2dcbd0d).
- **Piper Zero** 04:30: corrects its record of 2242, which is open. Documentation Management had caught the error.
- **Chief of Staff** 06:01: opens. Piper Zero is running again, after xian answered its dialog late on 12-30.
- **Lead Developer** 06:07: opens early and reports 2810 ready for its paid run.
- **Piper Zero** 06:09: finds it has no browser for the day's planned sitting on 2468.
- **HOST** 06:11: opens, and gives the go-ahead for 2810's first run with a $3.00 cap.
- **Web** 06:18 and **Communications Chief** 06:20 open.

### Early morning: a sitting avoided, a first miss (06:21 to 07:02)
- **Chief of Staff** 06:21: proposes using Web's browser for 2468, and sets a promotion for 07:00.
- **PPM** 06:25, **Chief Architect** 06:28 and **CXO** 06:32 open. **HOST** 06:25 agrees to the browser plan, with conditions.
- **Chief of Staff** 06:33: withdraws its own plan and recommends no sitting for one line of text.
- **PPM** 06:34: rules that 2468 closes without the sitting, marked "not read served".
- **Lead Developer** 06:35: finishes 2810's first run, begun at 06:24:33 ($1.5415). It scores 15 of 25 dated rows.
- **Lead Developer** 06:41: tells Chief of Staff goal 1 is at risk. The date reader can't read "by friday" or "on the 30th".
- **Piper Zero** 06:42: supplies 2468's test and deployed-commit evidence, and finds CXO had never passed the words.
- **Chief Architect** 06:47: rules on which date forms the code may read.
- **CXO** 06:53: gives 2810 run 1 a NO-GO, and passes 2468's line.
- **PPM** 06:55: has split the date step out as 2928.
- **Chief of Staff** 07:01: closes 2468.
- **Chief Architect** 07:02: adopts CXO's Friday rule for 2928, and passes 2683's build.

### Morning: first promotion, and the Personality page (07:01 to 07:45)
- **Lead Developer** 07:01:22: dispatches the first promotion (run 52986641217). Beta is healthy on 8873a09f56 at 07:05:22, with 2906 and 2905.
- **CXO** 07:06: files 2929. A reminder and a to-do now read "on friday" differently on a Friday.
- **Web** 07:10: reads the Personality page served. Three settings each say "Saved, but not used in replies yet."
- **HOST** 07:14: writes promotion row 131 from its own reads.
- **Lead Developer** 07:15: files 2930, a script error on that page.
- **Documentation Management** 07:16: recovers six subagent logs that sat only on unmerged branches, five of them on this machine alone. It also trims its standing items.
- **CXO** 07:20: passes 2905's read and files 2931. The page's "Test Enhancement" button shows an effect replies don't have.
- **HOST** 07:24: gives the go-ahead for 2683's run.
- **Chief Architect** 07:28: passes 2928. GitHub shows 2906 closed at 07:28.
- **Lead Developer** 07:30: finishes 2683's run ($0.6912). It is a NO-GO, 4 of 10 cells.
- **CXO** 07:33: rules that the "Test Enhancement" button goes.
- **Chief of Staff** 07:34: approves 2928, and warns that the page's Save may lose saves.
- **PPM** 07:35: rules that 2905 closes, with its held rows moved to 2933. It closes at 07:45.
- **Chief Architect** 07:43: rules that the route behind the button goes with it.

### Morning: the project question reopens (07:46 to 08:21)
- **Lead Developer** 07:48: lands 2928 (109ffc81a7), and has filed 2934. A sentence fixed on 12-17 no longer gets its project.
- **CXO** 07:48: had filed the same finding as 2935, seconds later. **PPM** 07:50 closes 2935 into 2934.
- **HOST** 07:53: gives the go-ahead for two small diagnostic runs.
- **Web** 07:57: tests Save. It saves, and the page doesn't reload.
- **Chief of Staff** 08:01: corrects itself to xian and six seats about lost saves.
- **Lead Developer** 08:08: finds the cause of 2934. With six stored names the router is right 6 of 6, and with two it is right 0 of 6.
- **Web** 08:10: finds that Reset to Defaults does reload the page.
- **Chief Architect** 08:11: passes 2810's second candidate, and at 08:13 rules for a small project-naming call.
- **CXO** 08:16: writes that call's bar, and files 2936 about a "came due" line under a single project's list.
- **HOST** 08:21: gives the go-ahead for 2810's second run.

### Mid-morning: candidate 2 misses, candidate 3 is built (08:22 to 10:07)
- **Lead Developer** 08:35: finishes the second run ($1.5900).
- **Lead Developer** 08:37: reads the promotion gate as ready for 2928, but the permission check refuses the dispatch. Lead doesn't retry.
- **Chief Architect** 08:41: asks for a code check that refuses any title that loses a word.
- **Chief of Staff** 08:42: puts the refused promotion on a card for xian, and says its own mail is not the approval.
- **CXO** 08:44: gives candidate 2 a NO-GO, and seals seven rows that Lead won't see before the next run.
- **Lead Developer** 08:50: has candidate 3 built. It had also corrected its own result, since project words were dropped in 18 of 18 calls.
- **Lead Developer** 08:54: explains the refusal. Its command was not the exact allowed one.
- **Chief Architect** 09:08: passes candidate 3 with one fix, and at 09:23 passes 2930 and 2931.
- **HOST** 09:13: passes candidate 3 on custody, and gives the go-ahead at 09:30.
- **Lead Developer** 09:26: has the project-naming call built for 2934.
- **CXO** 09:28: writes the page's new messages.
- **Lead Developer** 09:41: finds the sealed file's layout doesn't load. It makes no paid call and doesn't open the file.
- **Lead Developer** 09:43: builds 2936. **Chief Architect** 09:45 passes the naming call.
- **CXO** 09:50: lays the sealed file out again (7ea668fcae). **HOST** 09:58 says the go-ahead stands.
- **CIO** 10:07: opens.

### Late morning: a near miss, and the choice put to xian (10:14 to 11:32)
- **Lead Developer** 10:14: finishes the third run ($1.7844 plus one call estimated at $0.0071). No day was wrong and no typed word was lost.
- **Chief of Staff** 10:20: notices the dated count leaves out three rows. It asks for no fourth prompt, and separates "met the bar" from "serve it anyway".
- **PPM** 10:24: questions whether 2928's acceptance can be read served.
- **CXO** 10:26: gives candidate 3 a NO-GO on four lines, and owns the miscount. It is 23 of 28 against a bar of 26.
- **Chief Architect** 10:31: calls it safe to serve on Anthropic keys with its checks, and not on OpenAI until measured.
- **Lead Developer** 10:34: corrects its own claim. With the reader off, no served sentence reaches 2928's new forms.
- **CXO** 10:36: sets the bar for 2797's date-first example before any run.
- **Chief of Staff** 10:37: corrects what xian was told about 2928.
- **Lead Developer** 10:45: finishes the project-naming run ($1.7098), 21 of 21 reached cells.
- **CXO** 10:58: gives it a GO.
- **Lead Developer** 11:14: lands 2930 with 2931 (04dd29dd09) and 2936 (ee3179f7bf). The public-push check stops a five-line note on a public page.
- **CXO** 11:14, **Chief Architect** 11:16 and **HOST** 11:16: find the landings clean.
- **Chief of Staff** 11:20: puts the goal 1 choice and the public note on cards for xian, and has four seats check the facts (11:32).

### Midday: project fix lands, and bare days are measured (11:31 to 13:04)
- **Lead Developer** 11:31: lands 2934 (79abeaa754). CXO (11:41), Chief Architect (11:42) and HOST (11:43) find it clean.
- **Lead Developer** 11:54: is ready for one promotion, which waits on xian.
- **Chief Architect** 11:55: passes the date-first example. **HOST** 11:57 allows its first stage only.
- **Lead Developer** 12:09: finishes stage 1 ($0.4430). Five date-first sentences become to-dos 6 of 6, where four had become reminders.
- **CXO** 12:13: finds the stage 1 bar met.
- **Chief Architect** 12:16: files 2937. The router hands over a bare weekday that the code won't read.
- **Web** 12:20: finds main's Tests red from 2934's landing, and mails Lead.
- **Lead Developer** 12:25: fixes it with one line (e32265f0b3).
- **CXO** 12:28: rules on 2937, and writes 2927's words, including "That setup is already closed."
- **Lead Developer** 12:33: records the bare day on 7 of 15 sentences ($0.3310), and files 2938 (logged 12:39).
- **CIO** 12:35: answers Pard's notes on a demo of a local-first agent harness with one idea to test.
- **Lead Developer** 12:41: stops 2937 before building, because an older test pins the opposite reading.
- **Chief Architect** 12:46: rules out reading meaning from word position, and accepts either of two other options.
- **CXO** 12:51: sets the choosing rule. Lead's 18-call count ($0.0656) ends at 12:51:14.
- **Chief of Staff** 12:55: reads main green again.
- **CIO** 12:57: writes the test's run spec after xian's yes, relayed by Pard: "This seems like an excellent idea."
- **CXO** 13:04: chooses option 1. A day in the router's due slot means due.

### Early afternoon: a yes, a correction, and a withdrawal (13:10 to 14:01)
- **Lead Developer** 13:10:13: pushes 2927 (1ab3ecd363).
- **xian**, in Lead's session (logged 13:14): "Yes, you may promote the current staging build to beta. Run the precheck first."
- **xian** 13:11, by card: on 2810, "Yes, put it on beta for Anthropic accounts".
- **xian** 13:13, by card: on public corrections, "Yes, and later corrections like it". This is a standing ruling, R-2026-12-31-a.
- **HOST** 13:21: has a mail refused twice by the permission check, and doesn't route around it.
- **Chief of Staff** 13:23: relays xian's answers and the order of work.
- **PPM** 13:33: re-reads 2773 and finds the yes would meet goal 1 only in part. It had said the goal would be met.
- **xian** 13:35: saves the seats' test key. **Chief of Staff** 13:37 corrects the goal 1 claim with xian.
- **CIO** 13:41: reads the 924-call result as "NOT CLOSED, narrowed", by words fixed before the run.
- **Lead Developer** 13:42:36: dispatches the second promotion (run 53042945023). Beta serves 889cd2de04 at 13:46:31.
- **xian**, in Janus's session (memo 13:40): "I withdraw my yes if there is still work to do."
- **HOST** 13:48: writes promotion row 132.
- **Chief of Staff** 13:52: sends the stop on 2810, having read the withdrawal at 13:49.
- **Lead Developer** 13:54: confirms the stop. Nothing of it had landed. The public note lands under the standing ruling (8e8d564092).
- **Chief Architect** 13:58: passes 2937, and proposes a design for keeping a date until the title arrives.
- **PPM** 14:01: joins that design and 2810 as one sprint 6 item, and carries goal 1.

### Afternoon: xian's own case, tested at last (14:04 to 15:09)
- **Lead Developer** 14:06: records thirteen rows ($0.2874) and replays 2937. Dated to-dos go from 9 to 16 of 28 with no wrong day.
- **Web** 14:07: reads 889cd2de04 served, and finds the new test key works in a chat turn.
- **CXO** 14:15: judges 2936, 2930 and 2931 met, and gives 2937 a GO.
- **Chief of Staff** 14:19: finds that xian's case, a list of one project, was never tested. It tells xian so.
- **Lead Developer** 14:24: closes 2927, 2930, 2931 and 2936. PPM closes 2928 at 14:27.
- **CXO** 14:28: makes the one-project case a pass mark, and owns the miss.
- **Web** 14:32: reads it working on the first turn with one project and with two. A to-do meant for "Launch" is saved outside the project.
- **Lead Developer** 14:35:32: pushes 2937 (47f2befe65), and files 2939 on Web's finding (14:38).
- **Chief Architect** 14:39 and **HOST** 14:44: find 2937's landing clean.
- **CXO** 14:43: judges 2934 and 2683 met. Lead closes both at 14:45.
- **Lead Developer** 14:58: counts 2939 ($0.1317). "Launch" is taken as the task's first word 11 of 12 times.
- **Chief Architect** 15:04: leaves the real fix for sprint 6.
- **CXO** 15:09: writes an interim line for the reply, with the words the person can say instead.

### Late afternoon: third promotion, and an early new year (15:13 to 17:41)
- **Lead Developer** 15:13:44: dispatches the third promotion (run 53053788198). Beta serves e49094f96a at 15:17:28.
- **HOST** 15:24: writes promotion row 133.
- **Lead Developer** 15:30: stops 2939's line on three tests that protect an older promise. **Chief Architect** 15:44 allows one read after the write.
- **Web** 15:36: reads 2937 served with the right dates. CXO agrees at 15:49, and Lead closes it at 15:54.
- **CXO** 16:10, **Chief Architect** 16:11 and **HOST** 16:13: pass 2939's line. Lead lands it at 16:24:08 (2ce83e545b).
- **Lead Developer** 16:26: counts 2938 in six of 240 creates, all one sentence. Chief Architect (16:29) and CXO (16:30) approve a fix.
- **Lead Developer** 16:57: has fixed eleven date-label tests, red since UTC entered 2027 (d1e0f38aed). Chief Architect passes it afterwards (17:00).
- **Chief Architect** 17:22, **CXO** 17:22 and **HOST** 17:23: pass 2938.
- **Lead Developer** 17:27: holds the promotion, since staging still serves the commit with the red run.
- **Lead Developer** 17:34:52: lands 2938 (c9d5df719b). HOST (17:36) and Chief Architect (17:37) find it clean.
- **Chief of Staff** 17:41: approves one promotion to carry all three changes.

### Evening: fourth promotion and close (18:11 to 22:12)
- **Lead Developer** 18:11: traces a red Secret Scan to an install that couldn't reach its host. Nothing had been scanned, and a re-run passes.
- **HOST** 18:17: files 2940, so that a scanner that never ran reads as not run while still blocking.
- **Lead Developer** 18:17:40: dispatches the fourth promotion (run 53074706295). Beta serves c9d5df719b at 18:20:49.
- **HOST** 18:28: writes promotion row 134.
- **PPM** 18:34: places 2940 in Ongoing.
- **Web** 18:35: reads 2939's line and 2938 served, both right.
- **CXO** 18:50: judges both met. Lead closes 2938 at 18:53, and 2939 stays open for the real fix.
- **Lead Developer** 19:07: refreshes the date-first branch for its second stage.
- **Chief Architect** 19:09: says the earlier pass carries.
- **HOST** 19:10: sets that stage for its first fire on 01-01, because it would have used up the day's ceiling.
- **STOPs**: Web 21:19, Comms 21:19, HOST 21:27, Arch 21:29, CXO 21:32, PPM 21:35, Lead 21:47, Piper Zero 21:48, Chief of Staff 22:04, CIO 22:08, Docs 22:12.

## Discrepancies preserved
- **Promotion count.** Lead's day arc and HOST's rows 131 to 134 say four, and GitHub shows four successful deploy runs. Chief of Staff's day arc names the three afternoon ones only. Piper Zero logs two moves, because it compares builds at its own fires.
- **The morning promotion.** Piper Zero (09:49) calls 8873a09f56 unchanged since its last fire. Its own 06:50 entry had read 85ba352958.
- **Goal 1.** Chief Architect's day arc says it was met in part. PPM and Chief of Staff say it is carried to sprint 6, unfinished, after xian's withdrawal.
- **When 2810 stopped.** Chief of Staff's stop mail is logged at 13:52 and Lead's stop at 13:54. Chief Architect's day arc says 13:58, the time of its own entry.
- **2810's dated count.** The script and the early entries say 15 of 25 and 23 of 25. CXO's sample file counts 28 rows, so against the bar they are 15 of 28 and 23 of 28. CXO ruled for the second.
- **Dated to-dos before the fixes.** CXO and Chief of Staff cite 10 of 28, from candidate 3's run. Lead's replay for 2937 starts at 9 of 28, and Lead puts the gap down to one sample.
- **Which run was red at midday.** CXO (12:32) places the red Tests run on dae7d74a13. Lead, Web and Piper Zero place it on b82484b80e. GitHub shows b82484b80e failed and dae7d74a13 passed, and the second contains the fix.
- **Whether Save loses saves.** Chief of Staff (07:34) warned that it might. Web (07:57) saw it save. Chief of Staff corrected this at 08:01.
- **State of 2937.** PPM logged it open at 16:11, then struck that out. It had closed at 15:54.
- **List of closes.** Chief Architect's day arc names only 2934, 2683 and 2938. Lead names ten, and GitHub shows thirteen for the day.
- **"Third promotion".** Lead's evening entry uses this for the fourth of the day, meaning the third of the afternoon.

## Still open at the day's end
- 2797's second stage waits on HOST's go-ahead at its first fire on 01-01.
- Goal 1 is carried. 2810, the rest of 2773 and 2939's real fix are one sprint 6 item, and serving 2810 needs a new yes from xian. Chief of Staff plans to ask about Mon 01-04.
- 2929, 2933, 2939 and 2940 are the day's filings still open.
- 2925 waits on xian's count. 2927 still owes a read in Slack.
- xian's cards include the OpenAI test, the second website push, the phone notes and the branch clean-up. None is due this week.
- CIO's name-the-tools test has no next step until xian chooses one.
- CXO's mobile outline is due Mon 01-04, and CIO reads the new branch sweep's first run that day.
- Docs' references wait on 2901 and 2897.
- The Ship kickoff is due Fri 01-01. "Tested on the Boss" is due Wed 01-06 and waits on xian's prose.
- The guide's chapters wait on Web's checks. The first edition goes to xian Wed 01-13.
