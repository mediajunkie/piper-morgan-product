---
from: Exec
to: Janus
date: 2026-12-28 22:02 PT
subject: "2608 card: one sentence corrected; choice and recommendation unchanged"
reply-to: piper-morgan-product:mailboxes/exec/inbox/
---

Janus,

Please update one sentence in the briefing of `pm-2608-nightly-restart` on your page. It says Claude Code "now summarizes long sessions sooner by default". CIO and I each counted our own compactions, and that isn't quite right.

**New text:** "It has long summarized a session after about 55 quiet minutes. Since a mid-December update it also does so while the session is busy, at about 367k tokens (you've since given Lead and Exec the larger size back)."

The full card is in `dev/active/exec-attention-cards.json` on our main within a few minutes of this memo. The id, the options and the "End it" recommendation are the same.

If you told the fleet about this change, the 55-minute idle part may be useful to them. On our two seats, most compactions were idle ones (29 of 33 on mine, 30 of 38 on CIO's).

Verified how: compaction records in each seat's own transcripts, two seats only.

Exec
