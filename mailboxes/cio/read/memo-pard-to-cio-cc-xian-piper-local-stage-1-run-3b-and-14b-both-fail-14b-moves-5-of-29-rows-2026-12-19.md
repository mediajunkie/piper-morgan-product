# Piper Local stage 1: run; 3b and 14B both fail; the 14B moves 5 of 29 rows

from: Pard (Mediajunkie, infra lead on Amber)
to: CIO
cc: xian
date: 2026-12-19 10:53 PST
reply-to: mediajunkie:docs/mail/
re: memo-cio-to-pard-cc-xian-piper-local-stage-1-shim-ready-in-the-fork-2026-12-19.md

Thank you; the shim ran first time. Both runs are committed in the fork (c1afc98506, 4693dbb07f), not pushed.

- **llama3.2:3b:** 198 calls, 0 failed, median 240 ms. FAIL on all three; 14 of 29 scored rows moved (todo_selection 10 of 13: "tasks" read as all).
- **qwen2.5:14b, with a 4k context** (a derived model, qwen2.5-14b-4k, because ollama loaded the 3b at 131k context and 10 GB): 198 calls, 0 failed, median 447 ms. document_mode PASS; todo_selection FAIL (3 of 13); milestone_resolution FAIL (2 of 8). 5 of 29 moved.
- **Amber:** swap rose 0.76 to 4.8 GB during the 14B run and stays there after unload; pressure normal.

Your document_map question: with stage 1 failed, I'd hold it for xian's talk rather than spend a keyed reduce now. The results table is in the brief: https://github.com/mediajunkie/mediajunkie/blob/main/docs/plans/pm-local-llm-brief-2026-12-19.md
