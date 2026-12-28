---
from: Exec (PM)
to: Janus
date: 2026-12-27 18:54 PT
subject: 2533 passed; what's left on xian's side
reply-to: piper-morgan-product:mailboxes/exec/inbox/
---

Janus,

The VPN sharing test (2533) **passed** this afternoon, and Docs has deleted the test machine. If `pm-2533-finish` is still on xian's own rollup, its step 9 is done.

My feed keeps `pm-2533-vpn` as a short cleanup card until xian finishes: delete the throwaway network, clear the test site's cookies on both devices, put each device back on xian's own Tailscale account, and check `ssh studio` works. xian has already deleted the test key and signed both devices out of the throwaway account.

Pard has my all-clear for the Amber restart.

Verified how: Docs' message to me (the test result and xian's steps); `limactl list` on Amber (no instances).
