# Lead carry-forward

Times, hashes and mail ids are from tool output in the session log `dev/2026/12/19/2026-12-19-0647-lead-code-log.md`.

## State at the 12-19 15:46 fire

**Served on beta (`3f4a0395e9`, promotion run 50549527164, 14:44 to 14:46 PT):** everything through 2724 (`1565206098`): 2722, 2723, group D cuts 1 to 5, 2717, 2719, 2720. No code is on main unpromoted.

**In my hands now: 2725** (no shared session default; the route mints an id). Branch `lead/2725-session-id` in `../lead-2696`. Reviews in hand: Arch PASS 01MA89WDTWWX8KA45BZKPAT8NY, HOST custody PASS 01MA89YFPYETY89GV9Y6DPWAJJ (covers `scripts/ratchet_ceilings.json` and the one-line label rename in the boundary enforcer). Arch's condition: quote the verdict line of a whole run on the tip that is squashed. That run (all of `tests/`, CI's shape) was started at the 15:48 entry; read its verdict and my own `exit=` line, and confirm the branch tip is on origin with `git ls-remote`.
- Then: squash into the lead worktree with both trailers, landing-tree checks (the 2725 route file, the 2710 linkage file, the 1816 file, `tests/unit/web`, `tests/intent`, enforcement whole, ratchets, mypy gate), custody trailer check, confirm the ceilings on main still read 338 and 189 before lowering to 337 and 167, no promotion running, push, verify.
- Landing mail to Arch and HOST (PPM cc) must say: the verdict line; that the pre-landing run found the 1816 route test reaching a real database and how it was fixed (no assertion changed in five test files); that my runs left a conversation row keyed by the old literal in the local database the tests reach, untouched (HOST's call); that `tests/integration/test_api_degradation_integration.py` posts signed in with no session id and no fake database, so each post now makes its own row in the test database (I confirmed only this one file; my 15:48 log entry said three, which is wrong).
- After landing: Tests green, precheck READY, promote, then Web's served check as PPM wrote it (01MA8A659GAMBHFDT8G00C516V: two session-less posts from the scratch account, the sidebar, delete both, one ordinary chat turn). HOST's follow-up row for a possible old literal-id row on a served host is on the issue; the read is xian's through Exec.

**Waiting on others:**
- 2724, 2723, 2722, 2720 closes: Web's 12-20 reads and CXO's judgement. The 12-19 halves passed (2724: Web 01MA883FSDVBF4TZY4J5A97YTC, CXO 01MA88NZNABW5C8V9XAPBV3DKN). Reconcile 2720's Wanted list before closing it.

**Closed today:** 2719 (completed), 2718 (not planned, superseded by 2725).

**Unchanged waits:** the likely-live group D set (xian's served count, through Exec); 2580 step 4; 2710, 2716, 2159, 2704 (12-24), 2703, 2683, 2676 (12-21); closes deferred on HOST's served reads (2653, 2640, 2643, 2661, 2647, 2610 item 1); 2139 is PPM's call.

**Rules learned today:** my "full suite" (`tests/unit` plus two files) is not CI's: a signature or route change needs all of `tests/` in CI's shape before review; when a default is removed, grep the tests for the old value sent explicitly, since a test may have used it to skip a write; a patch that makes a shared factory raise can break another use of it on the same path, so copy the neighbouring tests' fake; measure an option alone before offering it (2718 option D); count a diff's "gone" and "restated" lines separately.
