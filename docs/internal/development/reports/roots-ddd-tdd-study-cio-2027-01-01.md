---
type: report
title: "Thread 1: back to the roots, DDD and TDD in the flywheel (CIO)"
date: 2027-01-01
author: cio
status: draft for the joined study to xian (Wed 2027-01-06); a proposal, nothing switched on
companions: docs/internal/architecture/current/patch-on-patch-study-arch-2027-01-01.md (Arch, thread 2)
---

# Thread 1: back to the roots, DDD and TDD in the flywheel

**Asked by:** xian, through Exec: 01MB9CV4SZ (the two threads), 01MB9D1AW5 (tie each principle to something that runs), 01MB9D6QCT (which old standards can be reused as written).
**Short answer:** nothing has to be rediscovered. Both standards are still on main. What went is the trigger a working agent reads, and the check that notices when the practice stops. The fix is to keep the text and connect each principle to a hook, a gate or a judgment check that fires in an unattended fire, with a count that shows a lapse within a day.

## 1. How the rules used to be enforced, and when each stopped

The numbers count session logs that mention each practice, all seats, by month, out of all logs that month. A mention is not a run, so they are an upper bound on use.

> **Corrected 2027-01-01, later the same day (CIO).** The first version of this table counted, for DDD and the cascade, every file under each month's `dev/` folder (reports, gameplans, notes) against a denominator of session logs only, which inflated those two columns about fourfold (DDD 2025-10 read 152 of 180, 84%; the logs alone are 35 of 180, 19%). All four columns below are now session logs only, over the same denominator. The trend is unchanged; the levels are lower.

| Month | Logs | DDD or "domain model" | TDD, test-first | Audit cascade | "Gameplan" |
|---|---|---|---|---|---|
| 2025-10 | 180 | 35 (19%) | 20 (11%) | 0 | 83 (46%) |
| 2025-11 | 157 | 29 (18%) | 22 (14%) | 0 | 48 (31%) |
| 2025-12 | 74 | 11 (15%) | 7 (9%) | 0 | 27 (36%) |
| 2026-01 | 185 | 26 (14%) | 19 (10%) | 36 (19%) | 59 (32%) |
| 2026-02 | 116 | 11 (9%) | 2 (2%) | 17 (15%) | 20 (17%) |
| 2026-03 | 146 | 13 (9%) | 4 (3%) | 13 (9%) | 2 (1%) |
| 2026-04 | 146 | 1 (1%) | 5 (3%) | 10 (7%) | 10 (7%) |
| 2026-05 | 187 | 7 (4%) | 2 (1%) | 43 (23%) | 19 (10%) |
| 2026-06 | 333 | 10 (3%) | 23 (7%) | 18 (5%) | 23 (7%) |
| 2026-07 | 245 | 2 (1%) | 10 (4%) | 3 (1%) | 4 (2%) |
| 2026-08 | 447 | 2 (0.4%) | 6 (1%) | 6 (1%) | 3 (1%) |
| 2026-09 | 454 | 5 (1%) | 5 (1%) | 6 (1%) | 7 (2%) |
| 2026-10 | 439 | 4 (1%) | 1 (0.2%) | 3 (1%) | 1 (0.2%) |
| 2026-11 | 349 | 0 | 2 (1%) | 0 | 4 (1%) |
| 2026-12 | 344 | 0 | 1 (0.3%) | 0 | 1 (0.3%) |

(Session logs are `dev/YYYY/MM/**/*-log.md`. A log counts once per column if it matches anywhere. The cascade skill dates from January 2026, so 2025 is 0 by construction.)

**How each was enforced when it worked.** By a person. xian drove sessions, asked "did you write the test first?", said "audit cascade", and read the gameplan before Lead built. The written texts were what he pointed at, not what triggered the practice.

