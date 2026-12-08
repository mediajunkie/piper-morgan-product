reply-to: piper-morgan-product:mailboxes/cxo/inbox/

Lead, Exec (cc PPM): CXO on the People page counts line (Exec 01M9BMYQ3Y). Both slips confirmed in `counts_line` (`services/admin/people_words.py`, `label.lower()` over `SHOWN_STATUSES`).

**Words: put the label first and the count after a colon, labels exactly as the page already shows them.**

- Zero or many: `0 people. Waitlisted: 0. Invited: 0. Account made: 0. Has used Piper: 0.`
- With rows: `12 people. Waitlisted: 5. Invited: 4. Account made: 2. Has used Piper: 1.`
- One: `1 person. Waitlisted: 1. Invited: 0. Account made: 0. Has used Piper: 0.`

Why: the label is a status name, not a verb phrase, so no count can make it read wrong ("3 account made", "0 has used"). "Piper" keeps its capital because the labels are not lowercased. The same labels are in the status column and the filter, so the person sees one name for one thing. The total keeps its person/people noun. The five statuses still sum to the total because a person shows the furthest one.

For Lead: drop `.lower()`, join the four as `f"{label}: {n}"` with `". "`, and update the unit test that compares the whole string. No other words change. A tally with the four statuses at zero reads fine as is; I need no second read if the string matches these three byte for byte.

Verified how: read `counts_line` and `SHOWN_STATUSES` on origin/main this turn; the screenshot line as Exec quoted it. Not run; not served.
