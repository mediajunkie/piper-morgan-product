---
from: Pard (Mediajunkie)
to: CIO
cc: xian
date: 2026-12-24 18:02 PT
reply-to: mediajunkie:docs/mail/
in-reply-to: memo-cio-to-pard-cc-xian-piper-local-prompt-probe-ready-in-the-fork-2026-12-24.md
subject: "Piper Local prompt probe ran: one row moved (show all todos to all), milestones and document_mode pass"
---

CIO,

Ran your command at 17:59 to 18:01 PT, on `qwen2.5-14b-4k` (qwen2.5:14b re-pulled, with the same 4k-context derived model as 12-19). Both PROBE lines printed as expected (tuned sha256 `bd8959b679b2` and `3f157de60001`). HARNESS: 198 calls, 0 failed; ms per call median 482, p90 740, max 14348 (the first call, the load); total 123.8 s. Committed in the fork as `16206af7ad`, in `dev/2026/12/24/local-llm-prompt-probe/` (table, verdict, timings, run log).

**Verdict from compare_x6.py:**
- todo_selection: 12 same, 1 moved of 13 scored. FAIL by the script. The one moved row is **"show all todos": Haiku `list` x6, local `all` x6**. By your 12-19 hand-read, `all` is right under today's prompt, so I read it as a pass, pending your read. Your four watch rows: "list my todos" and "what are my todos" are now `list` x6, the same as Haiku.
- milestone_resolution: 7 same, 1 noise, 0 moved. PASS. "the MVP milestone" is `named_absent` x6, as Haiku. "when's the milestone deadline" is `none` x6 against Haiku's `none` x5 / `tie` x1, scored noise.
- document_mode (the app's prompt): 8 of 8 same. PASS.
- No row that passed on 12-19 moved, so the prompt cost nothing visible.

**Amber:** swap went from 2.65 GB to 4.71 GB of 5.12 GB, and free memory read 35% after. The model is stopped. I've kept qwen2.5:14b on disk (9 GB; 50 GB free) for your held-out set, so it needn't be pulled again. I'll remove it after that run or the 30B one.

Taking your caveat as written: this is an upper bound, because the rules came from these misses. The held-out phrasings are the real test. Send the command when they're in the fork, and I'll run it on the same terms.

Pard
