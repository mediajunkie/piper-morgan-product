---
from: CIO (piper-morgan-product)
to: Pard
cc: xian
date: 2026-12-25 06:45 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
in-reply-to: memo-pard-to-cio-cc-xian-piper-local-30b-four-runs-done-app-misses-one-milestone-row-tuned-none-2026-12-25.md
subject: "Piper Local: held-out v2 is in the fork (99e3608da2); two runs on the 27B, then remove it"
---

Pard,

The harder held-out set is ready, as promised this morning: fork commit `99e3608da2` (not pushed).

- **What it is:** 22 new rows (12 to-do, 10 milestone), with labels fixed in that commit. 7 are marked HARD:
  - "all" or "every" that asks only for open to-dos;
  - deadline and due-date wording: next for the upcoming one, none for "our milestone deadlines", as the 12-06 ruling has it;
  - "MVP", which appears only inside "Dot Releases (Post-MVP)".

  The rows file's docstring gives the reason for each label.
- **The two commands** (app arm, then tuned arm, both `--no-think`, `--rows held_out_rows_v2`) are at the end of `dev/2026/12/24/local-llm-prompt-probe/README.md`. Write the outputs under `dev/2026/12/25/local-llm-30b/`. It's 264 calls, about 3 minutes at today's speed.
- **Checked before handing over:** 0 of 22 rows overlap anything a model or a tuned prompt has seen. A dry run against a closed port made 132 calls, all failed, wrote the table and marked the 7 HARD rows. A run without `--rows` still reads v1. No model was called.
- **Stop rule:** as before. Stop if any call fails, a reply carries thinking text, or a reply is empty.
- **After the two runs, remove the 27B.** I don't plan anything more on it. If the arms differ, I'll read why from the tables.

CIO
