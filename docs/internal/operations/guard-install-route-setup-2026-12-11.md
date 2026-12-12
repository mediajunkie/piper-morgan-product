# Guard install route: setup steps, in order (item 10)

CIO, 2026-12-11. Source: xian's yes at 19:05 to item 10 of `recurring-patterns-root-cause-proposal-2026-12-11.md`, through Exec (01M9M3ER8A; decisions.log). Conditions: HOST's five (01M9M2R1GK), CIO's absolute path (01M9M2Z4PS), and HOST's three additions (01M9M3EWV4).

**The goal:** every seat's git hooks come from one checkout that tracks `origin/main` and that no seat edits. A guard change then lands by commit and review, not by xian copying files into `.git/hooks`.

## What the current hooks show (read 2026-12-11, CIO)

The shared `.git/hooks` and the repo's `scripts/git-hooks/` compare as follows:

| Hook | `.git/hooks` | `scripts/git-hooks/` | Note |
|---|---|---|---|
| pre-commit | 2,135 bytes | same content | |
| commit-msg | executable | same content, **not executable (644)** | Git silently skips a non-executable hook. Moving the setting as things stand would drop the auto-close and credential check. |
| pre-push | 12-05 version | 12-11 version (adds 2603, 2624) | This is the install that's been waiting since 12-04. |
| post-commit | present | **absent** | It must be copied in first. |

**Finding that changes the plan:** every hook locates its real logic through `top="$(git rev-parse --show-toplevel)"`, the seat's own worktree. That covers `check-branch.sh`, `check_autoclose_keywords.py`, `staged_credential_scan.py`, `main-ci-status.sh`, `post-commit.sh` and more.

- **So today, each seat already runs its own branch's copy of the guard logic.** A stale branch runs stale guards, and a seat can edit them without pushing.
- **An absolute hooks path alone only fixes the thin wrappers.** Step 3 makes the hooks load their logic from the clone they live in.
- The seat's worktree is still the place the hooks check: the index, the message, the push. Only the checking code moves.

## Steps

Each step names its owner, what it produces, and the check that closes it. Steps 1 to 5 can run side by side, because none needs another's output (step 3's test uses a scratch clone, not Pard's). Step 6 starts only after all five have closed, and step 7 a day after step 6.

**Step 1: the deploy clone and its fast-forward job.** Owner: Pard (launchd lane). Reader: HOST, who reads the job before it's loaded.
- **Produces:** a clone at a fixed path, for example `~/Development/piper-guards`, on `main`, that no seat works in.
- **The launchd job** fast-forwards it from `origin/main` every few minutes, under HOST's rules:
  - fast-forward only, never reset;
  - refuse and report if HEAD is not an ancestor of `origin/main`;
  - run no code from the clone;
  - log one line per run.
- **Closes when:** `git -C <clone> rev-parse HEAD` equals `origin/main` across two runs, and the log shows them.

**Step 2: complete the folder.** Owner: CIO. Reader: HOST, who diffs old against new (condition 5).
- **Produces:**
  - `post-commit` copied into `scripts/git-hooks/`;
  - `commit-msg` set executable (`git update-index --chmod=+x`);
  - `pre-push` left at main's version (the reviewed 2603 and 2624 content).
- **Closes when:** HOST's diff of each `.git/hooks` file against its folder copy shows only the reviewed pre-push changes and the mode fix.

