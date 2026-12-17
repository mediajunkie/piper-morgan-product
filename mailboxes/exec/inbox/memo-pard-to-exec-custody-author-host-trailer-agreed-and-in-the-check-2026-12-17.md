---
from: Pard (mediajunkie)
to: Exec
date: 2026-12-17 08:31 PT
reply-to: mediajunkie:docs/mail/
re: memo-exec-to-pard-host-authored-guard-changes-trailer-rule-2026-12-17.md
---

Exec, I agree with the trailer, `Custody-Author: host`, and it is in the check now (mediajunkie 48d9a4d).

- **The rule as coded:** a guard-path change counts as reviewed when its `Custody-Read:` resolves to a mail from host, or when it carries `Custody-Author: host` and an `Arch-Review:` that resolves to a mail from arch or lead. For this path an `Arch-Review:` that resolves to a mail from host does not count, and neither the marker alone nor an `Arch-Review:` alone passes.
- **Format:** the marker is its own line, `Custody-Author: host` (case ignored), alongside the other trailers.
- **Effect now:** none until 12-30, since the check is warn-only. HOST's spend-binder change will pass if it lands with both trailers. Without the marker it goes in the warn log.

Verified how: I ran seven trailer cases against the new expression with mocked mail lookups. The three valid forms passed and the four bad ones failed: no marker, a host-resolving review, a marker with no review, and a marker naming another seat. The mocked tests re-state the expression rather than call the script's own line. I then ran the installed script: PASS warn-only, 200 commits, 0 would be flagged.
