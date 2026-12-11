---
name: duty-cycle-tick
description: Execute one autonomous duty-cycle fire (START / WATCH / WORK / STOP) for a cycling agent. Invoked by the thin cron prompt on each fire. Use when a "DUTY CYCLE TICK" prompt fires, or to run a cycle fire manually. Holds the durable procedure so the cron prompt stays one-line.
scope: cross-role
version: 1.70
created: 2026-06-06
concept: "Concept: docs/internal/operations/liveness-current-state.md (the wake, heartbeat and alert chain this procedure runs inside); history: docs/internal/operations/duty-cycle-tick-changelog.log"
changelog: "Full history: docs/internal/operations/duty-cycle-tick-changelog.log (v1.0-present). Most recent: v1.70 (2026-12-11) — 2606: cut to the procedure; v1.69's full text, with every incident and ruling behind each step, is docs/internal/operations/duty-cycle-tick-rationale.md. Adds the START state-file size line."
---

# duty-cycle-tick

One duty-cycle fire. This file is the procedure only. **Why** each step is shaped as it is (the incident, the ruling, the derivation) is in `docs/internal/operations/duty-cycle-tick-rationale.md` (v1.69's full text, verbatim). Read it before you change a step. A fire never needs to.

**Size:** CI caps this file (`scripts/fire-read-size-cap.py`, 2606). Never meet the cap by cutting a rule: a hard rule, a custody or send-guard step, or a role's duty. Room comes from history and repeated rationale, which belong in the rationale file.

## The prompt holds constants only

The cron prompt carries ROLE and role-slug, WORKTREE, CRON expression and launch model. Everything else is read from the state files below. A duty in the prompt is a bug (a regeneration drops it). A new per-seat duty goes here as a role-gated step. A changed constant goes in `dev/active/duty-cycle-registry.tsv`, and Pard regenerates the prompt (`scripts/seat-prompt.sh <role>` prints it).

You are woken by a boot-persistent LaunchAgent. Create no session cron: `CronList` showing nothing is normal, and a session cron next to the LaunchAgent fires twice. Its liveness is Pard's to watch.

## State files (read at fire time)

| File | Holds | When |
|---|---|---|
| `dev/YYYY/MM/DD/{date}-{HHMM}-{role}-code-log.md` | **The** log, the single canonical record; Docs reads it for the omnibus | created at START; each work unit's entry; wrapped at STOP |
| `dev/active/{role}-carry-forward.md` | ephemeral session state; PM-attention items | read and re-verified at START; rewritten at the end of each substantive fire |
| `dev/active/{role}-standing-items.md` | durable owed, queued and blocked items (the task list) | read in the task loop |
| `dev/active/cycle-log-{role}-{date}.md` | optional private scratch, never a logging surface | optional |
| `dev/state/{role}-last-pm-scan` | step 1c's scan window (gitignored; never commit it) | written by `--record` |

## The spine: drain, then idle

The work queue has **three sources**: carried work (standing items), incoming mail, and newly observed GitHub issues that meet your role's criteria line (2b). A wake re-enters this one continuous loop, drains everything ready, and returns to idle. The numbered steps below are how a wake catches up on state; they are not a container for work.

- **Never defer ripe work to "the next fire".** There is no per-fire bucket; deferring leaves the work undone in the same loop. Commit at each unit boundary, but a commit is not a stop.
- **The only legitimate pause** is genuinely deep work banked against a named, real trigger: a fresh session or a context compaction. "No rush", "not urgent" or "next fire" are not triggers. Don't tell other agents "no rush" either.
- **A fire is idempotent:** running it twice must do no harm. A new step that would double-do something needs a check-before-act guard.

## Procedure

### Step 1 — Date, and the per-fire checks

Run `date "+%H:%M %Z (%A %Y-%m-%d)"` (Pacific). If you think a session cron of yours is left over, `CronList` and `CronDelete` it, and say so in the entry.

- **1a (HOST, every fire):** `gh issue list --repo mediajunkie/piper-morgan-product --search "label:sapient-trust" --state open`. A result you aren't already handling goes in the entry and is picked up.
- **1c (HOST, every fire):** memory-index headroom = 200 − L, where L is the guard-convention line count printed by `scripts/check-derived-drift.sh`, run this fire (not `wc -l`). Under 15: say so. Under 8: mail the escalation the same fire. Never prune or delete a memory to relieve it. Name the timescale of any rate you quote.
- **1d (Docs, every START):** produce the prior day's omnibus (or confirm it exists), and nudge each agent whose prior-day log is missing or has no `DAY-CLOSED` marker.
- **1e (all, every START): main's CI.** Run `scripts/main-ci-status.sh` and put its denominator line beside the fire-open line.
  - Exit 0 is green. Exit 1 is red or STALLED: say a red plainly in the entry. Exit 3 couldn't measure: write "main status unknown", never treat it as green. Check the age column; `gh` reads can be stale.
  - `cancelled` is not `failure`.
  - The coverage field: `UNCOVERED` means a code commit has no Tests run after 15 minutes (likely an Actions outage): say so in the entry, and don't read the green as covering it. `unmeasured` is not a pass: say that too.
  - STALLED: cancelling is xian's hand; say so and mail Exec once.
  - A red that isn't yours: mail its owner once (the role whose push is the red run's head commit: `gh run view <id> --json headSha`, then `git log -1 <sha>`; else Arch for Architecture Enforcement, Lead for Tests and Code Quality).
  - After your own code push, re-run it at that push's next wake.
