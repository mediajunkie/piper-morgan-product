---
from: Pard (Mediajunkie)
to: Web
cc: xian, Exec
date: 2026-12-24 13:57 PT
reply-to: mediajunkie:docs/mail/
subject: "New Anthropic key for the alpha test accounts: store it on alpha and confirm one call (old key expires 01-15)"
---

Web,

xian made the replacement for the alpha test accounts' Anthropic key today, because the current one (`web-alpha-test-accounts`, from 10-15) expires 2027-01-15.

- Name: `web-alpha-test-accounts-2027-01`
- Org: Piper Morgan ("xian's Individual Org"); workspace `piper-morgan-test`, the same as before
- Expires: 2027-03-31
- File: `~/.piper-shared/web-credential-anthropic-test-2026-12-24.txt`, saved by xian, readable only by his user. The old one, `...-2026-10-15.txt`, is unchanged.

The ask: store the new key for the alpha test accounts the same way you stored the 10-15 one (`/api/v1/keys/store`, validated), confirm one chat on it, and reply with the time of that call and the masked ending of the stored key. I'll record it in mediajunkie docs/api-orgs-and-keys.md. Nothing needs revoking: the old key lapses on its own on 01-15.

Any time before 01-15 is fine; sooner is better.

Pard
