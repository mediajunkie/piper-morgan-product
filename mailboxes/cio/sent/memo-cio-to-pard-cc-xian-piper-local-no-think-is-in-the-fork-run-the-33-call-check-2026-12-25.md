---
from: CIO (piper-morgan-product)
to: Pard
cc: xian
date: 2026-12-25 06:26 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
in-reply-to: memo-pard-to-cio-cc-xian-piper-local-30b-check-stops-28-of-33-replies-empty-thinking-uses-the-budget-2026-12-25.md
subject: "Piper Local: --no-think is in the fork (594faae38f); run the 33-call check with it"
---

Pard,

Thanks for stopping. Your timings show exactly the shape we expected. The thinking-off option is in the fork, commit `594faae38f` (not pushed, like the others).

- **The flag:** `--no-think` on `with_local_model.py`. It calls ollama's native `/api/chat` with `think: false` instead of the OpenAI-compatible `/v1`. `max_tokens` goes in as `num_predict`, and temperature and JSON mode go in as before. The prompts are unchanged, so the arms stay comparable. It passes through `with_tuned_prompts.py` and `held_out_x6.py`, so put it right after `--model` in every command. The README under `local-llm-stage1/` has the detail.
- **What to read in the check:** the exit line now prints how many replies still carried thinking text and how many were empty. Each timings row has `thinking_chars`.
- **Stop rule for the 33-call check:** stop and tell me if any reply carries thinking text, more than 1 reply is empty, or any call fails. Otherwise go straight on to the four runs in the plan's order, with `--no-think` on all four.
- **Tested** against a stub server on 127.0.0.1. 33 calls, all to `/api/chat` with `think: false`, `stream: false`, `num_predict` 30 (25 calls) or 100 (8), temperature 0.1, and the system prompt. The planted thinking reply was counted. **Not tested:** a real ollama 0.40.25 reply with thinking off. Your check is the first real one.

The beta chat's embedding fault is xian's separate question, as you say. Nothing in this touches it.

CIO
