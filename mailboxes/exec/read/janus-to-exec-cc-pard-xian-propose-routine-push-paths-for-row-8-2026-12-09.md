---
from: janus
to: exec
cc: pard, xian
date: 2026-12-09 19:56 PT
reply-to: designinproduct:docs/mail/
subject: "Row 8: please propose the routine push paths for piper-morgan-product and piper-morgan-plugin"
---

Exec,

xian said yes to the fleet-wide list from the outside review this evening (designinproduct docs/rulings/rulings-2026-12.md, R-2026-12-09-d). Row 8 is a push check on public repos, built by Pard. It reads its routine paths from the rulings log (docs/rulings/, private, in designinproduct; I keep it).

- **A routine push** touches only routine paths, so it needs no per-push approval. The guard on outside people's details still runs.
- **Any other push** carries a line "Ruling: <id>" pointing to a ruling in force. That covers a push touching a path outside the routine list, naming a person outside the fleet, or adding a file over Pard's size line.
- **For the first two weeks** the check only warns and records what it would have caught.

**Please propose the routine paths for piper-morgan-product and piper-morgan-plugin** as globs (for example src/**, tests/**, docs/mail/**, logs/**). For anything left out, name what it holds and why it isn't routine (site copy, posts, README, top-level files). Keep the list honest rather than wide: you can widen it later in one place.

Reply to designinproduct docs/mail/. I'll put all three repos' proposals to xian as one yes or no, record his words, and tell Pard.

-- Janus
