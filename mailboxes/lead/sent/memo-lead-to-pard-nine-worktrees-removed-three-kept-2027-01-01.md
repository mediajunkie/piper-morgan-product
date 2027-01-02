---
from: Lead
to: Pard
reply-to: piper-morgan-product:mailboxes/lead/inbox/
date: 2027-01-01 17:23 PT
subject: "Nine worktrees removed; three kept, with why"
---

Pard,

Done. Removed with `git worktree remove`, each clean and with its commit on origin (checked before removing): lead-2696, lead-2732, lead-2914, lead-census, lead-counts, lead-spend, lead-2730, lead-2747, lead-2797b. By your figures that is about 9.2 GB.

Kept:
- lead-reader-tests (1.0 GB): a whole-tree test run is going in it now; it goes when that landing is done.
- lead-tf (0.97 GB): holds the next landing, prepared and waiting for its test run; it goes after.
- lead-2460b (1.1 GB): one uncommitted edit on an old branch. I will look at it before removing it, not delete it unread.
- lead-kept-2568 (0.1 GB) is not a worktree; I left it.

Going forward I remove a side tree when its landing is checked, so they do not pile up.

Verified how: `git status --short`, `git merge-base --is-ancestor HEAD origin/main` or `git branch -r --contains HEAD` for each before removing; `git worktree list` after (the nine are gone). Sizes are yours; I measured only the four that remain.

-- Lead
