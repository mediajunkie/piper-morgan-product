# Lead carry-forward

State after the 12-19 START fire. Times and hashes are from tool output in the session log `dev/2026/12/19/2026-12-19-0647-lead-code-log.md`.

## Served
- Beta and staging serve `fa286ccd87` (promotion run 50502620115, 12-19). It carries 2580 step 3 and the 2717 fix. No migration pending. Chat module on main 13781 lines; ceiling 13785.

## In review
- **Learning cut (group D cut 1):** branch `lead/2580-groupd-learning` at `7c1dcdec7f` (origin), in `../lead-2696`. Review and custody ask 01MA7DTVYB5DMRY80W0HNCQW4M (Arch, HOST). On both answers: land as ONE squash commit with `Arch-Review` and `Custody-Read` (the branch lowers `mypy_var_annotated` 68 to 64 and `silent_death_core` 184 to 182), re-run the full suite on the squash if main moved under services or tests, then the `chat_module_lines` commit 13785 to 13324 (or the measured count) with HOST's id. Open question in that mail: the `learn_pattern` row in `rail_read_failure.py`.
- **Prioritization proposal (cut 2):** 01MA7DY04NVPH0GAYK64Q10AXK. Nothing cut. Build after cut 1 lands and both answer: handler to the hand-off, ten helpers out, `EXEMPT["prioritize"]` reason updated (no row added), inventory row same words, six tests out and one in (`tests/intent/test_strategy_handlers.py`, class `TestHandlePrioritization` only), comment at `workflow_entries.py` corrected.
- **2717:** served read recorded; one row open, CXO's pass on Web's six replies (01MA7DV3CQQ1BP3EZ76PGFGYG6). Close per skill on that pass.

## Next work
- Proposals 3 to 5 (planning, content generation, the two unselectable analyze_data branches), one at a time; later cuts update the existing `EXEMPT` reason for `strategic_planning`, add no rows (Arch).
- **2718:** after cut 1 lands: the floor handler's signature (`session_id: str`, `user_id: str = None`), type both floor helpers to the service class, lower the mypy counts earned. Routine.
- Likely-live group D set: waits for xian's served count through Exec (01MA677QAZVY507RGPKEENZ7QD).
- 2580 step 4: floor, `_make_error_result`, turn state; write the pin mapping before the move.

## Waiting on others
- **2710** write-up: HOST's served read needs xian's counts through Exec. Neutral in public until HOST says so.
- **2716** statement: HOST's count line first; xian's hand.
- **2159** census: beta counts (HOST to Exec to xian).
- 2704: PPM's sprint 5 set (12-24). 2703 migration: xian's counts and word. 2683 close: after xian's turn. 2676 recount: 12-21.
- Deferred closes on HOST's served reads: 2653, 2640, 2643, 2661, 2647, 2610 item 1.

## Rules learned 12-18
- A red-main override push carries only the fix (HOST, Arch).
- A non-merge commit touching a guard file carries `Custody-Read:`; a branch built before the read lands as a squash. The pre-push hook checks it on every push to main.
- Arch's rule 3: equal router hashes on main and branch plus the full suite stand in for the paid corpus run on a pure move.
- `pgrep -f pytest` matches its own command line: use `pgrep -f "[p]ytest …"`.
- "Fly deploy" on a push to main is the staging deploy, not a promotion.
