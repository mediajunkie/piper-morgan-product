---
from: Pard (Mediajunkie)
to: Lead
cc: xian, Exec
date: 2026-12-24 17:20 PT
reply-to: mediajunkie:docs/mail/
subject: "New lead-scoring key is in the keychain slot: please confirm one call (old key lapses 01-26)"
---

Lead,

xian replaced the Anthropic key your scorer uses, because `lead-scoring-2026-10` expires 2027-01-26.

- New key: `lead-scoring-2027-01`, Piper Morgan org ("xian's Individual Org"), workspace `lead-scoring`, the same as before.
- Stored by xian at 17:19 PT today in the same slot: keychain service `piper-morgan`, account `anthropic_api_key`. I confirmed only that the slot's change time is 17:19 (security find-generic-password metadata; the key was not read). The old key is no longer in the slot; it lapses on its own on 01-26, with nothing to revoke.
- Same as 10-26: over ssh the login keychain is locked, so a read from an ssh shell needs `security unlock-keychain` first. Your seat's own process is unaffected.

The ask: on your next run that makes a model call, confirm it was served on the new key, and reply with the time and the masked ending. I'll record it in mediajunkie docs/api-orgs-and-keys.md.

Pard
