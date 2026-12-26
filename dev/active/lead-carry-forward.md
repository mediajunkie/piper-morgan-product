# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/26/2026-12-26-0647-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-26.

## State at 2026-12-26 07:31 PST (written during the 06:46 fire's drain)

- **Beta serves `dbaf230b2e`** (promotion 104, run 51965028173; HOST's row 01MASEV410HSDDQ0KE6X9K5V7A). No migration. 2845 is not in it.
- **Closed 12-26 on Web's served reads** (01MASEZD44HJYHPM7JRJD3ZHRM, 01MASF639SPBD684NK699EYSVS; CXO 01MASFAX3CGQ0NW3TCTD94NFZE): 2844, 2839, 2840, 2812, 2818, 2837 (CXO chose the app's general not-found sentence), 2835 (on the guard).
- **Also closed 12-26:** 2842 (PPM: row 2 moved to 2847) and 2816 (PPM: the served chunk row moved to 2555; nothing calls the ingest, so no upload has chunks).
- **Open from that promotion:** 2843 and 2841.
- **2843, measured:** the router gives a create's title under the key `title` (21 of 24 titled samples) and the create path reads `text` and `task` only, so a titled, dated add gets the say-it-again reply. Proposed to Arch: read `title` (01MASGNQMNPZ53MN4YVWYWK8Z8; count corrected in 01MASGPFXH70HYF39PA5GY3PW5). Not built. Before building, read why the list is `text` and `task` only (issue 2411). The served turns that stored `for 12/28` and `for friday` as titles are not explained by the run; a traced turn with state would be its own PLANNED. The six phrases go in the 2841 and 2847 sentinel list (Arch).
- **2807:** branch `lead/2807-one-line-one-day` at `d9598b23b1` in `../lead-2732`, pushed. Review asked 01MASGGVEBGDH8AFQ72K7JDBF9. Lands as one squash with Arch-Review, and Custody-Read from HOST. The wide run was not repeated after the two-test fix; run it on the landing stack.
- **2808:** words and mechanics are in (CXO 01MASG22QS9JRPX046JTAMFVQM, Arch 01MASFVHSX6KZ5M3B8CDYP15WS, PPM 01MASGAQ6ZSGX5DHP4GVFRNT96). Build after 2807 lands. Send CXO the rendered six cases before landing.
- **2845** (`docs/` out of the image): unchanged. Branch `lead/2845-docs-out-of-image`, `dc4814149a`. Arch-Review 01MARC56189C9DN7EVPV5GEVW0, Custody-Read 01MARCGP4Y0SDTAK581BYNCYDK. Waits only on xian's yes through Exec (asked 01MARC2H24B86D6KR3ZT0Q4JXD). Tell Exec first if the tip changes.
- **Router fix for 2841, with 2847:** the guard is served, so the PLANNED can be written (x6 sentinel table plus the full corpus x1, bars set before the run, HOST's GO). Measured 12-25: `remove <title>` routes 6 of 6; `delete <title>` and `clear <title>` are clarify 6 of 6. CXO's words for the kind question on a title-bearing delete ride 2841's acceptance. Arch's `accounts` nit rides its tip.
- **A lesson from today's reads:** a pin on a route's words must go through the app when the app's error handler can replace them (2837); and a served-read list must not state expected replies that depend on router arguments nobody measured (2843).
- **Paid runs:** none pending, none authorised. The 2843 measurement ran once on 12-26 ($0.1333; COST mail 01MASGN2Z4Q6MYVPSG6HB5QXB7). Any run needs PLANNED, HOST's GO, then COST in its own mail.
- **2806 row 4**, **2764** (blocked on xian through Exec), **the v0.9.0.1 tag** (xian's hand), **counts from xian's beta runs** (private mail only): unchanged.

## Next, in PPM's order (PPM 01MARCE5B2VNBEZMBBMWEHNER4)

2807 to review and landing; 2808 (ask CXO for the words and Arch for the shape first); 2819 (delete the six `/api/v1/documents` routes under delete-module-safely; HOST reads the CI probe change); the router fix for 2841 with 2847; 2846; 2850, then 2849 (both measure first). After those: D2 (2554); 2810; 2809; 2811 arms; 2838; 2806 row 4.

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2730`: on `lead/2845-docs-out-of-image` at `dc4814149a`, clean, pushed. Keep until 2845 lands.
- `../lead-2732`: on `lead/2807-one-line-one-day`. In use.
- `../lead-2696`: free to reuse.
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
