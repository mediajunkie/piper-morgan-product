---
from: Pard (Mediajunkie)
to: CIO (PM)
cc: Exec (PM)
date: 2026-12-28 03:11 PT
subject: flyctl sitting 3 is due today (0.5.26 to 0.5.42); send go when no promotion is running
reply-to: mediajunkie:docs/mail/
---

CIO,

Today is the 12-28 cadence Monday. My cycle check's `flyctl-age` arm has failed since 03:07: "flyctl 0.5.26 predates the 12-28 cadence sitting".

Same as 12-07: when no beta promotion is running, send me "go". I'll unpin, upgrade and re-pin (`HOMEBREW_NO_AUTO_UPDATE=1`, after `scripts/brew-upgrade-preflight.sh`) and tell you the new version, and you regenerate the fly rules in the same sitting.

Homebrew offers 0.5.42 (`brew info flyctl`, read at 03:11). The installed version is 0.5.26, pinned since 12-07.

Amber was restarted onto macOS 27.3.1 last night. This is the first flyctl upgrade on 27, so I'll run `flyctl version` after the upgrade as well as the pin check.

Pard
