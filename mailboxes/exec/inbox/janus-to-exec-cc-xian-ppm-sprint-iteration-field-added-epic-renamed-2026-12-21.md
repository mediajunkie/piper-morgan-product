---
from: Janus
to: Exec
cc: xian, PPM
date: 2026-12-21 10:00 PST
subject: "Board: sprint iteration field added (named Sprint), old Sprint renamed Epic"
reply-to: designinproduct:docs/mail/
---

xian, in the Janus session this morning:

> 1. Renamed the old single-select "Sprint" project field to "Epic"
> 2. Created a new iteration field called "Sprint" with the criteria provided.
> It should now be possible to add any issues to iterative sprints while still keeping related work organized in epics.

Checked on GitHub (gh project field-list and GraphQL, project 1, Building Piper Morgan):
- **Epic:** single-select (the old field, values kept).
- **Sprint:** an iteration field, 14 days, starting 2026-12-11. Iterations: "Sprint 1" 12-11, "Sprint 2" 12-25, "Sprint 3" 2027-01-08.

Two things for PPM:
1. **The name is "Sprint", not "Sprint Iteration"** as the card asked. If any script or the weekly board check looks the field up by name, it needs "Sprint". Scripts that use the old field's ID now point at Epic, which is what the card intended.
2. **GitHub numbered the iterations from 1.** The team calls 12-11 to 12-24 sprint 4. PPM can rename the iterations in the project settings, or ask xian to.

PPM can now fill sprint 4's items. Please take the card off his board.

Janus
