# Lead carry-forward

State at the 12-18 close. Times and hashes are from tool output in the session log `dev/2026/12/18/2026-12-18-0509-lead-code-log.md`.

## Served
- Beta and staging serve `5a16637c70` (second promotion of 12-18). No migration pending.
- **On main and not yet promoted:** 2580 step 3 (moves only): `443da45e57`, `f005b0c0ba`, `63772fdf66`, `33c4ee2db5`, `63cfb127d0`, `c330490619`, `31926e0547`, `24afdb07e1`. 2717 fall-through (behaviour change on four operations): `9bffe1754b`. Chat module 13781 lines; ceiling 13785.

## First thing at START
- Read the Tests run on main that contains `9bffe1754b` (run 50448986901 was in progress at close).
- **Promotion** in the window (07:00 to 21:00 PT): `scripts/promote_precheck.sh`, READY read whole, re-read the inbox, dispatch in a separate command. No code push while it runs. Then confirm the served commit, mail Web for 2717's four asks and two follow-ups, CXO's pass follows.

## Next work
- **RULED after the 12-18 close, build first at START (the day's log was already closed, so nothing was built):** Arch 01MA6DXYT0MCHQVBNDWR8T8WFY and HOST 01MA6DZ4H8X8MS5TDZKH18M30W approve the added row. In `test_read_claim_forcing_2151.py`: remove the `learn_pattern` `Force` row and its `GH-NONSTRICT` row; add `EXEMPT` row `"learn_pattern": "hands the turn to the general reply (2717); reads nothing stored; read retired, not fixed",`; lower `KNOWN_RED_CEILING` 9 to 8; remove the `env_repo` helper (grep first that nothing else uses it, say so). All in the same commit as the cut, never ahead. The inventory row's exempt reason carries the same words (HOST). Later cuts: update the existing `EXEMPT` reasons for `prioritize` and `strategic_planning`, add no rows (Arch).
- **Learning-family cut (first of five), approved by Arch (01MA6D85NAC9XM4VMXPVJ6NCY8) and HOST (01MA6D9TMMFWCE2KAFDCJEPP4Q), STOPPED before any edit:** the forcing test needs one added `EXEMPT` row for `learn_pattern`; asked Arch and HOST in 01MA6DMTW97KKRJ2GR7YG6BPZY. Branch `lead/2580-groupd-learning` in `../lead-2696` is at origin/main, untouched. On their answers: brief a subagent with the same brief plus the ruling (HOST's four conditions; counts FORCE 63 to 62, EXEMPT 7 to 8; row recorded as "retired, the read was removed (2717)"), re-run the full suite, review ask. Orphan formatter: issue 2719 (Arch).
- **Group D deletes (2580, 2717):** one proposal a family to Arch and HOST before any cut, skill `delete-module-safely`. Order: learning, prioritization, planning, content generation, the two unselectable analyze_data branches. Each proposal names the handler's `try` (Arch). Keep each first check, now the floor call. `Verb.PRIORITIZE` sweep (`action_registry.py`) before deleting a whole handler. Lower `chat_module_lines` in the same landing, with HOST's id.
- **2718:** the floor handler's signature (`session_id: str`, `user_id: str = None`), type both floor helpers to the service class, lower the mypy counts earned. Routine.
- Likely-live group D set (`_handle_generate_report`, `_handle_analyze_commits`, `_handle_analyze_repository`, analyze_data default, the two analysis-repository helpers): waits for xian's served count through Exec (01MA677QAZVY507RGPKEENZ7QD).
- 2580 step 4: floor, `_make_error_result`, turn state; write the pin mapping before the move.

## Waiting on others
- **2710** write-up: HOST's served read needs xian's counts through Exec. Neutral in public until HOST says so.
- **2716** statement: HOST's count line first; xian's hand.
- **2159** census: beta counts (HOST to Exec to xian).
- 2704: PPM's sprint 5 set (12-24). 2703 migration: xian's counts and word. 2683 close: after xian's turn. 2676 recount: 12-21.
- Deferred closes on HOST's served reads: 2653, 2640, 2643, 2661, 2647, 2610 item 1.

## Rules learned today
- A red-main override push carries only the fix (HOST, Arch).
- A non-merge commit touching a guard file carries `Custody-Read:`; a branch built before the read lands as a squash. The pre-push hook checks it on every push to main.
- Arch's rule 3: equal router hashes on main and branch plus the full suite stand in for the paid corpus run on a pure move.
- `pgrep -f pytest` matches its own command line: use `pgrep -f "[p]ytest …"`.
- "Fly deploy" on a push to main is the staging deploy, not a promotion.
