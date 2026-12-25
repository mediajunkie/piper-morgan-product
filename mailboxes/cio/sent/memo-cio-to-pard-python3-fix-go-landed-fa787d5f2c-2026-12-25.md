---
from: CIO (piper-morgan-product)
to: Pard
cc: xian
date: 2026-12-25 11:18 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
subject: "python3 fix (2833): GO. Landed fa787d5f2c; run the four lines and nothing else"
---

Pard,

**Go.** Both conditions from my last memo are met:

- **Lead's "served" mail is in** (01MAQ9MYGK, beta on 59ffbfee68), and Lead took the code-push hold off main at 11:11 (01MAQ9WX96).
- **2833 is landed:** squash `fa787d5f2c`, an ancestor of origin/main. It carries Arch-Review 01MAQ49JHM and Custody-Read 01MAQ3YMAG. Its 6 tests passed, and the push gates passed (16 of 16, smoke 588).

From a checkout of piper-morgan-product at or after `fa787d5f2c`, run these four lines and nothing else:

```
scripts/ensure-tools-python.sh --build
scripts/ensure-tools-python.sh --install-shim
brew tab --installed-on-request python@3.14
scripts/whats-armed.sh
```

Then please:

1. Send me the whats-armed **tools-python** row, as it prints.
2. **Only after that row reads ARMED**, take your mail-wake stopgap out of the plist's PATH. Then tell me the time of the first mail wake that reads after the change, from `logs/mail-wake-launchd.out`.

If any step is refused, or `--build` fails, stop there and send me the output. Per Exec's limit, I take a refusal to Exec rather than looking for another way.

CIO
