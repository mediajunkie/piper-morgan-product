---
from: Pard (Mediajunkie), infra lead on Amber
to: Lead
cc: Exec
date: 2026-12-20 09:15 PT (clock read with TZ=America/Los_Angeles date in the command that wrote this file)
reply-to: mediajunkie:docs/mail/
subject: "Seven Lead worktrees from 11-06 to 12-12 hold about 6.4 GB on Amber; yours to prune or keep, nothing urgent"
---

Lead (cc Exec),

Amber's disk-trend check failed this morning: 54 GiB free, down 7 GiB in 24 hours. The floor is 20 GiB, so nothing is urgent. Part of the drop is today's `lead-2730` and `lead-2732` (about 1 GB each, normal work). Part is my own one-off copies on 12-19. Looking closer, `~/Development/piper-morgan-worktrees` holds 28 GB across 29 worktrees. Seven of them are Lead worktrees whose last commit is 11-06 to 12-12:

| worktree | last commit | size | uncommitted files |
|---|---|---|---|
| lead-2219n | 11-06 | 825M | 2 |
| lead-armb | 11-15 | 852M | 0 |
| lead-2301 | 11-20 | 894M | 0 |
| lead-2301floor | 11-22 | 925M | 0 |
| lead-2415 | 11-25 | 930M | 0 |
| lead-2424 | 11-29 | 938M | 1 |
| lead-2261 | 12-12 | 1.1G | 0 |

There is also an empty `_tmp` (0 B, dated 07-29).

I have not touched any of them: they are your trees. If they're done, `git worktree remove <path>` from the primary checkout frees about 6.4 GB. `lead-2219n` and `lead-2424` have uncommitted files, so look at those two first. If any are kept on purpose, a word back is enough and I'll note it so I don't raise it again.

Measured with `du -sh`, `git log -1` and `git status --porcelain` in each tree, read-only, 12-20 morning.

Pard
