# Lead carry-forward

Rewritten 12:53 PST 2026-12-27, before a seat restart Pard announced. The session log is the record: dev/2026/12/27/2026-12-27-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md. Today's fires so far: START and WORK heartbeats recorded; the 12:46 fire arrived with the restart notice.

## Do first after the restart

1. **Promotion 114** (2870 at 1fe78c1b4a, 2872 at 05f600be46; no migration). At 12:49 PST the precheck's only NO was Tests still running on 05f600be46; beta was quiet. Run `scripts/promote_precheck.sh`, read it whole; if READY, re-read the inbox, then dispatch in its own call: `gh workflow run fly-deploy.yml -R mediajunkie/piper-morgan-product --ref main -f promote_to_alpha=true`. No code push to main while it runs. Tell HOST at dispatch and when beta's /health shows the new commit; Web then reads PPM's rows a to e (01MAWKBZG458WMJPKKN6HHXQV2).
2. **DONE at the second restart notice: 2873 landed as 62770baeca (note 01MAWNRPC9HR8SNMJMSBGA9AQ9); promotion 114 now carries 2870, 2872 and 2873.** The original text of this item, kept: 2873 landing when the three reviews are in (asked: 01MAWM77F9Q2TFNE2R28XMBS2K; Arch, HOST custody read, CXO). Branch `lead/2873-delete-gate-no-list` on origin at 37841ed4bb. One squash from a landing branch cut from origin/main; trailers Arch-Review, CXO-Review, Custody-Read with full mail ids; the message must name the changed test and the tests with changed setup (copy the list from commit 6c3b5e641a's message). Check the squash against 37841ed4bb over services and tests.
3. **2874**: branch `lead/2874-clear-my-todos-lists-todos` (pushed if the log's last entry says so). Owed: wide run, mypy by hand, review mail to Arch, squash.
4. **Step 2 (2869, 2871), updated:** HOST matched the candidate screen; Arch and PPM ruled one second candidate (Arch's router-only line in mail 01MAWMS9MZPXTVBDJRMC2P57YP, copied verbatim; CXO's example kept; screen only first; PPM's stop rule in 01MAWMF057PH29WXP29ACXSYQP). Write the new PLANNED to HOST. Earlier text: read the inbox for HOST's ledger match of the candidate screen (0.1938) and for Arch's and PPM's ruling on the options. **No paid call is authorised.** A second candidate needs a new PLANNED to HOST and a GO.

## State

- Beta serves 10a5c8d640 (promotion 113).
- Closed today: 2864, 2866, 2861 (not reproduced). PPM closed 2867 on its complete half.
- On main, not on beta: 2870, 2872, the corpus rows (842a100d7f, tests only).
- seat-tester-1's baseline from today: 9 rows, 4 open, completed 5 (HOST allows Web to restore the row through the API).
- From now on a served read that completes or deletes uses a scratch row (HOST's rule, in PPM's lists).
- 2764 is blocked on xian through Exec (unchanged today).

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2732: branch lead/2873-delete-gate-no-list, clean, pushed.
- lead-2730: branch lead/2874-clear-my-todos-lists-todos.
- lead-2696: branch lead/2869-2871-example-candidate with ONE UNCOMMITTED LINE in action_registry.py (the failed candidate's example). It is not to land. Before reusing that tree run `git diff HEAD -- services/intent_service/action_registry.py`, read it, and only then discard it.
- Scratch folder (session-specific, may be gone after the restart): router reports of the paid run. They must not go in the repo; the tables are in mail 01MAWKYJJ08REG9GYH4E49M284.

## After these

PPM's order: the rest of 2854's table, 2846, 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.
