# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/26/2026-12-26-0647-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-26.

## State at 2026-12-26 09:52 PST (written during the 09:46 fire's drain)

- **Beta serves `dbaf230b2e`** (promotion 104). Main is ahead of it by 2807 and the 2843 title key.
- **2807: landed `83f76d10b7`, CLOSED 12-26.** No served row.
- **2843 title key: landed as squash `1912f3268f`** (Arch 01MASP14WHF2C74WCFBB6J07JC, HOST 01MASNVGF6WFJME8E4SFGE9J22, CXO 01MASNSCFXKNMAWDJJ2X915QZN); Arch and HOST validated the landing (01MASQ79N6552ECE95JBWKZYA2, 01MASQ8Q1NRDEX9E4HWHT88DFZ). **Owed:** promote once main's Tests run 51983382482 is green (precheck READY read whole, inbox re-read, dispatch in its own call, tell HOST at dispatch and when served); then Web reads `due Dec 28`, `due December 28`, `due Dec 28th` in fresh chats, plus CXO's fern sentence if cheap; then close 2843 on rows 1 and 2.
- **2808: built** in `../lead-2732` on local branch `lead/2808-overdue-line-offer` (not pushed), tip `7d3c43009b`: both CXO calls done (call 2 for the offer's path only; told CXO 01MASREWFYKBR49Y8AAX08Q4KB), plus two fixes the first wide run found (the "no" question armed where it is said; the read-claim pin's list). Second wide run going. (Older note follows.) CXO passed the words (01MASQG8KHEE7XQ5CZCX43DPZG): call 1, my off-list "no" sentence stands, add its test; call 2, the one-or-all question after the offer's yes says `(overdue, was due Mon, Dec 21, 2020)`. The tag comes from `todo_handlers.shared_title_line_tag`, which five callers share and whose 2794 ruling says "never the word overdue", so make it for the offer's path only and tell CXO. Then: wide run, push the branch, review mail to Arch and HOST citing CXO's mail, one squash.
- **2851: built and committed `4aab9e4c34`, 14 pins pass (81 with neighbours); mypy gate, wide run, branch push and build mail still owed.** (Older note follows.) Code and pins written in `../lead-2696` on local branch `lead/2851-below-floor-create`. Carrier: `inversion_live`'s per-turn route record, reason `sub_threshold`; declared on `create_todo` in the rail's ask-first slot (`router_filled_values`). One existing pin changed (`test_update_issue_live_path_2469.py`: the list of entries declaring the slot). Before it lands: creates' confidences from the 2841/2847 paid run (CXO's bar about 1 in 4 under 0.8). Free data in hand: 24 of 24 titled dated creates at 0.95 (12-26 measurement). Arch also wants a list of every write the older road reaches after a below-floor answer.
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
- `../lead-2732`: on `lead/2808-overdue-line-offer` (local). In use.
- `../lead-2696`: on `lead/2851-below-floor-create` (local). In use.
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
