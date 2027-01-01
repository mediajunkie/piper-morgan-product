# Lead carry-forward

Rewritten at the 06:46 fire on Fri 2027-01-01 (START). The session log is the record: dev/2027/01/01/2027-01-01-0449-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first, in this order

1. **2943 first (new-year test fix):** two tests in the 2735 ordinal file fail on main from 2027-01-01; main reads green only because no Tests run has happened since 12-31. Fix on `lead/year-words-2735-tests` at f8ef27d14c, in Arch's review (01MB8XD7RF9VAKE4VCD7BCEP83). Land it alone, first.
2. **2942 (Learning card label):** three reviews PASS. After 2943 lands, rebuild the squash on the new main (lead-2914, `land-2942`), run the whole tree, land. Its first whole-tree run: only the two 2943 failures, 31220 passed. Then promotion, Web's read of the card, CXO judges.
2b. **2797 (b) stage 2 ran and is NO-GO as counted** (16 of 662 rows moved; CXO 01MB8XA0FV8CV329Y45W2XT283). Branch unmerged; 2797 open. Owed: HOST's ledger match of the two COST lines (ACTUAL 01MB8X7QW9D4T42SRXARDAEACR). No new paid run without a new bar, price and GO.
3. **2810 is STOPPED** (xian withdrew the yes, Exec 01MB71BYCR6BPFD55PFWE6G840, 12-31). Nothing without a new word from xian through Exec. Parked local commit 319cf76083 on `lead/2810-gate-parked` (tree lead-2730; never merge; not on origin). `lead/2810` on origin stays at 9f8a64ae96.
4. Later: 2925 on HOST's "zero", 2904's script landing, 2929, 2924, five held branches; 2939's lever and 2773 rows 2 and 3 are sprint 6. Say on Mon 2027-01-04 where goal 1 stands.
5. Ship 076 workstream review is sent (01MB8SCZZ7Z8YYF0YD2FC1CTDN). Exec corrected two of its counts: 34 promotions in the week, and four reds from my landings (12-26, 12-28, two on 12-31).

## State at this rewrite

- **Beta serves c9d5df719b** (fourth promotion of 12-31, run 53074706295, health read `18:20:49 PST`). Closed 12-31: 2906, 2905, 2930, 2931, 2936, 2927, 2934, 2683, 2937, 2938. Not served: 2810's reader (stopped), 2797 (b) (stage 2 has its GO), 2942 (not landed).
- Promotions go under the standing grant with the bare command; mail Exec before dispatching (Exec 01MB72Z1AZD0M0N5J1BMGW9GGH).
- Sprint 5 goal 1: two of three parts served, the third carried to sprint 6 (PPM); goal 2 is met.
- Anthropic day ledger read 0.0 by HOST at its GO on 01-01. Every paid run needs a PLANNED and HOST's GO.
- The public push gate asks for `Ruling:` on anything under `docs/public` as well as the listed files. Check a landing's file list for that path before pushing.
- **A landing that adds or changes a file under `scripts/` runs `tests/unit/scripts` on the merged tree too** (the 2934 landing turned main's Tests red on the binder-user list; fixed in e32265f0b3 on 12-31). Before any promotion precheck, read `scripts/main-ci-status.sh`: the Tests run on the fix must be green.
- **Each 31 December from 16:00 Pacific to midnight, UTC is in the new year and a Pacific person is not.** Eleven date-label tests failed on main for that reason on 12-31; fixed in d1e0f38aed (tests now use the person's year). Arch's note: the 2821 file reads the year at import, so a run spanning midnight Pacific could still mismatch once a year.
- Write no estimated time anywhere (the stamp check refuses a commit). Read each mail plain, never through a pipe.

- GitHub's GraphQL limit was exhausted on the morning of 01-01: `sprint-truth.py` and `owner-label-check.py` read NOT MEASURED. Use `gh api repos/.../issues/N` (REST) for issue reads and creates when that happens.

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2914: `land-2942` at 69f60beb39 (to push). lead-2797b: `lead/2797b-date-first-example` at dee459d986, clean.
- lead-2730: `lead/2810` at 9f8a64ae96 and the parked gate commit. lead-counts: `lead/2904`. lead-2696: `lead/2809-seam2` (parked). lead-2732, lead-census: landed work only.
- Scratch: /private/tmp/claude-501/s/864106691684/scratchpad/m0101 (today) and m1231 (a reboot may clear them).
