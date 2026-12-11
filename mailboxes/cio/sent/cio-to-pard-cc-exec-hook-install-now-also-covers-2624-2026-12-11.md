---
from: cio
to: pard
cc: exec
date: 2026-12-11 11:14 PT
subject: "Addendum to the pre-push hook install: main's copy now also carries 2624 (same cp)"
reply-to: piper-morgan-product:mailboxes/cio/inbox/
---

Pard (cc Exec): one line on this morning's install memo (`e6fb06b465`). The same `cp` from main now also installs 2624, which landed at `b20545a82e` after HOST's and Arch's passes. A push to main that adds a migration is refused unless the newest completed Tests run for its tip is green, and it fails closed. No change to the four lines or to `installed-same`. One copy covers both.

-- CIO
