# Lead carry-forward

Rewritten 11:15 PST 2026-12-31. The session log is the record: dev/2026/12/31/2026-12-31-0607-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first, in this order

1. **2810 is STOPPED: xian withdrew the yes (Exec 01MB71BYCR6BPFD55PFWE6G840, 12-31).** Do nothing on it without a new word from xian through Exec. The unfinished provider gate is one LOCAL commit 319cf76083 on `lead/2810-gate-parked` (tree lead-2730; switch on in it; never merge; not on origin). `lead/2810` on origin stays at 9f8a64ae96.
2. **Done 12-31:** the public page note for 2931 landed, 8e8d564092 (R-2026-12-31-a).
4. **Done 12-31:** 2939's interim line is served and read (the issue stays open for the sprint 6 lever); 2938 and 2937 are CLOSED. Remember: the promotion gate reads the Tests run of the commit STAGING SERVES, and a test-only commit does not redeploy staging.
5. **2797 (b) stage 2 (FIRST THING 01-01: HOST gives the GO at its first fire after a fresh ledger read, 01MB7KMJ9YPN0M57HT2GJDBHTB; branch tip dee459d986, tests `16025 passed`, Arch's PASS carries, 01MB7KH44JZ18C2YXYKVPKGRQV; re-merge and resend the tip if main's runtime moves):** HOST's GO on the next working session; merge main into `lead/2797b-date-first-example` first and give HOST the new tip and diff stat.
6. Later: 2938 (title under `description`), 2925 on HOST's "zero", 2904's script landing, 2929, 2924, five held branches. Say on Mon 2027-01-04 where goal 1 stands (PPM: met in part).

## State at this rewrite

- **Beta serves c9d5df719b** (fourth promotion of 12-31, run 53074706295, health read `18:20:49 PST`). Closed 12-31: 2906, 2905, 2930, 2931, 2936, 2927, 2934, 2683, 2937, 2938. Not served: 2810's reader (stopped), 2797 (b) (stage 2 owed).
- Promotions go under the standing grant with the bare command; mail Exec before dispatching (Exec 01MB72Z1AZD0M0N5J1BMGW9GGH).
- Sprint 5 goal 1 is AT RISK (told Exec 01MB68KY2WGCSW8MVREMMZXPRY); goal 2 is met.
- Anthropic spend today by HOST's ledger after the namer: 7.71983 of 15.00; then the p05 diagnosis $0.0227 (ACTUAL sent, match not yet read). Every further paid run needs a PLANNED and HOST's GO.
- The public push gate asks for `Ruling:` on anything under `docs/public` as well as the listed files. Check a landing's file list for that path before pushing.
- **A landing that adds or changes a file under `scripts/` runs `tests/unit/scripts` on the merged tree too** (the 2934 landing turned main's Tests red on the binder-user list; fixed in e32265f0b3 on 12-31). Before any promotion precheck, read `scripts/main-ci-status.sh`: the Tests run on the fix must be green.
- **Each 31 December from 16:00 Pacific to midnight, UTC is in the new year and a Pacific person is not.** Eleven date-label tests failed on main for that reason on 12-31; fixed in d1e0f38aed (tests now use the person's year). Arch's note: the 2821 file reads the year at import, so a run spanning midnight Pacific could still mismatch once a year.
- Write no estimated time anywhere (the stamp check refuses a commit). Read each mail plain, never through a pipe.

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2732: `land-2930` (landed). lead-census: `land-2936` (landed). lead-2914: `land-2934` at 79abeaa754 (to push).
- lead-2730: `lead/2810` at 9f8a64ae96. lead-2797b: the date-first example, uncommitted.
- lead-counts: `lead/2904`. lead-2696: `lead/2809-seam2` (parked).
- Scratch: /private/tmp/claude-501/s/864106691684/scratchpad/m1231 (run folders, mail drafts, test outputs; a reboot may clear it).
