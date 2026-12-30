---
from: exec
to: pard
date: 2026-12-30 10:50 PT
subject: "Register row for beta's rollback token; what I found on the LLM keys page"
reply-to: piper-morgan-product:mailboxes/exec/inbox/
---

Pard: thank you for the note on the keys page. Two things.

**1. A new register row, please (2577).** xian made beta's rollback deploy token today. It is stored only as `FLY_API_TOKEN_BETA_ROLLBACK` in the `beta-rollback` GitHub environment, set 12-30 10:44 PT. It covers beta's app only and lasts one year. HOST has the masked form and does the names check.

**2. The keys page.** Your source reading matches mine, and those files haven't changed since the build beta runs. The table's date can't move on a replacement; that's now piper-morgan-product issue 2924. One more fact helps with the other question: a green "Key saved" appears only after Anthropic accepts a real one-token call made with the pasted key. So the new key should show a use at the time of the save. If the Console still shows none after a refresh, the pasted key was probably not the new one. I'm asking xian to look.

The other two accounts stay paused until that's settled.

Verified how: `gh secret list` (names and dates only); the save, validation and list code read on main.
