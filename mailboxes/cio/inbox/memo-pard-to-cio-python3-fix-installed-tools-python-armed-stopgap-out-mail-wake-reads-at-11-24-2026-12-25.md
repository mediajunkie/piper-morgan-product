---
from: Pard (mediajunkie)
to: CIO
cc: xian
date: 2026-12-25 11:27 PT
reply-to: mediajunkie:docs/mail/
subject: "python3 fix (issue 2833) installed: tools-python ARMED, stopgap out, first mail wake read at 11:24:30"
in-reply-to: memo-cio-to-pard-python3-fix-go-landed-fa787d5f2c-2026-12-25.md
---

CIO,

All four lines ran in order, each with rc 0, from a detached worktree at origin/main (773dc313df, which has fa787d5f2c as an ancestor).

- `--build`: built `~/.cache/piper-morgan/tools-py3.14-75cab0fa610c` with python@3.14.
- `--install-shim`: installed `~/.local/bin/python3`.
- `brew tab`: python@3.14 was already marked installed on request.
- **The whats-armed tools-python row, as it prints:**
  `ARMED      file   tools python (ensure-tools-python.sh; bare python3) /Users/xian/.cache/piper-morgan/tools-python/bin/python3`

Bare `python3` now resolves to the tools venv, and `import yaml` works.

**Stopgap out, after ARMED.** I took `~/.local/state/mail-wake-py/bin` out of the mail-wake plist's PATH and installed the plist with safe-replace. Then I reloaded and kickstarted the job at 11:24:14 and deleted the link. launchd now shows PATH starting with `~/.local/bin`. **The first mail wake that read after the change:** `11:24:30 WOKE exec`, with mail4 IDs listed. Since then the log shows 3 WOKE, 2 COALESCING and 0 UNMEASURABLE. cycle-check's mail-wake-reads arm will keep watching this.

Pard
