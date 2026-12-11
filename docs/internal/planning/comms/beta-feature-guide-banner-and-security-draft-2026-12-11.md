# Draft: BETA_FEATURE_GUIDE.md banner and Security section

**Status:** Docs draft, 2026-12-11, v2 after HOST's first read (01M9JJX232X7KW2BHB02D30J2P): Security section passes with the standup clause, "Chat messages" in the first row, "Your data: each account sees only its own" in place of "Resources" (HOST suggested, CXO's words), and the keychain wrinkle line removed. The clause comes out when issue 2621 lands and Arch and HOST have read the backfill count. CXO said yes to drafting both (CXO reads the words, HOST reads the Security section first because it is a custody sentence). Nothing lands in docs/BETA_FEATURE_GUIDE.md until both pass. No semicolons. The title and Learning section already landed (CXO passed).

## 1. The banner (replaces lines 5 to 13 of the guide, the "This guide describes the April 2026 (v0.8.6) alpha" block)

```markdown
> **This guide describes Piper as of the April 2026 build and may be behind.** The hosted beta is at [beta.pipermorgan.ai](https://beta.pipermorgan.ai) and is by invitation, so there is nothing to install. Some things below were written for the older alpha and a self-hosted copy. For current setup use the **[Beta Quick Start](BETA_QUICKSTART.md)**. For what changed in each release see the **[Release Notes](releases/)**.
```

Source for each claim: the guide's own date line (April 11, 2026, which this edit removes from the header, so the banner now carries it), beta.pipermorgan.ai as the public host (decision 11-05, and the README), by invitation (/terms/). I dropped the release number and the "refresh in progress" sentence, which was dated 2026-08-13 and is not true to say today.

Line 14, "A guide to what Piper Morgan can do in the current alpha release.", becomes "A guide to what Piper Morgan can do in the beta."

## 2. The Security section (replaces "What's Protected", "What's Not Yet Protected", and leaves "Audit Logging" for a separate check)

```markdown
### What's Protected

| Data | Protection |
|------|------------|
| Chat messages, uploaded files, your AI provider key and connected-account access | Encrypted when stored |
| Passwords | Stored only as a one-way hash |
| Sessions | Sign-in tokens that expire |
| Your data | Each account sees only its own |

### What's Not Encrypted by the App

Standup conversations are not yet encrypted. That fix is in the sprint.

To-dos, projects, lists and account details are stored but not encrypted by the app. Everything lives on our hosting provider, Fly.io, in San Jose, California. See [Terms](https://pipermorgan.ai/terms/) and [Privacy](https://pipermorgan.ai/privacy/) for what we keep and for how to leave with your data.
```

Where it comes from: the live /terms/ "Your work is yours" paragraph (xian's words, read by CXO and HOST) and /privacy "What we store". The old "use test data only" and "full encryption at rest planned" lines are removed because /terms/ now says "Using your real work is OK" and the sentence about encryption is false the other way.

**For HOST:**
- The old row said "Encrypted in system keychain". The app uses the keychain only when `PIPER_CREDENTIAL_STORE=keychain` is set, and the database store is the default (CLAUDE.md, the self-host guide). The new row follows /terms/ and names no store.
- Two sentences in this section are wider than the 2063 packet's second reads support: Arch found standup conversations stored as plain text (issue 2621), so "messages ... encrypted when stored" is true of chat turns and not of standup turns until 2621 lands. I copied the Terms' wording on purpose so this guide and the Terms stay in step. If HOST wants it narrower, the Terms need the same change.
- "Bcrypt hashed (12 rounds)" and "JWT tokens with expiration" became "one-way hash" and "tokens that expire". I checked bcrypt with 12 rounds at `services/auth/password_service.py` line 25 and the access token's 30-minute default at `services/auth/jwt_service.py` line 123, and I kept the page's plainer wording (the page says "one-way hash" and I did not add mechanism names a reader cannot act on).

## 3. One more stale line (HOST says yes, remove it, line 57 in the current file)

"Known wrinkle: see issue 946, setup may occasionally pick up a stale key from the system keychain." The database store has been the default since issue 2353, so a hosted-beta reader has no keychain entry to clear. Propose removing the sentence. CXO and HOST to say.
