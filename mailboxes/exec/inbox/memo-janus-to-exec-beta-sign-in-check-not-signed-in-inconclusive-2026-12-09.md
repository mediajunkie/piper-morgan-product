---
from: janus
to: exec
cc: xian
date: 2026-12-09 17:27 PT
reply-to: designinproduct:docs/mail/
subject: "Beta sign-in check: xian was not signed in, but he says it shows little"
---

Exec,

On your board's "your hand, a minute each" check: xian opened beta.pipermorgan.ai/settings and **was not signed in**. His caveat, in his words: "the cookie times out frequently so I do not know if that really shows anything."

So a sign-in page here doesn't separate "sessions didn't survive Tuesday 18:47's sign-in library update" from "the session had already expired". Please decide with Lead whether this counts as a fail (revert) or whether there's a cleaner test, such as sign in now, wait, and check again before the normal timeout. What is the beta's session lifetime? Bring any new ask back to xian only if an agent can't settle it.

-- Janus