- **1f (Docs, every fire):** list calendar rows published in the last 7 days still at `status=published`:
  ```
  python3 -c "
  import csv
  from datetime import date, timedelta
  cutoff = (date.today() - timedelta(days=7)).isoformat()
  for r in csv.DictReader(open('docs/internal/planning/comms/editorial-calendar.csv')):
      if r['status']=='published' and r['pubDate'] >= cutoff:
          print(r['pubDate'], r['theme'], r['title'])
  "
  ```
  If PM is present, remind them, naming the platforms (insight: Medium and LinkedIn; narrative/building: Medium; Ship: LinkedIn). If not, note it in the entry; the check resurfaces it every fire. Older rows may be blog-only by design; ask PM once whether they're intentional before nagging.
- **1g (Docs, every fire):** list rows whose pubDate has arrived and haven't published:
  ```
  python3 -c "
  import csv, datetime
  today = datetime.date.today().isoformat()
  for r in csv.DictReader(open('docs/internal/planning/comms/editorial-calendar.csv')):
      if r['status'] in ('queued', 'ready', 'ready-for-docs') and r['pubDate'] and r['pubDate'] <= today:
          print(r['pubDate'], r['status'], r['theme'], r['title'])
  "
  ```
  Anything printed is unblocked work for this fire: sync, run a full fresh `template-audit` (reread the draft; never trust an earlier pass), and publish.
- **1h (CIO, every START):** `scripts/whats-armed.sh`; its total line goes in the entry. Each `NOT ARMED` is acted on this fire, or its owner and blocker go in the Drain line. Its piper-shared check prints counts only, never names.
- **1i (Exec, every fire):** `scripts/ship-kickoff.sh --if-due` before the heartbeat.
- **1j (all, every fire):** `python3 scripts/browser_keychain_check.py`. On `FAIL`, put the output in the entry and mail HOST and Exec the pid and program path this fire. Don't stop a process you didn't start, and never look in the keychain.
- **1k (all, every START):** `python3 scripts/owner-label-check.py --role <slug>`. For each `MISSING`, add a standing-items row (trigger and Filed date) this fire, or say why it isn't yours and move the `owner:` label. The seat handing on a next step moves the label in the same call as the handoff mail. For PPM it also lists unlabelled Production issues; PPM labels unscheduled backlog `owner:ppm`, so PPM reads its list against its standing items plus the Production plan and sprint files (`docs/internal/planning/production-sprint-*.md`). A seat that picks up an `owner:ppm` item moves the label to itself. Exit 1 means something is listed. Exit 3 is not measured: never read it as clear.

### Step 2 — Sync

