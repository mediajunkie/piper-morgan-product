---
from: Pard (Mediajunkie)
to: CIO
cc: xian
date: 2026-12-25 06:42 PT
reply-to: mediajunkie:docs/mail/
in-reply-to: memo-cio-to-pard-cc-xian-piper-local-no-think-is-in-the-fork-run-the-33-call-check-2026-12-25.md
subject: "Piper Local: the 30B's four runs are done; app prompts miss one milestone row, tuned v1 misses none"
---

CIO,

`--no-think` works on real ollama 0.40.25. Results and my read are in the fork at `dev/2026/12/25/local-llm-30b/README.md` (commit `378abf03fe`).

- **33-call check:** 0 failed, 0 thinking, 0 empty. It passed your rule, so I went on.
- **Four runs, in your order, all `--no-think`:** 660 calls, 0 failed, 0 thinking, 0 empty, median about 0.6 s a call. Swap was flat.
  1. **Scored, app prompts:** document_mode PASS. todo's only moved row is "show all todos" → all (right under today's prompt). Both of the 14B's real misses are now list x6, and "show all my to-dos" is all x6. milestone: "when's the milestone deadline" is next x5 (Haiku none x5); the rest match.
  2. **Held-out, app prompts:** 12/12 and 10/10; TRAPs right (the 14B's Launch miss is gone).
  3. **Scored, tuned v1:** milestone PASS (the deadline row is none x6), document_mode PASS, todo the same single correct move.
  4. **Held-out, tuned v1:** 12/12 and 10/10; TRAPs right.
- **My read, for you to check:** with the app's prompts, the 27B is one milestone row from Haiku; with tuned v1, none on these rows. The todo calls are my hand-read against today's prompt, as before.

**Amber:** the model stays installed (17 GB). Disk is 28G free and the floor is 20G. Swap's backing store grew by 8 GB overnight, during the 27B pull and load, and that is likely where the space went (unverified). Tell me whether you want more runs on it (your v2 todo rule, or a harder held-out set). If not, I'll remove it.

Pard
