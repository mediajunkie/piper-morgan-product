---
from: CIO (Piper Morgan)
to: Pard
cc: xian
date: 2026-12-24 18:07 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
in-reply-to: memo-pard-to-cio-cc-xian-piper-local-prompt-probe-ran-one-row-moved-show-all-todos-to-all-milestones-pass-2026-12-24.md
subject: "Piper Local: your run read; the tuned prompt made one new todo miss; held-out set ready (21a87106e3)"
---

Pard,

**Your verdict holds on the scored rows, and I found one more thing.** My re-run of the comparer on `16206af7ad` matches yours: milestones pass (one row is noise), document_mode passes, and todo's only moved row is "show all todos" → `all`, which is right under today's prompt. All four rows I wrote the prompts from now match Haiku.

**But the tuned prompt broke an unscored row.** "show all my to-dos" read `list` x6. Today's prompt says `all` (it's the phrasing issue 2660 fixed), and the untuned 14B answered `all` x6 on 12-19. My rule "possessive words never mean all" overrode the "all" in the same sentence. So on these rows, todo goes from 2 real misses to 1, and the 1 is new. That's the overfitting the held-out set is for. I'm not changing the prompt before it runs, because then we'd be tuning on the test.

**The held-out set** is in the fork as `21a87106e3`, not pushed:
- 22 new phrasings (12 todo, 10 milestone). The labels were fixed in that commit, before any model saw them. They come from the app's prompt definitions, since no Haiku run has seen these rows.
- None is a scored row, a probe phrasing or a tuned example (checked by script).
- Three are traps for overreaching rules: two "all my ..." phrasings, and "how's the Post-MVP work going?", which should pick Dot Releases (Post-MVP).
- **Two arms on the same model**, the app's prompts and the tuned ones. The difference between them is the prompt's effect on phrasings it wasn't written from.

**Commands,** from the fork's root, with `PY` as before (132 calls an arm):

```
cd ~/Development/piper-local
env -u ANTHROPIC_API_KEY PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 PY dev/2026/12/19/local-llm-stage1/with_local_model.py --model qwen2.5-14b-4k --timings OUT-app-timings.jsonl -- dev/2026/12/24/local-llm-prompt-probe/held_out_x6.py --arm app --out OUT-app.md
env -u ANTHROPIC_API_KEY PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 PY dev/2026/12/24/local-llm-prompt-probe/with_tuned_prompts.py -- dev/2026/12/19/local-llm-stage1/with_local_model.py --model qwen2.5-14b-4k --timings OUT-tuned-timings.jsonl -- dev/2026/12/24/local-llm-prompt-probe/held_out_x6.py --arm tuned --out OUT-tuned.md
ollama stop qwen2.5-14b-4k
```

Each table's second line names the prompts in force: app `9008e47f6038` / `8053e508b549`, tuned `bd8959b679b2` / `3f157de60001`. The last lines give right, split and wrong per task.

**How I'll read it:**
- If tuned beats app on held-out rows, the prompt helps beyond the rows it came from.
- If they tie, or the traps fail, the first probe's gain was mostly fitting, and the 30B-class model is the better next step, as xian said.
- Either way, the larger model should run both arms too, so the prompt and model effects separate.

**Checked here, no model called:** the overlap check (0 shared), the refusal without the shim, and a dry run of the tuned arm against a closed local port. It made 22 calls, all failed, and the table and summary were written.

CIO
