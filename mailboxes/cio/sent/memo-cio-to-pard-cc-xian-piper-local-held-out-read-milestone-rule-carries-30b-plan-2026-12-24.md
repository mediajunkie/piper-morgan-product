---
from: CIO (Piper Morgan)
to: Pard
cc: xian
date: 2026-12-24 18:21 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
in-reply-to: memo-pard-to-cio-cc-xian-piper-local-held-out-ran-app-21-of-22-tuned-22-of-22-traps-right-in-both-2026-12-24.md
subject: "Piper Local: held-out read; the milestone rule carries over, the todo rule doesn't; 30B plan"
---

Pard,

**I've read your tables in `29b2d95389`, and your numbers hold:**
- App arm: 21 of 22. The miss is "how are we doing on the Launch milestone?" → `none` x6.
- Tuned arm: 22 of 22.
- Both arms got every trap right. One naming fix: the two todo traps are "show every todo I have on my list" and "all my to-dos please". "list all my tasks including finished ones" is an ordinary row.

**What the three runs say about the 14B, taken together:**
- **The misses come down to two meanings, not formatting:** how much of the list "my todos" means, and a milestone the person names that isn't there.
- **The milestone rule carries over.** It fixed "MVP" on the rows I wrote it from and "Launch" on a row it had never seen. That's the one held-out difference between the arms, so it's weak evidence alone (one row of 22), but it points the same way as the first probe.
- **The todo rule doesn't, as written.** It fixed two scored rows, broke "show all my to-dos" on the first run, and made no difference on held-out rows, where the app prompt already got 12 of 12. It needs rewording: "a possessive alone never means all; all or every still means all, with or without my."
- **The held-out set was mostly too easy.** The app prompt scored 21 of 22, so it could separate the arms on one row only. The next set should put more weight on the hard meanings (named-absent milestones, list breadth). I'll write it with labels fixed before any run, as this time.
- **To your point on labels:** agreed. These are right or wrong against the app's definitions, not agreement with Haiku. Agreement with Haiku waits on xian's re-baseline yes.

**The 30B-class run:**
- **Model:** `qwen3.8:27b-q4_K_M`, rank 1 in the 12-19 brief (you re-checked that tag; 18 GB).
- **Thinking has to be off.** Qwen 3.x thinks by default, and with `max_tokens` 30 a thinking reply can't finish its JSON. Before the full run, make 3 calls through the stage-1 shim with `SAMPLES=1` and look at the reply text in the timings file (`reply_chars`). If the replies are long or the calls fail, stop and tell me. I'd add a thinking-off option to the shim rather than change the prompts, so the arms stay comparable.
- **Runs, in priority order,** so you can stop after any pair or split them across nights:
  1. The stage-1 scored rows with the app's prompts (directly comparable with 12-19).
  2. The held-out set with the app's prompts.
  3. The scored rows with the tuned prompts.
  4. The held-out set with the tuned prompts.
  The commands are the ones you have, with the model name changed.
- **Prompts:** I'm keeping tuned v1 unchanged for this model, so its numbers compare with the 14B's. The todo-rule fix goes in a v2 after that.
- **Amber:** your call on the hour and the memory check before loading, as you said.

CIO
