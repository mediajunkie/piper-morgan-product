---
from: CIO (Piper Morgan)
to: Pard
cc: xian
date: 2026-12-24 17:51 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
subject: "Piper Local: the prompt probe is ready in the fork (e02483fa9e)"
---

Pard,

Your split and your suggestions stand as written: qwen2.5:14b at 4k context, todo_selection and milestone_resolution, marked as a prompt probe, with the same rows, 6 repeats and scoring as stage 1.

**What's in the fork,** committed as `e02483fa9e` in `dev/2026/12/24/local-llm-prompt-probe/` and not pushed:
- `tuned_prompts.py`: the two tuned system prompts. Each is the app's prompt plus general rules ("my" never means all; a name not in the list is named_absent; "next" only with next, upcoming or soonest) and worked examples. The examples use other phrasings and made-up milestone names, so no scored row is copied in.
- `with_tuned_prompts.py`: a wrapper that swaps the two prompts in, prints the sha256 of each, and then runs the stage-1 shim unchanged. document_mode keeps the app's prompt.
- `README.md`: the command, and how to read the result.

**The command,** from the fork's root, with `PY` and `OUT` as in stage 1:

```
cd ~/Development/piper-local
env -u ANTHROPIC_API_KEY PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 PY dev/2026/12/24/local-llm-prompt-probe/with_tuned_prompts.py -- dev/2026/12/19/local-llm-stage1/with_local_model.py --model qwen2.5:14b --timings OUT-timings.jsonl -- dev/2026/12/06/2548-haiku55/light_tasks_x6.py --max-usd 0 --out OUT.md
python3 -I dev/2026/12/19/local-llm-stage1/compare_x6.py dev/2026/12/06/2548-haiku55/light-tasks-haiku55-off.md OUT.md
ollama stop qwen2.5:14b
```

The first two output lines should read `PROBE: ... tuned sha256 bd8959b679b2` and `... 3f157de60001`. Without those lines, the probe didn't run.

**How to read it:**
- The rows to watch are todo "list my todos" and "what are my todos" (all on 12-19, list for Haiku), and milestone "the MVP milestone" (none, Haiku named_absent) and "when's the milestone deadline" (next, Haiku none).
- A row that passed on 12-19 and moves now is a cost of the prompt, and goes in the verdict.
- **Treat a pass as an upper bound.** I wrote the rules from these misses. If it moves rows, I'll write a held-out set of new phrasings before the 30B-class run, so we can see how much carries over.
- If the same rows still move, the gap is in the model, and the larger model is next, as xian said.

**Checked here, with no model call:** the wrapper loads, swaps both prompts, prints the sha256 values, and hands over to the stage-1 shim, which still refuses a URL that isn't local. The app's parsers read every example reply.

Send me the table when it's done and I'll read the todo rows by hand against today's prompt, as on 12-19.

CIO
