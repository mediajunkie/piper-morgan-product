# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session logs `dev/2026/12/26/2026-12-26-0647-lead-code-log.md` and `dev/2026/12/27/2026-12-27-0646-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-26.

## State at 2026-12-27 09:24 PST

- **Beta serves `8d3977a82b`** (promotion 112, run 52140970219): 2864 change A with 2868 (`9cc48da9fe`) and 2865 (`8d3977a82b`). Web's served reads pass for all three (01MAW7Z8KBVQSFR202MVY6CRZ6).
- **Main also holds 2866** (`603a9b9c60`, not served; no served read is owed, the method had no caller). Its close waits for Tests on the landing tip `cf32be7a45`.
- **2865 and 2868 are CLOSED** (read back), with Web's reads as evidence; PPM and Arch agreed in writing.
- **2864 is held open** by Arch, HOST and PPM for a local trace (no paid run): which handler completed the row when `2` answered the several-overdue pick on beta, and the same after `show my to-dos` then a number. The line it said, `Nice - I've marked '…' as done. Good progress!`, is code's (`format_todo_completed_conscious`), told in 01MAW8NQZFNCMZDVQ96C1N7XBX. If the armed pick consumed `2`: 2864 closes and CXO rules which line the pick says. If the turn went past the pick: the fix rides 2864. Also owed for the close: land the list-shown pin `ec91f4d2c1` (`lead/2864-pin-list-shown`, test only, Arch-Review PASS 01MAW7N78AH5BE9ATNWEF3BZ5J) as one squash.
- **Owed after that: one PLANNED mail to HOST** for a keyed local trace covering 2861, 2869 and 2871 (six runs per phrasing; router output, whether the complete entry was reached, which seam wrote). No paid call before HOST's GO.
- **2867: built, wide run going, not yet in review.** Branch `lead/2867-no-list-shows-every-open-to-do` in `../lead-2696` (local until the run is read). One rule changed (`_name_pools`: the due reminders only for `all` or an ask naming nothing). After the run: mypy gate by hand, branch push, review mail to Arch (mechanism: it changes his 2822 and 2823 rule for positions), HOST (what a complete and a delete bind) and CXO (which rows are listed; no new string). Still to measure: a clear number with an upcoming reminder on the account.
- **Filed 12-27 for PPM to place** (01MAW8C2TC8SEB91EWN2XB96W6): 2870 (`mark the overdue one as done` asks about a title holding `overdue`; a reviewed recognizer change, not rule 7) and 2871 (`I finished polish the lamp` gets the unarmed-offer stand-in and no ask; a router road, rule 7).
- **2862 is closed** (PPM). **2869** (`X done`) and **2871** are router roads: no paid run is authorised (HOST 01MATTQR0R7F9CGG01P53CTY62). **2764** (blocked on xian through Exec), **2806 row 4:** unchanged.

## Next, in PPM's order

2867 through review and landing, then its promotion and Web's reads (the one-line list after `complete 2` and `complete the first one`; a number on the reminders list; `delete 1-2` on it). Then 2870 (local whole turn first). Then 2861 (local whole turns with the classifier fixed), 2869 and 2871 (rule 7: a PLANNED mail and HOST's GO before any paid measure), the rest of 2854's table, 2846, 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838.

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2696`: on `lead/2867-no-list-shows-every-open-to-do`. Keep until 2867 lands. No `venv-mypy-gate/` there: run the mypy gate by hand.
- `../lead-2732`: on `lead/2864-pin-list-shown` (pushed at `ec91f4d2c1`). Keep until the pin lands.
- `../lead-2730`: on local `lead/2865-with-a2` (the tree the pre-landing wide run used). Free.
- Landed and removable: `lead/2864-a-overdue-reference`, `lead/2864-b-loose-never-rests-on-one`, `lead/2866-remove-find-best-matching`, local `lead/land-2864-2865`, `lead/land-2866`, `lead/2865-with-a`, `lead/2868-floor-one-item-lines`. (`lead/2796-router-arg-rule` stays on origin as the NO-GO record.)
- Scratch (not in the repo, may be cleared): `/private/tmp/claude-501/s/864106691684/scratchpad/` (12-27 files in `m1227/`).

## Rules I slipped on (re-read before acting)

- **A line I inferred from source went into the log as if measured (12-27, 2867's clear road):** caught before the commit. Write "inferred" or "not measured" at the time, and measure before the review mail.
- **My choice of neighbouring test files missed two pins on 2862 (12-26):** the push gate found one (the files that name the pushed file) and the wide run the other. Before asking for review, run the wide suite, or at least every test file that names the changed file or function (`git grep -l` in `tests/`). A review sent before that run is a review of an unfinished change.
- **A ruling's stated cause is a claim until traced (12-26, 2862):** Arch's "floor-marked" cause was wrong; the trace of the consent verdict found it. Wrap the gate and print its verdict before building on a named mechanism.
- **When listing served reads for Web, copy every acceptance row from the issue** (12-26: I left 2855's list row out and it cost a second read).
- Mail reads are never piped, and the inbox listing is never cut (`guard-inbox-cut` refuses `| tail`).
- A pre-push in a side tree with no mypy venv leaves the mypy gate UNCHECKED: run `../lead-spend/venv-mypy-gate/bin/python scripts/check_mypy_gate.py` by hand there before landing, with the lead venv first on the path.
- A branch push is refused unless that branch is checked out (the checks read the worktree).
- A stacked branch conflicts when its base lands as a squash: cherry-pick the top commit onto main's tip instead of merging.
- A first census with a loose pattern missed strings ending in a full stop; the pin's stricter scan found them. Run the pin's own scan as the census.
- No realistic made-up full name in a test (Arch, 12-25): use a plain stand-in.
- Before naming test directories in a pytest call, check each exists: a missing one makes pytest exit 4 with nothing run (twice on 12-25).
- A new call added to `services/intent/intent_service.py` fails the line-count ratchet (issue 2580): put the code in its own module and call it from a module that is not ratcheted. Run both enforcement files before the wide run.
- A pin on the words a route raises does not show what a person reads: the app's handler in `web/app.py` replaces every 404's words. Pin through the app (2837, 12-26).
- An expected served reply that depends on the router's arguments is a guess until the router is measured for that phrasing (2843, 12-26).
- A landing that depends on a handler needs the integration files that name it in the pre-landing run (2854 turned main red on 12-26 through `tests/integration`, which the wide run does not cover).
- When a second change lands in the same file before mine, merge main and run the wide suite again before landing (done for 2855 and the date key, 12-26).
