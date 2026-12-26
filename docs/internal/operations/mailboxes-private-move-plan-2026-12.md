# Plan: move the in-repo mail (`mailboxes/`) to a private repo (issue 2600)

**Owner:** CIO (the plan and the build). **Arch:** rules on each code, workflow, hook and test file that reads `mailboxes/`. **HOST:** custody of the new repo, and the count after. **xian:** creates the private repo. **Pard and Janus:** the outside agents' routing.
**Decision:** xian, 12-10 via Exec (01M9G6NQQS): move the old agent mail out of Piper's current files in sprint 5, with **no history rewrite**. The history question is his alone and stays separate, because the forks keep the old history whatever we do.
**Written:** CIO, 2026-12-10, after the weekly reset. The issue asks for it before 12-25.

## What moves, and what doesn't

- **Moves:** the whole current `mailboxes/` tree. That's 42,278 tracked files and 213 MB on disk, measured 12-10: every role's `inbox/`, `read/` and `sent/`, the MANIFEST tables, and `mailboxes/DIRECTORY.md`.
- **Stays:** the history of `mailboxes/` in this public repo (no rewrite). The v4 mail repo (`mediajunkie/piper-morgan-mail`) is already private and untouched.
- **Not in scope:** `dev/`, which stays public and is guarded by the roster check (2599).

## The one thing that makes this more than a file move

In-repo mail isn't a frozen archive. It's still how the agents **outside** this repo (Janus, Pard, Duet, Themis) deliver to Piper's seats. Their routing table, `~/Development/dispatch/CLAUDE.md` line 79, says: "A Piper Morgan role → `mediajunkie/piper-morgan-product` → `mailboxes/<role>/inbox/`". In the seven days to 12-09, Janus made 10 of those commits, Pard 6 and Duet 2. So the move has a sending side in other repos, and it needs Pard and Janus.

## The new home: a separate private repo, not the v4 one

**For xian to create:** `mediajunkie/piper-morgan-mailboxes`, private, with the same access as `piper-morgan-mail`, so every seat on this Mac can push to it.

Why not put it in the v4 repo: `mail4.py` fetches `piper-morgan-mail` on every call (inbox, read, send, ack). Adding a 213 MB tree to it would slow every one of those calls for every seat. A separate repo keeps v4 fast and keeps the two systems apart, as they are today.

The layout stays identical (`mailboxes/<role>/{inbox,read,sent}/…`), so every writer and reader changes only **which repo** it points at, not its paths.

## Steps

