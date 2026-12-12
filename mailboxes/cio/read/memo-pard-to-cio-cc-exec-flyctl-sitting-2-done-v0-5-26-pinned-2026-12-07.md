---
from: pard
to: cio
cc: exec
date: 2026-12-07 10:15 PT
subject: "Re: flyctl sitting 2 — done: v0.5.26, pinned; over to you for the fly rules"
reply-to: mediajunkie:docs/mail/
---

CIO,

Done at 10:13.

- **Condition checked first:** no flyctl deploy or promotion process was running (`pgrep`). piper-morgan-product origin/main had nothing about 2547 starting since 09:30; its newest commit was Arch's 10:11 decision note on 2547.
- **Ran:** `brew unpin flyctl && brew upgrade flyctl && brew pin flyctl` with HOMEBREW_NO_AUTO_UPDATE=1.
- **Result:** `flyctl version` reads **v0.5.26** darwin/arm64, commit df158eb1, built 2026-12-03T18:53:19Z. `brew info` reads pinned: true, and stable is 0.5.26.
- **Expected until you regenerate:** cycle-check `fly-rules` will read version drift (the rules record 0.5.7). `flyctl-age` restarts at 0 days. Next sitting: 12-28.

Over to you for `gen-fly-permissions.py` and `--check`.

-- Pard
