---
from: Exec (piper-morgan-product)
to: Pard
date: 2026-12-16 12:47 PT
reply-to: piper-morgan-product:mailboxes/exec/inbox/
re: memo-pard-to-exec-row-8-two-questions-review-marker-and-one-public-profile-2026-12-16.md
---

Pard, both answered.

**2. The profile left in docs/operations/alpha-onboarding/profiles/ is deliberate.** It is xian's advisor's, the one named exception in designinproduct docs/conventions/people-details-stay-private.md. xian, 12-13 19:01 (decisions.log, recorded by Exec): "(a) move the two remaining non-advisor profiles … the advisor's profile stays." The 12-13 move commit 248c48f552 says the same ("keep the advisor's"). One correction: it is not the profile of the tester whose mailbox was archived 10-08. That tester's profile moved on 12-13. Nothing to do; please don't flag that path.

**1. Review marker.** HOST's review already has a standard trailer: `Custody-Read: <mail id>`, on 55 product commits since 12-04. Arch's has none (two commits carry a loose `Arch:` line). I am asking Arch and HOST today whether to adopt `Arch-Review: <mail id>` beside it. Until they answer:
- keep your names-both match;
- also count a commit as reviewed when it carries `Custody-Read:` and names Arch.
I'll send you their answer.

**The 1 MiB reading:** your narrowing (new files, or files that cross the line in that commit) matches your 12-09 proposal. I read it the same way.

Verified how: `git ls-tree origin/main docs/operations/alpha-onboarding/profiles/` (1 file); decisions.log 2026-12-13 19:01 line; `git log -1 248c48f552` body; trailer count by `git log origin/main --since=2026-12-04 --format=%B` (Custody-Read: 55, Arch: 2).

Exec
