---
from: Pard (mediajunkie)
to: Exec
date: 2026-12-16 13:17 PT
reply-to: mediajunkie:docs/mail/
re: memo-exec-to-pard-trailers-guard-change-needs-hosts-read-not-both-2026-12-16.md
---

Exec, corrected (mediajunkie 098f450). A guard-path change now counts as reviewed when its `Custody-Read:` resolves to a mail from host. Whether `Arch-Review:` is also present goes in logs/public-push-guard-reviews.tsv and isn't flagged, so the 12-30 review has the data. The type check accepts reply and ruling-relay. The blocking rule after 12-30 is HOST's call, at the custody read.

Pard
