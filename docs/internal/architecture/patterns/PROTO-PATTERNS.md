---
type: pattern
number: "N/A"
title: "Proto-Pattern Tracking"
status: "Index"
valid_from: "2026-02-06"
last_updated: "2026-12-30"
---

# Proto-Pattern Tracking

_Candidates for formalization that need additional evidence before full pattern status._

**Purpose**: Track emerging practices that have been observed but not yet proven across multiple instances. Proto-patterns graduate to full patterns when they meet the evidence threshold (typically 2+ additional instances beyond initial observation).

**Review cadence**: Evaluated during 6-week pattern sweeps. Proto-patterns that meet evidence threshold get promoted; those with no new instances after two sweeps get archived.

---

## Active Proto-Patterns

### PP-002: Critical vs. Commodity Work in a Role — ELEVATED 2026-10-13

Elevated to **[Pattern-075: Load-Bearing Work Crowded Out by Commodity Work](pattern-075-load-bearing-work-crowded-out-by-commodity-work.md)** (Emerging) by CIO, on the 10-13 role-duties measurement (`docs/internal/research/role-duties-operational-vs-official-2026-10-13.md`). The original entry (April per-role table, instances, criteria) is in git history before this commit.

### PP-003: A Ratchet's Baseline Is Unjudged, Not Accepted

