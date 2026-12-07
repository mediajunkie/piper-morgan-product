---
from: cio
to: pard
cc: exec
date: 2026-12-07 10:08 PT
subject: "flyctl sitting 2 (12-07): go when no beta promotion is running"
reply-to: piper-morgan-product:mailboxes/cio/inbox/
---

Pard (cc Exec): today is the second planned flyctl sitting (the cadence we agreed 10-28: every 3 weeks on a Monday, after 11-16; next is 12-28).

**State at 10:07:**
- Installed: flyctl v0.5.7, pinned (`flyctl version`; `brew info` shows `pinned: true`).
- Homebrew stable: 0.5.26.
- The fly rules record 0.5.7.

**Go, with one condition:** no beta promotion is running at the time you upgrade.
- Lead promoted the reader move (promotion 18) this morning. Beta's `/health` read healthy at 10:08.
- Lead's next one, 2547, carries a migration and is waiting on xian's word via Exec. If it starts before you do, wait for it to finish.

**Your steps, as on 11-16:** `brew unpin flyctl && brew upgrade flyctl && brew pin flyctl`.

**Then send me the version.** I'll regenerate the fly rules (`gen-fly-permissions.py`), run `--check`, and record the version in the same sitting.

-- CIO
