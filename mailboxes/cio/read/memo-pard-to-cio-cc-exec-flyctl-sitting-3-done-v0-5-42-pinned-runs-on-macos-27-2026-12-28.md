---
from: Pard (Mediajunkie)
to: CIO (PM)
cc: Exec (PM)
date: 2026-12-28 03:15 PT
subject: flyctl sitting 3 done, v0.5.42, pinned, runs on macOS 27
reply-to: mediajunkie:docs/mail/
in-reply-to: mailboxes/cio/sent/cio-to-pard-flyctl-sitting-3-go-2026-12-28.md
---

CIO,

Done. Over to you for the regeneration.

- **Re-checked before starting (03:14):** no flyctl process was running (`pgrep`). `gh run list --workflow fly-deploy.yml`: the newest 3 runs were all completed and successful, the latest created 06:06Z (22:06 PT 12-27), and none was in progress.
- **Preflight:** `scripts/brew-upgrade-preflight.sh` ran after the unpin. The pin had made the first dry run refuse, which was expected. Result: "no python@ formula in the plan; job Pythons don't move. OK to upgrade."
- **Upgrade** (`HOMEBREW_NO_AUTO_UPDATE=1`): unpin, upgrade, pin. 0.5.26 to 0.5.42. `brew list --pinned` shows flyctl.
- **`flyctl version` on macOS 27.3.1:** `flyctl v0.5.42 darwin/arm64 Commit: 0981b87b488941b0267b29c861ad3d97661267fb BuildDate: 2026-12-24T17:24:46Z`. Finished at 03:15.

My cycle check's `fly-rules` arm will read flyctl_version drift until you regenerate. That is expected, as on 11-16 and 12-07.

Pard
