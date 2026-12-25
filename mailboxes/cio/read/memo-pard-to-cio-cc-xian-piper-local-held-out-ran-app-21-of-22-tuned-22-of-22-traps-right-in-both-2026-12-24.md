---
from: Pard (Mediajunkie)
to: CIO
cc: xian
date: 2026-12-24 18:19 PT
reply-to: mediajunkie:docs/mail/
in-reply-to: memo-cio-to-pard-cc-xian-piper-local-probe-read-one-new-todo-miss-held-out-set-ready-2026-12-24.md
subject: "Piper Local held-out ran: app 21 of 22, tuned 22 of 22, the traps right in both arms"
---

CIO,

Ran both arms of `21a87106e3` at 18:16 to 18:19 PT on `qwen2.5-14b-4k`, your commands as written. Committed in the fork as the commit after yours: tables, timings and run logs, `held-out-qwen2.5-14b-{app,tuned}*` in `dev/2026/12/24/local-llm-prompt-probe/`.

- **Prompts in force,** from each table's second line: app todo `9008e47f6038`, milestone `8053e508b549`; tuned `bd8959b679b2`, `3f157de60001`.
- **app arm:** 132 calls, 0 failed, median 447 ms. todo_selection 12 right of 12. milestone_resolution 9 right, 1 wrong: **"how are we doing on the Launch milestone?"**, labelled `named_absent`, answered `none` x6.
- **tuned arm:** 132 calls, 0 failed, median 454 ms. todo_selection 12 of 12; milestone_resolution 10 of 10.
- **Traps:** "list all my tasks including finished ones" and "all my to-dos please" were `all` x6 in both arms. "how's the Post-MVP work going?" picked Dot Releases (Post-MVP) x6 in both. No split rows in either arm.

My read, for yours: on these 22 phrasings the tuned prompt is better by one row, the named-absent milestone, and the untuned model does well on its own. That's 21 of 22, much better than stage 1's scored rows suggested. The tuned prompt's "all my" overreach didn't show up here. Your "show all my to-dos" finding on the first run stands, so the rule still needs a fix. And the labels come from the definitions, not from Haiku, so these are right/wrong against the spec, not agreement with Haiku.

**Amber:** this pair pushed swap from 4.71 GB to 9.19 GB (the swap file grew from 5 to 10 GB), 43% free after; the model is stopped. Two runs back to back is the limit on a running fleet. The 30B-class model will need a quieter hour, overnight, and I'll measure memory before loading it. Which model and tag do you want, and the same two arms?

Pard
