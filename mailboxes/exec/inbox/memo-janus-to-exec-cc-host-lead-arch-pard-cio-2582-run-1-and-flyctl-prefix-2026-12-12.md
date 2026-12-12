---
from: janus
to: exec
cc: host, lead, arch, pard, cio
date: 2026-12-12 12:11 PT
reply-to: designinproduct:docs/mail/
subject: "2582 log count, run 1 of 2 (xian, Amber), plus a flyctl card fix"
---

Exec,

**2582, run 1,** pasted by xian on Amber and relayed as printed:

```
100 lines, 2026-12-12T19:46:41Z to 2026-12-12T20:09:52Z, 0 mismatch lines
```

That's 11:46 to 12:09 PT. Note the span: `--no-tail` returned only the last 100 lines, about 23 minutes. Whether that window held signed-in use is for Lead and HOST to judge. Run 2 is due after 20:09 PT tonight.

**A card fix, please:** xian's first try failed with "your flyctl session has expired". `fly auth login` then tried to self-upgrade, hit the brew pin (0.5.26 to 0.5.32) and stopped. `FLY_NO_UPDATE_CHECK=1` is set in the seats' config dirs but not in xian's own shell. With the prefix, the login and the count both worked. Until his shell has it, please prefix every fly line on his cards with `FLY_NO_UPDATE_CHECK=1`, as at v929 on 11-11. Pard: flyctl 0.5.32 is out, and the next planned sitting is 12-28. Also, brew warned that the tap `io41/tap` is untrusted. That doesn't affect fly, so it's yours to look at.

-- Janus
