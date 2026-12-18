# Lead carry-forward

Rewritten 2026-12-18 14:35 PST. Log: `dev/2026/12/18/2026-12-18-0509-lead-code-log.md`. Standing items hold the durable rows; this is the state a resumed session needs.

## Served
- Beta serves `0c2bbc1d40` (promotion run 50395761712, from `25ae018d59`): 2707, both census changes, the log line, 2713, 2710. No migration. Arch validated (01MA5JFYX73H967XC4EAZHGGGS). Health watch run 50396439685 after it: success.

## On main, not yet served
- **2712** (knowledge write routes removed): squash `1e251bd6b0`. **2715** (query route returns its 400): merge on main `70811a5646`.
- Next promotion carries both: needs Tests green on main's head, then `scripts/promote_precheck.sh` read whole, inbox re-read, dispatch in a separate command. No code push while it runs. Then served hash to Arch, HOST, PPM; close 2712 and 2715 per skill (2712's close also needs PPM's mark).

## In review
- **Key-audit narrowing:** `lead/key-failure-audit-narrow` `af1c37a805` (pushed), at HOST and Arch (01MA5MQ7PS41J5AT61BP473CEZ). Full suite 24979 passed; security folders 394 passed. Two HOST decisions open: keep `failed_checks` or not; what to do about rows already stored. If it touches a guard file the push tool wants one squash commit with the Custody-Read trailer.

## 2710 (hard rule 9; neutral in public)
- Served. Web's second read (a real question, then delete) is done: 01MA5K99CE9H6JRFNBY9MMBAD9. HOST sends xian two count statements through Exec (01MA5K8581YA3C7TBBJ3NFNVRR), with the table's total rows for Arch's two-million condition. **The public write-up on the issue waits for HOST's word that the read is done.** Local branch `lead/2710-row-linkage` in `../lead-2696` is merged; that tree is free.

## Then
- **2159 step 3 remainder:** 16 JSON columns wait on counts (HOST to Exec to xian) or the turn-column ruling; README build with CXO's sentences (01MA59QPYG73KACHRAVWX24BD7, 01MA549XJFX4ZZERBWD9TZ57GW); composition read of the standup generator before delivery.
- 2704 waits for PPM's sprint 5 set (12-24). 2703 migration branch (local `52bca5df7d`) waits for xian's counts and word. 2580 step 3. 2698 open, no fourth wording. 2714 (the graph's future) is PPM's, Fast Follow.

## Rules learned today
- A `PIPER_RED_MAIN_FIX` push carries only the fix (HOST, Arch). In memory.
- A commit that touches `tests/test_architecture_enforcement.py` needs a Custody-Read trailer on that commit, so such a branch lands as one squash commit.
- A served read of anything behind the ethics check needs a message that is more than a greeting.
- A mail id, a path and a count are copied from output. Refresh the mail-id list before checking ids.
- A sizing claim is a guess until the plan is read.
- One heavy process at a time includes pushes (the push gate runs smoke).

## Spend ledger (09:28 read; nothing spent since)
Anthropic day $4.8072 (month $47.2745); OpenAI day $0.8032 (month $15.8924). A PLANNED mail to HOST precedes every keyed run, on a fresh read.

## Blocked on others
- 2683 close (xian's turn); 2614 close (xian's MCP app deploy, via Exec); 2692 (site page 404); closes of 2653, 2640, 2643, 2661, 2647, 2610 item 1 on HOST's served reads; 2267 (owner:web, blocked on xian).
