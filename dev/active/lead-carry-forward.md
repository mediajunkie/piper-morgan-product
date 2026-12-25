# Lead carry-forward

Times, hashes and mail ids are from tool output in the session log `dev/2026/12/24/2026-12-24-0605-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-23.

## Morning of 12-25 (written after the mail wakes, before the 06:46 fire): what changed overnight

- Main's Tests run went red on a chance key draw in a test, not on code. Re-run green on `dcba4f0a71` (holds 2818, 2822, 2823, 2828). Test fix on main: `18ce9aa5c6`; its Tests run is 51786055181.
- Item 3 below is superseded: the migration is one commit on `lead/migration-c2813docrec-c`, draft pull request 2832 (run 51785888329). Reviews hold (Arch 01MAPKC5TAR3C5RPD5RJHWVYF1, HOST 01MAPKDT97W6NT05WA6SEE9R2M). Next: read the run whole, send Exec the day's notice, close 2826.
- New: issue 2831 built on `lead/2831-short-words-whole-token`, review asked in 01MAPKPR0CHA4X0QTF21FQ7YR5.
- Workstream review for Ship 075 sent: 01MAPKTEW5J1V36SE5R3QRK77C.
- Item 1 (the promotion) is unchanged and next at 07:00 PT.

## At STOP 12-24 (written at the 21:46 fire): tomorrow's order, read this first

1. **Promote** once the window opens (07:00 PT) and main's Tests run is green on a head holding all four: **2818 (`affedb251e`), 2822 (`abdbc79ce1`), 2823 (`1ed01aff1e`), 2828 (`eb4e3a6470`)**. No migration in it. Precheck READY read whole, inbox re-read, dispatch in its own call, tell HOST at dispatch (name the image staging held at the precheck) and when served. If CIO's code-push hold is on main by then, write `ops/code-push-hold.md` before the gating Tests run and remove it after the served read.
2. **Ask Web for the served reads** after it is served: 2818 (CXO's list), 2822 (a to-do no other row holds marked done with a reminder pending; one title on a due reminder and a to-do; a name matching nothing), 2823 (delete by name with a reminder pending; a miss; the clear preference turn), 2828 (one project question quoted whole; the empty Documents page). Close each on the green Tests run and CXO's pass of the served read.
3. **2813 with 2814 (migration `c2813docrec`):** `lead/migration-c2813docrec-b` at `07bd5e897c`, draft pull request 2826. Arch-Review 01MANMMGE31JJJTW31RSD5SHRH and Custody-Read 01MANMHF2FD99FG2S5ES7JPFXS stand for that tip (confirmed after the rebuild: 01MANQ143NPZKY0Y25WAER2RJQ, 01MANQ28CB5QE4B8AR4QRH7GVJ). **Pull request 2826's Full Test Suite FAILED (run 51723449112; Exec 01MANWQM8WDQP38CJ188WVBZA6, read after the day was closed, not yet read by me from the run):** 2 errors in `tests/integration/test_document_processing.py`, class `TestDocumentProcessingEdgeCases`; by Exec's read the fixture's clean-up deletes `uploaded_files` rows while a `documents` row still points at them (`fk_documents_uploaded_file_id`, RESTRICT as ruled), and the second error is left over from the first. **Do first at START:** read the run's failed log myself, fix the fixture (delete the `documents` rows before the uploads, as in `tests/conftest.py`), add the `documents` delete before the upload delete in all four files Arch's grep found (01MANX41M3V1F18G0B2E24TTD6: `tests/integration/test_document_processing.py`, `tests/unit/services/intent_service/test_document_question_owner_scope_2541.py`, `tests/unit/web/api/routes/test_files_owner_id_1697.py`, `tests/unit/web/api/test_files_durable_storage_1401.py`; read each first, the line numbers are in the mail), run that file and the erase round trip on migrated suite 2 (then downgrade to `b2651split` and check READY), push a new tip, and ask Arch and HOST for a short re-read of the delta. When the run is green: send Exec the day's notice naming Monday 2026-12-28 or later, with an expected time. Then xian's snapshot through Exec: counts run first, snapshot last, at most 30 minutes from snapshot to dispatch, a fresh snapshot if the precheck fails after. Land the same commit, then recipe 14 on Amber (upgrade, read back the revision, `ensure-test-db.sh 1` and `2`). HOST's landing check: 0 lines of difference from `07bd5e897c` over 15 files.
4. **Then, in PPM's order:** 2821 (two reply words after a one-row pick; CXO's words in 01MANB33XJ5G3J8HH1YK45AFHS), 2816, 2830 (clear question's noun; CXO's words in 01MANTYZHW0HA85AWDFG1VM36T), 2829 (the wider "todo" sweep; rendered list to CXO before landing), 2827 (precheck deploy row; HOST's read and xian's yes through Exec before landing), 2819 (delete the six documents routes; after 2813, 2814 and 2816), 2807, choices 4 (2810) and 2 (2809), 2811's arms (rule 7; no paid call is authorised).

## State

- **Beta serves `b569c9a78a`, 0.9.0.1** (promotion run 51719824315, 12-24 19:49 PT dispatch). It carries the counts line, 2159 step 2, 2815 and 2820.
- **Closed 12-24:** 2794, 2798, 2815, 2820 (and earlier ones in the log).
- **On main, not served:** 2818, 2822, 2823, 2828.
- **Paid runs:** none authorised. Any run needs PLANNED, HOST's GO, COST, then ACTUAL.
- **The v0.9.0.1 tag push is xian's own hand.** Nothing for Lead.
- **2764 local Slack read:** blocked, no seat has a test Slack workspace (issue comment 8052842856); clears: xian through Exec.
- **Counts from xian's beta run stay in private mail only** (HOST's rule): no number in a log, issue, comment or commit.

## Trees

- `../lead-2730`: on `lead/2823-names-delete-clear` (`72bfe7e38f`, landed as a squash), clean. Free to reuse.
- `../lead-2732`: on `lead/2828-land` (landed), clean. Free to reuse.
- `../lead-2696`: on `lead/migration-c2813docrec-b` at `07bd5e897c`. **Keep as is** until the migration lands. Suite 2's database is at `b2651split`.
- Scratch (not in the repo, may be cleared): `/private/tmp/claude-501/s/864106691684/scratchpad/` holds `resolve-log.py`, `mutate2822.py`, `mutate2823.py`, `render2823.py`.

## Rules I slipped on today (re-read before acting)

- Mail reads are never piped. I piped a read through `cut` again today; I re-read it plain.
- A pre-push in a side tree with no mypy venv leaves the mypy gate UNCHECKED: run `../lead-spend/venv-mypy-gate/bin/python scripts/check_mypy_gate.py` by hand there before landing.
- A branch push is refused unless that branch is checked out (the checks read the worktree).
- A stacked branch conflicts when its base lands as a squash: cherry-pick the top commit onto main's tip instead of merging.
