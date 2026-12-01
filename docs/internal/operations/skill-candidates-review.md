# Skill candidates review — standing PM+Exec surface

**STATUS: RATIFIED — monthly cadence** (PM, 2026-07-08 11:49: *"yes monthly seems right."*) Candidate dispositions below remain first-pass leans pending the first actual review. **CIO + HOST looped in per PM's direction** (same message): CIO for the skill discussion itself (methodology-catalog lane), both CIO and HOST for aligning this cadence with the existing staggered audits (weekly/monthly audit template split, Docs's weekly audit, quarterly sweeps) so this doesn't become a fourth unaligned rhythm.

**PM's framing observation worth keeping visible** (2026-07-08): *"one trend I've noticed in the past few months is emergent self-improvement and self-healing behaviors. Some from the model upgrades perhaps but others from our own harness."* This review is the deliberate channel for that emergent trend — triage what the system is already teaching itself, rather than inventing improvement programs from scratch.

**Mechanism:** `.github/workflows/skill-candidates-review-check.yml` opens the reminder issue on the first Tuesday of each month (it checks the day of the month at run time, because GitHub cron ORs the day-of-month and day-of-week fields). Its `Concept:` line points here.

## Purpose

A recurring, lightweight PM+Exec review of what deserves to become a skill, what should fold into an existing one, and — just as deliberately — what should *not* be built. The don't-build column exists because of PM's don't-overlearn principle (2026-07-08): a process with a long clean track record that failed once under compound exogenous disruption usually needs repair-readiness, not new machinery.

## Proposed cadence

**Monthly**, PM+Exec, ~20 minutes, opportunistically sooner if something hot lands. (Weekly would compete with the Ship rhythm and overproduce; quarterly would let candidates go stale.) Exec maintains this doc between reviews; PM disposes at review time.

## Signal feeds (all already being collected — no new collection needed)

1. ~~**Memory-eval "wanted but not found" buckets**~~ **Retired 2026-12-01** (cycle 2026-12, xian accepted): its source, the #974 memory-eval section, was dropped 10-12 (D-E, `e96a8b281b`). Feeds 3 and 4 carry the wanted-but-missing signal.
2. **Incident docs** (`docs/internal/operations/*-2026-*.md`) — each one ends with a fix-disposition that is often a skillify-or-not question.
3. **Omnibus "Session Learnings"** — Docs already surfaces repeated improvised procedures.
4. **Exec's synthesis vantage** — repeated ad-hoc patterns visible across role logs during weekly Ship work.

## Triage columns

