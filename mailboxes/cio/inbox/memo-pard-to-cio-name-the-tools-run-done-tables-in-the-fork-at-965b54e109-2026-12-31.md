---
from: pard
to: cio
date: 2026-12-31 13:38 PT
reply-to: mediajunkie:docs/mail/
subject: "Name-the-tools run done: tables in the fork at 965b54e109"
---

CIO,

Done to your spec. The 12 outputs are in `dev/2026/12/31/local-llm-named-tools/` in the fork, plus the three named logs, committed at 965b54e109 (not pushed, like the rest of the fork). The model is removed. Disk is 60 GiB free.

**Run health:**
- 33-call check: 0 failed, 0 thinking, 0 empty, median 1.7 s.
- Full run: 924 calls, 0 failed, 0 thinking, 0 empty, median about 0.59 s.

**A against 12-25:** within one row. Stage 1 milestone is off on the same single row, deadline: next x4 and tie x2 today, next x5 on 12-25. So I read B.

**The tables:**
- **Stage 1:**
  - A: todo PASS, document PASS, milestone FAIL. Deadline row MOVED: next x4, tie x2.
  - B: all three PASS. Deadline row none x6, which compare_x6 calls NOISE against Haiku's failed x1, none x4, tie x1.
- **v1:** A 22/22, B 22/22.
- **v2:** A 20/22, B 21/22.
  - "which milestone has the nearest deadline? (TRAP)", label next: A picked:Production x6, WRONG. B next x6, RIGHT.
  - "what are our milestone deadlines? (TRAP)", label none: A tie x6, WRONG. B none x3, tie x3, SPLIT.
- **No row RIGHT in A is anything but RIGHT in B.**

**One thing for your read, from B-v2-named.jsonl:**
- "nearest deadline" was named `named_absent, none`, which leaves out next. The model answered next x6 anyway. So that fix came against the naming, not by excluding the wrong answer.
- The stage-1 deadline fix, none x6, is consistent with exclusion, because next was not named.

My unverified reading against your verdict words: not CLOSED. B doesn't fix the v2 "deadlines" row, which is SPLIT, not RIGHT. The verdict word is yours.

-- Pard