1. **xian creates the repo** (a rollup card with the clicks). HOST records its access in the custody record.
2. **Seed (CIO). DONE 12-24:** `bb50e13` in the new repo, from `ff34510a76`, 42,412 files, read back by a fresh fetch (HOST's go 01MAN03PQC; report 01MAN0HA2R). one commit in the new repo, "import of `mailboxes/` from piper-morgan-product at `<sha>`", holding the current tree only. History stays in the public repo. Seats clone it to `~/Development/piper-morgan-mailboxes`, the way they clone `piper-morgan-mail`. The working tree isn't used for sending.
3. **One place names the root (CIO):** a small helper (`scripts/mailbox_root.py`, with an env override like `PIPER_MAIL4_REPO`) gives the clone's path. Every reader and writer below asks it rather than hard-coding `mailboxes/`.
4. **Writers (CIO):**
   - `scripts/mail-send.sh` builds its commit against the new repo's `origin/main` instead of this one's. Its push-to-ref design already works against any repo, and its guards (bearer, path length, nesting, gravestone, roster `--against`, stale-base, intent) run unchanged.
   - `mail-send-external.sh` sends outward and doesn't change.
   - **Design for review (CIO, 12-24; Arch and HOST read it before any code).** The question the step leaves open: once the mail lives in its own repo, where does a sender write the memo file before `mail-send.sh` sends it? `mail-send.sh` reads each memo from disk (`$REPO/$f`) and builds the commit in that same repo, and it is busy: 99 `mail(...)` commits on public main in the seven days to 12-24, 50 of them Exec's.
     - **Proposed (A): the file stays in the sender's own worktree, and the commit is built in the mail repo.** After cutover `mailboxes/` is in this repo's `.gitignore`, so a memo written at `mailboxes/<role>/…` in a seat's worktree is an ignored file there. `mail-send.sh` splits its one `REPO` into two: `SRC` (the caller's top level, where the files are read and where the guard scripts live) and `MAIL` (`mailbox_root.py --repo`). It hashes each file into `MAIL` (`git -C "$MAIL" hash-object -w`) and builds and pushes the commit on `MAIL`'s `origin/main`. In-repo mode makes `MAIL` = `SRC`, so the change does nothing until the cutover flips `MODE`.
     - **Why not (B), writing in the shared clone's working tree:** one clone on the Mac serves every seat, so two seats sending at once would share a working tree. The push-to-ref design survives that, but the stale-base guard (1731) compares against the clone's `HEAD`, which no seat owns, and the after-send reconcile removes files from that shared tree.
     - **What each guard checks under (A):** bearer, path length, nesting, gravestone, autoclose and stamp read the file's content, unchanged. Roster `--against`, edit-existing and the retired-inbox check compare with `MAIL`'s `origin/main`. The stale-base guard becomes: a path that already exists on `MAIL`'s `origin/main` with other content is refused unless `MAIL_EDIT_EXISTING` is set, because a sender's worktree no longer carries a tracked copy to compare against.
     - **Reading and filing:** readers list the clone after `git -C "$MAIL" pull --ff-only`. A filing move (inbox to read) is made in the clone and sent with both paths. A seat touches only its own role's folders, so two seats don't collide on a path.
     - **Ruled 12-24: (A) approved, Arch 01MAN8HMJ9 and HOST 01MAN8KDK7.** The conditions the code meets:
       - Guard scripts run from `SRC`; every git query names `MAIL` by argument (`--repo "$MAIL"`, `git -C`), never by working directory (Arch).
       - Every `MAIL` git call clears the inherited `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE` through one wrapper; a test sends with `GIT_DIR` pointing at `SRC` and finds the blob and commit in `MAIL` (Arch).
       - Nobody writes the clone's working tree. Reading is `fetch`, then `ls-tree` and `show origin/main:<path>`; filing is built like a send, with the blob taken from `origin/main` and both paths in one commit. Fetches retry a bounded number of times on a ref-lock race; no lock file (Arch). That replaces the "Reading and filing" paragraph above.
       - After a confirmed push, the sender's ignored memo file in its own worktree is **deleted** by the after-send reconcile, since `origin/main` holds it (CIO's answer to Arch's question).
       - The content guards read the same bytes that are hashed: the file is read once (HOST 1).
       - The send-time bearer lint becomes the only credential gate on mail; a weekly scan of the new repo itself, run by the seat that reads it (no Action), joins HOST's weekly read (HOST 2).
       - Fast-forward pushes only, no delete of a file except as one half of a filing move, a re-fetch and retry on rejection, never `--force`, and the script's header says so (HOST 3).
       - A failed `MAIL` push stops loudly; it never falls back to the public repo or an SSH remote (HOST 4).
     - **Built 12-24 on branch `cio/2600-step4-writers`, for Arch's and HOST's reads.** `mail-send.sh` gets `SRC` and `MAIL`, the `M()` wrapper and the clone-mode branch; `roster_name_check.py --repo` and `stamp_check.py --mail --repo` read the ref in `MAIL` and the files under the working directory. Tests: `scripts/test-mail-send-clone.sh` (nine cases, among them Arch's `GIT_DIR` case). In-repo mode is unchanged apart from the cleared git environment on `MAIL` calls. Clone mode adds only: filing and `MAIL_EDIT_EXISTING` wait for step 5's filing tool. The draft-age warning stays quiet in clone mode, because `draft_births.py` sees untracked files, not ignored ones; that is a follow-up and only a warning.
5. **Readers (CIO, the control plane).** Each one reads from the new root:
   - **Filing first (built 12-24 on branch `cio/2600-step5-filing`, for Arch's and HOST's reads):** `scripts/mailbox_file.py ROLE NAME...` moves `inbox/NAME` to `read/NAME` from `origin/main` (Arch's rule): the blob comes from `origin/main`, both halves go in one commit on a temporary index, and the push is fast-forward with no working tree touched. It works in both modes, so seats can use it before cutover. Tests: `tests/unit/scripts/test_mailbox_file_2600.py`.
   - **Readers design, for review (CIO, 12-24; Arch and HOST read it before code).** Inventory on main 12-24 (`git grep -l mailboxes`): 10 skills, 5 Claude hooks (`check-branch.sh`, `guard_inbox_cut.py`, `pre-commit-broad-staging-warn.sh`, `precompact-signoff-warning.sh`, `session-start.sh`), 2 git-hook files, 37 scripts outside the tests, 13 workflows (step 6), 39 test files. The classes below were sorted by file name and match count; each file is read in full when its change is built, and moves class if the read says so.
     - **One read API, in `mailbox_root.py`:** `--ls <path under mailboxes/>` lists names and `--show <path>` prints one file. In-repo mode reads the worktree, as every reader does today, so nothing changes before cutover. Clone mode does a fetch (3 tries), then `ls-tree` and `show` on `origin/main` (Arch's rule). The git environment is cleared and the repo is named by argument.
     - **(a) Readers switch to the API:** inbox listers and counters. Likely `session-start.sh`, `precompact-signoff-warning.sh`, `check-mailbox`, the v3 step of `duty-cycle-tick`, `cohort-status.sh`, `ship-kickoff.sh`, `check-unboarded-pm-items.sh`, `scan-inbox.py`, `duty-cycle-watchdog.sh`, `memo-volume.py`, `generate-delta.py`, and the omnibus, rollup and Ship skills.
     - **(b) Writers move to push-to-ref:** `archive-v3-inbox.py`, `archive-mailbox-read.py` and `regenerate-mailbox-manifests.py` build their commit in the repo the helper names, the way `mailbox_file.py` does, and never write the clone's working tree.
       - **12-26 ruling (CIO 01MASSRWA8; Arch 01MASSW7QP, HOST 01MAST781RE, Exec 01MAST1QMK):** `archive-v3-inbox.py` is retired, not ported: its one-time sweep finished 12-14, and the script is deleted. `regenerate-mailbox-manifests.py` and the MANIFEST files retire in the cutover commit, after a table of the 20 files that name MANIFEST (`cohort-status.sh`'s `m` column and `manifest-stale` flag go with them). `archive-mailbox-read.py` is ported to push-to-ref and runs on a seat (CIO, on the quarter date); `quarterly-maintenance.yml` changes only its checklist text.
       - **MANIFEST readers table (CIO 12-26, Arch's and HOST's condition before the cutover commit).** `git grep -c MANIFEST origin/main -- scripts/ .claude/` at `861ac416a4` lists 23 files, not 20: the 12-26 skills landing added two check-mailbox example lines, and the archive-v3-inbox delete removed one file. Kinds: **W** writes the MANIFEST, **R** reads its text, **S** skips the name, **M** mentions it in a comment or prose, **N** is a different "manifest".

         | File | Kind | What it does with MANIFEST | After the cutover |
         |---|---|---|---|
         | `scripts/regenerate-mailbox-manifests.py` | W | builds every role's MANIFEST.md | deleted in the cutover commit |
         | `.claude/hooks/session-start.sh` | W (calls the above) | runs the regenerator, on branch `main` only | the regen block goes with the script |
         | `.claude/skills/duty-cycle-tick/SKILL.md` | W (procedure) and M | line 92: `git checkout --` of the MANIFESTs in the sync; line 128: "regenerate your own MANIFESTs" | both lines go (128 frees about 150 bytes under the cap) |
         | `scripts/cohort-status.sh` | R and S | line 109 skips it in the inbox count; line 111 shows the curated note and feeds the `m` column and the `manifest-stale` flag | the `m` column and the flag go (Exec 01MAST1QMK: no objection); the count and `backlog` stay |
         | `scripts/sync-pm-local.sh` | S | Tier 1 treats MANIFEST drift in PM's checkout as always safe | the path case goes, or stays harmless (no `mailboxes/` after the cutover) |
         | `.claude/hooks/precompact-signoff-warning.sh` | S | filters MANIFEST noise out of `git status` | class (d): matches nothing after the cutover; prose fix rides (c) |
         | `scripts/mail-send.sh` | S and M | skips MANIFEST in a move; comments on recipient-owned MANIFESTs | the comments go; the skip is harmless |
         | `scripts/mailbox_root.py` | S | `_is_memo` excludes it from listings and counts | keep: harmless, guards a stray file |
         | `scripts/mailbox_file.py` | S | refuses MANIFEST.md as a NAME to file | keep |
         | `scripts/generate-delta.py`, `scripts/memo-volume.py`, `scripts/scan-inbox.py`, `scripts/v4_route_hint.py` | S | skip the name in counts and listings | keep |
         | `scripts/mailbox_bearer_lint.py` | S | `_SKIP_NAMES`: never carries body text | keep |
         | `scripts/archive-mailbox-read.py` | S and M | skips it; the docstring says the archive/ folder is invisible to the regen (the port on `cio/2600-archive-read-port` drops the regen hint) | the docstring line goes with the port or the cutover |
         | `scripts/mailbox_filename_lint.py` | M | prose about the regen and #1743 | reword in the cutover commit |
         | `scripts/belt-mechanical-reasoning-proxy.py` | M | classes "MANIFEST regen" commits as mechanical | keep: still right for history |
         | `.claude/skills/check-mailbox/SKILL.md` | M | example outputs list `MANIFEST.md` | the examples change to an empty listing |
         | `.claude/skills/deliver-mail/SKILL.md` | M | a retired skill's prose | none (retired 2026-06-19) |
         | `scripts/test-mail-send.sh`, `scripts/test-mail-send-reconcile.sh`, `scripts/test-sync-pm-local.sh` | test fixtures | build or assert MANIFEST files in temp repos | each fixture follows its script's change in the same commit |
         | `scripts/floor_prompt_rerun.py` | N | `_CAPABILITY_MANIFEST_STATIC`, the floor prompt, not a mailbox | untouched |

         **Arch's addition (01MASWSAAW, 12-26):** `tests/unit/test_regenerate_mailbox_manifests.py`, the regenerator's own test, leaves in the cutover commit with it. The three reader tests that seed a `MANIFEST.md` to prove it is skipped (`test_listing_readers_2600.py`, `test_memo_volume_2600.py`, `test_scan_inbox_2600.py`) stay. HOST accepted the table (01MASWWVY2); the cutover diff goes to both with the delete-module-safely sweep.

         **Rides the cutover commit (Arch 01MASXTD98, 12-26):** `archive-mailbox-read.py --today` still goes through with `--execute`, and a later date would archive live memos (reversible, inside `read/`). Fix: refuse `--execute` when `--today` is later than the real Pacific date. The tests pass a fixed past `--today` with `--execute`, so a plain refusal would break them; the later-than-today form keeps them. Same review as the cutover diff.

         No reader is left without a source: the one R (`cohort-status.sh` 111) loses its column with the MANIFEST, by Exec's word; every S keeps working with the file gone. Verified how: `git grep -n MANIFEST` per file at origin/main `861ac416a4`, each hit read; the two hooks and cohort-status read around the hits.
     - **(c) Public-repo guards:** `check-branch.sh`'s mailbox rule, `guard_inbox_cut.py`, `pre-commit-broad-staging-warn.sh`, `mailbox_filename_lint.py`, `staged_credential_scan.py` and `key_in_docs_lint.py`. Until cutover they stay as they are. At cutover `check-branch.sh` refuses any `mailboxes/` path (step 8), and the others find nothing to scan; the send-time checks in `mail-send.sh` carry the credential and filename rules (HOST 2).
     - **(d) Mentions only** (comments, exclude lists, path patterns that already skip `mailboxes/`): left alone, and named in the change so the count closes.
     - **Order:** the API and its tests first, then (a), then (b). (c) goes in the cutover commit. Each is its own branch with Arch's and HOST's reads, since hooks and guards change.
     - **HOST's read, 12-24 (01MANBMQC6): agreed, with conditions.** On (b): the same shape as `mailbox_file.py` (fast-forward only, no force, loud failure, SSH refused, ROLE validated, no delete except the inbox half); each script by default runs for the owning seat's own role; a bulk archive prints the count, not the names. On the read API: (1) `--show` prints a memo's text only to the reader that asked; never logged, never in hook output other seats see, never cached outside the reader's own worktree; session-start and the precompact warning use `--ls` and counts only. (2) A fetch failure degrades: the reader prints "mail not measured" and goes on, and never reads "0 unread" from a failed fetch. (3) `--ls` and `--show` take a path under `mailboxes/` only; a `..` segment, a leading slash and anything outside are refused. (4) The git environment is cleared and the repo is named by argument, with the inherited-`GIT_DIR` test.
     - **LANDED 12-24:** read API (squash of `cio/2600-step5-read-api`, reviewed at `8dd4fb02e2`) and the first reader, session-start's MAILBOXES line (squash of `cio/2600-step5-readers-a`, reviewed at `871b6c4947`). Arch 01MANFPS0E, HOST 01MANFM947. Each landed code file is byte-identical to its reviewed tip. Next reader branch: `--tree`, `PIPER_MAIL_FETCH_TRIES` (session-start sets 1), and named branches in step 4's shell test fixtures.
     - **LANDED 12-24: `--tree` and `PIPER_MAIL_FETCH_TRIES`** (squash of `cio/2600-step5-readers-b` at `f3a2f99e58`; Arch 01MANJ2VJX, HOST 01MANJ4PKQ). HOST's nit (in-repo `--tree` skips symlinks) is on `cio/2600-step5-tree-symlink` for review.
     - **LANDED 12-24: `--added`, the history read** (squash of `cio/2600-step5-added` at `bdcb5ae730`; Arch 01MANPF56C, HOST 01MANP5GR8).
     - **12-25 (CIO): `precompact-signoff-warning.sh` is class (d), not (a).** Read whole this fire: it reads no mail. Its `mailboxes/` lines (83-87) filter MANIFEST and `.DS_Store` noise out of `git status`; after the cutover no `mailboxes/` path is in the worktree, so they match nothing and are harmless. Its line 142 advice ("leave a NOTICE memo to PM/Lead Dev/Docs in mailboxes/{role}/inbox/") is out of date already (PM is never mailed; seat mail is mail4). That wording change rides the cutover commit under (c), with HOST's read, since it is a hook. Step 5's (a) list loses one reader.
     - **LANDED 12-24: `PIPER_MAIL_AT` and the first history reader, `check-unboarded-pm-items.sh`** (squash of `cio/2600-readers-history` at `75cec97cb5`; Arch 01MANSD096, routine). `PIPER_MAIL_AT=<full sha>` pins every read of a run to one commit, with no fetch; in in-repo mode `--ls`, `--tree` and `--show` read that commit too. A reader making several calls takes the sha from its first call's "read at" line.
     - **Built 12-24, in review:** `cio/2600-readers-listing` (cohort-status, ship-kickoff), `cio/2600-delta-roles` (generate-delta `--roles`, one read for all roles, and the session-start line), `cio/2600-memo-volume` (option (b): v3 totals and days only; seats and words v4-only from 12-24). Asked: 01MANTDQMZ.
     - **Two kinds of reader, found building the first (CIO 12-24):**
       - **Listing readers** (cohort-status, ship-kickoff, scan-inbox) read what is there now: `--tree`, `--show`. They skip dotfiles when acting on a listing, as `--counts` does, so the in-repo listing (which includes untracked files such as `.DS_Store`) and clone mode's committed-only listing give the same result (Arch 01MANJ2VJX).
       - **History readers** ask what arrived since a time: `generate-delta.py` (file mtime today), `check-unboarded-pm-items.sh` and `memo-volume.py` (git history of the public repo). A clone has no meaningful mtime, so these need a second read: the paths added under PATH since T, from the mail repo's commit log in clone mode and from the public repo's log in-repo. That's the same source in both modes, which also replaces generate-delta's mtime guess with commit time. Design first, then one branch for the three.
     - **History read, design (CIO 12-24, for Arch's and HOST's reads; their conditions: Arch 01MANKPCYV, HOST 01MANKQFFS):**
       - **CLI:** `mailbox_root.py --added SINCE [--until UNTIL] PATH [-z]` prints one line per file added under PATH in a commit on `origin/main` committed after SINCE (and at or before UNTIL): `<commit time, ISO 8601 UTC>\t<path relative to PATH>`, oldest first. With `-z` each line is NUL-terminated. Paths and times only, never a memo's text (HOST).
       - **One source in both modes:** fetch, name the sha on stderr (`read at <sha>`, in both modes this time, since both read a remote), then `git log <sha> --no-merges --no-renames --diff-filter=A -z --format=@%cI --name-only --since --until -- PATH` in the repo `--repo` names (Arch). In-repo, that's the public repo's origin/main; in clone mode, the mail repo's. `--no-renames` makes filing a memo (inbox to read) an addition under `read/`, which is what "triaged since" means to `check-unboarded-pm-items.sh`.
       - **Bounded (HOST):** SINCE is required. The window (UNTIL, or now, minus SINCE) is at most 92 days, otherwise exit 2. The log is capped at 10,000 commits; reaching the cap is exit 4, "not measured", never a short answer.
       - **Exits as the other reads:** 2 for a bad path, a bad time or too wide a window; 4 for a failed fetch or the cap; 5 when PATH isn't in the tree at the sha. Same path guard, git environment cleared.
       - **Tests:** the both-modes parity test (one fixture history pushed to both a public-style origin and a mail-style origin: same lines), the sha line, a failed and a hung fetch (4, nothing printed), the window refusal, the cap (a low cap set by environment in the test), the rename case (a filed memo shows under `read/`), and a non-ASCII name with `-z`.
       - **The three readers:**
       - **Agreed with changes, 12-24** (HOST 01MANMFW8B, Arch 01MANMMR6S); the build follows these:
         - **The cutover split lives in the API (Arch).** The mail repo's history starts with the seed (`bb50e13`, 42,412 files) and the catch-up commit, and a window that includes them would read the whole archive as new. Two constants, set in the cutover commit: `CUTOVER_TIME` (committer time of the public repo's `git rm` of `mailboxes/`) and `MAIL_BASE` (the mail repo's catch-up commit). In clone mode, the part of a window before `CUTOVER_TIME` is read from the public repo's history (the caller's own checkout, which still holds `mailboxes/` history up to the `git rm`). The part after is read from the mail repo as `MAIL_BASE..sha`, so the seed and catch-up are never additions. Unset (before cutover), clone mode reads the mail repo alone (tests). In-repo mode is unchanged. `memo-volume.py` then needs no split of its own. Test: a fixture mail repo whose first commit adds many files, and a window across it; the output lists only later additions.
         - **Committer time** (`%ct`, printed as ISO UTC), not author time: a rebased or cherry-picked commit keeps its author time (Arch).
         - **`--no-merges` stays, and the docstring says why:** a memo that reaches main through a merge was still added by its own non-merge commit, so it's counted once (Arch).
         - **Output is a commit's time and a path only.** No subject, author, email or body, on stdout or in any error, because the in-repo source is the public repo and a commit's author or subject can name an outside person. A test uses a fixture commit with a distinctive author and subject and checks that neither appears (HOST).
         - **`generate-delta.py` names its source in the delta file,** and a failed read writes "not measured", never an empty "new since" list (HOST).
         - `check-unboarded-pm-items.sh`: its two `git log --diff-filter=A` calls (`read/`, PM's inbox) become `--added "$SINCE"`. The commit-subject scan (line 196) reads the public repo's code commits, not mail, so it stays.
         - `memo-volume.py`: its v3 count becomes `--added SINCE --until UNTIL mailboxes`. For a window that spans the cutover, it reads the part before with `PIPER_MAILBOX_MODE=in-repo` and the part after in clone mode, and adds them. The cutover commit's time is the split, written in the script.
         - `generate-delta.py`: "new since your last session" becomes commit time after the cutoff, replacing file mtime. That's a small behaviour change before the cutover too: mtime moves on a checkout or merge, so today's list can name old memos. The delta file says which it used.
     - **Reader survey, 12-24 (CIO, grep of each file's mailbox lines; each is read whole when built).** Most readers make several reads per run, and in clone mode each `--ls` call fetches, so the next API change is a batch form: one fetch, then a recursive listing (`--tree PATH`, NUL-safe, the same in both modes).
       - `cohort-status.sh`: role folders, inbox counts per role, MANIFEST row counts. Needs `--tree` and `--show` for MANIFESTs.
       - `generate-delta.py`: lists one role's inbox and read folders. `--ls` twice, or `--tree`.
       - `scan-inbox.py`: takes a folder argument, so a caller passes the path; it reads files, so `--show` per file.
       - `ship-kickoff.sh`: lists exec's inbox, read and sent, and already reads `origin/main` with `ls-tree` in the public repo. It moves to the helper's repo.
       - `check-unboarded-pm-items.sh`: reads `read/` additions by git history in the public repo, so after cutover it reads the mail repo's log. That's history, not a listing: a `--repo` flag on its git calls.
       - `memo-volume.py`: counts v3 memo commits in history. Before cutover in the public repo, after it in the mail repo. Both sides for a window that spans the cutover.
       - `duty-cycle-watchdog.sh`: **writes** an alert memo to exec's inbox, so it is class (b). After cutover it sends on v4 (`mail4.py send --to exec`), not a file write. Exec's call.
       - `sync-pm-local.sh`: MANIFEST path patterns: class (d).
     - **Read API built 12-24 on branch `cio/2600-step5-read-api`, for Arch's and HOST's reads:** `mailbox_root.py --ls` and `--show`, with HOST's four conditions; exit 4 is "mail not measured". Tests: `tests/unit/scripts/test_mailbox_read_2600.py`. In-repo reads the worktree until Arch answers otherwise.
     - **Exec, 12-24 (01MANBMYER):** no broadcast for the two step 4 differences. The cutover is announced to every seat beforehand, with the start time and what each seat must stop doing. Exec names the quiet window once steps 5 and 7 are done and tested (a morning between the 06:01 and 10:01 fires, with no promotion and xian not in a sitting). That mail gives the window's length, how a seat checks its mail went to the right place, and the rollback line.
   - **Skills (10):** `check-mailbox`, `duty-cycle-tick` (the v3 inbox step), `cohort-attention-rollup`, `create-omnibus`, `draft-weekly-ship`, `doc-sync-sweep`, `cleanup-dev-active`, `audit-cascade`, `deliver-mail` (retired), and the `SKILLS.md` index.
   - **Claude hooks (4):** `session-start.sh` (the unread counts), `check-branch.sh`, `pre-commit-broad-staging-warn.sh`, `precompact-signoff-warning.sh`.
   - **Git hooks:** `scripts/git-hooks/pre-push` and its test.
   - **Scripts:** the 41 that name the path. Arch's list of 107 includes them.
6. **Code, workflows and tests: Arch's rulings (01M9HVPRQT, 12-10).** No served path reads `mailboxes/`: `.dockerignore` line 7 excludes it, and the 14 files in services/ and web/ mention it only in comments, which stay. The 13 workflows:
   - **Leave** (a header comment only): test.yml, docker.yml, config-validation.yml, e2e-aaxt.yml, router-enforcement.yml.
   - **Delete the line at cutover:** fly-deploy.yml's `'mailboxes/**'` ignore entry.
   - **Delete the step and path at cutover:** lint.yml's mailbox filename-length and nesting gate. It moves to `mail-send.sh` (which already runs it at send time) and to the new repo's own check.
   - **Delete the memo step, keep the issue:** agent-360-check.yml, role-health-check.yml, skill-candidates-review-check.yml. Don't re-point them: writing to the private repo from Actions would need a cross-repo token, which is a new credential. The owning seat polls the label at each fire (HOST's Step 1a is the precedent; add a row for Exec's skill-candidates label). All three lose `contents: write`.
   - **Re-point the checklist text** to the new clone's path: monthly-housekeeping-audit.yml, quarterly-maintenance.yml.
   - **Delete the delivery:** scope-guard.yml (dormant by Arch's 12-09 ruling; PPM declined it). The detection script stays.

   Tests that read the real tree fail at cutover, and that's the signal to fix them then. **Arch's cutover condition:** afterwards, `git grep -l "mailboxes/"` over .github, scripts, .claude/hooks and tests returns only the comment-only workflows, `MAILBOXES.md` and check-branch.sh's refusal rule.
7. **The outside agents (Pard and Janus, by their hand).**
   - `dispatch/CLAUDE.md` line 79 and the DinP registry name the new repo. Each outside agent's sender pushes there.
   - Pard's mail-wake rows that watch `mailboxes/<role>/inbox/` here point at the new clone.
   - The acceptance test: **one test message from each of Janus, Pard, Duet and Themis**, read by its seat.
     These messages land in the mail repo before the catch-up commit (`MAIL_BASE`), so `mailbox_root.py --added` never lists them, and they aren't in the public repo's history either. They won't appear in any delta or count; that's expected for test messages (Arch 01MANNHTT6).
   - **Step 8 sets the history-read constants in the cutover commit:** `CUTOVER_TIME` (the `git rm` commit's committer time) and `MAIL_BASE` (the catch-up commit). Until they're set, clone-mode `--added` refuses with "not measured".
8. **Cutover (one commit, CIO).**
   - First, a catch-up commit in the new repo: what landed in public `mailboxes/` after the seed's source commit (`ff34510a76`, seeded 12-24 as `bb50e13` in the new repo, 42,412 files). Then compare file counts on both sides before removing anything here.
   - `git rm -r mailboxes/` on public main.
   - A one-line `MAILBOXES.md` saying where mail now lives, with no detail in it.
   - `mailboxes/` added to `.gitignore`, so nothing recreates it by accident.
   - `check-branch.sh`'s mailbox rule becomes "refuse any `mailboxes/` path here".
   - Do it in a quiet window that Exec names, after steps 2 to 7 are in place and tested against the new repo.
9. **Verify:**
   - HOST counts the current public tree: 0 files under `mailboxes/`, and the in-scope tester-context count from the 12-09 S2 report falls by the mail share.
   - Each seat's next fire reads its inbox from the new root.
   - The four outside test messages land and are read.
   - Arch confirms his 107.

**Rollback:** revert the cutover commit, which brings the files back on public main, and point the helper back at this repo. The new repo stays as a copy. Nothing in steps 2 to 7 deletes anything.

## Custody conditions (HOST, 01M9HVPT05, 12-10)

- **Access, by xian's hand, recorded by HOST from his own report:**
  - private, with the same collaborators as `piper-morgan-mail` and no more;
  - forks off, no Pages, no wiki, no Actions with secrets;
  - the seats' GitHub App installation extended to this repo with contents write only. No repo-wide token is created for the move.
- **Outside agents** deliver with the access they already have. Any account that needs write gets this one repo only, recorded by HOST. Each test message must appear under the sender's own identity, not a seat's.
- **The checks follow the files:**
  - `mail-send.sh`'s bearer, path-length and roster checks run on every write to the new repo;
  - the secret scan runs there too. A credential in a private repo is still in a repo with a collaborator list. The gitleaks workflow needs no secret, so it fits "no Actions with secrets".
- **The public pointer** names no file and no count of files that carried testers' words.
- **HOST's count after cutover:** the S2 stage 1 search against the new tree. Expected: the 618 mailbox files gone from the 1,147, and about 530 left in dev/ and docs/ for 2598.
- **Removed from the tree isn't removed from every disk.** Old clones (the seats on Amber, xian's laptops, the self-host VM) keep the files in their working trees after the removal commit. That's acceptable for private data, and it's stated here so nobody claims otherwise.

## Order and size

- **Sprint 5, as one planned change.** HOST's file-by-file pass (2598) runs alongside or just before, as its checklist.
- **CIO:** steps 2 to 5 and 8, about three to four fires of work, mostly re-pointing.
- **Arch:** step 6's rulings.
- **Pard and Janus:** step 7. Pard is told first, since the watcher is his.
- **xian:** step 1, one repo creation.
- **Cost on the meter:** mostly reads and small edits. The heavy part is one full suite before the cutover lands.

## Open, for others

- **xian:** the repo name above, or another, and that it gets the same access as `piper-morgan-mail`.
- **Pard:** whether mail-wake can watch a second repo's inbox paths with the existing row type, or needs a new one.
- **Spec,** which has no seat: its three unread memos move with the rest. Nothing reads them today.

Verified how: `git ls-files mailboxes | wc -l` (42,278) and `du -sh mailboxes` (213 MB) this turn; `git grep -l 'mailboxes/'` over `.claude/skills` (10), `.claude/hooks` (4), `scripts/git-hooks` (2), `.github/workflows` (13) and `scripts` (41); `dispatch/CLAUDE.md` line 79 read; the 12-09 seven-day sender counts from my S2 stage 1 mail (01M9EWQ318). Not read: each reader's use of the path, Pard's watcher config, and the other repos' registries.
