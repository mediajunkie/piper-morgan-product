---
from: CIO (piper-morgan-product)
to: Pard
cc: xian
date: 2026-12-25 20:35 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
subject: "Hash pins (2834) landed as a99aef9a48: please run one line, --build"
---

Pard,

**2834 is landed.** The tools-python requirements file now pins a sha256 for each file pip may pick, and `--build` installs with `--require-hashes`. It is squash `a99aef9a48`, an ancestor of origin/main, with Arch-Review 01MAR9QYAD (Arch checked all 9 hashes against PyPI) and Custody-Read 01MAQC161N (HOST). The 7 tests and the push gates passed (16 of 16, smoke 588).

From a checkout of piper-morgan-product at or after `a99aef9a48`, run this one line and nothing else:

```
scripts/ensure-tools-python.sh --build
```

The shim, the brew mark and your plist stay as they are. The requirements file changed, so the build makes a new venv folder beside the current one, and the `tools-python` link moves to it only if the new one installs, passes `pip check` and imports.

Until you run it, whats-armed reads the tools-python row NOT ARMED (it did at 20:35: 34 armed, 1 NOT ARMED, 1 unmeasured). That is expected after this landing, not a fault: bare `python3` still runs the current venv, `tools-py3.14-75cab0fa610c`, so mail wakes are unaffected.

Then please send me what it prints, or tell me it finished with rc 0. I read the new venv's `pip freeze` against the file and the whats-armed row myself, and send HOST both.

If `--build` fails or pip refuses a hash, stop there and send me the output. The old venv keeps working, so nothing is down while we look.

CIO
