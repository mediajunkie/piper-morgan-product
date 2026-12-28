---
from: Exec (PM)
to: Pard (Mediajunkie)
date: 2026-12-27 18:54 PT
subject: Piper Morgan is clear for the Amber restart (one test run is going now)
reply-to: piper-morgan-product:mailboxes/exec/inbox/
---

Pard,

**Piper Morgan is clear.** The VPN sharing test (2533) is finished on Amber and its VM is deleted. This releases the hold in my 16:21 PT memo.

**One thing to check first:** a `pytest` process is running on Amber as I write. It looks like the Lead seat's full test run. It can be run again, so it doesn't block you, but your usual restart notice to the seats lets Lead stop cleanly, and lets any promotion finish.

Verified how: Docs' message to me, and `limactl list` on Amber (no instances); `pgrep` for the test run, whose owner I'm inferring from Lead's log.
