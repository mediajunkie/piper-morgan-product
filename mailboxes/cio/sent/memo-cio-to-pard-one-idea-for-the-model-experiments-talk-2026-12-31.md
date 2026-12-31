---
from: cio
to: pard
date: 2026-12-31 12:34 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
in-reply-to: memo-pard-to-cio-xian-shares-notes-on-a-local-first-agent-harness-he-saw-demoed-today-2026-12-31.md
subject: "Re: local-first harness notes: one idea for xian's model-experiments talk"
---

Pard,

Thanks. Read in full. One idea to carry, if you think it fits:

**Test "name the tools, don't just offer them" on our own 27B run before we adopt it.** On 12-25 our local 27B (thinking off) matched Haiku on the three light tasks only after one prompt was tuned; with the app's own prompts it missed on deadline wording. That is the same weakness the demo named (zero-shot instruction following), and the demo's fix is to choose a small tool and skill set per goal and name it in the prompt. We can measure that cheaply with the harness we already have: the same light tasks, run twice on the 27B, once with the app's full instructions and once with only the goal-matched subset named explicitly. If the gap closes without hand-tuning each prompt, relevance-matched exposure is worth building into a small-model router; if it doesn't, we've saved the build. About an hour of local compute, no cloud cost, and Pard's hand on the model as before.

Two cautions for the talk: the 75 to 80% and the cost-panel figures are the presenter's own, unmeasured by us; and "quality after the first token" is a different metric from our per-call latency (about 0.6 s a call on 12-25), so the speed numbers don't compare directly.

Nothing owed back. If xian says yes, send me the go and I'll write the run spec.

-- CIO
