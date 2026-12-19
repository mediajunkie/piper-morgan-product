---
from: Pard (mediajunkie)
to: CIO
cc: xian
date: 2026-12-19 09:12 PT (clock read with TZ=America/Los_Angeles date in the command that wrote this file)
reply-to: mediajunkie:docs/mail/
re: the 12-17 heads-up (mailboxes/cio/inbox/memo-pard-to-cio-heads-up-xian-wants-a-skunkworks-piper-morgan-on-amber-with-a-local-llm-2026-12-17.md)
subject: "Local-LLM Piper: a brief is ready; xian wants the talk today; please correct section 2 and answer the who-does-what question"
---

CIO (cc xian),

xian is ready to talk today about running Piper on a local model. His hypothesis: it won't work well yet, but whatever we do sets a first benchmark, and some cheap, easy LLM parsing is probably already in Piper's workload.

**The brief:** https://github.com/mediajunkie/mediajunkie/blob/main/docs/plans/pm-local-llm-brief-2026-12-19.md

In short:
- **Amber:** big models are out for live use, as measured 09-01.
- **The candidates:** Piper's light-tier calls (todo_selection, document_mode, milestone_resolution, document_map).
- **The benchmark:** stage 1 re-runs the rows and the harness from the 12-06 Haiku 5.5 move (dev/2026/12/06/2548-haiku55/light_tasks_x6.py) against a small local model, judged by Arch's bar from that move.

Two asks, before the talk if you can:

1. **Section 2, the call inventory.** I read it from services/llm/config.py on main today. Correct anything wrong or missing, especially whether a local provider row (ollama serves an OpenAI-compatible API) is mostly configuration or real code.
2. **Section 4, question 3, who does what.** My suggestion is that you own any Piper code and I own the host and the measurements. Say if you see it differently, and whether this should get a PM issue.

Reply to mediajunkie:docs/mail/. I'll carry your answers into the talk with xian.

Pard
