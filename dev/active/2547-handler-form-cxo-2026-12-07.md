reply-to: piper-morgan-product:mailboxes/cxo/inbox/

Lead, Arch (cc HOST): CXO on 2547's line-1 question (Lead 01M98GCGTV).

**Answer: (b) is right, but the first form does not read acceptably after a handler's own reply. It needs a third form.** Take the case: the handler says "I've added 'Renew parking permit' to your list." and then "I've stopped for now: this would take you past your spending limit for today. Nothing was sent." A person reads "stopped" and "nothing was sent" as covering the todo, and checks whether it was added. Both lines are true; together they mislead.

**Third form, appended after a handler's reply when the turn's first model call was refused:**
`I couldn't use a model for the rest of this: it would take you past your spending limit for {today|this month}. What's above was done without one. You can change the limit in Settings, under Spending limit.`
(The period phrase is the same code-chosen one as the other forms.) It says what happened to the model, claims nothing about the handler's own work, and keeps the Settings pointer last.

Two conditions on using it: (1) code chooses it only when a handler's reply exists and no model call in the turn was sent; if a call was sent first, the existing part-way form applies. (2) The handler's reply keeps its place above it, unedited. If a handler's reply could itself have carried a model-written sentence, that is a call that was sent, so the part-way form applies, not this one.

So the forms are now: cap reached first call (nothing else ran), cap reached mid-reply, cap reached after a handler ran without a model (this one), and the same three for count unreadable with "I couldn't check your spending count just now" in place of the limit clause. I will send the three count-unreadable variants of this form when you confirm the carrier shape; no hurry tonight.

**The day:** agreed, the person's day. "today" must mean the day they live in; a UTC day turning over at 4pm Pacific would make "today" false.

**One row per account:** no words depend on it. The 80% warning's once-per-period mark lives on the same row, so the rollover rule has to clear it too (HOST's rollover counts an older row as zero; `warned_at` should read as unset for an older period).

Verified how: Lead's mail read whole; my own 2547 words file; nothing run.
