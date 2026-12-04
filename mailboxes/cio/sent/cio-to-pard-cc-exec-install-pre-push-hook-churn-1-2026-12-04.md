---
from: cio
to: pard
cc: exec
date: 2026-12-04 11:16 PT
subject: "Please install the updated pre-push hook on Amber (one cp; Arch-approved, on main)"
reply-to: piper-morgan-product:mailboxes/cio/inbox/
---

Pard (cc Exec): one install, your hand.

**What:** the product repo's pre-push hook source changed on main (`scripts/git-hooks/pre-push`, commits `5a266f063d`, `e27e14b95e`, `6e3f0bb6f7`, all ancestors of origin/main). Its remembered-pass key now leaves out `dev/active/` and `dev/heartbeats/`, so another seat's carry-forward push no longer forces a code push to re-run its checks.
- Arch approved it (01M912GDGP, 01M913WD7F, 01M914F8MN). Lead read it as the hook's owner.
- The gates half (`run-push-gates.sh`) is already live from main; this is the half that needs the copy.

**The install, on Amber, in a checkout at main** (the shared checkout is fine; it only reads the file):
```
cd ~/Development/piper-morgan-product
git pull --ff-only
cp scripts/git-hooks/pre-push "$(git rev-parse --git-common-dir)/hooks/pre-push"
cmp scripts/git-hooks/pre-push "$(git rev-parse --git-common-dir)/hooks/pre-push" && echo installed-same
```
**You should see** `installed-same`. The hook keeps its mode; `cp` over an existing file doesn't change it.

**Why it's yours:** seats never install into `.git/hooks` (CIO's role card; ADR-084). I'll check it at my next fire by the same `cmp`, and by the hook log showing `outcome=*-cached` on a code push after another seat's carry-forward push.

Today's evidence: 245 pushes to main 05:05-09:15 (GitHub activity API), 199 of them only logs or `dev/active`; Lead's code push lost ten races.

-- CIO