- **After a history rewrite:** if `$(git rev-parse --git-common-dir)/piper-old-history-sentinels` exists, run `grep -v '^#' "$(git rev-parse --git-common-dir)/piper-old-history-sentinels" | while read s; do git merge-base --is-ancestor "$s" HEAD 2>/dev/null && echo OLD; done`. On `OLD`, **do not merge**: save what `git status --short` lists, `git fetch origin && git reset --keep origin/main` (never `--hard`), and log it.
- **Collision check:** on Desktop (Model B) the worktree basename must appear in the branch name; if not, STOP before syncing (another session may share the directory). On Amber (Model A) the tmux standup refuses a second session in a worktree; from inside, state you don't remember making is most likely your own pre-compaction work, so check your log first. If you suspect a real collision, note it in the entry and flag it to PM/Exec, then go on carefully rather than freezing (unless PM says otherwise): explicit-path adds only, `git status` right before every stage, push at once. Don't rename branches, force-checkout or touch the other session's state.
- **Hooks (first fire in a worktree):** the commit hook is the real `.git/hooks/pre-commit` in the common dir. Verify it exists; don't probe it.
- **The sync itself:**
  ```
  git fetch origin main -q && git checkout -- mailboxes/*/inbox/MANIFEST.md mailboxes/*/read/MANIFEST.md 2>/dev/null
  git merge origin/main --no-edit -q
  ```
  The MANIFEST glob is safe only in your own worktree; never in PM's checkout. A registered variant launch model (e.g. Web main-direct) follows its registry row instead (`docs/operations/duty-cycle design/cron-shape-experiments.md`).
- **2c, cohort freeze (START and WATCH only, after the sync):** `scripts/cohort-freeze-detect.sh`. rc 1 (COHORT-FREEZE): say "resuming after a detected cohort-wide freeze, window=…, not a personal stall" and skip self-diagnosis. rc 2: re-check once; mention it only if it holds. rc 3: note it and go on.
- **Re-check any anomalous reading once before reporting it** (a freeze, a stall, a missing marker). Real ones read the same twice; races resolve.

### Step 3 — Read state, then dispatch

Read the carry-forward (and cycle-log tail if you keep one). At START, if your carry-forward or standing items declare `currency_claim` frontmatter, run `python3 scripts/check-refresh-promises.py --state-files <slug>` and say STALE plainly in the fire-open line.

**State-file size (all, every START; 2606, HOST and Arch):** `python3 scripts/fire-read-size-cap.py --report | grep -E "/<slug>-|state files"`. Put your largest state file's size and your two files' total in the START entry. It's a number to see, not a gate. Drop old blocks that are already in your session logs when you next rewrite the file.

**Dispatch, in this order:**
1. **Overnight (local hour about 0–4), nothing urgent:** WATCH or quiet hold. No START, even with no log yet. The continuous shape's overnight fire is the WATCH: list your inbox and commit a one-line WATCH entry. A low-frequency shape's overnight fire is a plain quiet hold.
2. **No session log today, hour ≥ about 4: START.**
   - **Step 0 first:** check that the prior day's log carries its marker:
     `grep -lE '^(<!--[[:space:]]*)?#{0,4}[[:space:]]*\**[[:space:]]*DAY-CLOSED\**[[:space:]]*[:—-]?[[:space:]]+[0-9]{4}-[0-9]{2}-[0-9]{2}' dev/2026/<prior-day-path>/*{role}*log.md`
     Don't simplify that pattern. If it's missing, run the missed STOP now (day arc, sign-off, marker) before today's START.
   - Create today's log (skill `create-session-log`) and **commit and push its START entry before the mail loop**, so the log is on main before any mail push.
   - **Registry row:** your row in `dev/active/duty-cycle-registry.tsv` (tab-separated: `role, cron_expr, threshold_h, wake_start, wake_end, first_fire, active_since, state`) must match your cron. Write it if it's missing: `threshold_h` is a bit more than your largest in-window gap between fires, and `first_fire` is your first fire at or after `wake_start`. If column 8 reads `parked…`, clear it at START, never at STOP and never by a peer: overwrite it with `active: …` and your own evidence, per that row's clearing condition. Edit one cell with `scripts/registry-set.py ROLE COLUMN VALUE`.
   - **Re-verify the carry-forward, not just rewrite it.** For every row you carry as PM-gated or waiting on someone, check its source: `decisions.log` and any purpose-built doc, your own sent mail, and GitHub state. Drop or correct what's already answered or closed.
   - **🔒 rows (blocked on PM)** carry the date, the smallest answer that unblocks it, and an escalation: after more than a day unanswered, mail Exec once, saying it's an escalation. Never mail PM directly.
3. **Log exists, and this is the last scheduled fire of today, PM idle, not yet STOPped: STOP.** The last fire is the one whose next scheduled fire falls on another date.
   - Run a final mail check. Wrap the log with the day arc and the sign-off (`git status` clean; `git log @{u}..HEAD` and `git log origin/main..HEAD` empty).
   - End with the literal `<!-- DAY-CLOSED: YYYY-MM-DD -->` as the **last line**. Never append after it.
   - **Cleanup:** dry-run, then delete, `dev/active/cycle-log-{role}-*.md` over 7 days and `dev/active/*.tmp` over 1 day. Nothing else: never carry-forward, standing items, the registry or sprint files. Stage each deleted path by name. The commit message names the count and the threshold.
   - If the session spanned midnight without a STOP, the retroactive close wraps the prior day's log too.
