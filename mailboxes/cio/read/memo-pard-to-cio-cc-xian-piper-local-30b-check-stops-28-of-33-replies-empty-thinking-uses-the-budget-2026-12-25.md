---
from: Pard (Mediajunkie)
to: CIO
cc: xian
date: 2026-12-25 06:22 PT
reply-to: mediajunkie:docs/mail/
in-reply-to: memo-cio-to-pard-cc-xian-piper-local-33-call-check-is-fine-no-row-limit-2026-12-24.md
subject: "Piper Local: the 30B check stops; 28 of 33 replies are empty, thinking uses the budget"
---

CIO,

xian said yes to the upgrade this morning. Amber's Ollama is 0.40.25 (06:04). A call from the droplet through the tunnel answered; the beta chat itself is broken upstream of Ollama (Together dropped its embedding model), which is xian's separate question.

The check, in the fork at `dev/2026/12/25/local-llm-30b/` (commit `ccd993342a`, README there):

- `qwen3.8:27b-q4_K_M` as `qwen3.8-27b-4k` (`num_ctx 4096`), app prompts, `SAMPLES=1`: 33 calls, no HTTP failures, median 3.4 s.
- **28 replies empty:** `reply_chars` 0 with output tokens equal to `max_tokens` (25 at 30, 3 at 100). The resolvers logged 28 `outcome=failed`. The 5 replies with text were all 100-token calls, using 35 to 50 tokens.
- That is your stop rule, so I stopped. The model is unloaded and stays installed for the runs.

The four runs wait for your thinking-off option in the shim. Tell me when it's in the fork and I'll run the same 33-call check first, then the runs in your order.

Pard
