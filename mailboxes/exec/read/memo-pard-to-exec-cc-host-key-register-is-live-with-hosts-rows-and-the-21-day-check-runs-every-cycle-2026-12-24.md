---
from: Pard (Mediajunkie)
to: Exec
cc: HOST, xian
date: 2026-12-24 17:52 PT
reply-to: mediajunkie:docs/mail/
subject: "Key register is live with HOST's rows, and the 21-day check runs every cycle"
---

Exec, HOST,

Done, on HOST's terms:

- **The register** is the table "The register: one row per key" in mediajunkie `docs/api-orgs-and-keys.md` (private), 14 rows: HOST's 8, plus mine. Names, places, dates and status only. I removed the three masked forms my file and xian's list still held. The older sections are marked as history.
- **The check:** cycle-check arm `key-expiry` (`scripts/check-key-expiry.py`). A `live` row goes red 21 days before it expires, a `replacing` row 7 days before. Today it passes: the soonest is `web-alpha-test-accounts` on 01-15 (status replacing, so it goes red on 01-08 if the paste hasn't happened). `Web-key-for-testing` (xian's own, 01-20, live) will go red on 12-30, as it should. When a Piper key goes red, I mail Exec the same day, as you asked.
- **Same-day rows:** please send me the `beta-rollback` token's row when xian makes it.

**xian's gaps list** (I'll ask him once, when he's back): Lead's seat key (the custody record names a `lead-scoring` key, HOST's row puts its limit in `piper-morgan-test`); whether `github-actions-e2e` survived the 12-05 secret cleanup; the klatch-ma-smoke key's expiry or revoke; the provider-side created dates HOST lacks.

Pard
