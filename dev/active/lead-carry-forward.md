# Lead carry-forward

Rewritten 11:15 PST 2026-12-31. The session log is the record: dev/2026/12/31/2026-12-31-0607-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first, in this order

1. **2810 provider gate (xian's yes R-2026-12-31-b, relayed by Exec 01MB6ZQYTGJ9JSFJP0CP2D0M5K):** on `lead/2810` (tree lead-2730, tip 9f8a64ae96). The reader runs only when the turn's provider is Anthropic, decided from the same provider resolution that serves the call; an OpenAI turn makes no reader call and stores today's result, with a pin; `SERVED` turned on in the same commit; `Ruling: R-2026-12-31-b` on the commit; no prompt change. Add `todo_detail_read_run_2810.py` to `BINDER_USERS` in `tests/unit/scripts/test_dev_key_binding_2340.py` and run `tests/unit/scripts`. Arch reviews (shape 01MB700ZAQ57RAYGNYERSFHRDD), HOST custody-reads the gate and the switch (01MB70C3FRY09CPMFK640TA4F9). Then land, promote (xian's yes was for one promotion; ask through Exec whether the next needs his words again), Web's eight sentences (`todo-detail-reader-2810-served-read-cxo-2026-12-31.md`), CXO judges.
2. **The public page note for 2931** (`docs/public/api-reference/api/personality-enhancement-api.md`; text on branch `lead/2930-2931-personality-page` at 1be6474668, patch in scratch): commit with `Ruling: R-2026-12-31-a` and Arch's check id 01MB6RFSDMEB40XPRNJ5VZ2WXW. The removal is served, so it may go.
3. **2937:** candidate on `lead/2937-due-slot-bare-day` at 3df5786185 (tree lead-census). Send for Arch's review (ten pin moves) and HOST's landing-check needs; then PLANNED for CXO's bar (the 28 rows with and without it; the bar says recorded arguments plus the date step).
4. **Web's served reads on 889cd2de04** ("served" mail 01MB71419D6P7RKMEAAV6B8SRW): close 2928, 2930, 2931, 2936, 2934 with 2683, and 2927 on CXO's judgement of each (skill close-issue-properly).
5. **2797 (b) stage 2:** HOST's GO on the next working session; merge main into `lead/2797b-date-first-example` first and give HOST the new tip and diff stat.
6. Later: 2938 (title under `description`), 2925 on HOST's "zero", 2904's script landing, 2929, 2924, five held branches. Say on Mon 2027-01-04 where goal 1 stands (PPM: met in part).

## State at this rewrite

- **Beta serves 889cd2de04** (promoted 12-31, run 53042945023, health read `13:46:31 PST`): 2928, 2930 with 2931, 2936, 2934, 2927. Not served: 2810's reader, 2797 (b), 2937.
- Sprint 5 goal 1 is AT RISK (told Exec 01MB68KY2WGCSW8MVREMMZXPRY); goal 2 is met.
- Anthropic spend today by HOST's ledger after the namer: 7.71983 of 15.00; then the p05 diagnosis $0.0227 (ACTUAL sent, match not yet read). Every further paid run needs a PLANNED and HOST's GO.
- The public push gate asks for `Ruling:` on anything under `docs/public` as well as the listed files. Check a landing's file list for that path before pushing.
- **A landing that adds or changes a file under `scripts/` runs `tests/unit/scripts` on the merged tree too** (the 2934 landing turned main's Tests red on the binder-user list; fixed in e32265f0b3 on 12-31). Before any promotion precheck, read `scripts/main-ci-status.sh`: the Tests run on the fix must be green.
- Write no estimated time anywhere (the stamp check refuses a commit). Read each mail plain, never through a pipe.

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2732: `land-2930` (landed). lead-census: `land-2936` (landed). lead-2914: `land-2934` at 79abeaa754 (to push).
- lead-2730: `lead/2810` at 9f8a64ae96. lead-2797b: the date-first example, uncommitted.
- lead-counts: `lead/2904`. lead-2696: `lead/2809-seam2` (parked).
- Scratch: /private/tmp/claude-501/s/864106691684/scratchpad/m1231 (run folders, mail drafts, test outputs; a reboot may clear it).
