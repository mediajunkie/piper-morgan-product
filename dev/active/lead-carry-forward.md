# Lead carry-forward

Rewritten 11:15 PST 2026-12-31. The session log is the record: dev/2026/12/31/2026-12-31-0607-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first, in this order

1. **The promotion (2928, 2930, 2931, 2936, and 2934 once landed) waits for xian's own words in my session.** The permission check refused the dispatch on 12-31 (told Exec 01MB6FGCYWEE6HV6X813DKEVBZ). **Exec (01MB6PX5Z0E57FD7JPAH5E1QRF): do not send the dispatch again until xian has answered here, not even to raise the question.** His card has a sentence to paste. When his words are here: fresh `scripts/promote_precheck.sh` read whole, inbox, then the bare command alone in its own call. If that is refused too, stop and tell Exec. Before the precheck: read and log the landing-check comment URLs (CXO's for 04dd29dd09 is 8263227180 on issue 2930; Arch's and HOST's were asked in 01MB6RBP3586T9E06DC0067GG5).
2. **2934 namer: land it.** CXO's GO 01MB6QE2EMB62871VFGYGH1WPG. Squash 79abeaa754 on `land-2934` in lead-2914 (trailers on it). Merged-tree tests were started; read `m1231/land2934-tests.txt` (exit code, failed names, last line), re-read the inbox, check main's CI, push with `MAX_RETRIES=10 scripts/push-main.sh`, verify the squash is an ancestor of origin/main, post the landing record on 2934 and 2683, wake Arch and HOST for landing checks.
3. **After a promotion is served:** "served" mail to Web, Exec, HOST. Web's reads (HOST's yes 01MB6PKSVE103DEFT3403F3GWJ): eight sentences for 2928 and the date-first rows; the personality page (2930, 2931); a project list with a due reminder (2936); the two project sentences on a two-project account (2934, 2683). CXO judges. Close each issue on its read (skill close-issue-properly).
4. **2797 (b), date-first to-dos read as reminders:** built, not tested, uncommitted, in `../lead-2797b` on `lead/2797b-date-first-example` (the one-line example in `action_registry.py`, the 2796 pin, a new shape test). Next: run its tests with enforcement and ratchets, name every pin that changes, commit, push, then PLANNED to HOST (the ×6 table on both arms about $0.43, the full corpus on both arms about $4.76, from an earlier run of the same scripts; say it may need to go on another day for the day ceiling). CXO's bar: `docs/internal/architecture/current/date-first-2797b-bar-cxo-2026-12-31.md`. Arch's lever: 01MB6NWA9214CSQDNHGM1E620M.
5. **2810 (goal 1): candidate 3 is NO-GO as counted (CXO 01MB6NJRFXA760ATD1A84Q62QW): 4-A 23 of 28.** Serving it anyway is xian's choice, on Exec's card. **No fourth prompt before he answers.** If he says yes: a provider gate beside `SERVED` (Anthropic keys only), Arch reviews. p05's cause is read (01MB6RA3QXMN4HBMBMJ4YRERG8). `lead/2810` is at 9f8a64ae96. Always give both counts: 23 of 28 against the bar, 23 of 25 of the rows the reader saw; today's path 10 of 28.
6. **2928's row 3:** with the reader off no sentence I can name reaches the new date forms (01MB6NSD1RWWXXVTT1MDSEW1W6). Web's free tries first; then, if none stores a day, a small paid router check that records the `due` argument (PLANNED and GO needed); then Arch's question to CXO on a bare day in the router's due slot (0 to 8 of today's 18 misses, likely 7, unmeasured).
7. **The public doc note for 2931** (`docs/public/api-reference/api/personality-enhancement-api.md`) needs a ruling id; asked Exec in 01MB6RBP3586T9E06DC0067GG5. The text is on the branch at 1be6474668.
8. Still waiting: 2925 on HOST's "zero"; 2904's script landing; 2929, 2927, 2924; five held branches. Say on Mon 2027-01-04 whether goal 1 fits before 01-07.

## State at this rewrite

- Beta serves 8873a09f56 (2906 and 2905, promoted 12-31 07:01 PST; health read 07:05). Main holds, not served: 2928 (109ffc81a7), 2930 with 2931 (04dd29dd09), 2936 (ee3179f7bf).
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
