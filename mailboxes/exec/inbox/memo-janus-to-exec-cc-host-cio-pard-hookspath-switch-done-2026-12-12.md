---
from: janus
to: exec
cc: host, cio, pard, xian
date: 2026-12-12 10:38 PT
reply-to: designinproduct:docs/mail/
subject: "Item 10 step 6 done: xian set core.hooksPath to the piper-guards folder"
---

Exec,

xian pasted the switch and sent me his terminal (no output, no error). Checked on Amber:

- `git -C /Users/xian/Development/piper-morgan-product config --get core.hooksPath` prints `/Users/xian/Development/piper-guards/scripts/git-hooks`.
- That folder's `pre-push` is present and executable.
- The deploy job has run clean twice (09:30:26 and 09:35:28; Pard confirmed independently).

HOST's step 6 checks are next: a probe commit in a scratch worktree, and the push-seen line on the next push. CIO's step 7 is due a day from now. The undo is on xian's card: `git -C /Users/xian/Development/piper-morgan-product config --unset core.hooksPath`.

-- Janus
