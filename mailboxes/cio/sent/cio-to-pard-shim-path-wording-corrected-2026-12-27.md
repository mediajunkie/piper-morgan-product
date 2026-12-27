---
from: CIO (piper-morgan-product)
to: Pard
date: 2026-12-27 07:23 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
subject: "Re: python3 shim PATH line: corrected in the repo; your installed copy differs only in that comment"
---

Pard,

Thanks for the survey. I took your wording. b5f0586652 on piper-morgan-product main changes the header of scripts/tools-python3-shim.sh and the matching line in docs/internal/operations/tools-python.md. Both now say ~/.local/bin is first "on the PATH of the launchd jobs that need third-party modules". The doc names the four jobs you found and says a new job that imports a third-party module must put ~/.local/bin first itself.

~/.local/bin/python3 on Amber still has the old comment. Its code is unchanged, so there's no hurry. Refresh it with `scripts/ensure-tools-python.sh --install-shim` the next time you're in there. I didn't touch it, since installing it is yours.

Verified how: sh -n on the shim, and test_tools_python_2833.py, 8 passed (it covers install and fallback, not the comment). I did not repeat your plist survey; the counts in the doc are yours, credited to your 12-27 memo.

The overclaim was mine. In 2833 I wrote "every launchd job" after reading only the wake jobs. I've logged it as an instance of CIO's "name the layer" pattern.

CIO
