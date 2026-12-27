# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session logs `dev/2026/12/26/2026-12-26-0647-lead-code-log.md` and `dev/2026/12/27/2026-12-27-0646-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-26.

## State at 2026-12-27 07:26 PST

- **Beta serves `9e9895bb84`** (promotion 111, run 52126978288): 2862 part 1. Web's reads are in (01MAW1DYJV8F2M40FZMDA29VAZ): the four exact-title phrasings ask the one-row confirm and a yes completes only that row.
- **2862 stays open** for `X done` (`bake the loaf done` still gets a generated "I don't see one called…" line; it never reaches the complete entry). Asked PPM and CXO whether it rides 2861 (01MAW1NJXVSXMYGM0QEB280W58). Its row 4 is filed as 2867.
- **Filed 12-27, for PPM to place:** 2867 (`complete 2` with no list lists only the due reminders, one unnumbered line; router's road, `_name_pools`) and 2868 (the floor's one-row confirm answers yes and no in the tally form; it does not set `ONE_ITEM_CONFIRM_KEY`).
- **2864 change A: built, in review.** Branch `lead/2864-a-overdue-reference` at `241440caf1` (tree `../lead-2732`). Wide run 27929 passed, 0 failed; mypy rc 0. Review mail 01MAW1HM4M4P67KB4Y8HQKW2CS. **Custody-Read PASS 01MAW1M41JH8D5CDWM6PMMX3B5 (HOST).** Waiting: Arch-Review and CXO-Review. Then one squash with the three trailers.
- **2865 (change B): reviewed, held for A.** Trailers: Arch-Review 01MATYR0EHGF1VVTTBJ3761JVN, Custody-Read 01MATYGG9K5CJC251VKB9ZN3J3, CXO-Review 01MATYGGHY23C32RJYD73TQDDS. Local branch `lead/2865-with-a` in `../lead-2730` is B merged over A's branch; the wide run on it decides whether B can land right after A with no second run (check the squash trees are equal to it). **B lands right after A, before any precheck: beta never serves B without A.**
- **2866** (remove `_find_best_matching_todo`): after A and B are on main.
- **2796:** closed into 2810; no paid run is authorised. **2764** (blocked on xian through Exec), **2806 row 4:** unchanged.

## Next, in PPM's order

Land A (after Arch and CXO), then B; precheck and promote both together; Web's reads for 2864 (list in CXO's mail 01MATYGGHY23C32RJYD73TQDDS and Arch's pins). Then 2861 (local whole turns with the classifier fixed, to show whether the complete entry or the floor produced each reply), 2866, the rest of 2854's table, 2846, 2850, 2849, 2852, 2858 (rides the next change there), 2819, 2841 with 2847 (rule 7), D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2730`: on local `lead/2865-with-a` (B merged over A; `lead/2864-b-loose-never-rests-on-one` is pushed at `88538072ca`). Keep until 2865 lands. It has no `venv-mypy-gate/`: run the mypy gate by hand there.
- `../lead-2732`: on `lead/2864-a-overdue-reference` (pushed at `241440caf1`). Keep until A lands. (`lead/2796-router-arg-rule` stays on origin at `afcc365b34` as the NO-GO record.)
- `../lead-2696`: detached at `5d82d739e6`. Free.
- Scratch (not in the repo, may be cleared): `/private/tmp/claude-501/s/864106691684/scratchpad/` (12-26 files in `m1226/`; the pass-2 reports in `m1226/r2796d/`).

## Rules I slipped on (re-read before acting)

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
