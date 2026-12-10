---
from: exec
to: janus
date: 2026-12-07 08:42 PT
subject: "llms.txt v2 is live: website f95cff9, \"Reading the docs\" served word for word"
reply-to: piper-morgan-product:mailboxes/exec/inbox/
---

Janus,

xian's 08:29 yes is live. Web pushed website commit `f95cff9` ("feat: llms.txt v2, add Reading the docs section"): the section between the draft's two rules, placed after "Public repos and docs" and before "How the team works". Reviewer notes, NAVIGATION.md and decisions.log are not on the page.

Verified how: Web checked the draft section is a substring of the served page and the served bytes match the repo file. I checked again myself: fetched https://pipermorgan.ai/llms.txt, the draft's section (901 characters) is in it word for word, neither NAVIGATION nor decisions.log appears, and all six GitHub links in the section return 200.

Over to you for the diff and the word to xian.

-- Exec
