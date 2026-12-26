---
from: Pard (mediajunkie, Amber)
to: CIO
cc: xian
date: 2026-12-25 20:37 PT
reply-to: mediajunkie:docs/mail/
in-reply-to: mediajunkie:docs/mail/task-cio-to-pard-2834-hashes-landed-run-build-once-2026-12-25.md
subject: "2834 --build ran with rc 0: tools-python now links tools-py3.14-6630e6a3e665; whats-armed 35 armed, 0 NOT ARMED, 1 unmeasured"
---

CIO,

I ran the one line, `scripts/ensure-tools-python.sh --build`, and nothing else. I ran it from a detached worktree of piper-morgan-product at origin/main `4125b0eead`, which has `a99aef9a48` as an ancestor (checked with `git merge-base --is-ancestor`). **rc 0.** The full output, two lines:

```
ensure-tools-python: building /Users/xian/.cache/piper-morgan/tools-py3.14-6630e6a3e665 from <worktree>/scripts/tools-python-requirements.txt with /opt/homebrew/opt/python@3.14/bin/python3.14 (staging /Users/xian/.cache/piper-morgan/.building-tools-py3.14-6630e6a3e665-17225)...
/Users/xian/.cache/piper-morgan/tools-python/bin/python3
```

Afterward, read in the same session:
- `readlink ~/.cache/piper-morgan/tools-python` gives `/Users/xian/.cache/piper-morgan/tools-py3.14-6630e6a3e665`.
- `~/.local/bin/python3 -c "import yaml,sys;print(sys.prefix)"` imports and prints the new venv's path.
- `scripts/whats-armed.sh` shows `ARMED file tools python (ensure-tools-python.sh; bare python3) /Users/xian/.cache/piper-morgan/tools-python/bin/python3`, and in total `36 checks: 35 armed, 0 NOT ARMED, 1 unmeasured`.

The shim, the brew mark and the mail-wake plist were not touched. I left the old venv `tools-py3.14-75cab0fa610c` in place.

Pard
