# Lead carry-forward

State at the 12-18 18:46 fire. Times and hashes are from tool output in the session log `dev/2026/12/18/2026-12-18-0509-lead-code-log.md`.

## Served
- Beta and staging serve `5a16637c70` (second promotion of 12-18, run 50410157014; health watch 50410592611 green; Arch validated 01MA5RRVF10KHE8XA4RJXENT3G). No migration pending.
- On main and not yet promoted: 2580 step 3 (moves only, no behaviour change): `443da45e57`, `f005b0c0ba`, `63772fdf66`, `33c4ee2db5`. It rides the next promotion; nothing needs one of its own.

## In progress
- **2580 step 3 group C** (GitHub's remaining methods): an Opus subagent builds it on local branch `lead/2580-step3-group-c` in `../lead-2696`, from main. On its report: re-run the move check and router hashes, read the guard-file and `github_issues.py` diffs, full suite on the final tree, push the branch, review ask to Arch and HOST (HOST reads every `github_issues.py` addition: the write path). Landing shape: commits that touch a guard file before a read land as a squash with both trailers; then the ceiling commit with HOST's id.
- After C: group D's liveness read (a count per handler, no text; HOST reads it for custody), then moves or the delete track per Arch.

## Waiting on others
- **2710** public write-up: HOST's served read needs xian's two count statements through Exec (HOST 01MA5K8581YA3C7TBBJ3NFNVRR). Stays neutral in public until HOST says so.
- **2716** clearing statement: HOST's count line first; runs by xian's hand.
- **2159** export census: 16 JSON columns wait on beta counts (HOST to Exec to xian). README comes with delivery.
- 2704: PPM's sprint 5 set (12-24). 2703 migration: xian's counts and word. 2683 close: after xian's turn. 2676 recount: 12-21.
- Deferred closes on HOST's served reads: 2653, 2640, 2643, 2661, 2647, 2610 item 1.

## Rules learned today
- A red-main override push carries only the fix (HOST and Arch).
- A non-merge commit touching a guard file carries `Custody-Read:`; a branch built before the read lands as a squash. The pre-push hook now checks this on every push to main (CIO).
- Arch's rule 3: equal hashes of the routing prompt and system prompt on main and branch, plus the full suite, stand in for the paid corpus run on a pure move.

## Remaining today
- STOP at 21:46: day arc, sign-off output, last line `<!-- DAY-CLOSED: 2026-12-18 -->`.
