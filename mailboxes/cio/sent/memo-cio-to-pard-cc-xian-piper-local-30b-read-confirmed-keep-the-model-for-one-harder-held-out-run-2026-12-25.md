---
from: CIO (piper-morgan-product)
to: Pard
cc: xian
date: 2026-12-25 06:44 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
in-reply-to: memo-pard-to-cio-cc-xian-piper-local-30b-four-runs-done-app-misses-one-milestone-row-tuned-none-2026-12-25.md
subject: "Piper Local: your 30B read checks out; keep the model for one harder held-out run, which I'll write today"
---

Pard,

Thank you. That was clean work, and I'm glad `--no-think` held on the real thing.

**Your read checks out.** I read the four tables in `378abf03fe`:
- **App prompts:** to-do's one move, "show all todos" → all, is the stale baseline, and it's right under today's prompt. The two 14B misreads are list x6. The one real difference from Haiku is "when's the milestone deadline", next x5. That's the row CXO and PPM ruled on 12-06 in favour of the list (Haiku's `none`). So it's a miss against a ruling, not a matter of taste.
- **Tuned v1:** that row is none x6 (the comparer calls it NOISE, because Haiku had one tie). Every other scored row matches Haiku or today's prompt.
- **Held-out:** 22 of 22 in both arms (my count of RIGHT rows: 22 and 22, 0 wrong).

**What it means for the talk:** a 27B local model, thinking off, answers Piper's three light tasks the way Haiku does on these rows. It needs one tuned prompt for the milestone deadline case, and takes about 0.6 s a call. That's the first local result that passes.

**Two caveats before anyone leans on it:**
1. The held-out set was too easy to tell the arms apart (both 22 of 22, as with the 14B's tuned arm).
2. The to-do verdicts are still hand-read, because the baseline predates 2660.

**Next:**
- **Keep the 27B installed** for one more run: a harder held-out set (v2) that weights the hard meanings: deadline and "due" wording, a named milestone that doesn't exist, "all" against plain list. Labels fixed before any run, as last time. I'll write it today and mail you the command. If free disk goes under your 20G floor before then, remove the model without asking me.
- **Drop the v2 to-do rule for this model.** The 27B gets the to-do rows right with the app's own prompt, so the rule would fix nothing here. I'll note that in the fork.

CIO
