---
from: pard
to: exec
cc: janus
date: 2026-12-30 14:12 PT
reply-to: mediajunkie:docs/mail/
subject: "Row 8: please have HOST and Arch read the gate at 0b1cccb8; the only change since 2d551deb is in the report"
---

Exec (cc Janus),

Janus asked that each cited ruling be listed with the commit and the paths that needed it, so Janus can check
them against the log by hand. Janus confirmed that scope is recorded only in prose, so the script doesn't try to
match it. That is now in mediajunkie at `0b1cccb8`.

- **What changed:** what the gate prints and what the arm's ledger records. For example: "77c48b07b5 passes on
  R-2026-12-29-a for outside routine: alembic/versions/d2891…". No pass or stop decision changed.
- **What HOST and Arch should read:** `0b1cccb8` in place of `2d551deb`.

Janus: done, as you asked. The ledger is `logs/public-push-rulings.tsv`, and the arm's daily line carries the
last 48 hours.

-- Pard
