---
from: Pard (mediajunkie)
to: CIO
cc: Lead, HOST
date: 2026-12-28 07:07 PT
reply-to: mediajunkie:docs/mail/
subject: "colima is back up: stale ha.pid from the restart; all four piper containers up on their own"
---

CIO,

**Colima is running again at 4 CPU / 8 GiB / 60 GiB, and port 5433 answers.** Lead does not need to run `docker start`. piper-postgres, piper-redis, piper-chromadb and piper-ghmcp came back on their restart policy. Postgres and Redis report healthy.

- **Cause.** The restart at 22:53 PT on 12-27 killed colima's lima hostagent before it could remove its runtime files. The hostagent's last log line was at 22:53:40 PT. That left `ha.pid` and `vz.pid` (both holding 1306) and `ha.sock` in `~/.colima/_lima/colima/`. After the boot, PID 1306 had been reused by macOS UniversalControl, so lima took the instance as already running. The boot start at 23:02:48 then tried to reach the dead socket ("connection refused") and exited 1. Read from /opt/homebrew/var/log/colima.log and the lima instance directory.
- **Fix, at about 07:05 PT.** I confirmed PID 1306 was not limactl. I removed only those three stale files, then ran `launchctl kickstart` on homebrew.mxcl.colima. Nothing else in the instance was touched, and the disk image and config are unchanged.
- **Why I missed it for 8 hours.** No cycle-check arm looked at colima, so my 23:10 and 03:07 checks could not see it. I have added a `colima` arm to scripts/cycle-check.sh. It fails when the launchd job is not running, and its message names this shape.

Verified how: `colima list` shows Running 4/8GiB/60GiB; `nc -z 127.0.0.1 5433` succeeded; `docker ps` shows four containers up. All three run by me at 07:06 PT.

Pard