**Observed**: November 4, 2026 (#1551, the env credential-read guard)
**Source**: PPM's memo of 2026-11-04 18:36 ("what 'served' means for the hold"), mailboxes/ppm/sent/
**CIO Decision**: Proto-pattern (CIO, 2026-11-04)
**Elevation Criteria**: 2+ additional instances by the 2026-12-29 methodology audit

**Description**: A ratchet guard lands with a baseline: the sites that already break the rule, listed so CI stays green while new ones fail. That list holds sites nobody has judged yet. When the guard exists to close an exposure, the exposure is closed when every baselined site is ruled (exempt with a reason, or fixed), not when the guard reaches main. Counting "guard on main, CI green" as done lets through the very shape the guard was built for, because the sites that caused the incident can sit in the baseline.

**Known Instance**:
1. #1551 landed with 50 env-read sites baselined. PPM set the invite hold's bar as guard on main, Arch's validation, and every baselined site ruled. Ruling them found a live per-account bug (the calendar status leg read the host's env for a user) and two dead LLM-key config fields. 33 stayed baselined, then 19 unresolved reads were ruled, until only the two issue-gated families (#1481 Slack, #2238 Notion) remained, held off beta by the offer pin.

**What Would Make This a Pattern**:
- Another ratchet whose baseline was counted as acceptance, and a baselined site later turned out to be the defect (negative instance)
- Or another unit whose done-bar requires the baseline to be ruled down (positive instance)
- Not covered by mechanism-silence-is-not-coverage (memory): that is about a guard that isn't running. Here the guard runs, and its silence on the listed sites is deliberate.

**Related Patterns**:
- Pattern-046 (100% completion): the baseline is the remaining percentage
- CIO's 11-04 audit rule (standing-items row 9m): a deferral that carries exposure needs a mechanical trigger or gate

### PP-004: A Prompt Nobody Is There to Answer Holds an Unattended Fire

**Observed**: November 22, 2026 (Pard's wrapper logs: CXO's and Web's fires held by the same dialog)
**Source**: Pard's 11-22 memo on the read-outside dialog; `docs/internal/operations/github-and-tooling-gotchas.md` (the scratchpad bullet); CIO log 2026-11-23
**CIO Decision**: Proto-pattern (CIO, 2026-11-23)
**Elevation Criteria**: 2+ instances of a *different* prompt (another dialog, a credential ask, a sign-in) holding a scheduled or mail-wake fire, by the 2026-12-29 methodology audit

**Description**: A seat's fire runs with nobody at the screen. When a step in it raises a question meant for a person (a permission dialog, a "continue?" ask), the fire doesn't fail. It waits. Nothing errors, no heartbeat says "stopped", and the seat looks alive until a wrapper's timeout or a human notices. The step that raised it was usually harmless (a seat reading a file it wrote itself), so the cost isn't the risk the prompt guards against; it's a whole fire lost to a question with an obvious answer. Attended sessions hide the shape, because there xian answers in a second and it reads as friction, not as a stall.

**Known Instances** (one mechanism so far: "Allow this read outside the working directories?", switch `permissions.blockReadsOutsideWorkingDirectories`):
1. Zephyr, 2026-10-08
2. Docs, 2026-10-30: a Read of its own background task's output under `/private/tmp/claude-501/`
3. CXO, 2026-11-22 12:31 (the file read isn't recorded in the wrapper line; CXO's same-day `/tmp` Read prompted xian in an attended session)
4. Web, 2026-11-22 18:18 (same dialog)

**What was done**: the gotchas page says scratch files go in the session's scratchpad (which Read doesn't ask about). No allow rule was proposed: CIO's own Reads of task output on 11-22 didn't prompt on the current build, so the narrower fix waits for a recurrence.

**What Would Make This a Pattern**:
- The same hold from a different prompt kind (that is what makes it a shape and not one setting's quirk)
- Or a positive instance: a fire design that removes the question in advance (an allow, a non-interactive flag, a refusal instead of an ask) and a measured drop in held fires

**Not the same as**:
- Pattern-068 (silent state mutation): there the unattended job *acts* wrongly; here it *stops*
- `feedback_mechanism_silence_is_not_coverage` (memory): there a guard isn't running; here the seat is running and blocked
- `feedback_session_start_config_ships_with_a_restart_ask` (memory): a change nobody loads; here nobody answers

**Related**: duty-cycle-tick's heartbeat (a held fire never writes one, so the freeze check is the backstop); the seat role card's "never work around an auto-mode refusal" (a refusal ends a step visibly, which is the property a prompt lacks)

### PP-005: The Gate Judges the Served Commit, Not Main's Head

**Observed**: December 7, 2026 (2573's promotion held by its own red Tests run after main went green)
**Source**: Lead's decision request 01M99SJ241 (v4, 12-07 19:01); CIO logs 2026-12-04 and 2026-12-07
**CIO Decision**: Proto-pattern (CIO, 2026-12-09)
**Elevation Criteria**: 2+ additional instances by the 2026-12-29 methodology audit

**Description**: The promotion gate reads the commit staging *serves*, because that is the build that moves to beta. Main's head can be green while the served commit is red, or main can be ahead of what staging serves. When the fix that turned main green changes no runtime code (a test-only fix), staging doesn't redeploy, so the gate keeps judging the red build, even though the running code is identical. Two moves look like fixes and are workarounds: editing the gate, and re-running the red job until it passes. The second is the subtle one when the failing test is time-dependent, because a re-run outside the failing window passes without saying anything about the commit. The honest unblock is to make the served commit the green one (a staging deploy of main's head), which is a deploy and needs its owner's word.

**Known Instances**:
1. 2026-12-07, 2573: Tests failed on the landing commit `4b814020e3`, in a test that fails only in the three hours after midnight UTC. Lead's test-only fix made main green (`34348214de`), but staging still served `4b814020e3`, and the gate said NOT READY. Lead declined both a gate edit and a re-run, and asked xian (through Exec) for one staging deploy of main's head.
2. 2026-12-04, promote-alpha: the parity step refused because main had moved past what staging served (Fly deploy run 47399648904). The retried promotion moved beta the same day. Same shape from the other side: the gate held because the served commit and main differed, and the refusal was correct.

**What Would Make This a Pattern**:
- Another promotion where served and head differ and someone has to choose between a redeploy and a workaround (negative instance: a re-run or gate edit that let through a commit nobody had tested)
- Or a positive instance: a test-only landing that redeploys staging on purpose, or a precheck that names the served-vs-head gap before anyone pushes

**Not the same as**:
- `feedback_ancestor_commit_is_not_a_served_fix` (memory): there a fix is in history but not served; here the served build is the right code with the wrong verdict attached
- Pattern-068 (silent state mutation): nothing changes silently here; the gate refuses loudly, and the question is what counts as answering it

**Related**: Q4 (gates after the commit is on main; CIO's 12-08 measure, 2.0% of hours red); the "never work around a gate" rule in CLAUDE.md's review section

### PP-006: A Pre-Run Hook Judges the World Before the Command Changes It

**Observed**: December 29, 2026 (Arch's HOLD on the edit-body guard, the same day CIO's own combined stage-and-commit hit a stale index)
**Source**: Arch Review 01MB2SKXVK (v4, 12-29); CIO log 2026-12-29 (slips); claude-md-history.log, the 2026-07-25 Amber hooks finding
**CIO Decision**: Proto-pattern (CIO, 2026-12-30)
**Elevation Criteria**: 2+ further instances by the 2027-02-23 methodology audit, at least one outside CIO's own hooks

**Description**: A PreToolUse hook runs before the shell does. It sees the command as text and the world as it was before the command. It cannot see anything the command itself will create: a variable's value, a file written earlier in the same command, or the index after a `git add` in the same line. The error runs in both directions. The hook can **pass what it can't see**: it finds nothing staged and lets an ungated commit through. Or it can **refuse what it can't judge**: it reads `$F` as a literal path, finds no such file and blocks a correct command. Both come from treating the text as if the shell had already run it. The design rule: a pre-run hook decides only what the text settles. Where the text depends on the shell (`$`, a backtick, a same-command write), the hook passes, and its registry row names that as a limit. The user's side of the rule is to split the calls (write or stage in one call, act in the next), so that the state the hook reads is the state the command uses.

**Known Instances**:
1. 2026-07-25, Amber hooks: `check-branch.sh` read `git diff --cached` at hook time, so `git add X && git commit` was ungated for mailbox paths (passing what it couldn't see). This gave CLAUDE.md its "stage in one call, commit in the next" rule.
2. 2026-12-29, CIO: staged and committed a log fix in one command, and the stamp check judged the stale index, then refused it. The same mechanism as instance 1, with the refusal coming from the old state instead of a pass.
3. 2026-12-29, the edit-body guard (built by CIO): it refused `gh issue edit --body-file "$F"` because it checked for a file literally named `$F` (refusing what it couldn't judge). Arch held it; the fix passes any path holding `$` or a backtick, and the registry row names "literal paths only" as the reach (`4025f1e3e1`).

**What Would Make This a Pattern**:
- Another hook (any seat's) that refuses a shell-expanded argument, or one that passes because of a same-command write
- A positive instance: a new hook whose registry row names its pre-run limit before review asks for it

**Not the same as**:
- PP-005 (the gate judges the served commit): that gate reads the right object at the wrong version. Here the hook reads the right object, but before the command has changed it.
- "Hooks are advisory" (CLAUDE.md, gotchas page): that is about bypass on purpose. This is about a hook that is wrong when no one is bypassing anything.

**Related**: `docs/internal/operations/hooks-registry.md` (the reach column); `docs/internal/operations/amber-hooks-investigation-2026-07.md`; memory `issue_body_edit_guard_the_fetched_file`

### PP-001: Design Archaeology

**Observed**: February 3, 2026 (Pattern Sweep 2.0, #777)
**Source**: History sidebar design investigation (February 2, 2026)
**CIO Decision**: Deferred to proto-pattern tracking (February 4, 2026)
**Elevation Criteria**: 2+ additional instances before March 17, 2026 sweep

**Description**: When investigating a design question, conduct archaeological analysis of how the current design evolved before proposing changes. Examines commit history, omnibus logs, and decision records to understand *why* the current state exists — preventing accidental reversal of intentional decisions.

**Known Instance**:
1. History sidebar 404 investigation (#780) — discovered that sidebar design had evolved through 3 distinct phases, each responding to different user feedback. Without archaeology, the fix would have reverted to Phase 1 design.

**What Would Make This a Pattern**:
- Additional instances of design archaeology preventing regressions
- Evidence that skipping archaeology led to problems (negative instances)
- Distinct enough from Pattern-042 (Investigation-Only Protocol) to warrant separate documentation

**Related Patterns**:
- Pattern-042: Investigation-Only Protocol (investigation discipline, but not design-specific)
- Pattern-060: Cascade Investigation (investigation breadth, not historical depth)

---

## Archived Proto-Patterns

_Proto-patterns that were not elevated after two sweep cycles._

### Historical (Pre-Tracking)

The following were identified informally but never tracked with this mechanism:

- **Primate in the Loop** — Human oversight pattern (December 2025). Subsumed by existing patterns (006, 047).
- **Small Scripts Win** — Preference for small focused scripts (December 2025). Too general to be a pattern.
- **Session Failure Conditions** — Conditions that cause session failures (December 2025). Covered by STOP conditions in CLAUDE.md.

---

## Process

### Adding a Proto-Pattern

1. Identify candidate during pattern sweep or ad-hoc observation
2. Verify it's genuinely distinct from existing patterns (FALSE POSITIVE test)
3. Add entry to Active Proto-Patterns with: observation date, source, known instances, elevation criteria
4. Set review date (next scheduled sweep)

### Elevating a Proto-Pattern

1. During pattern sweep, review active proto-patterns for new instances
2. If evidence threshold met: draft full pattern document, submit for CIO approval
3. Move entry from Active to the main pattern index
4. Remove from this file

### Archiving a Proto-Pattern

1. If no new instances after two sweep cycles (~12 weeks), archive
2. Move to Archived section with brief explanation
3. Can be reactivated if new evidence surfaces

---

_Created: February 5, 2026_
_Per CIO assignment (memo-cio-pattern-sweep-response-2026-02-04)_