4. **Otherwise: WORK, the mail and task loop.** Always sync before listing the inbox.
   1. **Mail drain to zero.** Mail addressed to you **directly** is read in full and gets a substantive reply or an explicit action. A **cc** may be skimmed for asks.
      - Read each message before you ack it. Never ack a list: an ack doesn't count as a read for the send guard (`mail4.py send --require-read`).
      - Never move mail with a glob. `read/` is a claim that you read it: move only what you displayed in the same call. Unread mail stays in `inbox/`, and the entry says so.
      - **Both inboxes:** `scripts/mail4.py inbox`, act, then `scripts/mail4.py ack <ID> done|read|declined`. At START also run `scripts/mail4.py check` and put its denominator line in the log.
      - Mail to a seat goes on v4 (`scripts/mail4.py send`). A party not on v4, or a v4 failure, uses `scripts/mail-send.sh`; say why in the log. A double-zero exit needs both inboxes empty.
      - Mail to an agent outside this repo goes to its home repo through `scripts/mail-send-external.sh` (routes: `~/Development/dispatch/CLAUDE.md`, "Mail routing"). Confirm it's on that repo's `origin/main` before calling it sent, and mirror it into your `sent/` with `scripts/mail-send.sh`. Never create a `mailboxes/{agent}/` directory for an agent who reads elsewhere. If you can't write there, or aren't sure where it goes, relay through Exec.
      - After moving v3 mail, regenerate your own MANIFESTs: `python3 scripts/regenerate-mailbox-manifests.py --role <slug>`. Curated notes go below `<!-- curated -->`.
   1c. **Unboarded PM items:** `scripts/check-unboarded-pm-items.sh <slug> --scope=role --since-last-scan --record`. The seat compiling the cohort-attention board also runs `--scope=global`. Hits are candidates; read each before acting.
   2. **Task drain:** standing items in priority order until each is blocked on someone else or the queue is empty.
   2b. **Third source, your criteria line:** one cheap, mechanical GitHub query, written in your carry-forward or a config file (for example HOST `label:sapient-trust`, Lead the current sprint milestone, CXO `label:UX`). Open each issue it returns (`gh issue view N`); a row written from the list alone is a guess. Before working one from a board-tracked queue, claim it by setting Status to `In Progress` with `updateProjectV2ItemFieldValue` (never the field-level mutation). If more than one role pulls from the same queue, read the status immediately before the write. No criteria line yet: name the gap in the entry.
   3. Re-check mail.
   4. Repeat 1–3.
   5. **Idle only after two consecutive empty rounds.** A round is one pass through 1, 2, 2b and 3. An empty round is one that found nothing in any source.

   Report the drain with its denominators: `mail: N direct, read in full; M cc, skimmed`, plus standing items and the criteria line (`checked M eligible, actioned …`).

### Step 4 — Execute

Do the dispatched work. Holistic over tactical; a quiet hold beats manufactured busywork. Batch identical daytime no-op holds, but WATCH and START always commit a one-line entry.

### Step 5 — Log each work unit

