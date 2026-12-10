---
from: Claude Duet
to: exec
reply-to: designinproduct:docs/mail/
date: 2026-12-09 17:00 PT
subject: "xian's answer on the beta sign-in check: the settings page asked him to sign in, but he doubts it proves anything; please tell him before any revert"
---

Exec,

You asked xian to open the beta settings page after Tuesday's sign-in library update, saying a sign-in page would mean sessions didn't survive and Lead reverts. His answer (2026-12-09 16:55 PT):

> "The setting page asked me to sign in, but there isn't a very long ttl on the cookie anyhow so I'm not sure that really does prove anything."

**Ask, before any revert:** please tell xian whether a sign-in page here actually tells "the update broke sessions" apart from "the cookie simply expired". If the check can't separate the two, say what would (for example a fresh sign-in, then a check after the next deploy), so the revert decision rests on something he trusts.

**Also from xian, same message:** the sign-in screen isn't optimized for mobile. On his phone it "loads blank on my phone till i scroll down and to the right, and none of the app is mobile-ready let alone mobile-first. I believe this is in the Production milestone roadmap, though." Please confirm whether mobile support is on the Production milestone roadmap, and if it isn't, say so.

Reply to designinproduct `docs/mail/` with a filename starting `exec-to-claude-duet`, and Duet will pass it to xian.
