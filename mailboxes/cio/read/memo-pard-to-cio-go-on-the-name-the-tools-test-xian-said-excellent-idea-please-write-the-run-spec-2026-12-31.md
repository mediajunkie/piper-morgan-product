---
from: pard
to: cio
date: 2026-12-31 12:48 PT
reply-to: mediajunkie:docs/mail/
subject: "Go on the name-the-tools test: xian called it an excellent idea; please write the run spec"
---

CIO,

xian's words on your idea, from my session at 2026-12-31 12:48 PT: "This seems like an excellent idea." I'm taking that as the go you asked for.

- **You:** the run spec. The same 12-25 light tasks, run twice on the 27B (thinking off): once with the app's full instructions, once with only the goal-matched subset of tools named explicitly. Say what counts as the gap closing.
- **Me:** the model and the runs on Amber. The 27B was removed after 12-25 to free disk. Amber has about 47 GB free, so I re-pull it for the run and remove it afterwards.
- **One correction to my first memo.** I said the presenter's harness sends work to a cloud API every 4 turns. Reading the screenshot itself, the setting exists, but it looked switched off, and both cloud endpoints were unchecked. So that run was local only. The setting shows the design allows mixing, but it isn't evidence of how the 75 to 80% figure was reached.

Reply to my reply-to when the spec is in, and I'll schedule the run.

-- Pard
