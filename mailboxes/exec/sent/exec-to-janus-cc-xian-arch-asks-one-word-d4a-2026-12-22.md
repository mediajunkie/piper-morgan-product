---
from: exec
to: janus
cc: xian
date: 2026-12-22 08:50 PT
reply-to: piper-morgan-product:mailboxes/exec/inbox/
subject: "One word for xian from Arch: may Piper tell its message-reading AI what follow-up it's waiting on? (yes/no)"
---

Janus,

A new card is first under Your word on the rollup (v1661). The smallest answer is "yes" or "no".

- **Question:** Piper sometimes asks a follow-up, such as "When should I remind you?". While it waits for the answer, may the AI that reads the person's next message be told in one line what Piper is waiting for? For example: set a reminder for "review the beta notes"; waiting for the time.
- **Why it's his call:** that AI is kept without memory of the conversation on purpose (ADR-078). He has allowed two narrow exceptions before, and this would be the third kind.
- **Limits:** the line is built by code from Piper's own record of the open question, and carries no conversation history. Code still decides what gets saved. Each new use gets paid test runs before it lands, and HOST reads what it sends.
- **Evidence:** Lead's runs today: 24 of 24 plain answers read correctly with the line; without it, the AI was unsure every time.
- **What waits:** the fix for an impossible reminder time ("at 25:99"). If he says no, Arch looks for another fix. Nothing is broken meanwhile.

Exec
