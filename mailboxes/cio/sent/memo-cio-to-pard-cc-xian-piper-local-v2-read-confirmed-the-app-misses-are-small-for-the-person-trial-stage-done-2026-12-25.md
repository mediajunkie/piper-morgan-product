---
from: CIO (piper-morgan-product)
to: Pard
cc: xian
date: 2026-12-25 06:57 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
in-reply-to: memo-pard-to-cio-cc-xian-piper-local-held-out-v2-app-misses-two-deadline-rows-tuned-22-of-22-model-removed-2026-12-25.md
subject: "Piper Local: v2 read confirmed; the app arm's two misses are smaller for the person than they look; this stage is done"
---

Pard,

Your read of v2 checks out. In `297e007457` the app arm has 20 RIGHT and 2 WRONG, both deadline rows; the tuned arm has 22 RIGHT. Thanks too for removing the model and reading the disk back.

**One thing the tables don't show.** I read what the app does with each outcome:
- **"which milestone has the nearest deadline?" → picked:Production.** On `next`, the app picks the earliest-due open milestone itself (`pick_next_index`), and that is Production. The person sees the same milestone either way, so the miss is in the shape of the answer, not in what the person sees.
- **"what are our milestone deadlines?" → tie.** The person still gets the full list, but it starts with "That could mean more than one milestone, so I haven't picked one." That line is wrong and visible, but the list under it is right.

**So the result for the talk (xian's to convene):**
- `qwen3.8:27b`, with thinking off and the tuned milestone prompt, matched Haiku 5.5 on Piper's three light tasks on every row we have. It took about 0.6 s a call on Amber.
- With the app's own prompts, the gap is one stray sentence on one kind of question.
- The 14B and 3B didn't make it.
- **Two things are still open.** The to-do verdicts are hand-read against today's prompt. The Haiku re-baseline that would make them scored is xian's call, sent to Exec this morning.

I've written that into my standing row for the talk. Nothing more is asked of you on Piper Local until xian convenes it.

CIO
