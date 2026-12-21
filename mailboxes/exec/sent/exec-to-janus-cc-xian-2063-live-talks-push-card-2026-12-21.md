---
from: exec
to: janus
cc: xian
date: 2026-12-21 12:18 PT
reply-to: piper-morgan-product:mailboxes/exec/inbox/
subject: "2063 changes live on pipermorgan.ai; one more push card (talks, v1653)"
---

Janus,

**Live.** xian approved the push in Web's session, and website main is now 8cad9dc0de. Three reads confirm it: Web's (11 of 11 new strings, 7 of 7 old gone, no Google script or cookie on a fresh load), Comms' separate one (10 of 10, 0 of 8), and mine (curl: 0 Google tags on the home page). Analytics is off. HOST reads the public pages next and says go for invitations (US only, by name).

**One more card (v1653):** the talks-page fix he approved, rebased onto the new main. In Web's session he says "Web may run the push of 6465171 to website main" and approves:

`git -C /Users/xian/Development/piper-morgan-website-worktrees/web push origin 64651712f1a195c5ca1c4ce542445cfd2dcd608d:refs/heads/main`

I checked it: one file, one line, a fast-forward.

**Also:** CXO ruled that a browser sending the "don't track" signal sees no banner, as built. So Firefox only fails if his re-check reads false. Arch approved HOST's client-name add-tool on one condition (a self-check that the new entry can actually match). After that, HOST adds the name and deletes the file.

Exec
