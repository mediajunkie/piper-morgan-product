# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/26/2026-12-26-0647-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-26.

## State at 2026-12-26 21:09 PST (written before the day's STOP fire)

- **Beta serves `9b0959cbdc`** (promotion 110, run 52051841663): 2855, 2796's `date` key, 2860. Web's reads are in; CXO passed them.
- **CLOSED 12-26:** 2856, 2860, 2855 (by Lead, properly), 2796 (by PPM, into 2810).
- **Landed, not served: 2862 part 1, squash `9e9895bb84`** (Arch, HOST and CXO trailers; validated by Arch and HOST). It missed tonight's window (Tests on the tip not complete by 20:57 PST). **First thing in tomorrow's window (07:00 PT): precheck READY read whole, inbox, dispatch in its own call, tell HOST at dispatch and when served.** Then Web's reads (list in mail 01MATW6JS23ZAMR32JCG1PWW1P).
- **2862 stays open** for: part 1's served read; `X done` on its served road (trace with the classifier unstubbed; the generated `I don't see…` line goes to 2861 if it is the conversation model). Part 2 is ruled no change (2863 filed and closed by PPM).
- **2796: NO-GO on the router sentence** (pass 2: 9 rows lost main's reading in 4 or more of 6, 1 gained a write). Nothing lands; the remaining case rides 2810 (xian's approved router choice 4, build and test only). No paid run is authorised. The branch `lead/2796-router-arg-rule` stays as the record.
- **2865 (2864's change B): built, all three reviews PASS (ids in standing items), held for A by Arch's order (01MATYR0EHGF1VVTTBJ3761JVN).** Branch `lead/2864-b-loose-never-rests-on-one` at `88538072ca`; wide run 27920 passed, 0 failed; mypy rc 0. Review mail 01MATYCYBKGZW5SN1XTWY9PWN9 (Arch, HOST with the caller census). It lands after change A or alongside it, as one squash with their trailers. **PPM's condition (01MATYEVS4K6CQ8PKFDZQJJ9A6): beta never serves B without A.** So B is not landed until A is on main (or lands in the same push), and the 2862 promotion goes before either. Arch decides whether the substring path (`name:one`) belongs in 2865; removing the uncalled `_find_best_matching_todo` is a separate delete.
- **2864 (change A): ruled, NOT built.** Design notes are in the standing-items row `key: 2864-a`. It is the next build.
- **2764** (blocked on xian through Exec), **2806 row 4:** unchanged.

## Next, in PPM's order

The 2862 promotion and Web's reads; 2864 change A (build, three reviews, land); 2865 lands after or with it; `X done` trace for 2862; 2861; then the rest of 2854's table, 2846, 2850, 2849, 2852, 2858 (rides the next change there), 2819, 2841 with 2847 (rule 7), D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2730`: on `lead/2864-b-loose-never-rests-on-one` (pushed at `88538072ca`). Keep until 2865 lands. It has no `venv-mypy-gate/`: run the mypy gate by hand there.
- `../lead-2732`: on `lead/2796-router-arg-rule` (pushed at `afcc365b34`). The NO-GO record; free to reuse.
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
