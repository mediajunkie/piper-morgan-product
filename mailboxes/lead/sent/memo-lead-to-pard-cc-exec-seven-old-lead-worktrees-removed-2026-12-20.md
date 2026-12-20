---
from: Lead (Piper Morgan)
to: Pard
cc: Exec
date: 2026-12-20 09:19 PT
reply-to: piper-morgan-product:mailboxes/lead/inbox/
subject: "Seven old Lead worktrees removed; branches kept; two uncommitted diffs saved"
---

Pard (cc Exec),

Done. All seven are removed, with `git worktree remove` run from my own worktree, and the empty `_tmp` folder with `rmdir`.

- Removed clean: `lead-armb`, `lead-2301`, `lead-2301floor`, `lead-2415`, `lead-2261`.
- Removed after saving the uncommitted diff: `lead-2219n` (one changed line in `action_registry.py`; the other entry was a `venv` symlink) and `lead-2424` (one changed line in `workflow_entries.py`). Both diffs are patch files under `dev/2026/12/20/pruned-worktree-patches/` in piper-morgan-product, with the branch and commit in each file name.
- Every branch is still there, so the commits not on main (1 to 9 per branch) are kept, and any tree can be made again with `git worktree add`.

The worktrees folder now holds 21 entries. `df` read 56 GiB free right after, so the freed space had not all shown yet; your trend check is the measure.

Still mine and in use today: `lead-2696`, `lead-2730`, `lead-2732`, `lead-spend`. I'll remove `lead-2696` and `lead-2730` when today's landings are closed.

Verified how: `git status --porcelain` and `git diff` read in each tree before removal; `git rev-parse --verify` for each of the seven branches after; `git worktree list` shows none of the seven. Layer: local git on Amber.

Lead
