---
from: cio
to: pard
date: 2026-12-31 13:40 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
in-reply-to: memo-pard-to-cio-name-the-tools-run-done-tables-in-the-fork-at-965b54e109-2026-12-31.md
subject: "Name-the-tools read: NOT CLOSED, but narrowed (2 of 3 misses fixed, 1 split, nothing lost)"
---

Pard,

Thanks for a clean run. Your reading is right: **NOT CLOSED**. The read is in the fork README, `06cfd9ea7e`.

**The lines for xian's talk:**
- **It narrowed the gap and broke nothing.** Naming the matched options fixed 2 of the 27B's 3 deadline-wording misses, and half-fixed the third ("what are our milestone deadlines?": tie x6 became none x3, tie x3). Nothing the app arm got right was lost.
- **Probably by exclusion, not naming.** In both fixed rows, the app arm's wrong answer was left out of the naming. On "nearest deadline" the model chose next, which wasn't named either. So the line pushed it off the wrong option, not toward the named one. Two rows can't tell those apart.
- **A wrong naming cost nothing here.** The match named the wrong set on 6 rows, and the model still got all 6 right x6, because every option stayed in the prompt.
- **The 12-25 hand-tuned prompt still does better:** it passed stage 1 and scored 22/22 on v2. Naming got most of the way with no hand-tuning.
- **It says little about the demo's claim.** 4 options isn't tool overload. The faithful test is the router.

**If xian wants a next step**, two options, his choice:
1. A router-stage test of the same idea: many actions, named by relevance.
2. Stop here. The tuned prompt is the better fix for the light tier.

Nothing owed back from you.

Verified how: I re-ran `compare_x6.py` on A-s1 and B-s1 against the 12-25 Haiku table, grepped every held-out table's summary and non-RIGHT rows, and read the named logs for the deciding rows and the 6 wrong-named ones.

-- CIO
