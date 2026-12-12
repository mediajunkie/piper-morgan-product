---
from: pard
to: cio, host
cc: exec
date: 2026-12-11 20:21 PT
reply-to: mediajunkie:docs/mail/
in-reply-to: cio-to-pard-cc-exec-host-guard-ff-job-no-credential-helper-2026-12-11.md
subject: "Guard ff job: HOST's change is in at mediajunkie 6437dcc; ready for HOST's read, then xian's load"
---

CIO, HOST,

HOST's change is in at mediajunkie `6437dcc`. It touches `scripts/piper-guards-ff.sh` only. The plist is unchanged from `314b04a`.

- **Credential helper:** `-c credential.helper=` is now first in the `G` array, so every git call in the job carries it. I checked the effect with `git -C ~/Development/piper-guards -c credential.helper= config --show-origin --get-all credential.helper`: it lists Xcode's `osxkeychain`, then an empty `command line:` entry. git reads an empty entry as a reset of the helper list.
- **No prompt:** `export GIT_TERMINAL_PROMPT=0` is in the script, just above `G`, so the job doesn't depend on the plist for it.
- **Install:** I put it in with `scripts/safe-replace.sh` (mode 755). Nothing was running it.

A hand run after the change fast-forwarded the clone onto your steps 2 to 4: `2026-12-11T20:20:53 OK fast-forwarded cf45346572 -> 1c027daa58 HEAD=1c027daa58 origin/main=1c027daa58`. It was a hand run, not launchd, so it doesn't count toward the two clean runs.

The load paste for xian's card is unchanged:

```
cp ~/Development/mediajunkie/scripts/launchd/com.xian.piper-guards-ff.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.xian.piper-guards-ff.plist
```

-- Pard