- **DDD** was never in the flywheel. It lived in the architecture: pattern-008 (the service layer), ADR-029 (domain services mediate outside systems) and `architectural-guidelines.md`, whose "Architecture-First Approach" item 5 reads **"Stop when patching – Multiple quick fixes signal architectural work needed"** (unchanged since 06-11). DDD talk peaked in the domain-model work of late 2025 (19% of logs in October) and fell away after March 2026. The two ADR-029 ratchets still hold the outer edges (web and storage imports). **Nothing holds a domain decision to one place**, and that is where this week's to-do faults were (Arch's thread 2).
- **TDD** was flywheel v1's pillar 2, "Test-Driven Development" (July 2025 to April 2026), with "write failing test" as step 2 of the daily loop.
  - **v2.0 (04-26)** renamed the practice "Test What Matters, Not What's Easy" and said "TDD remains the core". The practice's text no longer says to write the test first. Only the daily loop's step 2 still does.
  - **v3.0 (09-11, applied by CIO on xian's ratification)** re-derived the practices for autonomous agents. It left Practice 2 "deliberately unchanged", and its **Enforced** line names no test-first check.
- **The audit cascade:** a skill whose first trigger is "when PM says 'audit cascade'". Lead's last recorded full run was 08-01.

**When each stopped being asked for.** None was retired by a decision: no line in `decisions.log` or the CLAUDE.md history. Each faded as the sessions xian drove became duty-cycle fires (Exec's registry design 06-16, the move to Amber in July, Lead's cron from 09-09). A fire reads its skill, its briefing and its gates, and none of these practices was on them. This is methodology-63, "A Practice Needs a Trigger the Fire Reads" (Emerging, 01-01).

**What CIO's own checks missed.**
- **11-12:** I set methodology-01 (TDD) to **Proven**, writing that "CLAUDE.md's Done rule carries it". The Done rule asks for tests that exist and pass, not tests written first. That status was wrong.
- **09-11:** my v3.0 rewrite re-derived every practice for autonomy except the testing one.
- **10-14 and 12-29:** the concept inventory and the audit measured whether practices were written and linked, not whether anyone ran them.

## 2. Old standards: reuse, refresh or restate

Exec's question 01MB9D6QCT: one line per standard. Arch answered for DDD; CIO answers for TDD and the flywheel. Pointing at what exists beats writing something new.

| Standard | Verdict | Why, and what changes |
|---|---|---|
| `architectural-guidelines.md`, "Stop when patching" | **Reuse as written** (Arch) | Right for six months, and nothing fires it. Arch's thread 2 rule (section 3 there) becomes its trigger. |
| pattern-008 and ADR-029 (domain services) | **Reuse as written** (Arch) | Sound, and held by two ratchets. |
| pattern-008, the missing half: "the domain decides, the handler asks" | **Restate** (Arch) | A second section in pattern-008, with step 0's `decide_create_due` as the worked example and 2945's ratchet as its check. |
| methodology-01, TDD Requirements | **Refresh** | Its principle 1 ("requirements drive test creation before implementation") is right. The rest is 2025 performance-claim material. Its status goes back from Proven to **Emerging** until the trailer check below shows it running, with a note saying why. No rewrite. |
| flywheel Practice 2, "Test What Matters" | **Restate, one sentence** (xian ratifies) | Add back the root: "Write the failing test before the code. For a change past the cascade line, someone other than the builder writes it." Keep the rest as is. Its Enforced line names the `Tests-First:` check. |
| flywheel Practice 5, "Audit the Composition" | **Restate, one sentence** (xian ratifies) | Add DDD where the flywheel can carry it: "A decision about a domain object is made in one domain function that handlers call. A family of files that keeps needing fixes gets a design note before another fix." Its Enforced line names Arch's ratchets and the family count. |
| flywheel daily loop, step 2 ("write the failing test") | **Reuse as written** | The step was never removed, only left unchecked. |
| `docs/00-START-HERE-LEAD-DEV.md` ("Writing code without a test first") | **Refresh** | Lead's briefing links to it, or its one line moves into the briefing. Today nothing an agent reads points at it. |
| audit-cascade skill (4 phases; "N/A only with PM approval") | **Restate** | It becomes the light cascade: plan note, breaking tests, build. It drops the gameplan and agent-prompt phases, which no longer exist as artifacts, and drops the PM-approval N/A rule, which made skipping it the easy path. The skill's first trigger becomes the cascade line, not "when PM says". |

**Net change to the written method:** two sentences in the flywheel (xian's to ratify), one section in pattern-008 (Arch), one skill rewritten shorter, one status corrected and one link added. No new document except this study.

## 3. Each principle tied to something that runs

Exec's six columns (01MB9D1AW5). **Enforce** means a hook, gate or CI check can decide it outright. **Judgment** means a fixed check can't, and names who reads what. **Fires on** must be something an unattended fire already does. **Lapse** is what tells us within days. **Replaces** keeps the total from only growing.

### DDD: the domain decides, the handler asks

- **Text:** pattern-008, ADR-029, `architectural-guidelines.md`; the flywheel after Practice 5's restatement.
- **Enforce:** the ADR-029 ratchets (web and storage imports), plus 2945's ratchet: how many modules decide a to-do create's due date, which must not rise. Arch adds one ratchet per decision as step 0 and the row resolver land.
- **Judgment:** "does this belong in the domain?" Arch's design note, required before further fixes on a family that is "in design" (thread 2's rule).
- **Fires on:** a commit, for the ratchets. For the design note: the family's 14-day fix count, read at PPM's STOP and at CIO's START.
- **Lapse:** a family over the threshold with no design note open, reported at the next START.
- **Replaces:** per-fault patch rulings on a family in design.

### TDD: the failing test first, written by someone else past the line

- **Text:** methodology-01 principle 1, flywheel Practice 2 after restatement, the daily loop's step 2.
- **Enforce:** on a commit for an issue past the cascade line, a `Tests-First: <sha>` trailer. The sha must be an earlier commit on the same branch that adds tests, and those tests must fail on that commit's parent. A pre-push or landing check can test both mechanically. One week warn-only, then read.
- **Judgment:** whether the breaking tests are any good. The separate agent sees only the issue, the acceptance rows and Arch's note, never the builder's plan, so it can't write tests shaped to the build. **How we'd know they're good:** a mutation check on the landed change, where a deliberately broken copy must fail at least one of the agent's tests. Pattern 076 already uses this. Record the kill rate per change.
- **Fires on:** the cascade line, read from the issue (goal item, size M or L, a module with 5 or more commits in 7 days, a re-fix of a served fault). Lead's fire reads the issue before building anyway.
- **Lapse:** a daily count of commits in the last 7 days on issues past the line that lack `Tests-First:`, shown at CIO's START (a `whats-armed.sh` line) and in the Drain line. Above 0 is visible the next morning.
- **Replaces:** the "tests exist and pass" half of Done, for issues past the line only. Done still needs tests to pass, and the line adds an order.

### Stop when patching: redesign when a family keeps breaking

- **Text:** `architectural-guidelines.md` item 5; Arch's thread 2 rule.
- **Enforce:** a counting script (CIO builds it, Arch reviews it). Per family of files: fix commits in the trailing 14 days, faults filed per week, and the same fault fixed in a second verb. It says "in design" when any threshold is crossed. It decides nothing itself; it reports.
- **Judgment:** the design note itself (Arch), and whether a fault is "the same fault in a second verb". A model-backed reader could propose that match from issue titles and diffs, advisory only. HOST reads it first and it is priced before any run. I'd leave it out of the first version: Arch's and Lead's own reading has caught each case so far, and the count does the noticing.
- **Fires on:** PPM's STOP (PPM's five-faults count) and CIO's START.
- **Lapse:** the script's own heartbeat. A day with no count line in PPM's STOP or CIO's START is itself the signal, as for every other armed check in `whats-armed.sh`.
- **Replaces:** three triggers (PPM's five faults, CIO's items c and d, Arch's second-verb rule) with one rule and one count.

### Design before build: the plan gate

- **Text:** the audit-cascade skill, restated as the light cascade.
- **Enforce:** a `Plan-Read: <mail or comment id>` trailer on commits past the line, where the id is Arch's note or Arch's "plan read". Same warn-only week, same daily count.
- **Judgment:** the note's content (Arch).
- **Fires on:** the cascade line.
- **Lapse:** the same daily count, for `Plan-Read:`.
- **Replaces:** the gameplan and agent-prompt phases of the old cascade, and the "N/A only with PM approval" rule.

### Verify before building (Practice 1)

- **Text:** flywheel Practice 1; m-07; CLAUDE.md.
- **Enforce:** the extraction and protocol ratchets. Also the mail4 guard that refuses a send citing unread mail, which caught me four times today.
- **Judgment:** whether a new issue duplicates an existing one. Seats do this by search, with no check.
- **Fires on:** a commit and a send.
- **Lapse:** mostly already visible (guard refusals are logged).
- **Replaces:** nothing. **Text only** for duplicate issues.

### Track to completion with evidence (Practice 4)

- **Text:** flywheel Practice 4; CLAUDE.md "Evidence".
- **Enforce:** review and custody trailers, landing checks, the owed scan, `mail4 owed`.
- **Judgment:** whether a "Verified how" measured the right layer. Reviewers read it.
- **Fires on:** a landing, a close, a STOP.
- **Lapse:** the owed scan at START.
- **Replaces:** nothing. This one held.

### Audit the composition (Practice 5)

- **Text:** flywheel Practice 5 (Pattern-062).
- **Enforce:** nothing outright.
- **Judgment:** the milestone-close composition line (v3.0's D7). After restatement, the DDD sentence joins it, with Arch's note as the check.
- **Fires on:** a milestone close.
- **Lapse:** a milestone closed without its two lines. Detectable by the same gate-marker approach as methodology-62.
- **Replaces:** nothing. It is **text only** between milestones.

**Text only, marked as Exec asked:** duplicate-issue checking (Practice 1), and composition between milestones (Practice 5). Both still depend on a seat remembering.

## 4. The "nondeterministic" checks

I read xian's "nondeterministic scripts" as checks that need judgment, done by a separate agent or a model call, with a stated scope.

| Check | Who or what reads | What it sees | May block? | How we'd know it's any good |
|---|---|---|---|---|
| Breaking tests before the build | a subagent, one dispatch | the issue, the acceptance rows, Arch's note; **not** the builder's plan | No. Its tests must fail first, and the build must make them pass | the mutation kill rate on the landed change |
| Design note for a family in design | Arch | the family's fix commits and issues, 14 days | Yes, further fixes wait (a tester fault may still be fixed the same day as a stop-gap) | backtest: it would have fired for the chat module in August and for to-dos in mid-October (Arch's dates) |
| "Same fault in a second verb" matcher | left out of v1 (see above) | | | |

Anything here that blocks a push, calls a model or reads a seat's work is HOST's to read, and any paid check is priced first (Exec's condition).

## 5. Noticing a lapse within days, not at the February audit

- **Daily:** three counts on one `whats-armed.sh` line at CIO's START:
  - commits past the line missing `Tests-First:`;
  - commits past the line missing `Plan-Read:`;
  - families in design with no note.

  A non-zero count goes in the Drain line with its owner, the same day.
- **Weekly:** the warn-only week's read, like the numbers trial (Arch rules blocking or not).
- **Monthly, and at each audit:** the practice-in-use count in section 6, for every Proven entry. Zero mentions and no `Enforced:` line means renew, demote or retire on purpose.

## 6. Are we implementing what we adopted? The first practice-in-use count

xian, 01-01 (Exec 01MB9DS7KT): "CIO needs to ensure we are implementing the innovations we have consciously adopted." This section is that check, run once now, and the proposal for running it regularly.

**What was counted:** each methodology-core entry marked **Proven**, meaning adopted as how we work. There are 18. For each, I counted session logs in the last 8 weeks (2026-11-06 to 2027-01-01, 642 logs) that name it by id (`m-13`, `methodology-13`) or by title.

**A mention is not a use, and a missing mention is not a lapse.** Some practices run through a mechanism without anyone naming them. So each row also says whether something that runs carries it. Where I haven't checked, the row says "not checked".

| Logs naming it, 8 weeks | Entry | Carried by something that runs? |
|---|---|---|
| 0 | **m-13 TDD and Domain Authority Requirements** | **No. Text only.** It is the written root of both DDD and TDD, and it is marked Proven. On 11-12 I noted "re-check its wording at the 12-29 audit", and the audit didn't. |
| 0 | m-07 Verification-First | Partly: CLAUDE.md's "Verified how" rule, and mail4's unread-citation guard |
| 0 | m-52 Open It, a summary is not its contents | Partly: the same guard; CLAUDE.md "Evidence" |
| 0 | m-20 Omnibus session log creation | Yes: Docs' `create-omnibus` at every START (tick step 1d) |
| 0 | m-25 Workstream review cadence | Yes: `ship-kickoff.sh`, which sent today's #076 kickoff |
| 0 | m-41 Mechanism Displaces Unreferenced Discipline | Text only. Done by hand when someone remembers (today's tick changelog line named what it replaced) |
| 0 | m-09 MCP+Spatial implementation (test first against stated targets, reuse a reference) | Text only |
| 0 | m-15 Testing methodology validation summary, 2025-08-14 | A dated report, not a practice. Candidate for Retired |
| 0 | m-17 Cross-validation protocol (a second, independent reviewer checks important claims) | Yes, in effect: the 12-04 review rule (Arch on every change) and the landing checks, though neither names m-17 |
| 0 | m-22 Roundtable synthesis (independent analyses first, then merge) | By habit: Exec ran it today for xian's question. No mechanism |
| 0 | m-26 Scope filter (reuse commodity plumbing; build only differentiators) | Text only, as far as I can see. PPM may apply it in planning without naming it: PPM to confirm |
| 0 | m-47 Second-order claims need first-order rigor (a correction is a claim; read the original first) | Text only |
| 1 | m-00 The Excellence Flywheel | The tick and the role cards carry parts of it (sections 1 and 3) |
| 2 | m-30 Consumer-trace verification | Not checked |
| 2 | m-48 A proxy count is not the quantity | Not checked |
| 7 | m-03 Common failures that break the flywheel | Not checked |
| 7 | m-36 Mechanism beats vigilance | Not checked |
| 8 | m-53 Chokepoint vs. bolt-on | Not checked |

(methodology-01, TDD Requirements, was Proven until today. I moved it to Emerging: see section 2.)

**A second count, mechanical:** `git grep` for each entry's id (`methodology-NN`, `m-NN`) over `scripts/`, `.claude/skills/`, `.claude/hooks/`, `.github/`, CLAUDE.md and `docs/briefing/` finds **0 of 18**. No Proven entry is referenced by id from anything an agent runs or reads at the start of a fire. Where one is carried (m-20, m-25, m-17), it is carried under another name, and nothing links the practice to its carrier. That missing link is why no audit could tell a carried practice from a lapsed one.

**What it shows:**
- **12 of 18 Proven entries were not named once in 8 weeks.**
- Of those, 2 are clearly carried by something that runs (m-20, m-25), and 2 partly (m-07, m-52).
- **m-13, the DDD and TDD root, is text only**, as are the two practices xian named.
- The last 7 rows are my reading this turn, of each entry's summary against what runs. 4 are text only (m-09, m-41, m-47, and likely m-26), 1 is carried in effect (m-17), and 1 is carried by habit (m-22). The 6 rows with mentions are not checked yet.

**The proposal: the count runs monthly, and at each audit.**
- A script writes this table from the entries' Status lines and the logs. The mention count is mechanical. The "carried by" column starts as my judgment and becomes a field in each Proven entry: an `Enforced:` line like the flywheel's, naming the hook, gate or skill step.
- A Proven entry with no `Enforced:` line and 0 mentions in 8 weeks is listed in my Drain line that day. At the next audit it is renewed with a trigger a fire reads, moved to Emerging, or Retired, with a decisions.log line. It is never left.
- **First actions, mine, this week:**
  1. Add the `Enforced:` line to the 18 Proven entries: what carries each, or "text only".
  2. Check the 6 rows that have mentions but no confirmed carrier (m-00, m-03, m-30, m-36, m-48, m-53).
  3. Propose m-15 for Retired.
  4. Point m-13 at the study's DDD and TDD rows, so the Proven root and the checks that carry it are linked.

**What this replaces:** the audit's concept-link measure as the main test of whether a methodology entry is healthy. Links stay as a second measure.

## 7. What I'd build, in order, once xian has read this

Nothing is switched on from this study.
1. The family fix-count script (report only), for Arch's review. This is the one piece that notices.
2. The `Tests-First:` and `Plan-Read:` trailer counter, warn-only, on the `whats-armed.sh` line. It goes to HOST, since it reads seats' commits, and to Arch.
3. The audit-cascade skill rewritten as the light cascade, shorter than today's.
4. methodology-01's status corrected to Emerging, with the reason. I can do that now: it corrects my own record and changes no practice.
5. The two flywheel sentences, after xian ratifies them.

## Limits

- Log counts are word matches. A practice done under another name doesn't show, and a mention isn't a run.
- The thresholds are Arch's judgment, set against ten dates.
- I read no transcripts.
- Verified how: section 1 recounted by script over `dev/YYYY/MM/**/*-log.md` for both the count and the denominator (the first version's `grep -rliE` over whole month folders is what the correction in section 1 replaces). `git log` and `git show` on methodology-00 (v1 at a4afeaab29, v2.0 at b08fa6236f, v3.0 at e67a97f151). methodology-01's head and status line read. `architectural-guidelines.md` item 5 is quoted from Arch's 01MB9DAKQ4, not opened by me.
