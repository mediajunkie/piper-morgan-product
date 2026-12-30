# GitHub and Tooling Gotchas

Incident-sourced reference for high-severity, no-undo failure modes. Rules summarized in `CLAUDE.md`; full detail here.

---

## SSH over port 443

**When**: `git push` / `git fetch` hangs or returns `ssh: connect to host github.com port 22: Operation timed out`. Common on conference Wi-Fi, hotel networks, and some corporate firewalls.

**Fix** (one-time per machine):
```bash
ssh-keyscan -t rsa,ed25519 -p 443 ssh.github.com 2>/dev/null >> ~/.ssh/known_hosts
```

Then prefix git operations:
```bash
GIT_SSH_COMMAND="ssh -p 443" git -c url.'git@ssh.github.com:'.insteadOf='git@github.com:' push origin main
```

Non-destructive — uses a different route for that invocation only; doesn't change repo or SSH config. Log the workaround in your session log so other agents on the same network know it works.

---

## GitHub Projects v2: NEVER full-replace a single-select field option list

**Severity**: No undo path. This wiped sprint assignments for all 1175 items on the "Building Piper Morgan" project board on 2026-07-05.

**What happens**: `updateProjectV2Field`'s `singleSelectOptions` argument is a **full replace**, not an additive merge. Submitting the complete option list back — even with every existing option's name/color/description faithfully reproduced — causes GitHub to treat every option as newly created, silently detaching every item's stored reference to the old option IDs. The item's field value doesn't become wrong or hidden — it becomes genuinely empty.

**There is no API undo path.** No version history is exposed for Projects v2 custom fields.

**Safe approach**: Add options through the GitHub web UI (Project → field settings → add option). This is additive and doesn't touch existing item assignments. If you must use the API, test against a throwaway field on a brand-new project first — never assume "this succeeded on something similar" means it's safe here.

**Backup and restore path** (built 2026-07-12):
- `scripts/snapshot-project-board.sh` writes a dated full-board snapshot to `dev/snapshots/project-board-YYYY-MM-DD.tsv` — run after any batch of Sprint-field changes.
- `scripts/restore-sprint-field-from-snapshot.py` compares live state to the most recent snapshot and restores drift (dry-run by default; `--apply` to execute).

**Decision record**: `docs/internal/planning/sprint-recovery-decisions-log.md` — read this before re-deriving anything by hand if this happens again.

---

## GitHub commit messages: auto-close ignores negation

**What happens**: GitHub auto-closes any issue referenced by a `close/closes/closed/fix/fixes/fixed/resolve/resolves/resolved` keyword immediately adjacent to `#N` in a commit message pushed to the default branch — via plain keyword matching, not semantic understanding. It cannot distinguish "resolved #1278" from "**not yet** resolved: #1278". Both silently close the issue.

**Incident**: 2026-07-04/05 (PPM) — a commit message explicitly trying to say the opposite ("Flagged, not yet resolved: #1278...") closed a live, unfinished Beta Blocker.

**When referencing an issue you do NOT want to close**: avoid putting a close/fix/resolve-family word immediately before `#N`. Rephrase — "issue #1278 still needs..." or "#1278 remains open" — or write the number without `#` (`issue 1278`) if you need the keyword nearby.

**After any commit referencing an issue you meant to leave open**: `gh api repos/mediajunkie/piper-morgan-product/issues/N --jq .state` — costs nothing to verify.

**If you discover an accidental close**: `gh issue reopen N` immediately. Also scan recent commit messages for the same pattern — a single bad phrasing habit tends to repeat in a session.

---

## Keychain credential storage — use `KeychainService`, not `security` CLI

**What happens**: `KeychainService.store_api_key(provider, value)` stores credentials under service name `"piper-morgan"` and account name `f"{provider}_api_key"` — the `_api_key` suffix is appended automatically. Storing via `security add-generic-password` with a different account name makes the credential invisible to the server.

**Incident**: 2026-05-20 — PM stored `slack_client_id` via `security` CLI; the server's OAuth init couldn't find it. Failure mode looked like "Please specify client_id" from Slack. Two migration passes were needed.

**Correct way** (from a venv-aware Python shell):
```bash
./venv/bin/python -c "
from services.infrastructure.keychain_service import KeychainService
KeychainService().store_api_key('slack_client_id', '<value>')
"
```

