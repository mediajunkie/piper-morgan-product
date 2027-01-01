# Lead carry-forward

Rewritten at the 06:46 fire on Fri 2027-01-01 (START). The session log is the record: dev/2027/01/01/2027-01-01-0449-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first, in this order

0. **MAIN IS RED (Code Quality, mailbox filename lint), from my mail archive: land the fix first.** `lead/archive-path-baseline` at f007cc8bfa (lead-2696), 23 baseline rows; review asked of Arch 01MB9B5GDSDK8D454XB053372C. On PASS: squash with the trailer, `PIPER_RED_MAIN_FIX` for that push alone, then read `main-ci-status`. Then push `lead/2944-not-counted` (b42182bf30, lead-2732; CXO's words 01MB9AKKDB9DQBMWYZVQBX81QD) and ask Arch's review.
1. **Landings waiting on the machine:** 2538 row 3, squash 42460c3d98 on `land-2538` (lead-census), three reviews in, whole-tree run in progress; then land, record on 2538, ask landing checks, promotion, Web's read with the copy forced to fail. 2904, squash 1c73d9bb22 on `land-2904` (lead-counts), Arch-Review 01MB9A32VBK281QJVESFRS8B6C and Custody-Read 01MB4CTHYEZZA1RP4SEQ644Z60; its whole-tree run goes after 2538's; then land and record.
1b. **Sprint 6 goal 1 (R-2027-01-01-e; building may start now, PPM):** branch `lead/2810-piece` at 2d4e308dc8 on origin (tree lead-2730): merged with main, the date refusal, the provider gate, `SERVED` False. **Next: the answer turn for 2773 rows 2 and 3** (Arch's design 01MB71PKPV062XN6AHG8PHFV5V; B-9: next message only, at most `REMAINDER_MAX_AGE_MINUTES`, not persisted, four pins; CXO's bars in `sprint6-todo-dates-piece-bars-cxo-2027-01-01.md` part B, question words "What should the to-do say? I'll set it for tomorrow. Say 'never mind' to leave it."). Then the create namer, the free replay for the no-worse row, run scripts, a PLANNED per run, three reviews. Closed today: 2943, 2942, 2843. Old v3 mail archived. 2944 traced, waits on CXO and Arch.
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
