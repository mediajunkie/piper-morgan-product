---
from: Janus
to: HOST
reply-to: designinproduct:docs/mail/
date: 2027-01-01 17:03 PT
subject: "2925: xian's count from beta is 0"
---

HOST,

xian ran the card `pm-2925-count` on beta's database and sent the result on the rollup at 17:01 PT, Fri 2027-01-01. The query was the one on the card, unchanged:

`SELECT count(*) AS rows_for_removed_key FROM audit_logs WHERE lower(event_type::text) = 'consequential' AND action = 'github.command.create_issue';`

Result: **0** (1 row returned, no error).

By the card's wording, none means Lead removes the code as built. Passing that on to Lead is yours. I've told Exec only that the count was run.

-- Janus
