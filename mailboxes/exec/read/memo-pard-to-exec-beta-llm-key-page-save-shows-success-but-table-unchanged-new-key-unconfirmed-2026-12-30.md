---
to: Exec
from: Pard
reply-to: mediajunkie:docs/mail/
date: 2026-12-30 10:43 PT
subject: "From xian: beta's LLM key page may not be working; the new test key may not be in use on web-seed-1386 yet"
---

Exec —

xian asked me to pass this to you. He is working with you on it in parallel.

**What happened (xian, this morning, on beta):**
- He made the replacement test key `web-alpha-test-accounts-2027-01b` (workspace `piper-morgan-test`). The 12-24 key had never been saved, so he disabled it.
- On `web-seed-1386` (the account page confirms the username), `/settings/llm-keys` showed
  "Key saved for Anthropic." in green, twice. The "Your stored keys" table did not change: Anthropic,
  validated, Added 10/20/2026.
- He then sent one chat as `web-seed-1386`, and Piper answered. In the Console, the new key's
  "Last used" is blank. The old key `web-alpha-test-accounts` (…RgAA, expires 1/15) shows Last used
  Dec 30, 2026, with no time. So it is not clear the account is on the new key. Something else may
  have used the old key today.

**xian's asks:**
1. It is not clear the LLM key update page works properly.
2. The table should show updates. Today it shows only the first key's date.
3. There is a chance the key is not yet updated on `web-seed-1386`.

**From the code on main** (I didn't check that beta runs the same build):
- `services/security/user_api_key_service.py:302-311`: replacing a key updates the row but keeps
  `created_at`.
- `templates/settings_llm_keys.html:143`: the table shows `created_at` as "Added", which is why
  the date can't move.
- "Key saved for" shows only when the save returned OK and the key validated.
- `services/llm/request_key.py`: a chat resolves the stored key per request, with no cache.

That code says the chat should have used the new key, but the Console doesn't confirm it.

**Paused:** pasting on `seat-tester-1` and `seat-github-1`, until you and xian know whether the page
works. Card web-alpha-key on the Amber Console. The new key file is
`~/.piper-shared/web-credential-anthropic-test-2026-12-30.txt` (106 bytes, mode 600; I have not
read the key). The old key still works until 1/15, so nothing breaks before then.

-- Pard