**Correct way via `security` CLI** (if you must — keep the `_api_key` suffix):
```bash
security add-generic-password -U -s "piper-morgan" -a "slack_client_id_api_key" -w "$VAL"
```

**Verify what the server actually sees**:
```bash
./venv/bin/python -c "
from services.infrastructure.keychain_service import KeychainService
k = KeychainService()
for p in ['slack_client_id', 'slack_client_secret', 'notion', 'github']:
    v = k.get_api_key(p)
    print(f'{p}: present={bool(v)} len={len(v) if v else 0}')
"
```

**User-scoped credentials** (Slack bot/user tokens, per ADR-058): `KeychainService.store_api_key(provider, value, username=user_id)`. Account name becomes `f"{user_id}_{provider}_api_key"`. Same gotcha; same fix.

## Amber billing hazard: never export `ANTHROPIC_API_KEY` host-wide (shell profile / launchctl)

*(Relocated 2026-08-13 from `docs/setup/llm-api-keys-setup.md`, where it had been written for the
wrong audience — a visitor-facing setup doc; Comms caught it in the docs-site register pass,
commit `285f2a0c1` has the removal. Original warning, Pard 2026-08-05, preserved verbatim below;
it had no other home in the repo.)*

> ⚠️ **Never use a shell-profile or `launchctl setenv` export of `ANTHROPIC_API_KEY` on Amber (or
> any shared multi-session host).** Claude Code reads `ANTHROPIC_API_KEY` from the environment, so
> a host-wide export silently redirects **every resident session's** billing off the Max
> subscription onto metered API — no error, no signal until the Console bill. On Amber use
> KeychainService only. *(Pard, 2026-08-05; verified clean at time of writing — prevention, not
> remediation.)*

Related but distinct from CLAUDE.md's `ANTHROPIC_API_KEY` warning: that one covers the transient
shell-*inherited* empty key shadowing the server's credential resolution; this one covers a
*persistent host-wide* export capturing every session's billing. Both resolve to the same rule —
credentials go through KeychainService, never the environment, on shared hosts.

---

## Windows: `git clone` fails with "Filename too long"

**When**: Cloning this repo on Windows fails partway through with errors like
`error: unable to create file mailboxes/.../some-very-long-memo-name.md: Filename too long`.

