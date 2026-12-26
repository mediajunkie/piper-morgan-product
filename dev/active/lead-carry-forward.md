# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/26/2026-12-26-0647-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-26.

## State at 2026-12-26 09:52 PST (written during the 09:46 fire's drain)

- **Beta serves `dbaf230b2e`** (promotion 104). Main is ahead of it by 2807 and the 2843 title key.
- **2807: landed `83f76d10b7`, CLOSED 12-26.** No served row.
- **2843:** title key served on `bda2e45767`; CXO passed Web's four reads. Open only for acceptance row 4: four corpus rows on local branch `lead/2843-corpus-rows` (`../lead-2732`, `de4ba42812`, then main merged). Owed: test run result, push, routine review mail to Arch (state the eight checks), land, close 2843 (description first).
- **2808: LANDED `eb4865872d`,** validated by Arch (01MASVV2SY2981H8QCE2AX3KXF). Owed: promote when Tests run 51993394495 is green (precheck READY read whole, inbox, dispatch in its own call, tell HOST), then Web's served read, then close.
- **2851: branch pushed, tip `829f0cb6bc`; build mail 01MASVWN9K31RV2E9DK231RJN4** to Arch, HOST, CXO with one boundary question (a plan with a below-floor element). Does not land before the creates' confidence table (paid run; PLANNED not written). Arch's follow-up also owed: trace what each of the eleven live writes does on the older road after a below-floor answer.
- **2853 filed** (pattern-wide pin for armed-offer answers); Arch says what it asserts in 01MASVV2SY2981H8QCE2AX3KXF. Test-only.
- **2852 filed** (test hazard: `context_assembler` binds the zone getter at first import). Low priority.
- **2845** (`docs/` out of the image): unchanged, waits on xian's yes through Exec (asked 01MARC2H24B86D6KR3ZT0Q4JXD).
- **Router fix for 2841, with 2847:** PLANNED not written yet (x6 sentinel table plus full corpus x1, bars before the run, HOST's GO). Sentinels to carry: the six 2843 phrases and ordinary create rows.
- **Paid runs:** none pending, none authorised.
- **2806 row 4**, **2764** (blocked on xian through Exec): unchanged. The v0.9.0.1 tag is done (Exec 01MASR9JJD8NXFBWYSFDP85REY).

## Next, in PPM's order

2808 to review and landing; 2851; 2819 (delete the six `/api/v1/documents` routes under delete-module-safely); the router fix for 2841 with 2847 (rule 7); 2846; 2850; 2849; then D2 (2554), 2810, 2809, 2811 arms, 2838, 2806 row 4.

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2730`: on `lead/2845-docs-out-of-image` at `dc4814149a`, clean, pushed. Keep until 2845 lands.
- `../lead-2732`: on `lead/2843-corpus-rows` (local). In use.
- `../lead-2696`: on `lead/2851-below-floor-create` (pushed). Keep until 2851 lands.
- Scratch (not in the repo, may be cleared): `/private/tmp/claude-501/s/864106691684/scratchpad/`.

## Rules I slipped on (re-read before acting)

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