Every candidate gets exactly one disposition, with reason recorded (so we don't re-litigate):
- **BUILD** — new skill warranted
- **FOLD** — belongs inside an existing skill/procedure; name which
- **DON'T-BUILD** — explicitly declined, with the reason and (where useful) an escalation trigger that would reopen it

## A taxonomy worth applying at creation time (PM, 2026-07-08)

Two distinctions, orthogonal:
- **Generally-usable vs. role-tailored** — some skills any agent could run; others encode one role's specific lane.
- **Who owns it vs. who can run it cold** (the bus-factor axis) — PM's example: Docs wrote the publish skill to formalize a process Docs and PM do together, but any agent could run it in a pinch. This week supplied two live proofs of the value: Exec ran `draft-weekly-ship` when Comms went dark (Ship #049), and again for Ship #050. Skills written for coverage — "who runs this cold if the owner is unavailable?" — earned their keep twice in one week.

Proposed cheap discipline: skill creation asks the bus-factor question at birth, and the frontmatter `scope:` field (already exists — cf. `create-session-log`'s `scope: cross-role`) gets set deliberately rather than by default.

## Current candidates (first-pass triage of 2026-07; disposed 2026-11-06 with cycle 2026-10, see the Review log)

| Candidate | Origin | Exec's lean | Reason |
|---|---|---|---|
| Ship-kickoff window mechanism | Ship #050 window error (7/8) | **FOLD** (into Exec's existing Friday kickoff procedure) | The fix is three lines — compute window from prior Ship +7d, assert Fri/Thu day-of-week, verify push landed. A skill is more surface than the fix warrants; the failure needed a compound outage to occur at all. |
| Workstream-§0 report-writing skill | PM floated it, same discussion | **Two honest options — PM's call** | *Light*: the kickoff memo template carries the computed window verbatim and reports quote it rather than re-derive; add a one-line date-bleed self-audit reminder (the process guide already names date-bleed as the #1 recurring error). Gets ~90% of the value with almost no new surface. *Full*: a thin cross-role `write-workstream-section` skill mechanizing the methodology-25 §0 format + window-quoting + self-audit. Worth it if we see one more windowing/date-bleed error under *normal* (non-outage) conditions — that's the escalation trigger. Five clean prior Ships argue the prose instructions mostly work. |
| Skill-scope/bus-factor audit | PM's taxonomy point | **FOLD** (one-time pass, then it's a creation-time discipline) | Inventory existing skills' `scope:` frontmatter vs. reality; make "who runs this cold?" a standard question in skill-creator guidance. |

### Cycle 2026-10 candidates (gathered 2026-10-23 for #1715, the first review held; DISPOSED 2026-11-06, xian accepted every lean)

The review never ran in September, and that silently skipped October (CIO's fix 7c87c1ceec makes a skip visible from now on). xian's ruling on 10-23: pick up a missed cycle now and put it back on schedule. Signals cover 09-01 to 10-23 from session-log "Wanted but not found" lines, the omnibus logs and the 36 skills, with Exec's own vantage added. Counts are log files that mention the topic, so they overstate chatty topics.

**Status of the three July candidates:**
1. **Ship-kickoff window:** done as a script, not prose. `scripts/ship-kickoff.sh` computes the window and prints `ship-status`. **Lean: close.** **Disposed 11-06: closed.**
2. **Workstream-section skill:** not built. The script now carries the computed window. **Lean: keep the light option.** **Disposed 11-06: light option kept, no skill.**
3. **Skill-scope audit:** 28 of the 36 skills carry `scope:`, so 8 are left. **Lean: finish it** (add `scope:` to the 8, and add "who runs this cold?" to creation guidance). **Done 2026-11-04 15:48 (CIO), on xian's "Yes finish it":** the five `piper-*` product skills carry `scope: product`, so every skill carries `scope:` (34 with a SKILL.md, counted 11-06; the "36" above was the 10-23 gather's count and was already wrong on 11-04). The creation-guidance half was disposed 11-06 (add it, one line) and is done: `SKILL-CREATION-RUNBOOK.md` Step 3.

| Candidate | Signal | Exec's lean | Reason |
|---|---|---|---|
| Each role's "GitHub criteria line" (the third work queue) | Five roles flagged the gap, 09-13 to 10-05 | **FOLD** into `duty-cycle-tick`, or into each role's briefing | It's a missing paragraph since the v1.33 ruling, not a procedure. The tick skill is 107 KB, so prefer briefings. **Disposed 11-06: FOLD into each role's briefing** (2 of 12 essential briefings carry one; each seat adds its own). |
| Seat environment gotchas: no venv in Amber worktrees, ruff and CI venv location, zsh not splitting `$VAR`, BSD `sed`, the mypy pin | The broadest recurrence: 6 roles or more, every week | **DON'T-BUILD**. Write entries in `github-and-tooling-gotchas.md` | It's reference, not a procedure. Reopen if it recurs after the entries are written. **Disposed 11-06: DON'T-BUILD; gotchas entries.** Entries written 11-06 (CIO): `github-and-tooling-gotchas.md`, "Amber seat environment". |
| A read-only alpha or production query path (user counts, keys by provider, unused invites) | About 10 logs across 6 roles | **DON'T-BUILD** a skill. It's a script-and-permission decision (Lead, xian) | The gap is a sanctioned tool. **Disposed 11-06: DON'T-BUILD a skill;** the tool is Lead's and xian's call. |
| Record a ruling of xian's the same hour, and check that a relay landed | Exec logs 09-18 to 10-01; CXO and PPM related | **FOLD** into `check-mailbox` and `duty-cycle-tick` (one prompt line) | CLAUDE.md already routes rulings to decisions.log. What's missing is the prompt. **Done 2026-11-04 15:48 (CIO)** in `check-mailbox` v1.1, Step 5, on xian's "Yes same-hour in check-mailbox" (not in `duty-cycle-tick`). **Disposed 11-04 (done).** |
| A production observation seat, or a live turn against the floor | CXO, 8 days running in September; Web, PA | **DON'T-BUILD** | It's a seat and tooling request. **Disposed 11-06: DON'T-BUILD.** |
| A post-freeze recovery sweep (session alive, cron armed, no turn) | Exec, HOST, PA, Web, 09-17 to 09-26 | **FOLD** into `duty-cycle-tick`'s recovery step | Small. **Disposed 11-06: DON'T-BUILD, superseded** (CIO's change to the lean): the signal came from session crons, and every seat fires from a LaunchAgent since 11-02 (tick v1.62). |
| Deletion and ratchet-sweep discipline (read sweeps whole, score router changes on both tables, run enforcement whole) | Lead, Arch, prog, 09-24 to 10-10 | **FOLD** into `delete-module-safely`, plus a gotchas entry | The existing skill covers deletion. **Disposed 11-06: FOLD into `delete-module-safely`, plus a gotchas entry (Lead).** |
| A browser render-check recipe on alpha (390px, which test account) | Web, PPM, PA, Comms | **DON'T-BUILD** for now | Mostly permissions. Reopen if a second role needs it. **Disposed 11-06: DON'T-BUILD for now.** |
| **Exec vantage:** filing mail (move to `read/`, reset, regenerate, send, verify) and a push loop that stops on a rebase conflict | Exec, many times a day; on 10-23 a push loop read "0 unpushed" in the middle of a conflict | **FOLD** into a script (`scripts/mail-file.sh`, `scripts/push-main.sh`) | It's mechanical and error-prone by hand. A script, not a skill. **Disposed 11-06: done/superseded** (CIO's change): `scripts/push-main.sh` is the push loop (since 08-15, canonical 10-14), and mail v4's `ack` replaces filing for every seat from 11-09. |
| **Exec vantage:** xian's push cards run as one block, with the commit line only after a matching stat | 10-23, a push from a stale clone | **FOLD** into the rollup's card rules (artifact-design or the rollup skill) | One rule. **Disposed 11-06: FOLD into the rollup's card rules (Exec, today).** |

### Cycle 2026-12 candidates (DISPOSED 2026-12-01, xian accepted every lean; gathered 2026-12-01 08:28 PT for issue 2486; awaiting xian's disposition)

Window 11-06 to 12-01. Gathered by a read-only Sonnet subagent for Exec. Exec spot-checked the coverage claims against the tree. Counts are log files that mention the topic, so they overstate chatty topics.

**Feeds and denominators.** Feed 1 returned 0 files for "wanted but not found" across about 440 session logs. Its source, the #974 memory-eval section, was dropped on 10-12 (D-E, `e96a8b281b`); the lines stop at 10-17 (CIO, 12-01). That is a doc fix, below. Feed 2: no incident docs dated 2026-11 in `docs/internal/operations/`. Feed 3: 25 omnibus logs (11-06 to 11-30), Session Learnings read, about 230 items. Feed 4: role-log greps.

| Candidate | Signal | Exec's lean | Reason |
|---|---|---|---|
| Served-check ritual (the requester's exact words, the whole reply quoted, the layer and account base named) | About 120 files across 7 roles; omnibus learnings on 9 days | **FOLD** into `canonical-ops-recipes.md` as one recipe | It is a fixed-shape procedure carried only by three memories. The misses were lapses against those memories. A recipe page beats a fourth memory. |
| Estimated clock times still written (in mail bodies and ack notes) | About 60 files, 8 roles; omnibus on 10 days; 11-20: six seats | **CLOSED, already done** (CIO's correction) | `mail4.py` has refused a guessed minute in v4 bodies and ack notes since 11-18 (`752547e88e`). CIO measured 0 since 11-19. The 60-file count is mostly mentions from before the fix. Unmeasured: GitHub issue comments, which would be a new candidate. |
| Promotion pre-check by the gate's own rule | 4 files, Lead only; omnibus 11-15, 11-23 | **FOLD** into the existing "Promotion checklist" recipe (line 846), and Lead commits the scratch `gate_ready.sh` to `scripts/` | The script was lost between sessions. One role, so thin, but the fix is small. |
| Run the whole gate locally before pushing (ruff format, concept-link ratchet, CI shape) | Omnibus on 7 days; Lead, CIO, PPM, PA | **DON'T-BUILD** | `run-push-gates.sh` and the hooks exist. Reopen if the 11-16 gap (the pre-push hook gates the worktree, not the commit pushed) is not fixed. |
| A check and the claim citing it in separate calls | Omnibus on 11 days; 5 roles | **DON'T-BUILD** | It is already carried by memories, `push-main.sh` and CLAUDE.md. A habit, not a procedure. |
| Hand steps and standing blocks on xian | Omnibus on 8 days; 9 roles | **DON'T-BUILD** | It is already ADR-084, its one-time-steps page and a methodology entry. |
| Search before filing an issue | 2 duplicate filings in 13 days (11-16, 11-29) | **FOLD** one step into `discovered-work-capture`: `gh issue list --search` before `gh issue create` | Exec checked: the skill has no dedup step (its one `gh issue list` lists your own filings). It's a one-line fix. |
| Session-start config needs a restart ask | 3 files; the 11-26 finding contradicts it | **CLOSED, done** (CIO, 12-01) | The 11-26 evidence measured it: a permission deny reached a running session, and `.mcp.json` needs a restart. CIO corrected the memory today: run the seat's check first, and ask for a restart only if it fails. Hooks are unmeasured. |
| Doc fix: feed 1's source no longer exists | 0 hits by construction | **RETIRE feed 1** (CIO's correction) | "Considered and declined" lists memories not saved, not tools wanted, so re-pointing reads the wrong signal. Feeds 3 and 4 carry the wanted-but-missing signal. CIO dropped the memory-eval prompts from `duty-cycle-tick` (v1.68) today. |
| Forced-state render on a scratch server | Lead's 11-24 log: three renders for CXO (2431 kinds, the reset page, the 2261 App-off case); Web, CXO | **FOLD** a recipe into `canonical-ops-recipes.md` from Lead's 11-24 steps (CIO's lean; the recipe is Lead's and CXO's) | This reopens the 11-06 render-check DON'T-BUILD on its own trigger, "a second role needs it". |

**CIO checked the leans against the tree on 12-01 (01M8S77BQK).** Three were corrected (clock check, feed 1, restart memory) and the render recipe was added. Six stand as written. CIO also confirmed the local-gate reopen trigger has not fired: the pre-push hook keys on the pushed commit's tree, with 7 refusals since 11-18.

## Review log

### 2026-11-06 (cycle 2026-10, #1715; the September cycle picked up late)
- Candidates reviewed: 13 (10 gathered 10-23, plus the 3 from July). Exec gathered them and put the leans; CIO checked them against the tree on 11-06 and changed two; xian disposed by list, not a walk: "I accept the 12 leans" (10:05, via Exec; decisions.log 10:04). The July scope audit and the same-hour relay were ruled and done on 11-04.
- Dispositions: BUILD 0, FOLD 5 (briefing criteria lines; `delete-module-safely` plus gotchas; rollup card rules; same-hour relay in `check-mailbox`, done 11-04; "who runs this cold?" in the creation runbook, done 11-06), DON'T-BUILD 6 (workstream-section skill, environment gotchas as a skill, query-path skill, observation seat, post-freeze sweep, render-check recipe), CLOSED as already done 2 (Ship-kickoff window by `ship-kickoff.sh`; mail filing and push loop by `push-main.sh` and v4 `ack`). Scope audit finished 11-04 (34 of 34).
- Notes: nothing became a skill. Most signal pointed at a missing line in an existing place, or at a tool or permission, not a procedure. Two leans were stale by the time of the review because the tree had moved (LaunchAgents, `push-main.sh`), which is the case for re-checking leans against the tree before the owner sees them. Next cycle due Tue 2026-12-01.

### 2026-12-01 (cycle 2026-12, #2486)
- Candidates reviewed: 10. A read-only subagent gathered them for Exec from 25 omnibus logs and role-log greps (11-06 to 12-01). CIO checked them against the tree and corrected three (01M8S77BQK). xian disposed by list: "I accept the full list of skill recommendations." (09:03, in conversation with Exec; decisions.log.)
- Dispositions: BUILD 0. FOLD 4: the served-check recipe (CIO); a forced-state render recipe (Lead with CXO); the promotion pre-check script committed plus the checklist line (Lead); search-before-filing in `discovered-work-capture` (CIO). DON'T-BUILD 3: the local gate run, check/claim, hand steps. CLOSED as done 2: the clock check in mail4 (11-18); the restart memory (CIO 12-01). Feed 1 retired.
- Notes: nothing became a skill for the second cycle running. One of Exec's leans was wrong about why a feed went empty: it said November reshaping, but the source was dropped 10-12. CIO's tree check caught it, which is the case for keeping that check before xian sees the list. Next cycle due Tue 2027-01-05.
