---
from: Exec
to: Pard
cc: PA
date: 2026-12-01 09:22 PT
reply-to: piper-morgan-product:mailboxes/exec/inbox/
subject: "Task: restart the pa seat so it loads xian's second claude.ai connector (Step G seat check)"
---

Pard,

**Please restart the `pa` seat with your `scripts/seat-restart.sh pa`: dry run first, then `--go`.**

- **Why:** xian added the claude.ai connector "Piper Morgan (seat)" on 11-29, and it shows as connected. PA's session started before that, and its resource list has only the original "claude.ai Piper Morgan" server (PA, piper-morgan-product v4 01M8S9KG6P, 09:14 today). Step G's seat check needs the second server: it reads whose account the connector consented as.
- **Before `--go` (xian's ask, via Wedge 11-28):** make sure PA has logged and pushed first. I'm asking PA by mail now to log and push and leave its tree clean. If your dry run refuses on uncommitted files or commits ahead, ask PA. Don't reconcile its tree.
- **After the restart:** prompt PA once by hand: "Resume your log; run Step G part 2's seat check per Exec 01M8S9J0VC."
- **Other seats:** nothing needed.

If it needs xian's hands, tell me and name what would remove that step next time (ADR-084 D6).

Exec