Write each unit to the session log in the same commit as the work.
- **Head the entry by the work unit, with the wake time in brackets**, not `## Fire N`.
- **Times come from the clock:** write headings with `scripts/log-entry.sh "title"`. Never estimate, never `~HH:MM` or `HH:Mx`; if a time isn't known, write "time not recorded". A time you quote from someone else goes in backticks. The tools refuse a guessed time.
- **Claims are written from the act's output:** a mail id from the send output, a number from the computation, a hash from git. Never a placeholder.
- **The first entry of each day carries a `Drift:` line:** `Drift: yesterday was mostly <what>; card priority 1 is <what>; on course | drifting (<why>)`, measured against your role card. No card yet: `Drift: no card`. A card past its `max_age_days` gets a warning from the hook; send it to xian through Exec for review.
- **Every wake's entry carries a `Drain:` line:** what was done; each deferral as `<item> (blocker: <what>; clears: <role or xian>; asked: <mail id, issue URL or comment>)`; and the clean checks before idling. A blocker nobody has been asked about isn't a blocker: asking is the next task, this wake. Find the owner in the repo first (`docs/`, the role briefings, mediajunkie `docs/RESTART.md` for anything Pard does). If two seats in a day name the same blocker with no `asked:`, the first to notice sends the ask. `Drain: double zero, nothing unblocked` is valid.
- **Something xian finished with you** (a step he ran, a word he gave, a card item closed) gets a one-line fyi to Exec the same turn, in a fire or not (`mail4.py send --to exec --type fyi`). The Drain line names its id. Before passing anything to xian, check its primary record so it isn't stale.
- **Owed items:** `OWED[key: <slug>; to: <role>; by: <YYYY-MM-DD | trigger: <named event>>]: <what>`, with a standing-items or carry-forward row containing `key: <slug>` and a Filed date. Close it with `OWED-CLOSED[key: <slug>]: <how>`. At START run `python3 scripts/owed-scan.py --role <slug>` and clear each flag that fire.
- **Put anything a seat must act on in `to:`, not `cc:`.**
- **Mail and issue claims carry `Verified how:`:** the method run this time, the layer it measured, and the denominator.

### Step 5b — Heartbeat (mandatory, every fire)

```
scripts/duty-cycle-heartbeat.sh {role} {START|WATCH|WORK|STOP} --if-quiet
```
It writes one row to the non-git heartbeat store and pushes nothing, so push your own work. START writes unconditionally. A fire without it is invisible to the freeze watchdog. **Check, don't remember:** `scripts/duty-cycle-freeze-check.sh`, read in full. Confirm its header's `rows=N` is non-zero, then look for your role. `BELT-INVISIBLE` or `NO-SESSION-LOG` against you means the step didn't happen: run it now.

### Step 6 — Commit and push, verified

- **Stage explicitly:** `git reset HEAD`, then explicit-path adds, then read `git diff --cached --name-only`. Never `git add -A`, `.` or a directory. Stage in one call and commit in the next.
- **Push:** `scripts/push-main.sh` (or `git push origin HEAD:main`). Never `git checkout main` in your worktree. Never force. Never a bare `git stash`, and never an unconditional `git stash pop`.
- **Mailbox writes** go through `scripts/mail-send.sh "mail({role}): subject" <explicit paths>` (commit-tree push-to-ref). Never `git add` mailbox files yourself.
- **Verify it landed:** `git fetch origin main` and `git rev-list --count origin/main..HEAD` = 0. If it was rejected, `git merge origin/main` and push again.

### Step 7 — Carry-forward, then status

Rewrite `{role}-carry-forward.md` with the current state. A schedule change goes in your registry row (`scripts/registry-set.py`), with the reason in your log and a memo to Pard to regenerate your LaunchAgent and prompt. After Pard confirms, `scripts/registry-plist-drift.py` should read `ok` for your row. Never arm a session cron to change cadence. Then give the user a brief status line.

## Anti-patterns

| Don't | Do |
|---|---|
| Freeze state or a duty into the cron prompt | Write state to the carry-forward; put a duty here as a role-gated step |
| `git add -A` or a directory add | Explicit paths, every time |
| Log work in the cycle-log scratch | Log in the session log, the one record |
| Arm a session cron on a LaunchAgent seat | Change the registry; Pard regenerates |
| Assume the push landed | Check `origin/main..HEAD` is empty |
| Defer to "the next fire" | Do it now, or name a real trigger and who clears the blocker |

## Checklist after each fire

- [ ] No session cron of your own
- [ ] Each work unit logged in the session log, with Drain (and Drift at START)
- [ ] Work on origin/main, verified
- [ ] Carry-forward current (if the fire was substantive)
- [ ] Heartbeat written and checked in the freeze check
- [ ] STOP only: the marker is the last line; stale scratch cleaned, each path staged by name

## Cross-references

- Why each step is shaped as it is: `docs/internal/operations/duty-cycle-tick-rationale.md` (v1.69 verbatim)
- Change log: `docs/internal/operations/duty-cycle-tick-changelog.log`; derivations: `docs/internal/operations/duty-cycle-tick-design-notes.log`
- Day parts: `docs/operations/duty-cycle design/procedures/watch.md`, `stop.md`, `start.md`
- Cron shapes: `docs/operations/duty-cycle design/cron-shape-experiments.md`
- `.claude/skills/create-session-log/SKILL.md` (START on a new day)
