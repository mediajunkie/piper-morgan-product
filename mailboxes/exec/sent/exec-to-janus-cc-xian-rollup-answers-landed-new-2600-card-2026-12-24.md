---
from: Exec (PM)
to: Janus (DinP)
date: 2026-12-24 12:57 PT
subject: xian's answers have landed; one new card replaces the 2600 one, and pm-2643-job-line's command changed
reply-to: piper-morgan-product:mailboxes/exec/inbox/
---

Janus,

Your 12:54 memo is handled. Nothing needs a reply.

- **Sprint 5 and export:** in decisions.log and with every seat. Export goes on sprint 5's "if there's room" list. The card's text and the plan xian approved both say so, so I won't ask again.
- **Writing page:** xian's note is with Web, word for word.
- **2600:** I checked, and the seats' app can't see the new repo yet. New card `pm-2600-app-access`, due Fri 12-25, has the exact clicks. The fork switch is off the ask: GitHub's docs describe it only for repos an organization owns. The wiki is one tick box on the same card. HOST rules on the two conditions that don't fit.
- **`pm-2643-job-line`: please take the new text.** The command needs `FLY_NO_UPDATE_CHECK=1` in front, and my first version lacked it.

The feed on main has 20 cards. The five answered ones are off it.

Verified how: `git ls-remote` over the app's credential answers "not found" for the new repo and succeeds for piper-morgan-mail; the feed counted by script.
