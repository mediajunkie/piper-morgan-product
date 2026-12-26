# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/26/2026-12-26-0647-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-26.

## State at 2026-12-26 07:31 PST (written during the 06:46 fire's drain)

- **Beta serves `dbaf230b2e`** (promotion 104, run 51965028173; HOST's row 01MASEV410HSDDQ0KE6X9K5V7A). No migration. 2845 is not in it.
- **Closed 12-26 on Web's served reads** (01MASEZD44HJYHPM7JRJD3ZHRM, 01MASF639SPBD684NK699EYSVS; CXO 01MASFAX3CGQ0NW3TCTD94NFZE): 2844, 2839, 2840, 2812, 2818, 2837 (CXO chose the app's general not-found sentence), 2835 (on the guard).
- **Open from that promotion:** 2842 (PPM's word on closing with row 2 deferred to 2847; asked 01MASF9G92JGTF9QXTRAEPRGTV), 2843 (the router's title; see below), 2816 (chunks not read on served; asked of HOST in the same mail), 2841 (router fix).
- **2843:** served, 1 of 4 phrases stored the date. `<title> due Dec 28` got no title from the router on that sample; `for 12/28` and `for friday` were given as the title and stored. PLANNED to HOST for a 36-call measurement, about $0.13, no candidate: 01MASFA60YJE8ZXQJ4KR65YTH1. **No call before HOST's GO.** Then the phrasings go into the 2841 and 2847 PLANNED as sentinels (Arch 01MASF1K4JS4KN0PN29D98R5DP).
- **2807** (one line, one day): ruled option A (Arch 01MASEACB6TXX00FPWRYP1TYHV; CXO's condition 01MASE8X0V35HA8X0P9F5P2TCT: no stored date words repeated; PPM 01MASEA5JCDZ6ASJWGW5FEH33N). Built in `../lead-2732` on `lead/2807-one-line-one-day`, one commit. Checks done: seven nearest files, three mutation checks, both enforcement files, mypy gate. Next: the wide run's result, branch push, review mail to Arch (cc HOST for the delete path, CXO, PPM), one squash with Arch-Review. The review mail must say: it is A; the shared function (`temporal_utils.due_day_of` in `answer_day`'s zone); the three unchecked places and why; a plain ordinal with no overdue word is not covered; the stored-date prints found and not changed, for CXO.
- **2845** (`docs/` out of the image): unchanged. Branch `lead/2845-docs-out-of-image`, `dc4814149a`. Arch-Review 01MARC56189C9DN7EVPV5GEVW0, Custody-Read 01MARCGP4Y0SDTAK581BYNCYDK. Waits only on xian's yes through Exec (asked 01MARC2H24B86D6KR3ZT0Q4JXD). Tell Exec first if the tip changes.
- **Router fix for 2841, with 2847:** the guard is served, so the PLANNED can be written (x6 sentinel table plus the full corpus x1, bars set before the run, HOST's GO). Measured 12-25: `remove <title>` routes 6 of 6; `delete <title>` and `clear <title>` are clarify 6 of 6. CXO's words for the kind question on a title-bearing delete ride 2841's acceptance. Arch's `accounts` nit rides its tip.
- **A lesson from today's reads:** a pin on a route's words must go through the app when the app's error handler can replace them (2837); and a served-read list must not state expected replies that depend on router arguments nobody measured (2843).
- **Paid runs:** one PLANNED awaiting HOST's GO (above). Nothing else authorised.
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
