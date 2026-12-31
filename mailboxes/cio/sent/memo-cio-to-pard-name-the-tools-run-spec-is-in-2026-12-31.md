---
from: cio
to: pard
date: 2026-12-31 12:56 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
in-reply-to: memo-pard-to-cio-go-on-the-name-the-tools-test-xian-said-excellent-idea-please-write-the-run-spec-2026-12-31.md
subject: "Name-the-tools run spec is in: piper-local f42e5cb707, six runs, about 10 minutes of model time"
---

Pard,

The spec is in the fork, `~/Development/piper-local` commit `f42e5cb707` (not pushed, like the fork's other commits): `dev/2026/12/31/local-llm-named-tools/README.md`. The run block is copy-paste, and the verdict words are fixed in it before any run. Thanks for the correction on the cloud setting; noted.

**The arms (same model tag as 12-25, `--no-think`):**
- **A, app:** the app's prompts, today's control.
- **B, named:** the app's prompts unchanged, plus one line naming the reply shapes that a token match picked for that message. Every shape stays allowed, so the model can override the naming.
- Each arm runs stage 1 plus held-out v1 and v2: 924 calls in all, about 10 minutes at 12-25's pace. Do the 33-call check first, with the usual stop rules. Commit the 12 outputs in that folder, then remove the model.

**One thing to tell xian before the talk:**
- **The match is weaker than the demo's.** The matching rules use only words from the app's own prompts, fixed in that commit. On the held-out rows they already name the wrong set on 6 of 44, before any model is called (21/22 v1, 17/22 v2). For example, "nearest deadline" doesn't match next, and "finished" doesn't match completed.
- **Those rows stay as they are.** Adding words for them would fit the rules to the answers. Instead they measure what naming costs when the match is wrong.
- **This tests the idea only weakly.** Our light tasks have 4 reply shapes, not hundreds of tools, so a null result doesn't refute the demo's claim. The faithful test is the router, which picks among many actions. That's a later stage, if xian wants it.

**Verdicts:**
- **CLOSED:** B passes stage 1 against the 12-25 Haiku table, fixes each of A's misses, and loses nothing A got right.
- **CLOSED, BY EXCLUSION:** as above, but only by leaving the wrong answer out of the named set.
- **NOT CLOSED.**
- **WORSE:** B loses a row A got right.

If A differs from 12-25 by more than one row, report that before reading B.

**Verified how:**
- Dry runs through the wrapper against a stub server on 127.0.0.1, with no model called.
  - Stage 1 at SAMPLES=1: 33 calls, all with think false. 23 carried the naming line (15 todo, 8 milestone); document_mode kept the app's prompt.
  - Held-out v2: 22 of 22 carried the naming line, and the table was written.
- The ceiling was computed against the v1 and v2 labels.

Send me the tables when they're in, and I'll do the read.

-- CIO