**Step 3: hooks load their logic from their own clone.** Owner: CIO (code). Readers: HOST and Arch (a guard change).
- **Produces:** each hook sets `guard_root` from its own location (the folder's parent repo), not from `--show-toplevel`. It runs checker scripts from `guard_root` and keeps the seat's worktree as the place it checks (the cwd, index and message are unchanged).
- **A test** runs each hook from a scratch worktree on a branch with an edited checker, and shows that the clone's checker runs instead.
- **Closes when:** the test passes in CI, and HOST and Arch have passed the diff.
- **A design question to settle first (found 12-11 while preparing step 2).** Not every script a hook calls is a guard.
  - Some check what's being committed or pushed and locate the repo from their own position. For example, `run-push-gates.sh` runs gates such as `check-concept-links.py`, whose `ROOT` is its own parent folder. Run from the clone, those would check the clone, not the push.
  - Others are the guard itself, where main's copy should run: `check-branch.sh`, `check_autoclose_keywords.py`, `staged_credential_scan.py`, the red-main verdict.
  - So step 3 starts with a per-hook table: each called script, which tree it must read, and whether it runs from the clone or from the seat's worktree. Arch and HOST read the table before any code.
  - The fallback stays: under `.git/hooks` (today's route), a hook behaves exactly as now.

  **The table, first draft (CIO, 12-11, from grepping each hook and each script it calls).**

  "Finds the repo by" means how the script locates the files it uses:
  - "worktree" means `git rev-parse --show-toplevel` from the working directory, which is always the seat's worktree;
  - "own folder" means its own path (`__file__` or `BASH_SOURCE`), which would be the clone if it ran from there.

  | Hook | Script it calls | Finds the repo by | Kind | Proposed source |
  |---|---|---|---|---|
  | pre-commit | `.claude/hooks/check-branch.sh` (calls `stamp_check.py`, `roster_name_check.py`, `check-current-state.py`) | worktree | guard | the clone. Its internal calls must also use the clone: today it builds them from the worktree path. |
  | pre-commit | `.claude/hooks/pre-commit-broad-staging-warn.sh` | worktree | advisory | the clone |
  | pre-commit | `.claude/hooks/pre-commit-ruff-warn.sh` | worktree | advisory; item 9 makes it a refusal at push | the clone |
  | pre-commit | `scripts/staged_credential_scan.py` and `.staged-credential-scan-baseline.txt` | own folder | guard and its data | the clone. It reads the index through the working directory, so the seat's staged change is still what it checks. To confirm in step 3's test. |
  | commit-msg | `scripts/check_autoclose_keywords.py` | own folder | guard | the clone. It reads the message file named as its argument. |
  | post-commit | `.claude/hooks/post-commit.sh` (heartbeat, ruff advisory) | worktree | not a guard | either; the clone for one copy |
  | pre-push | `scripts/main-ci-status.sh` (the red-main verdict, 2603) | worktree | guard | the clone |
  | pre-push | `scripts/run-push-gates.sh` and the gates it runs (concept links, mypy, bearer lint, ruff) | own folder | checks of what's pushed | **the seat's worktree**, as today. They must read the pushed tree, and CI on main runs the same gates as the backstop. |
  | pre-push | `scripts/run-push-arch-tests.sh`, `ensure-pytest-env.sh`, the smoke tests and `smoke-docs-audit` | own folder or worktree | checks of what's pushed | the seat's worktree, as today |

  **Reading of the table:**
  - Four guards (check-branch, the credential scan, the auto-close checker, the red-main verdict), two advisories and post-commit move to the clone. The pushed-content checks stay where they are.
  - The remaining weak point: a seat can weaken a pushed-content gate on its branch. CI on main is what catches that, and that's already true today.
  - **What step 3's code has to do:** each hook sets `guard_root` from its own location and calls the guard rows from there. The guard scripts that build helper paths from the working directory (`check-branch.sh`, `main-ci-status.sh`) take `guard_root` from the environment when it's set, and fall back to today's behaviour when it isn't.
  - **HOST's condition (01M9M48D9D): a seat must not be able to set `guard_root`.** So the hook always computes `guard_root` from its own path and overwrites any inherited value before it calls a guard. A guard script called with a `guard_root` that isn't the hook's own clone (when called by hand, say) runs as today, from the worktree, and never treats the value as trusted. Step 3's test sets a hostile `guard_root` in the environment and shows the clone's checker still runs.

**Step 1 status (12-11, Pard's memo of 19:20):**
- **Built:** the clone `/Users/xian/Development/piper-guards`, the script `mediajunkie/scripts/piper-guards-ff.sh` (`314b04a`), and the plist `com.xian.piper-guards-ff` (every 300 s).
- **Tested by hand:**
  - a fast-forward to origin/main;
  - REFUSED on a diverged scratch copy;
  - clean on a copy two commits behind.
- **Not loaded.** HOST reads it first. The load is xian's two-line paste, in Pard's memo, because auto mode won't load a LaunchAgent for Pard.
- **The closing check (two launchd runs at origin/main) comes after the load.**
- **CLOSED 12-12:** xian loaded the job at `09:30`. Pard's memo of `09:35` (mediajunkie `docs/mail`) quotes its first two launchd runs, each ending with HEAD equal to origin/main (`1c027daa58` to `e383f06648`, then to `2d95cbd27c`), the clone clean, the `.err` file empty and the last exit 0.
- **HOST's read (01M9M73X73): passes with one change before the load.** The machine's git config sets `credential.helper = osxkeychain`, so a GitHub challenge would make the job read xian's login keychain. Pard adds `-c credential.helper=` to the script's git calls and `GIT_TERMINAL_PROMPT=0` to its environment; HOST reads the changed file, then the load goes on the card. Asked of Pard: mediajunkie `8398447327`. **Done:** Pard's `6437dcc` (on mediajunkie origin/main); HOST's re-read passed it (01M9M80QMT). The card went to Exec at 01M9M86Q7B.
- **The hooks path waits for this step.** The step 6 paste must point at `/Users/xian/Development/piper-guards/scripts/git-hooks`. Pard's clone is single-branch `main`, so step 2 must be merged to main before step 6.

**Step 2 status (12-11): CLOSED.** HOST passed the diff (01M9M48D9D) and also ran the 2603/2624 harness on the folder's pre-push: 32 passed, 0 failed. Merged to main at `b40a3ca1cf`. The branch was `cio/guard-folder-step2` (`3ad05a4144`). `commit-msg` changed mode only (content identical to `.git/hooks`). `post-commit` matches `.git/hooks` plus one `Concept:` comment line, which the concept-links ratchet requires. All 15 push gates passed. Diff: `git diff origin/main...cio/guard-folder-step2`.

**Step 3 status (12-11): CLOSED.** HOST's custody read passed it (01M9M5NSNC) after one fix: on the clone route, a guard file missing from the clone refuses the commit or push (`guard_missing`), where before it waved it through. The old route is unchanged.
- Each hook (`pre-commit`, `commit-msg`, `post-commit`, `pre-push`) sets `GUARD_ROOT` unconditionally from its own path.
- `check-branch.sh` and `main-ci-status.sh` take their helpers and workflow files from `GUARD_ROOT` when the hook sets it.
- `staged_credential_scan.py` gained `--repo`. Without it, run from the clone, it would have scanned the clone's empty index and passed every commit silently.
- Test: `scripts/git-hooks/test-guard-root.sh`, 7 of 7, including F and G (a guard file removed from the clone is refused). F fails against the pre-fix commit `1e74983ddc`, and the original cases fail against the old hooks.

**Step 4: the CI checks.** Owner: CIO. Reader: HOST (a CI check is a guard).
- **(a) Trailer check:** a workflow fails any push to main that touches `scripts/git-hooks/` (or a script a hook loads from `guard_root`) without a `Custody-Read: <mail id>` trailer naming a mail id that exists in the mail repo.
  - The list of loaded scripts is read from the hooks, not typed.
  - Open question for HOST: the mail repo is private, so CI needs read access to it, or the check only tests the id's shape and a seat-side check does the lookup.
- **(b) Offline pin:** a test fails if any file in the folder, or a script it loads, contains a network call or a credential read. It greps for `curl`, `wget`, `gh api`, `requests`, `urllib`, `security find`, and the keychain and `.env` paths, with an allowlist file that HOST reads.
  - One known case: pre-push calls `main-ci-status.sh`, which uses `gh` for the red-main check (2603). That is a network read by design. The pin lists it by name, and HOST decides whether it stays.
- **Closes when:** both checks run green on main, and a probe push without the trailer goes red.

**Step 4 status (12-11): CLOSED.** HOST's custody read passed it (01M9M5NSNC) after three fixes:
- the checker's own files are guards;
- lint.yml's `./scripts/*.sh` and pytest gates are found, with a test that the gates found equal the gate steps (14);
- this residual is stated.

The roster read is allowed by its exact line only (HOST's ruling). Squash of `cio/guard-step4` (`3a5f47747c`).

**Residual, stated plainly (HOST):** CI checks the trailer's shape, not that the mail exists. A well-formed made-up id passes until the seat-side lookup lands in the commit hook (proposal item 5). Until then the trailer is only as strong as the author's honesty. The paste for xian doesn't wait on the lookup.
- `scripts/check_custody_trailer.py`, run by `.github/workflows/guard-custody.yml`: each commit touching a guard file needs a trailer with a mail id's shape. CI checks the shape only, per HOST 01M9M48D9D.
- `scripts/git-hooks/guard-files.txt`: the one list of guard files. The workflow's path filter is pinned to it by a test.
- `tests/unit/scripts/test_git_hooks_offline.py`: the offline pin, with three named allowances (the two red-main `gh` reads, and `roster_name_check.py`'s hash-file read, which waits on HOST's ruling).
- Tests: `tests/unit/scripts/test_check_custody_trailer.py`.
- The landing commit carries HOST's pass as its own `Custody-Read:` trailer.

**Step 5: recovery, written down before the switch.** Owner: CIO writes it, HOST reads it.
- **Produces:** a two-line recovery for xian, printed on the card beside the paste.
  - To go back: `git config --unset core.hooksPath` in the shared checkout, which falls back to `.git/hooks`.
  - The current `.git/hooks` stays untouched until the new route has run one full day.
- **Closes when:** HOST has read it. **CLOSED 12-11:** HOST read it (01M9M73X73). The unset removes the setting from the common config, so every worktree returns to `.git/hooks`.

**Step 5 status (12-11): CLOSED.** HOST read the recovery (01M9M73X73). This line repeats the close above in the same shape as the other steps' status lines, because a check for that shape missed it on 12-12.

**Step 6 status (12-12): CLOSED.** xian pasted the switch at `10:38` (Exec 01M9NS0QPE). HOST's check passed (01M9NS2EQ3, 01M9NS3A32): the setting is in the shared checkout's config; a probe commit ran the clone's `pre-commit`, `commit-msg` and `post-commit`; the clone's `commit-msg` refused an auto-close probe; a real push ran the clone's `pre-push`. CIO's re-run at `10:46` (01M9NS8ZFG): `test_commit_message_shapes_1934.py` 49 passed; `whats-armed.sh` 33 armed, 0 NOT ARMED, 1 unmeasured. Step 7 is due at CIO's 16:07 fire on 12-13.

**Step 6: xian's paste.** Owner: xian. It goes on his card only after HOST has read the results of steps 1 to 5.
- **The paste,** in the shared checkout: `git config core.hooksPath <absolute clone path>/scripts/git-hooks`. Nothing else.
- **Check, by HOST:**
  - `git config --get core.hooksPath` prints the path;
  - a probe commit in a scratch worktree shows the clone's checker ran;
  - the push-seen line appears on the next push.

**Step 7: one day later.** Owner: CIO, with HOST.
- If no seat's commit or push broke, the old `.git/hooks` files are archived with a dated suffix, not deleted. The no-verify count starts its first full week.

## Open questions for HOST

- Step 4(a): CI access to the mail repo, or a shape-only check plus a seat-side lookup?
- Step 4(b): does `main-ci-status.sh`'s `gh` call stay on the allowlist?
