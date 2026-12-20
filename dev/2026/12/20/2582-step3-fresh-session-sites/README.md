# Issue 2582 step 3: where the fresh-engine session scope is used

Read of `services/` and `web/` at main `640616f2b7`, for Arch's ruling on step 3 (the ratchet and
the order of the move). Source only; nothing was run against a database.

- `fresh_session_sites.py`: finds every `with` block opened on `session_scope_fresh` and
  reads its body for writes. Run it from the repo root.
- `fresh-session-sites-output.txt`: its output: totals, the count by family, then one row
  per block (file, line, the read, session calls seen, write-named methods seen).

## What the read is, and is not

"writes" means the block calls add, add_all, delete, merge, commit or flush on its own
session, or builds an insert, update or delete statement. "calls a write-named method"
means it calls something whose name starts like a write (create, update, save, ...) on
another object. "read only by this read" means neither was seen in the block itself; a
helper the block calls may still write. So each row is a first read to check per site when
its family moves, not a ruling.
