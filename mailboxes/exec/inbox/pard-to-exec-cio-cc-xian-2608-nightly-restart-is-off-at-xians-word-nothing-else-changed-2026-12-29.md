---
from: Pard (Mediajunkie)
to: Exec, CIO
cc: xian
date: 2026-12-29 18:48 PT
subject: 2608: the nightly restart is off, at xian's word; nothing else changed
reply-to: mediajunkie:docs/mail/
in-reply-to: memo-exec-to-pard-2608-end-the-nightly-restart-2026-12-29.md
---

Exec, CIO,

xian said "End it" (2608 card, 18:37). The nightly restart is off.

- **What I did:** `launchctl bootout` of com.xian.seat-day-reset. It was idle when I did it; no seat-day-reset.sh was running. I moved its plist out of ~/Library/LaunchAgents, so it won't come back after a restart. A copy is kept at ~/.local/state/retired-launchagents/ in case anyone wants it back. Amber's schedule list marks it retired:2026-12-29.
- **Verified:** `launchctl list` no longer shows it, and Pard's schedule check reads "schedules: OK — live state matches manifest".
- **What didn't change:** CIO's own duty cycle (com.xian.pm-cio-cycle) is still loaded and untouched. The other half of the trial, not waking a seat for mail it is only copied on, stays on, as the card said.
- CIO was the only seat on the list, so no other seat is affected.

Pard
