# Issue 2691: neutral-clause control on the guidance entry (2026-12-16)

Question (Arch, mail 01M9ZWN4SH4XHGNSVB8NJ4HDGH): three status clauses on `get_contextual_guidance` each moved "can you connect to GitHub?" off `get_capabilities`. Is that row fragile to any added words on this description, or do the status clause and that row conflict on this entry?

Control arm: the description plus ", and general how-to questions" (branch `lead/2691-control-neutral`, not for main). Method as `clauses-anthropic.md`: `router_sync.py`, `claude-haiku-4-5`, synchronous, main and control trees in turn, six samples. 36 calls of 36 answered, $0.1281 (12 COST lines in `control-anthropic.harness.txt`).

| phrase | main | control |
|---|---|---|
| is github connected? | get_capabilities x6 | get_capabilities x6 |
| can you connect to GitHub? | get_capabilities x6 | get_capabilities x6 |
| what can you do? | get_capabilities x6 | get_capabilities x6 |

**Result 2, by the meanings set before the run:** the neutral clause moves nothing. The row is not fragile; the status clause and "can you connect to GitHub?" conflict on the guidance entry, whatever the words. No fourth wording goes on this entry.

Layer: the router's one model call, Anthropic. Not a served turn.