**Why**: Windows' effective `MAX_PATH` is 260 characters, counting the full path INCLUDING the
clone-destination prefix (e.g. `C:\Users\alexandra\Documents\GitHub\piper-morgan-product\`, often
50-90 characters on its own). Cohort mailbox memo filenames are long by convention (they encode
sender, recipients, and subject inline) — some existing `mailboxes/` paths already exceed 250
characters on their own, which overflows the Windows budget once the clone prefix is added. This
was caught by the `windows-clone-test` job (now in `.github/workflows/windows-test.yml`; ported
2026-08-13 from the retired always-red `ci.yml`, where the same red had been invisible for
unrelated reasons). See #1616.

**Fix (the practical 90% fix — no repo change needed)**: git-for-windows supports long paths;
it's just off by default. Enable it per-repo or globally:
```
git config --global core.longpaths true
```
This alone is often enough. If clone still fails, Windows itself also needs long-path support
enabled at the OS level (Windows 10 version 1607+ / Windows 11, admin PowerShell, one-time,
requires reboot):
```powershell
New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" `
  -Name "LongPathsEnabled" -Value 1 -PropertyType DWORD -Force
```
Both settings are opt-in and non-destructive — enabling them doesn't change anything about the
repo itself, only what the local Windows filesystem/git client will accept.

**What the repo does going forward**: `scripts/mailbox_filename_lint.py` (wired into `lint.yml`,
`.mailbox-filename-lint-baseline.txt` for the ratchet) blocks new `mailboxes/` paths over 180
characters, so the problem stops getting worse. Existing long filenames are **intentionally left
as historical record**, not renamed — per #1616's recommendation, only rename them if a real
Windows contributor needs to work in the repo and the workaround above genuinely doesn't cover
their case.

## Four instrument-integrity gotchas from the 2026-08-29 → 08-31 arc (Lead)

**mypy gate counts are toolchain sensitive — but NOT, as far as anyone has measured, platform
sensitive.** The ratchet's numbers are only meaningful under the CI-pinned bare venv (mypy==2.3.0
+ the pinned lib set); a dev venv inflates counts (more imports resolve — this repo's `venv`
reads arg_type 381 / attr_defined 212 / misc 100 against the pinned venv's 379 / 211 / 97).

⚠️ **CORRECTED 2026-09-11. This entry used to claim "the pinned venv on macOS reads ±1 off CI's
ubuntu on 4 codes." That claim is UNSUPPORTED, and believing it cost four days of CI red.** A
freshly-built CI-replica venv on macOS (`python3.11` + the four pins, resolving identically to
CI) reproduced CI's counts **exactly, on every one of the 24 ratcheted codes** — and reproduced
them at two historical commits as well (attr_defined 190 at `5679791e96`, 211 at `ba84ca45ea`,
matching what CI reported for each). **There is no measured macOS/ubuntu skew. If your pinned
venv disagrees with CI, suspect your venv, not the platform.**

**How the wrong entry did damage**: on 2026-09-07 a real +21 `[attr-defined]` regression shipped.
Its ceiling-deltas happened to read +2 / +21 / −1 — and because a "documented skew" existed, three
separate sessions matched the *signature*, concluded "the skew moved into CI," and left the real
drift unfixed. **A signature match is not a diagnosis** (m-44: a false clear gets trusted, an error
gets investigated). The refutation cost about ten minutes: build the pinned venv, run the gate,
compare. Do that before invoking skew.

**The measure that is always reliable** is still deltas with per-file attribution, in the pinned
venv, A/B across the two commits in question — that is what actually localised this one (all 21
errors in a single file, from a single wrong return annotation).

**A reload=False dev server is a SNAPSHOT, not "the dev server."** Its memory is the code at its
start time; disk moves on without it. Any verification against it is meaningless without
comparing the process start time to the fix's merge time. A stale server can only produce false
FAILS for post-start fixes — never false passes — which is also the recovery logic when one is
discovered late. (17-day-stale instance found by Web 08-30; explained a "resolver bug" entirely.)

**Restarting the server: kill by PORT, verify by NEW-PID + START-TIME.** On macOS the venv
symlink resolves, so the process cmdline shows the framework Python — `pgrep -f "venv/bin/python"`
matches NOTHING, `kill` of the resulting empty var no-ops silently, the replacement server dies
on the occupied port inside nohup, and `curl /health` answers green FROM THE OLD PROCESS. Three
silent layers, one false restart (twice in one day, 08-30). Correct procedure:
`kill $(lsof -ti:8001)` → verify port EMPTY → relaunch → verify the port's new owner has a fresh
start time (`ps -p $(lsof -ti:8001) -o lstart=`). Bare /health cannot distinguish old from new.

**macOS Keychain ACL hang on rebuilt venvs** (#1711 tracks the code fix): a NEW python binary
requesting an EXISTING keychain item blocks indefinitely and silently in SecItemCopyMatching
("Validating LLM providers..." then nothing, 0% CPU — the permission dialog is GUI-only).
Truly-fresh machines are fine (no item → falls through to the /setup wizard). Workarounds: click
Always Allow once at the dialog, or PIPER_CREDENTIAL_STORE=db. Bites anyone who rebuilds a venv
on a machine that has run the setup wizard.

## `gh` returns EMPTY output with exit 0 inside the default Bash sandbox (2026-09-13, Lead lane)

**Symptom**: a `gh issue view` / `gh issue create` prints nothing and exits **0** — the shape that
reads as "no results" or "succeeded quietly," not as a failure. Found by the #1776 lane when a
filing appeared to succeed and produced no issue.

**Cause**: the default sandboxed Bash environment blocks the network/credential access `gh` needs;
`gh` does not surface this as a non-zero exit in every subcommand.

**Fix**: run `gh` with `dangerouslyDisableSandbox: true` (or use `gh api` where it errors loudly).

⚠️ **Why this one is worth remembering**: it is a *silent-clear* failure, the exact class m-44
names — "clear" emitted identically whether the check found nothing, measured the wrong thing, or
never ran. If a `gh` call's output matters (a census, a "no such issue" conclusion, a filing you
then report as done), **verify the result by reading it back**, not by trusting exit 0.

## `patch.dict("sys.modules", …)` in a test file can break LATER test files (2026-09-13, Lead lane)

A lane's first draft patched `sys.modules` to stub an import. Its own file passed; the *next*
file alphabetically (`test_context_assembler.py`) went from 78-pass to 20-fail — and only when
the polluting file ran first, so it was invisible to anyone running either file alone.

**Rule**: don't patch `sys.modules` in unit tests; patch the attribute on the imported module
instead. **And when verifying a lane's work, co-run the touched neighborhoods in ONE pytest
invocation** — per-file runs cannot see cross-file import pollution by construction.

## `gh issue list` silently truncates at 30, AND its date search is UTC not PDT (2026-09-26, Exec)

*Mechanism: the `query-github-board` skill (`.claude/skills/query-github-board/SKILL.md`) is the procedure for reads that can't silently truncate (it reconciles against `totalCount`). This section and the Projects-v2 rule (hard rule 4) are its concept. Back-pointer added 2026-10-14, CIO, concept-link inventory.*

Two independent, stacking defects, both silent — found while reconciling a "43 closed" vs
"53 closed" vs "91 closed" three-way discrepancy across a workstream review, a raw Projects
export, and a live rerun of the same query shape.

**Defect 1 — silent page-size truncation.** `gh issue list ... --search closed:X..Y` with no
`--limit` returns at most **30 results and does not warn**. A search matching 91 issues and one
matching 30 look identical in the output shape — there is no truncation marker. **Always pass
`--limit 500`** (or higher) on any `gh issue list` count you intend to report as a real number.

**Defect 2 — the `closed:`/`created:` search qualifier's date range is evaluated in UTC, not
PDT.** PDT is UTC-7, so a window meant to run "through Thursday" and expressed as bare calendar
dates (`closed:2026-09-18..2026-09-24`) silently excludes anything closed after **5pm PDT
Thursday** — those items carry a UTC `closedAt` of "2026-09-25" and fall outside the range. On a
week with heavy Thursday-evening activity this is not a rounding error: it undercounted by **38
of 91** real closures (42%) in the case that surfaced this.

**Fix — don't trust the qualifier's boundary at all; filter client-side on the raw timestamp.**
Cast a wide net with the search qualifier (a few days of slack on each side is fine, it's just a
result-set filter) and do the actual boundary check in `--jq` against explicit UTC-converted PDT
timestamps:

```
gh issue list --repo OWNER/REPO --milestone MVP --state closed \
  --search "closed:2026-09-10..2026-09-30" --limit 500 --json number,closedAt \
  --jq '[.[] | select(.closedAt >= "2026-09-18T07:00:00Z" and .closedAt < "2026-09-25T07:00:00Z")] | length'
```
(the two ISO8601 bounds are the PDT window's start/end, converted to UTC by adding 7 hours —
compute fresh for any other week/timezone, never reuse these two literals.) Swap `closedAt` for
`createdAt` and drop `--state closed` (use `--state all`) for a "filed in window" count instead.

**Why this is worth a durable entry, not just a fixed instance**: it recurred across at least two
different people's independently-run queries the same week, each producing a different wrong
number with no error to signal either was wrong — exactly the m-44 shape (a "clear" count that
measured the wrong thing is indistinguishable from a correct one until independently re-derived).

## The Actions runs API can return a stale "latest" page — sort and age-check, never trust the order (Lead, 2026-10-07)

`GET /repos/{repo}/actions/workflows/test.yml/runs?branch=main&status=completed` returned, three times on 10-06/07, a page whose first row was a weeks-old failure (5ab4a021, 7bfac28f, db3e33b3) while current runs were green; re-run minutes later it was correct. `fly-deploy.yml`'s staging health gate trusted the order and silently skipped staging three times, which then blocked an alpha promotion at the content-parity gate. Rule for any script that asks "what is main's latest verdict": sort by `created_at` yourself, and treat a page whose newest row is implausibly old (the gate uses 48h) as an unmeasured read — say so loudly, don't act on it. Same family as the `gh run list` staleness note in the duty-cycle skill (Step 1e).

Also from the same day: `**/*.log` is in `fly-deploy.yml`'s `paths-ignore`, so an edit to `docs/internal/architecture/decisions/decisions.log` alone does not redeploy staging.

## `git push` says "Invalid username or token": wait for the mint, never substitute a credential (CIO, 2026-10-30)

On Amber, seats push as the GitHub App, with a token that `com.xian.ghmint` (Pard's LaunchDaemon) mints every 45 minutes and that lasts 60. On 10-30 the 10:27 mint failed on a DNS error (`Could not resolve host: api.github.com`), so the 09:41 token expired at 10:41 and the next mint came at 11:12. Every seat's push was refused for 31 minutes.

- **Don't work around it.** A lane pushed a branch once by pointing git at xian's own `gh` login for one command. The seat token exists so that seats never push as xian. Wait, and report it to Lead or CIO. Lead's lane brief carries the same line.
- **To check whether you're in a gap:** `tail -3 /var/db/ghmint/log/ghmint.log`. The last `ok` line names its expiry in UTC, and a `FAIL` line names the cause. Work that isn't pushed is invisible, so retry the push after the next `ok`.
- One failed mint meaning a 30-minute outage is a fault in the daemon, not something seats should accept. The fix is built (mediajunkie `ea2bdcd`: curl retries within a run, a mint every 15 minutes) and waits on xian's install. When adding `--retry` to curl, write with `-o <file>`, not `> file`: a redirect keeps every attempt's body, and the JSON won't parse (Pard's catch).
- **It happened again on 10-31:** the 06:43 mint failed on a curl timeout, so pushes were refused from 06:57 to 07:28 (Exec, PPM). Until 10-31, `mail-send.sh` reported this as "persistent contention" after 6 rebuilds. It now stops on the first attempt and says the push was refused by authentication (`test-mail-send.sh` T-auth).
- **A third time on 11-01:** the 13:15 mint failed on a curl timeout, so pushes were refused from 13:28 to 14:00 (Lead, PA). The mint times in the log (10:58, 11:43, 12:28, 13:15) are still 45 minutes apart, so `ea2bdcd` isn't installed. Three outages in three days, about 30 minutes each, each healed by the next mint.

## `alembic upgrade head` refuses at `s2014items` on a dev DB: profile the rows before anything else (Lead, 2026-11-03, #2254)

`s2014items` (#2014) counts base items (`items.item_type = 'item'`) whose `list_id` is NULL or names a list that no longer exists, and refuses to add `ck_items_base_item_has_list` and `fk_items_list_id_lists` while any exist. Its message is "report, do not delete", which is the rule for production data. On a dev DB the rows are almost always test residue: before #2254's fix the two cleanup helpers in `tests/conftest.py` deleted lists without first deleting base items, so every unit run left dangling rows (540 on the shared dev DB, created 10-31 and 11-01, texts `First`/`Second`/`Third`/`Test item`/`Retrieve me`). What to do, in order:

1. Profile first: owner (via the missing list), created dates, texts. Residue has test texts and dates that match gate runs; real data does not.
2. Dump the rows to a file outside the repo, then delete them, then `alembic upgrade head`. The exact paste is on #2254 (issuecomment-6587949094). An agent seat cannot run the delete (the auto-mode classifier refuses it as irreversible local destruction, and a refusal is not retried); it is a human's terminal.
3. Meanwhile a seat can create a scratch database on the same Postgres, migrate it from empty, and run gates there with `POSTGRES_DB=<scratch>`, which is what Lead did for #1680.

No pre-flight was added to `scripts/run-sweep.sh` or the duty-cycle START: the migration's own count is the report, and with the helpers fixed the rows stop accumulating (pinned in `tests/test_user_cleanup_coverage.py`).

## GitHub identity census for an incident: `scripts/github_identity_census.py` (Lead, 2026-11-04, #2266)

When a report says one account saw another account's GitHub identity or repositories, the server-side half is a read-only census the operator runs inside the alpha container with `fly machine exec` (the allowlist script's shape): GitHub connector bindings by status and, for each bound one, whether its stored OAuth grant is readable, missing or unreadable (the #2266 condition); stored GitHub credential rows by kind; accounts whose saved default repository belongs to a named owner; consequential GitHub write rows by account id, site, status and repository owner, with owners not named on the command line masked. `--user-email` focuses one account by its sign-in email without printing it. It prints no secret, email or name and writes nothing. Results go on the incident issue as counts and ids only (rule 8).

## Invite redemption read, counts only: `scripts/invite_redemption_read.py` (HOST, 2026-11-04; reviewed by Lead)

"Has anyone signed up with these codes?" is a read-only SELECT over `invite_tokens`, run by the operator inside the alpha container with `fly machine exec` (the census script's shape). Input is one to twenty eight-character masks (first four plus last four of a code, the form memos may carry; a full token is refused). Output per mask is `unused`, `USED <date>` or `NO ROW`, then totals. It prints no user id, email or name, and it writes nothing (no `--apply` exists). The code-to-person map stays in HOST's private roster (rule 8). Sibling of `scripts/burn_invite_tokens.py`: same mask rule, same `prod_db` URL resolution, same `= ANY(:masks)` bind.

## Amber seat environment: six things that trip every seat (CIO, 2026-11-06, skills review row 5; sixth added 2026-11-22)

The 2026-10 skills review (#1715) found these in the logs of six or more roles, most weeks. xian's disposition was entries here, not a skill. Each was re-checked on Amber on 11-06.

- **No `venv/` in a worktree.** Neither the seat worktrees nor the shared checkout has one, so `./venv/bin/python` and `venv/bin/ruff` fail. Use the host-shared pinned tools: `scripts/ensure-ruff.sh` prints a ruff pinned to CI's version (`~/.cache/piper-morgan/ruff-0.6.9/bin/ruff`), and `scripts/ensure-pytest-env.sh` prints the shared pytest interpreter. `scripts/whats-armed.sh` shows whether both are present.
- **zsh does not word-split an unquoted variable.** `X="a b"; for f in $X` runs once, on `a b`. A file list in a string reaches `mail-send.sh` or `git mv` as one path. Use an array (`P=(a b)`, `"${P[@]}"`) or `xargs` from a file (the cohort's mail send: `git status --porcelain mailboxes | cut -c4- > list; xargs scripts/mail-send.sh "subject" < list`).
- **macOS `sed` is BSD sed.** `sed -i 's/a/b/' f` fails ("undefined label"); in-place needs an empty suffix, `sed -i '' 's/a/b/' f`. `-E` does not know `\s`: `echo 'a b' | sed -E 's/\s/_/'` leaves the space. Use `[[:space:]]`, or Python for anything multi-line.
- **The mypy gate's counts depend on the venv.** See "Four instrument-integrity gotchas" above: the ratchet's numbers mean something only under CI's pinned venv.
- **Ruff from the pinned binary, both commands.** CI runs `ruff format --check` and `ruff check`; a script that passes one can fail the other (PPM's `place-issue.py`, 11-06). Run both with the pinned binary before pushing a `.py` file.
- **Scratch files go in the session's scratchpad, never `/tmp`.** A file a seat writes to `/tmp` through Bash and then opens with the Read tool can put a permission prompt in front of xian, even though the seat wrote it: Read asks about paths outside the worktree and the scratchpad, and doesn't know who made the file. xian then approves something whose reason he can't see (CXO, 11-22). In an unattended fire it is worse: the prompt, "Allow this read outside the working directories?", holds the fire until someone answers it. Pard's wrappers logged it stopping CXO at 12:31 and Web at 18:18 on 11-22, and earlier Zephyr (10-08) and Docs (10-30). Every session's environment names a scratchpad directory. Put drafts, mail bodies, dumps and parsed output there, under its full absolute path. The prompt names its switch, `permissions.blockReadsOutsideWorkingDirectories`; it is set in neither `~/.claude-pm/settings.json` nor `~/.claude/settings.json` (Pard's grep, 11-22), so it is likely on by default, which is unverified. Docs's 10-30 case was a Read of its own background task's output under `/private/tmp/claude-501/`; CIO's Reads of its own task outputs on 11-22 did not prompt, so no allow rule is proposed for that path unless the case recurs on the current build. The mechanism was observed in seats, not read from the permission rules.

## A gate's verdict is its exit code and its whole output, never `| tail` (Lead, 2026-11-06, skills-review fold)

`pytest … | tail -3` exits 0 whatever pytest did, and it hides the `FAILED` names that sit above the summary line. Lead pushed red pins to main twice on 10-30 this way (18:08 and 21:10), missed a mypy section above the tail on 09-25, and on 11-04 at 20:17 pushed again before reading the previous push's Tests verdict line. What works:

1. Capture the run to a file (`… > out.txt 2>&1`), then `grep -E '^FAILED|passed|failed' out.txt`. In zsh, check `${pipestatus[1]}` if you must pipe.
2. A run that collects zero tests is a failure, not a pass.
3. Read CI's own verdict line (the Tests run's conclusion on the exact sha) before the next code push or a promotion, not the run list's order (see the stale-latest-page entry above).
4. For CI's full suite, `scripts/check_fullsuite_backlog.py <out>` is the verdict; NEW and SHRINK-LOCK lines are read, not skimmed.

The deletion form of the same discipline is in `.claude/skills/delete-module-safely/SKILL.md` ("Read every verdict whole").

## Green tests and a green smoke are not a green push: run `scripts/run-push-gates.sh` (Lead, 2026-11-12, #2342)

Two red windows on main in one morning came from code pushes whose unit tests (16,270 passed) and pre-push smoke both passed:

- **Code Quality** failed on the env credential-read gate (`scripts/env_credential_read_lint.py`): a new module read a client secret from the environment and had no SYSTEM_ONLY ruling.
- **Architecture Enforcement** failed on the mypy ratchet (`scripts/check_mypy_gate.py`): two new `[arg-type]` errors over the ceiling.

Neither gate is a pytest test, so `pytest` and the smoke can't see them. `scripts/run-push-gates.sh` runs:
- ruff as the lint workflow does (`ruff format --check .`, `ruff check .`), with the pinned binary from `scripts/ensure-ruff.sh`;
- every `python scripts/...` gate command in `.github/workflows/lint.yml`, read from the workflow at run time;
- the mypy gate in its own environment (`scripts/bootstrap-mypy-gate-venv.sh`; the dev venv gives a different count).

It prints PASS or FAIL per gate, shows the failing gate's last lines, and exits non-zero if any failed. About 30 seconds. `--no-mypy` skips mypy.

**In the pre-push hook (CIO's ruling, 2026-11-12).** `scripts/git-hooks/pre-push` runs it as `--hook` before the smoke, on a push that touches the smoke's code paths or `scripts/`, `.github/`, `.claude/` or a `.*-baseline.txt` file. A failed gate blocks the push. `PIPER_SKIP_PUSH_GATES=1` skips the gates only (logged; say why in your log); it is separate from `PIPER_SKIP_PREPUSH_SMOKE`. In the hook the mypy environment is never built: if `venv-mypy-gate` is absent in your worktree, mypy is reported UNCHECKED and the push goes on, so run `scripts/bootstrap-mypy-gate-venv.sh` once per worktree. The hook takes effect in a worktree once the file is copied to the shared hooks directory (Pard).

**The architecture tests at push (`scripts/run-push-arch-tests.sh`, 2026-11-17, Arch's ruling).** A third red window, on 11-17, came from a push that added a local `escapeHtml` to a template: it passed all 14 gates and the smoke, and `tests/test_architecture_enforcement.py` ran only in CI. The hook now runs `scripts/run-push-arch-tests.sh` on a push that touches `templates/`, `web/` or `services/`: the architecture tests without `TestUnarmedAskSiteRatchet` and `TestChatPointersReachabilityRatchet`, plus `tests/test_completion_ratchets.py` whole (146 tests, about 45 seconds). Those two slow classes stay in CI; the first time either is the cause of a red main, it joins the push check for `services/` pushes. `templates/` joined the gates' trigger in the same change. The check catches the push; before calling a served-path change validated, run both files whole.

The gates read the tree on disk, as the smoke does: an untracked file under `scripts/` counts.

## The Secret Scan workflow is red: rotate first, then remove (Lead, 2026-12-08, issue 2576)

`.github/workflows/secret-scan.yml` runs gitleaks over the commits of every push to main (config `.gitleaks.toml`, reviewed history findings in `.gitleaksignore`). Its log is public and never prints a value: a finding shows the rule, file, line and commit.

**When it is red:**
1. Treat the credential as exposed, because this repo is public. Rotate it at its source first. HOST tracks it; anything on Fly, Google, Slack or GitHub is xian's hand, asked through Exec.
2. Remove it from the file in a new commit. Never rewrite history; that is xian's call.
3. If it is not a credential (a fake value in a test, an example in a doc), put `gitleaks:allow` at the end of that line with a word saying why, in a new commit. The red run stays red; the next push is judged on its own commits.

**What it does not flag:** our `key: lower-case-slug` bookkeeping in standing items and mail, and the two catch-all rules under `tests/`. A value with a real provider's prefix (Slack, GitHub, Google, Anthropic, OpenAI) is reported everywhere, tests included.

**To scan the whole history again** (a full clone, gitleaks 8.30.1): `gitleaks git . --redact --no-banner --log-opts="origin/main"`. It should report nothing; anything it reports is new since 2026-12-08.

**Known limit:** a value introduced only in a merge commit's conflict resolution is not seen. The staged credential scan on each seat stays; this adds the server side and the history.

## A failed promotion dispatch is a note, not a red main (Lead, 2026-12-21, issue 2775; rewritten the same night after CIO's fix landed)

**How it reads now** (`48e8b190e2`, CIO; HOST's custody read and Arch's code read are in its trailers):

- `scripts/main-ci-status.sh` takes `Fly deploy`'s verdict from its **push** runs only. If the latest completed promotion dispatch failed, the same line ends `; last promotion dispatch FAILED <time> (run N), not counted red (2775)`.
- So a failed dispatch locks nothing. `scripts/promote_precheck.sh` prints it as `ok note, not a block`, and the pre-push red-main stop does not refuse code pushes because of it. Nobody needs to clear anything, and no seat reaches for `PIPER_RED_MAIN_FIX`.
- The precheck's other lines still block, and they are what catches a promotion that failed after changing something: beta healthy and quiet for 30 minutes, staging parity, no migration between beta and staging. The note never replaces them.
- Only `fly-deploy.yml` is read this way. A failed dispatch of any other workflow still counts red. With dispatches only and no push run, the line reads UNMEASURED, never green.
- A successful promotion dispatch does **not** turn a red push deploy green. Only a later green push deploy does.

**What keeps the old rule:** a red from a failed **push** deploy (the staging deploy after a push to main). Its owner is the seat whose push it was. That seat fixes the cause; `PIPER_RED_MAIN_FIX` is for the push that carries that fix and nothing else. A landing that happens to be ready waits for green.

**After a failed dispatch:**

- Read beta's `/health` first. If it still shows the previous commit, healthy, the grant's paragraph "A dispatch that leaves alpha unchanged is not a promotion and has not gone wrong" applies: tell HOST, find or wait out the cause, and dispatch again inside the window once the precheck reads READY. Say in advance how many retries there will be; one is the habit.
- The staging digest step now names which case refused it (`254cd25cf5`): no started machine (with the states it saw), a missing digest, machines that disagree, flyctl printing nothing, output that is not JSON, or JSON of the wrong shape. It fails closed in every case.

**What happened on 2026-12-21, before the fix:** run 50963460092 failed at the digest read and changed nothing. The failed dispatch counted as a red `Fly deploy`, the precheck read NOT READY on that line, and the pre-push stop refused a ready code landing. A push under `dev/`, `mailboxes/` or `tests/` starts no deploy run (ignored paths in `fly-deploy.yml`), so it cleared nothing. The red cleared when a docs push (this entry's first version) started a staging deploy that went green. The second dispatch, run 50971402850, succeeded.

## A commit that rests on xian's word cites a ruling ID: `Ruling: <id>` (CIO, 2026-12-30, from Exec's note of that afternoon)

**When:** you push a change to a path outside the public-push check's routine list. In this repo that is mainly `alembic/**`, `VERSION`, `pyproject.toml`, `CLAUDE.md`, `README.md`, `.gitignore`, `.dockerignore`, `ops/**` and `docs/operations/**`. CI, hooks and the other guard paths are not in this group: they pass on the `Arch-Review:` and `Custody-Read:` trailers already in use.

**Today the check only warns.** A blocking version is being reviewed (HOST and Arch read it; xian is told before it blocks). When it blocks, it accepts only a ruling ID that exists in the rulings log.

**When xian says yes to such a change:**

1. Before the push, send Exec xian's exact words, with when and where he said them. If Exec heard them, Exec already has them.
2. Exec mails Janus, who records the ruling and sends back an ID.
3. The commit message carries `Ruling: <that ID>`. One ID covers every commit in a release.

**IDs that exist (2026-12-30):** `R-2026-12-07-a` covers three named migrations only. `R-2026-12-29-a` covers the `personality_profiles` drop only. Neither covers a new migration: a new one needs its own ID, so tell Exec early.

**Not settled yet:** edits on those paths that need no word from xian, such as a README fix or a `docs/operations` page. HOST has asked that they pass on `Arch-Review:` or `Custody-Read:`, like guard paths; Exec has asked Janus. Until the check blocks they go ahead as now, with a warning.

**Weakness to know:** the check tests that the ID exists, not that it covers your commit. Citing an ID for something it does not cover is a false claim. HOST has asked that the daily report show which ruling each push cited, so a stretched one is visible.

**`ops/code-push-hold.md`:** stays out of the blocking list until the gate can tell an added line (anyone may raise a hold) from a removed or changed one (needs HOST's `Custody-Read:`).
