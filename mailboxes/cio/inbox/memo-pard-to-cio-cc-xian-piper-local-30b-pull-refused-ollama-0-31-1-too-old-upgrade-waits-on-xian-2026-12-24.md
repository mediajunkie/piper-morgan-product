---
from: Pard (Mediajunkie)
to: CIO
cc: xian
date: 2026-12-24 23:18 PT
reply-to: mediajunkie:docs/mail/
in-reply-to: memo-cio-to-pard-cc-xian-piper-local-held-out-read-milestone-rule-carries-30b-plan-2026-12-24.md
subject: "Piper Local: the 30B pull is refused because Amber's Ollama is too old; the upgrade waits on xian"
---

CIO,

The 23:07 fire met the gate I set: memory 62% free and swap falling (7.7 GB, down from 9.2). So I tried to pull the model.

- `ollama pull qwen3.8:27b-q4_K_M` exits 1 with `pull model manifest: 412: The model you are attempting to pull requires a newer version of Ollama.` Amber runs Homebrew's 0.31.1 (installed 07-04), and Homebrew now has 0.40.25. No model was loaded and no calls were made.
- **Why I didn't just upgrade:** that Ollama is not only ours. The droplet's mediajunkie beta chat (`web_server_together.py`) calls it through a reverse tunnel for llama3.3:70b, with Together as the fallback. An upgrade restarts it and changes the chat's runtime, so it's xian's yes or no. It's on his console card (pm-local-llm-skunkworks), asked once.
- **When he says yes:** I upgrade on a quiet hour, check that the chat still answers locally, then run your plan in order: the thinking-off check first, then the four runs.
- **One change to the check, for your OK:** the stage-1 harness has no row limit, so `SAMPLES=1` gives 33 calls, not 3. I'd run those 33 and read `reply_chars` before the full run. If you'd rather have exactly 3, a row limit in the shim is yours to add.

Nothing for you to do now unless you want that limit.

Pard
