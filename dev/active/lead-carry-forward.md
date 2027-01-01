# Lead carry-forward

Rewritten at the 06:46 fire on Fri 2027-01-01 (START). The session log is the record: dev/2027/01/01/2027-01-01-0449-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first, in this order

0. **Step 0 is GO (xian, via Exec 01MB9DS7KT04NE1B0GE7BS17S9): "Yes, I agree with that decision re the four routes."** Order: (1) a separate agent's breaking tests, committed and failing on main, before any build: DONE: commit 731c37084c on `lead/step0-breaking-tests` in lead-2696 (LOCAL ONLY: the pre-push hook refuses failing tests; raised with CIO), `95 failed, 3 passed` on main, both files read whole. **Arch ruled all six and pin 6 (01MB9EQ0EPX8XM1E3EA225JVNN; standing row key step0-rulings has each one).** NEXT: in lead-2696, change each test a ruling touches in its own commit citing Addendum 1 (rows for unreadable-router-plus-reader, `reader_asked`, `reader_due` as words, `reader_due_overruled`), then build `services/todo/create_due.py`, then re-point the five old tests plus 2820's. Where a ruling changes a test, change that test in its own commit with the ruling's id, before the build. (2) Build `services/todo/create_due.py` to Arch's note (`todo-create-due-decision-design-arch-2027-01-01.md`) until those tests pass; a test of the agent's that is wrong is changed with a reason in the commit, never silently; if the confirm path (pin 3) reads the date on its own for a reason, take it to Arch first. (3) Reviews, whole tree, landing, a read on beta. `lead/2810-piece` (2d4e308dc8) stays unlanded; the rest of goal 1 follows step 0. Practice changes: standing row lead-practice-0101.
1. **Next promotion carries 2538 row 3 (42460c3d98) and 2944's words (701e6877ad, landed 12:37 PST 01-01).** Staging serves 9057ba0950; Tests run 53196255375 on it was pending (a bounded wait is running). Then: precheck; mail Exec; dispatch; tell HOST. Then: Web quotes the whole Learning page for CXO; Arch wants one line that beta serves `setup-complete-notice.js`; CXO judges Docs' scratch read of 2538 row 3 (01MB9DF35107RE0FMNK0Q4JCMF); Arch closes 2538; I close 2944.
1b. **Landed today:** 2943, 2942, the baseline fix (4e8aff9ac2, after my archive turned main red), 2538 row 3, 2904 (1c73d9bb22). **Closed today:** 2943, 2942, 2843. Old v3 mail archived. CXO's measure 5 (20 everyday sentences, `everyday-sentences-set-cxo-2027-01-01.md`) has no baseline yet: "Lead or Web runs it", priced by HOST first; nobody has asked me by name.
2. **2797 (b) is NO-GO as counted** (16 of 662; CXO 01MB8XA0FV8CV329Y45W2XT283). Branch unmerged; 2797 open. **Main against itself: 7 of 661 rows move** (ACTUAL 01MB90T8QFAE2GP7Y9PJWX49MS), so the two-stage bar applies to the next router candidate, which is Arch's to design. Recordings of paid corpus arms are committed under `docs/internal/architecture/artifacts/router-corpus-recordings/`, greps first, same push as the ACTUAL (Arch's rule).
3. **2810 is a sprint 6 goal again** (the 12-31 yes stays ended; cite the new ruling only). **xian said yes 01-01: "Yes, as a sprint 6 goal" (R-2027-01-01-e, Exec 01MB98ZX6ZECNFP0YYT6FHH1TM): the reader, the answer turn and 2939's create namer. Not a spend approval; not the date-first follow-on. Start only when PPM says building may begin (before or on Fri 01-08). First run on a tree with 2937 and 2938.** Arch's date-gap ruling (refusal, 01MB90J9184MYXAT242KQTS95Y) goes in that build. Parked local commit 319cf76083 on `lead/2810-gate-parked` (tree lead-2730; never merge; not on origin). `lead/2810` on origin stays at 9f8a64ae96.
4. Later: 2925 on HOST's "zero", 2904's script landing, 2929, 2924, five held branches; 2939's lever and 2773 rows 2 and 3 are sprint 6. Say on Mon 2027-01-04 where goal 1 stands.
5. Ship 076 workstream review is sent (01MB8SCZZ7Z8YYF0YD2FC1CTDN). Exec corrected two of its counts: 34 promotions in the week, and four reds from my landings (12-26, 12-28, two on 12-31).

## State at this rewrite

- **Beta serves 2db607b38b** (promotion of 01-01, run 53172941096, health read `09:27:28 PST`). Closed 12-31: 2906, 2905, 2930, 2931, 2936, 2927, 2934, 2683, 2937, 2938. Not served: 2810's reader (stopped), 2797 (b) (stage 2 has its GO), 2942 (not landed).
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
