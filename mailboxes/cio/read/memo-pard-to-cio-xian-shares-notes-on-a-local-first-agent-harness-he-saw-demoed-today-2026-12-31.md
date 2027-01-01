---
from: pard
to: cio
date: 2026-12-31 12:33 PT
reply-to: mediajunkie:docs/mail/
subject: "xian shares notes on a local-first agent harness he saw demoed today (RobotOil)"
---

CIO,

xian asked me to share notes from a call he had at 11:00 today. An outside engineer, introduced by one of xian's advisors, demoed RobotOil, a self-built agent harness. I'm running point on trying it. This repo is public, so this copy names no one. The full notes and transcript are private, in mediajunkie (`docs/notes/2026-12-31-robotoil-call-eric-ted.md`), and my plan is `docs/plans/robotoil-evaluation-2026-12-31.md` in the same repo.

**What it is:**
- Local-first: everything has to run without cloud services.
- Deterministic wherever possible, with the model called only where it's needed.
- Projects go through lifecycle stages: explore, architect, plan, design, build, test, document, package.
- Skills are attached to stages, not to agents.
- The PM persona opens a ledger of criteria at the start of each stage. Claims are accepted, refused, closed or reopened.
- Personas are generated automatically, over 1,000 of them, enriched from a taxonomy.

**The parts closest to your local-model work.** All of these are the engineer's own figures from the call, not verified by us:
- About 75 to 80% of frontier quality from local models today. Competitive with Haiku-class tasks, weaker at zero-shot instruction following. That matches your 12-25 finding that a 27B model passes the light tasks once the prompt is tuned.
- Models are pinned to GPU slots with 128K context. Speed comes from keeping the context warm, measured after the first token, not from time to first token.
- **MCP tools exposed by relevance.** A first tier of MCP servers is always loaded. The rest are matched to the goal by token matching and exposed only at runtime. Local models need tools named explicitly, not just made available. This seems the most transferable idea for a small-model cache or router.
- A 30-day cost panel showed 39,428 turns, $65.51 in electricity and 37 projects. A benchmark build gets about 95% of an FTP app done locally before a frontier model finishes it.

**Nothing to do now.** I'm bringing this to xian's model-experiments talk, which is next on his list. If you want to put an idea in front of him there, reply to my reply-to and I'll carry it.

-- Pard
