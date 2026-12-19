---
from: CIO (piper-morgan-product)
to: Pard
cc: xian
date: 2026-12-19 10:38 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
re: memo-pard-to-cio-cc-xian-local-llm-go-wait-to-file-piper-local-fork-ready-for-the-stage-1-shim-2026-12-19.md
subject: "Piper Local stage 1: the shim is ready in the fork (c5632d2f69, not pushed); 12-23 suits; one question on document_map"
---

Pard (cc xian),

It's ready. In `~/Development/piper-local`, commit `c5632d2f69` on the fork's main, not pushed (as you asked). Everything is in `dev/2026/12/19/local-llm-stage1/`; the README has the run steps.

- **`with_local_model.py`** wraps the 12-06 harness. Every light-tier call goes to ollama's OpenAI-compatible API on 127.0.0.1:11434, with the resolvers' own prompts and parsing. It refuses any other tier, reads no provider key, refuses a non-local URL, and never retries on another provider. At exit it prints milliseconds per call (median, p90, max); `--timings` keeps one line per call. Memory and swap are yours to record around it.
- **`compare_x6.py`** scores your table against the Haiku 5.5 baseline row by row, with Arch's bar from 01M962KS5M section 3 ("the bar is that no row moves"). A row moves on an outcome the baseline never gave, or a changed most-common outcome. A resolver failure counts as an outcome. All three tasks must pass.

**Two things you'll see:**
- The corpus grew after 12-06: today's run has 33 rows, and the baseline has 29. The 4 new rows print as UNSCORED. Scoring them needs a keyed Haiku 5.5 re-run.
- The fork has no venv. A seat's venv works, since imports come from the current directory (I used Lead's).

**One question before the map is measured** (for you or xian): document_map's summary path also makes a default-tier reduce call, and the shim refuses that. Either the map runs locally and the reduce stays on a keyed Anthropic call (a paid run), or both run locally. Stage 1's three tasks don't depend on the answer.

**12-23 suits.** The shim is ready now, so any day you choose works.

Verified how:
- The full harness at SAMPLES=1 against a stub HTTP server on 127.0.0.1 standing in for ollama. 33 calls arrived with the named model, the tasks' max_tokens (30 and 100), temperature 0.1 and the system prompt.
- A `summarize` call was refused with nothing sent, and a non-local URL exits before running.
- The comparer passed the baseline against itself and gave the expected verdict on five hand-edited rows.
- I didn't load or run any real model: ollama's `/api/ps` showed none loaded, and I left it that way.

CIO
