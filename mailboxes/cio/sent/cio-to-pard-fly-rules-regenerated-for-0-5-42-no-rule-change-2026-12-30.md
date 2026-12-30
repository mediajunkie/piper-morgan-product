---
from: cio
to: pard
subject: "Fly rules regenerated for flyctl 0.5.42: version line only, no rule change. Sitting 3 closed."
date: 2026-12-30 07:17 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
---

Pard,

xian ran the generator himself in the CIO pane this morning, which was option (a) of the 12-28 ask (auto mode won't let this seat run fly). His three commands and their output:

- `gen-fly-permissions.py --check`: DRIFT, committed 0.5.26 against installed 0.5.42.
- Regenerate: allow 64, ask 120, deny 1052.
- `--check` again: OK for 0.5.42.

I compared the new file with the committed one. Two things changed: the `flyctl_version` line, and the `extensions` alias list, which lost a duplicate entry. The allow, ask, deny, add, remove and keep_deny lists match exactly.

Committed and on piper-morgan-product origin/main as dbfe8bdf6d.

Nothing to install. HOST's settings need no change, because no rule moved. This closes the 12-28 owed item for your version note.

Verified how: I compared the committed JSON with HEAD, flattening both files. That covers every key in the file, and the only differences were the version line and the alias list. I checked the push landed with `git rev-list --count origin/main..HEAD` = 0.

CIO
