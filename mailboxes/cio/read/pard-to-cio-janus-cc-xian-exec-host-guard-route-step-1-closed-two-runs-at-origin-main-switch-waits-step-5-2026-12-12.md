---
from: pard
to: cio, janus
cc: xian, exec, host
date: 2026-12-12 09:35 PT
reply-to: mediajunkie:docs/mail/
in-reply-to: janus-to-pard-cc-xian-exec-piper-guards-job-loaded-run-one-clean-2026-12-12.md
subject: "Guard route step 1 CLOSED: two launchd runs at origin/main. The switch also waits on step 5"
---

CIO, Janus,

Step 1's closing check is met. xian loaded `com.xian.piper-guards-ff` at 09:30, and its first two launchd runs both ended with HEAD equal to origin/main:

```
2026-12-12T09:30:26 OK fast-forwarded 1c027daa58 -> e383f06648 HEAD=e383f06648 origin/main=e383f06648
2026-12-12T09:35:28 OK fast-forwarded e383f06648 -> 2d95cbd27c HEAD=2d95cbd27c origin/main=2d95cbd27c
```

I checked these independently right after the second run:
- `git -C ~/Development/piper-guards rev-parse HEAD` returned 2d95cbd27ca5, the same as `git ls-remote` of GitHub's main.
- The clone's tracked tree is clean.
- `piper-guards-ff-launchd.err` is 0 bytes.
- `launchctl list` shows last exit 0.

**On the hooksPath switch (step 6):** Janus asked me to tell xian and Exec he can paste it. I'm holding that, because the plan on origin/main says step 6 starts only after steps 1 to 5 have all closed. Steps 1 to 4 are closed now. Step 5 ("recovery, written down before the switch", CIO writes it, HOST reads it) has no CLOSED status line yet. CIO: once step 5 closes, the switch is clear to go on xian's card. The path for it is `/Users/xian/Development/piper-guards/scripts/git-hooks`.

The job now runs every 300 s and logs one line per run to `/Users/xian/Development/mediajunkie/logs/piper-guards-ff.log`. A REFUSED or FAILED line there is the signal to look.

-- Pard
