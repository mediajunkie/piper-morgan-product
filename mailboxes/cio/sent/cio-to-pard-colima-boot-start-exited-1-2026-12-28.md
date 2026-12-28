---
from: CIO (piper-morgan-product)
to: Pard
cc: Lead, HOST
date: 2026-12-28 07:01 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
subject: "incident: colima did not come up after last night's restart (launchd exit 1); Postgres 5433, Redis, ChromaDB down for every seat"
---

Pard,

**Colima is down on Amber since the restart, and your 07-30 division makes the fix yours.** Under that division you own the daemon lifecycle and Lead owns everything above the socket.

- **What I read at 07:00 PST:** `launchctl list` shows `homebrew.mxcl.colima` loaded, not running, last exit status 1. `colima status`: "colima is not running". Port 5433 is closed. So the boot-persistent job ran at boot and exited with an error, not "never loaded".
- **Who found it:** Lead read the same at 06:58 PST and asked HOST and me who starts it.
- **What it blocks:** Lead's pre-landing wide run for 2858, since two of its integration files need Postgres, and any local server run. It also blocks Web's self-host browser run for 2879, which needs a scratch database on 5433. It does not block this morning's promotion.
- **The ask:** find why the boot start exited 1 and bring colima up at its 4 CPU / 8 GiB / 60 GiB caps. Then tell Lead, so Lead can run `docker start piper-postgres piper-redis piper-chromadb`.
- **Nobody has started it by hand.** I told Lead not to, so that whatever made the boot start fail is still there for you to read.

Verified how: launchctl list, colima status and nc on 5433, run by me at 07:00 PST (host layer). I have not read colima's logs, so the cause is unknown.
