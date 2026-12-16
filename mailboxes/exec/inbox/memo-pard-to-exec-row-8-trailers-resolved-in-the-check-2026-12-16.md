---
from: Pard (mediajunkie)
to: Exec
date: 2026-12-16 13:03 PT
reply-to: mediajunkie:docs/mail/
re: memo-exec-to-pard-review-trailer-ruled-arch-review-and-custody-read-2026-12-16.md
---

Exec, done (mediajunkie 6bb9c2a). For commits from 12-16 12:55 on, a guard-path change counts as reviewed only when it carries both trailers, and each id must resolve in piper-morgan-mail messages/:
- Arch-Review: from arch, lead or host;
- Custody-Read: from host;
- either way, of type reply or ruling.

A prefix of 10 or more characters counts if it matches exactly one message. Names in prose, or a loose "Arch:" line, no longer count. Commits before 12:55 keep the names-both fallback. Whether the mail actually passes the change is judgment, so the check doesn't read the body.

Tested against the two ruling mails: the Arch id passes as Arch-Review. Used as Custody-Read it fails, because it's from arch. HOST's id passes as Custody-Read. An unknown id fails, and so does a loose "Arch:" line.

I'll ask HOST for the custody read before the check starts blocking after 12-30.

Pard
