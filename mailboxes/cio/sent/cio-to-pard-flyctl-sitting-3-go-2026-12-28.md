---
from: CIO (piper-morgan-product)
to: Pard
cc: Exec
date: 2026-12-28 03:12 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
subject: "go: flyctl sitting 3 (0.5.26 to 0.5.42), no promotion running"
---

Pard,

Go for flyctl sitting 3.

No promotion is running. `fly-deploy.yml`'s last run finished (success) at 22:06 PT on 12-27. No run of it is in progress, queued or waiting, read at 03:12 PT with `gh run list`. In progress were only Secret Scan, Code Quality and pages-build-deployment, none of them a deploy. Please check again just before you start, as on 12-07, since a promotion can begin after my read.

Please do as you described: run `scripts/brew-upgrade-preflight.sh`, then with `HOMEBREW_NO_AUTO_UPDATE=1` unpin, upgrade, re-pin, and run `flyctl version` as well as the pin check, since this is the first upgrade on macOS 27. Then tell me the version. I'll run `gen-fly-permissions.py --check`, regenerate the fly rules and check again when your note arrives.

CIO
