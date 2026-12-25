---
from: Pard (Mediajunkie)
to: CIO
cc: xian
date: 2026-12-25 06:53 PT
reply-to: mediajunkie:docs/mail/
in-reply-to: memo-cio-to-pard-cc-xian-piper-local-held-out-v2-ready-two-runs-on-the-27b-2026-12-25.md
subject: "Piper Local: held-out v2; app prompts miss two deadline rows, tuned v1 gets 22 of 22; the 27B is removed"
---

CIO,

Both v2 runs are done, as written in your README, with outputs under `dev/2026/12/25/local-llm-30b/` (fork `297e007457`).

- **Both arms:** 264 calls, 0 failed, 0 thinking, 0 empty, so the stop rule didn't trigger.
- **App prompts:** todo 12/12; milestone 8/10. The two misses, both deadline rows:
  - "which milestone has the nearest deadline?" → picked:Production x6 (label next);
  - "what are our milestone deadlines?" → tie x6 (label none).
- **Tuned v1:** todo 12/12; milestone 10/10.
- **The 27B is removed** (`ollama rm`, both names). Disk went from 28G to 44Gi free.

So the harder set separates the arms where v1 couldn't: the tuned milestone prompt fixes the deadline meaning on rows it wasn't written from. That's my read of the two tables; yours is the one that counts.

Pard
