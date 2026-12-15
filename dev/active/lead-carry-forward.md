# Lead carry-forward — Fable 5.2 seat; Model A worktree ~/Development/piper-morgan-worktrees/lead

## STATE 2026-12-14, rewritten at the 21:46 STOP; read this first

- **Log:** `dev/2026/12/14/2026-12-14-0608-lead-code-log.md` (open; resume it). Older state blocks are in the 12-13 and 12-14 logs.
- **Beta served `7776cbd1d3`** (promotion run 49380356426, 12-14). Nothing landed since needs a promotion today by itself; the next promotion carries 2597, 2627, 2529, 2679.
- **Closed 12-14:** 2674, 2675, 2660, 2677, 2658, 2597.
- **Closed later 12-14:** 2679, 2627, 2529 (Tests run 49438294547 green). My 2529 landing had left main red on one count pin for one run; fixed in `04b360d67a`. Lesson in the log: before a delete, search `scripts/` and `tests/` for the file's path and run what names it.
- **2639 (address census) is ON MAIN** (`f41923cc90`, merged at `d1494fc508`). Open until a Tests run containing it is green and Web's served pass of the Connect buttons after the next promotion.
- **Beta serves `12eb85a697` since 19:45 on 12-14.** Main is ahead by the name check, 2537, 2596, the 2568 rows and 2681. Only 2681 changes what a person sees. The next promotion (window 07:00 to 21:00 PT) needs staging on main's tip with its Tests green and a green Alpha Health Watch; no migration is in it. After it: ask Web for the 2681 served check (the standing row has CXO's list).
- **Closed 12-14 on green CI:** 2639 (served), 2537, 2596. Nothing is waiting on CI to close.
- **2568 (12-14 night):** four stage scripts built and read by Arch, HOST and CXO. Measured: slot and question stage, both 5.5 arms 14 of 14 (pass); classification on 5.5 `between_tools` low MISSES (condition 5 18 of 26 cells against 4.6's 25; 30 invented action names against 3). Day's spend $5.42. Next on a new Pacific day: classification on adaptive low, then ethics, then prose, each with the ledger total in a pre-run mail to HOST. Filed from it: 2683 (4.6 weakness on one hidden-entry phrase), 2684 (ten stale-looking corpus rows). Detail and mail ids in the 2568 standing row.
- **2681:** on main (`a1a09bbd69`); waits for the promotion and Web's served check. 2682 is its follow-up, blocked on the chat module's line ceiling.
- **Main's Tests run on the tip was green at 21:46 (49465887808, `a1a09bbd69`).** The promotion is ready for the 07:00 window if the precheck reads READY; after it, mail Web for the 2681 served check on CXO's list.
- **Side trees:** `../lead-spend` and `../lead-2460b` are both landed; venv links removed 12-14. Stale remote branch to ignore: `lead/2580-move-check-names`.
- **Whole-suite runs leave `PIPER_CREDENTIAL_STORE` unset** (CI does not set it; set by name, two store tests fail). A cached red reading in the push hook clears with `PIPER_RED_MAIN_TTL=0`.
- **Issue comments and closes go through `scripts/issue-say.py comment|close N --body-file F`.**
- **2533 is no longer mine (12-14):** the guard was already on main since 12-05 (`24f68be668`); my row was stale. I did its fourth row (2474 re-read: ten of eleven ticked, comment 7721636340) and handed the rest to Docs and Exec (01M9VSXS53EY2C8H24WBJG9488; label now owner:docs). Next unblocked: the standing-items rows by sprint order (2605, 2615, 2596, 2537, 2568).
- **Open and waiting:** 2678 (CXO's trigger), 2651's OpenAI row (xian's key paste), 296 kept inbox files to read when their issue is pulled.
- **2674 closed 12-14.** 2651 stays open (CXO): the served rows add up; a served left-over case and the OpenAI row are still unseen.
- **Filed 12-14:** issue 2676 (four staging deploy failures on the image push, 12-11 and 12-12; count again 12-21). Exec's card walk answered (card 7 drop; card 8: 0 of 352 runs carried the retry notice, close 2523, which is Exec's).
- **Waiting on xian, on Exec's card:** the counts run on beta (one line; HOST reads the output); Web's one served OpenAI turn (both test names are served; needs his invite, his key paste, same-day removal and revocation, HOST's rulings of 12-13); 2577's `beta-rollback` environment settings (bypass off, main-only branches, a deny line for approval calls) before any token. No real rollback until HOST says go on the environment.
- **Waiting on others, all asked:** closes of 2653, 2640, 2643, 2661, 2610 item 1, 2658, 2647 (HOST's reads or words; see the standing items file for each).
- **Security rule in force:** issues 2653, 2647, 2643, 2640 and 2661 stay neutral in public (issue text, comments, commit subjects); detail in mail to HOST and Arch only.
- **Mail tool rules learned 12-13:** read each mail plain (`mail4.py read ID` or `--body-only`), never through a pipe or redirect; `send` refuses while any mail to me is unread; a subject with a deadline phrase needs `--due` (or `--due none`); a 10-character id prefix fails the custody checker, use the full 26.
- **Slips today, to watch:** a mail read through `| head` and once with a redirect before the plain read; a branch push before running the mypy gate (the hook caught it); CXO put in cc on a mail that asked CXO questions.
- **Known red on Amber only, intermittent:** `test_commit_message_shapes_1934::test_commit_msg_hook_is_a_git_hook_and_any_install_matches_source`.
